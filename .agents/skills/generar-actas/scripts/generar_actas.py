#!/usr/bin/env python3
"""Completa un fichero de actas a partir de las notas provisionales.

Uso:
    python generar_actas.py
    python generar_actas.py --grupo FPIB-Junio26
    python generar_actas.py --base-dir /ruta/al/proyecto
"""

from __future__ import annotations

import argparse
import csv
import math
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import xlrd
import xlwt
from openpyxl import load_workbook


INPUT_ACTA_SUFFIXES = (".xlsx", ".xlsm", ".xltx", ".xltm", ".xls")


@dataclass(frozen=True)
class ActaSheet:
    """Representación simple de una hoja del acta."""

    name: str
    rows: list[list[Any]]


@dataclass(frozen=True)
class ActaWorkbook:
    """Representación simple y portable del libro de actas."""

    sheets: list[ActaSheet]


@dataclass(frozen=True)
class ActaColumns:
    """Índices de las columnas relevantes dentro de la hoja del acta."""

    nombre: int
    dni: int
    nota_numerica: int
    calificacion: int


@dataclass
class FileConfig:
    weight: float
    min_grade: float | None
    sheet: str | None
    column: str | None


@dataclass(frozen=True)
class StudentGrade:
    """Nota consolidada de un alumno."""

    dni: str
    nota: float | None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Completa actas descargadas del campus virtual a partir de CALIFICACIONES/<Grupo>/notas_provisionales.xlsx"
    )
    parser.add_argument(
        "--base-dir",
        default=None,
        help="Raíz del proyecto. Por defecto se calcula automáticamente.",
    )
    parser.add_argument(
        "--grupo",
        default=None,
        help="Grupo concreto. Si no se indica, se intenta inferir cuando solo exista uno en CALIFICACIONES/.",
    )
    return parser.parse_args()


def project_root_from_script() -> Path:
    return Path(__file__).resolve().parents[5]


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def normalize_text(value: Any) -> str:
    import unicodedata

    text = str(value or "").strip().lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = text.replace("_", " ")
    text = " ".join(text.split())
    return text


def normalize_dni(value: Any) -> str:
    return normalize_text(value).replace(" ", "").upper()


def infer_group(calificaciones_dir: Path, requested_group: str | None) -> str:
    if requested_group:
        return requested_group

    candidates = sorted(path.name for path in calificaciones_dir.iterdir() if path.is_dir())
    if len(candidates) == 1:
        return candidates[0]
    raise FileNotFoundError(
        "No se puede inferir el grupo automáticamente. Usa --grupo y asegúrate de que existe CALIFICACIONES/<Grupo>/notas_provisionales.xlsx"
    )


def latest_acta_file(consolidacion_dir: Path) -> Path | None:
    try:
        md_path = consolidacion_dir / "consolidacion.md"
        weights_and_mins = parse_consolidacion(md_path) if md_path.exists() else {}
        grade_files = [n.lower() for n in weights_and_mins.keys()]
    except Exception:
        grade_files = []

    candidates = [
        path
        for path in consolidacion_dir.iterdir()
        if path.is_file()
        and any(path.name.lower().endswith(suffix) for suffix in INPUT_ACTA_SUFFIXES)
        and "-cumplimentadas" not in path.stem.lower()
        and "notas-consolidadas" not in path.stem.lower()
        and path.name.lower() not in grade_files
        and not path.name.startswith("~$")
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda item: item.stat().st_mtime)


def load_acta_workbook(path: Path) -> ActaWorkbook:
    if path.suffix.lower() == ".xls":
        workbook = xlrd.open_workbook(path)
        sheets = []
        for sheet in workbook.sheets():
            rows = [sheet.row_values(row_index) for row_index in range(sheet.nrows)]
            sheets.append(ActaSheet(name=sheet.name, rows=rows))
        return ActaWorkbook(sheets=sheets)

    workbook = load_workbook(path, data_only=False)
    sheets: list[ActaSheet] = []
    for worksheet in workbook.worksheets:
        rows = [list(row) for row in worksheet.iter_rows(values_only=True)]
        sheets.append(ActaSheet(name=worksheet.title, rows=rows))
    return ActaWorkbook(sheets=sheets)


def find_header_row(sheet: ActaSheet) -> tuple[int, ActaColumns]:
    aliases = {
        "nombre": {
            "nombre del estudiante",
            "nombre estudiante",
            "nombre alumno",
            "estudiante",
            "nom del estudiant",
            "nombre",
        },
        "dni": {
            "numero de identificacion",
            "numero identificacion",
            "número de identificación",
            "numero de identificacion (dni)",
            "dni",
            "identificacion",
            "nif",
        },
        "nota_numerica": {
            "nota numerica",
            "nota numérica",
            "nota",
            "nota final",
        },
        "calificacion": {
            "calificacion del alumno",
            "calificación del alumno",
            "calificacion",
            "qualificacio de l'alumne",
        },
    }

    for row_index, row in enumerate(sheet.rows):
        normalized = [normalize_text(cell) for cell in row]
        mapping: dict[str, int] = {}
        for column_index, value in enumerate(normalized):
            for key, values in aliases.items():
                if value in values and key not in mapping:
                    mapping[key] = column_index
        if {"nombre", "dni", "nota_numerica", "calificacion"}.issubset(mapping):
            return (
                row_index,
                ActaColumns(
                    nombre=mapping["nombre"],
                    dni=mapping["dni"],
                    nota_numerica=mapping["nota_numerica"],
                    calificacion=mapping["calificacion"],
                ),
            )

    raise ValueError(
        f"No se han localizado las columnas requeridas en la hoja '{sheet.name}'."
    )


def parse_consolidacion(md_path: Path) -> dict[str, FileConfig]:
    config = {}
    with open(md_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip() or line.strip().startswith("|-"): continue
            parts = [p.strip() for p in line.split('|')]
            if len(parts) < 4: continue
            
            filename = parts[1]
            if filename.lower() == "fichero" or not filename:
                continue
                
            weight_str = parts[2].replace(",", ".")
            min_str = parts[3].replace(",", ".") if len(parts) > 3 and parts[3] else ""
            sheet_str = parts[4] if len(parts) > 4 and parts[4] else None
            col_str = parts[5] if len(parts) > 5 and parts[5] else None
            
            try:
                w = float(weight_str)
                m = float(min_str) if min_str else None
                config[filename] = FileConfig(weight=w, min_grade=m, sheet=sheet_str, column=col_str)
            except ValueError:
                pass
    return config


def load_single_grades(file_path: Path, sheet_name: str | None = None, column_name: str | None = None) -> dict[str, float]:
    expected_col = normalize_text(column_name) if column_name else None

    def match_nota_col(h: str) -> bool:
        if expected_col:
            return h == expected_col
        return "nota" in h or "nota total" in h or "nota_total" in h

    if file_path.suffix.lower() == ".csv":
        grades = {}
        with open(file_path, newline='', encoding="utf-8") as csvfile:
            reader = csv.reader(csvfile)
            headers = next(reader, None)
            if not headers: return {}
            normalized = [normalize_text(h) for h in headers]
            dni_idx = None
            nota_idx = None
            for idx, h in enumerate(normalized):
                if h in ["dni", "identificacion", "nif"]: dni_idx = idx
                if match_nota_col(h): nota_idx = idx
            
            if dni_idx is None or nota_idx is None:
                return {}
            
            for row in reader:
                if len(row) <= max(dni_idx, nota_idx): continue
                dni = normalize_dni(row[dni_idx])
                if not dni: continue
                try:
                    nota = float(row[nota_idx].replace(",", "."))
                    grades[dni] = nota
                except ValueError:
                    pass
        return grades
    elif file_path.suffix.lower() == ".xls":
        import xlrd
        workbook = xlrd.open_workbook(file_path)
        if sheet_name:
            worksheet = workbook.sheet_by_name(sheet_name)
        else:
            try:
                worksheet = workbook.sheet_by_name("Resultados")
            except xlrd.biffh.XLRDError:
                worksheet = workbook.sheet_by_index(0)

        header_row_index = None
        dni_idx = None
        nota_idx = None
        for row_index in range(worksheet.nrows):
            row = worksheet.row_values(row_index)
            normalized = [normalize_text(str(cell)) for cell in row]
            for idx, cell in enumerate(normalized):
                if cell in ["dni", "identificacion", "nif"]: dni_idx = idx
                if match_nota_col(cell): nota_idx = idx
            if dni_idx is not None and nota_idx is not None:
                header_row_index = row_index
                break
                
        if header_row_index is None:
            return {}

        grades = {}
        for row_index in range(header_row_index + 1, worksheet.nrows):
            row = worksheet.row_values(row_index)
            if not row:
                continue
            dni = normalize_dni(str(row[dni_idx]) if dni_idx < len(row) else "")
            if not dni:
                continue
            nota_value = row[nota_idx] if nota_idx < len(row) else None
            if nota_value in (None, ""):
                continue
            try:
                nota = float(str(nota_value).replace(",", "."))
                grades[dni] = nota
            except ValueError:
                pass
        return grades
    else:
        workbook = load_workbook(file_path, data_only=True)
        if sheet_name:
            worksheet = workbook[sheet_name]
        else:
            worksheet = workbook["Resultados"] if "Resultados" in workbook.sheetnames else workbook.active
        
        header_row_index = None
        dni_idx = None
        nota_idx = None
        for row_index, row in enumerate(worksheet.iter_rows(values_only=True), start=1):
            normalized = [normalize_text(cell) for cell in row]
            for idx, cell in enumerate(normalized):
                if cell in ["dni", "identificacion", "nif"]: dni_idx = idx
                if match_nota_col(cell): nota_idx = idx
            if dni_idx is not None and nota_idx is not None:
                header_row_index = row_index
                break
                
        if header_row_index is None:
            return {}

        grades = {}
        for row in worksheet.iter_rows(min_row=header_row_index + 1, values_only=True):
            if not row:
                continue
            dni = normalize_dni(row[dni_idx] if dni_idx < len(row) else "")
            if not dni:
                continue
            nota_value = row[nota_idx] if nota_idx < len(row) else None
            if nota_value in (None, ""):
                continue
            try:
                nota = float(str(nota_value).replace(",", "."))
                grades[dni] = nota
            except ValueError:
                pass
        return grades


def load_consolidated_grades(consolidacion_dir: Path) -> tuple[dict[str, StudentGrade], dict[str, dict[str, float]], dict[str, FileConfig]]:
    md_path = consolidacion_dir / "consolidacion.md"
    if not md_path.exists():
        raise FileNotFoundError(f"No se encuentra el fichero consolidacion.md en {consolidacion_dir}")
        
    weights_and_mins = parse_consolidacion(md_path)
    if not weights_and_mins:
        raise ValueError("No se han encontrado ponderaciones válidas en consolidacion.md")
        
    student_file_grades: dict[str, dict[str, float]] = {}
    
    for filename, config in weights_and_mins.items():
        file_path = consolidacion_dir / filename
        if not file_path.exists():
            raise FileNotFoundError(f"El fichero referenciado {filename} no existe en {consolidacion_dir}")
            
        grades = load_single_grades(file_path, config.sheet, config.column)
        for dni, nota in grades.items():
            if dni not in student_file_grades:
                student_file_grades[dni] = {}
            student_file_grades[dni][filename] = nota
            
    final_grades: dict[str, float] = {}
    
    for dni, file_grades in student_file_grades.items():
        failed_minimum_grade = None
        
        # Comprobar condiciones de nota mínima
        for filename, config in weights_and_mins.items():
            if config.min_grade is not None:
                nota = file_grades.get(filename, 0.0)
                if nota < config.min_grade:
                    if failed_minimum_grade is None or nota < failed_minimum_grade:
                        failed_minimum_grade = nota
                        
        if failed_minimum_grade is not None:
            final_grades[dni] = failed_minimum_grade
        else:
            total = 0.0
            for filename, config in weights_and_mins.items():
                nota = file_grades.get(filename, 0.0)
                total += nota * config.weight
            final_grades[dni] = total

    result = {}
    for dni, nota in final_grades.items():
        result[dni] = StudentGrade(dni=dni, nota=round(nota, 1))
        
    return result, student_file_grades, weights_and_mins


def fill_acta_rows(sheet: ActaSheet, header_row_index: int, columns: ActaColumns, grades: dict[str, StudentGrade]) -> ActaSheet:
    updated_rows = [list(row) for row in sheet.rows]

    for row in updated_rows[header_row_index + 1 :]:
        row_length_needed = max(columns.nombre, columns.dni, columns.nota_numerica, columns.calificacion) + 1
        if len(row) < row_length_needed:
            row.extend([""] * (row_length_needed - len(row)))

        dni = normalize_dni(row[columns.dni])
        grade = grades.get(dni)
        if grade is None or grade.nota is None:
            row[columns.nota_numerica] = ""
            row[columns.calificacion] = "SP"
            continue

        rounded = round(grade.nota, 1)
        row[columns.nota_numerica] = rounded
        row[columns.calificacion] = "MH" if rounded >= 9.5 else ""

    return ActaSheet(name=sheet.name, rows=updated_rows)


def save_as_xlsx(workbook: ActaWorkbook, output_path: Path) -> None:
    from openpyxl import Workbook
    target = Workbook()
    if target.active:
        target.remove(target.active)

    for sheet in workbook.sheets:
        worksheet = target.create_sheet(title=sheet.name[:31] or "Hoja1")
        for row_index, row in enumerate(sheet.rows, start=1):
            for col_index, value in enumerate(row, start=1):
                cell = worksheet.cell(row=row_index, column=col_index, value=value)
                if isinstance(value, float) and not math.isnan(value):
                    cell.number_format = '0.0'

    target.save(str(output_path))



def generate_output_filename(input_path: Path) -> Path:
    return input_path.with_name(f"{input_path.stem}-Cumplimentadas.xlsx")


def generate_notas_consolidadas_xlsx(output_path: Path, student_names_map: dict[str, str], student_file_grades: dict[str, dict[str, float]], weights_and_mins: dict[str, FileConfig], final_grades: dict[str, StudentGrade]) -> None:
    from openpyxl import Workbook
    from openpyxl.worksheet.table import Table, TableStyleInfo
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    if ws is None:
        ws = wb.create_sheet()
    ws.title = "Consolidado"

    filenames = list(weights_and_mins.keys())
    
    headers = ["DNI", "Nombre"] + filenames + ["Nota Final (Calculada)", "Nota Final (Fórmula)"]
    ws.append(headers)
    
    row_idx = 2
    for dni, nombre in sorted(student_names_map.items(), key=lambda x: str(x[1])):
        grades = student_file_grades.get(dni, {})
        row_data: list[Any] = [dni, nombre]
        
        file_col_letters = {}
        col_letter_idx = 3
        
        for filename in filenames:
            file_grade = grades.get(filename, "")
            row_data.append(file_grade)
            file_col_letters[filename] = get_column_letter(col_letter_idx)
            col_letter_idx += 1
            
        python_final_grade = final_grades.get(dni)
        if python_final_grade is not None and python_final_grade.nota is not None:
            row_data.append(python_final_grade.nota)
        else:
            row_data.append("")
            
        formula_col_letter = get_column_letter(col_letter_idx + 1)
        
        minimum_checks = []
        sum_parts = []
        for filename in filenames:
            col_letter = file_col_letters[filename]
            cell_ref = f"{col_letter}{row_idx}"
            config = weights_and_mins[filename]
            sum_parts.append(f"IF(ISNUMBER({cell_ref}), {cell_ref}*{config.weight}, 0)")
            if config.min_grade is not None:
                minimum_checks.append((cell_ref, config.min_grade))
                
        sum_expr = " + ".join(sum_parts)
        
        if not minimum_checks:
            formula = f"={sum_expr}"
        else:
            formula = "="
            for cell_ref, min_grade in minimum_checks:
                formula += f'IF(AND(ISNUMBER({cell_ref}), {cell_ref}<{min_grade}), {cell_ref}, '
            formula += sum_expr
            formula += ")" * len(minimum_checks)
            
        row_data.append(formula)
        ws.append(row_data)
        row_idx += 1
        
    if row_idx > 2:
        end_col_letter = get_column_letter(len(headers))
        end_row = row_idx - 1
        ref = f"A1:{end_col_letter}{end_row}"
        tab = Table(displayName="NotasConsolidadas", ref=ref)
        style = TableStyleInfo(name="TableStyleMedium9", showFirstColumn=False, showLastColumn=False, showRowStripes=True, showColumnStripes=False)
        tab.tableStyleInfo = style
        ws.add_table(tab)
        
    wb.save(str(output_path))


def process_acta(acta_path: Path, consolidacion_dir: Path) -> Path:
    grades, student_file_grades, weights_and_mins = load_consolidated_grades(consolidacion_dir)
    output_path = generate_output_filename(acta_path)
    
    student_names_map = {}
    updated_main_sheet = False

    if acta_path.suffix.lower() == ".xlsx":
        from openpyxl import load_workbook
        
        shutil.copy2(acta_path, output_path)
        wb = load_workbook(output_path)
        
        for ws in wb.worksheets:
            rows = list(ws.iter_rows(values_only=True))
            sheet_mock = ActaSheet(name=ws.title, rows=rows)
            
            try:
                header_row_index, columns = find_header_row(sheet_mock)
            except ValueError:
                continue
                
            for row in rows[header_row_index + 1:]:
                if len(row) > max(columns.dni, columns.nombre):
                    dni_val = row[columns.dni]
                    nombre_val = row[columns.nombre]
                    dni = normalize_dni(str(dni_val) if dni_val is not None else "")
                    nombre = str(nombre_val) if nombre_val is not None else ""
                    if dni:
                        student_names_map[dni] = nombre

            for row_idx in range(header_row_index + 2, len(rows) + 1):
                dni_cell = ws.cell(row=row_idx, column=columns.dni + 1).value
                dni = normalize_dni(str(dni_cell) if dni_cell is not None else "")
                
                grade = grades.get(dni)
                if grade is None or grade.nota is None:
                    ws.cell(row=row_idx, column=columns.nota_numerica + 1).value = ""
                    ws.cell(row=row_idx, column=columns.calificacion + 1).value = "SP"
                    continue
                    
                rounded = round(grade.nota, 1)
                ws.cell(row=row_idx, column=columns.nota_numerica + 1).value = rounded
                ws.cell(row=row_idx, column=columns.calificacion + 1).value = "MH" if rounded >= 9.5 else ""
                
            updated_main_sheet = True
            
        if not updated_main_sheet:
            raise ValueError("No se ha encontrado ninguna hoja con las columnas requeridas del acta.")
            
        wb.save(str(output_path))
    else:
        workbook = load_acta_workbook(acta_path)
        updated_sheets: list[ActaSheet] = []

        for sheet in workbook.sheets:
            try:
                header_row_index, columns = find_header_row(sheet)
            except ValueError:
                updated_sheets.append(sheet)
                continue
                
            for row in sheet.rows[header_row_index + 1 :]:
                if len(row) > max(columns.dni, columns.nombre):
                    dni = normalize_dni(str(row[columns.dni]))
                    nombre = str(row[columns.nombre])
                    if dni:
                        student_names_map[dni] = nombre

            updated_sheets.append(fill_acta_rows(sheet, header_row_index, columns, grades))
            updated_main_sheet = True

        if not updated_main_sheet:
            raise ValueError("No se ha encontrado ninguna hoja con las columnas requeridas del acta.")

        save_as_xlsx(ActaWorkbook(sheets=updated_sheets), output_path)

    notas_consolidadas_path = consolidacion_dir / "notas-consolidadas.xlsx"
    generate_notas_consolidadas_xlsx(notas_consolidadas_path, student_names_map, student_file_grades, weights_and_mins, grades)
    print(f"Fichero de notas consolidadas generado en: {notas_consolidadas_path}")
    print(f"Acta cumplimentada generada en: {output_path}")
    
    return output_path


def main() -> int:
    args = parse_args()
    base_dir = Path(args.base_dir).resolve() if args.base_dir else project_root_from_script()
    calificaciones_dir = base_dir / "CALIFICACIONES"

    ensure_dir(calificaciones_dir)

    try:
        grupo = infer_group(calificaciones_dir, args.grupo)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    consolidacion_dir = calificaciones_dir / grupo / "ConsolidacionNotas"
    if not consolidacion_dir.exists():
        print(
            f"No existe el directorio de consolidación esperado: {consolidacion_dir}",
            file=sys.stderr,
        )
        return 1

    acta_path = latest_acta_file(consolidacion_dir)
    if acta_path is None:
        print(
            "No se ha encontrado ningún fichero de actas dentro de ConsolidacionNotas/. Copia dentro el Excel descargado del campus virtual.",
            file=sys.stderr,
        )
        return 1

    try:
        output_path = process_acta(acta_path, consolidacion_dir)
    except Exception as exc:
        print(f"Error procesando actas: {exc}", file=sys.stderr)
        return 1
    print(f"Acta cumplimentada generada en: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

