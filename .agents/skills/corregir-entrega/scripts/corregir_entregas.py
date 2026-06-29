#!/usr/bin/env python3
"""Corrige entregas descargadas y consolida las calificaciones provisionales.

Uso:
    python corregir_entregas.py
    python corregir_entregas.py --grupo FPIB-Junio26
    python corregir_entregas.py --base-dir /ruta/al/proyecto
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import unittest
import zipfile
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median
from typing import Any

from openpyxl import Workbook
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter


ARCHIVE_SUFFIXES = (".zip", ".tar", ".tar.gz", ".tgz")


@dataclass(frozen=True)
class TestMeta:
    """Metadatos de un test del corrector."""

    test_id: str
    puntos: float
    descripcion: str


@dataclass(frozen=True)
class StudentResult:
    """Resultado consolidado de un alumno."""

    grupo: str
    dni: str
    test_statuses: dict[str, str]
    nota_total: float


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Corrige entregas dentro de ENTREGAS y genera CALIFICACIONES/<Grupo>/notas_provisionales.xlsx, notas_definitivas.xlsx y un export _dlsi.txt"
    )
    parser.add_argument(
        "--base-dir",
        default=None,
        help="Raíz del proyecto. Por defecto se calcula automáticamente.",
    )
    parser.add_argument(
        "--grupo",
        default=None,
        help="Nombre de un grupo concreto. Si no se indica, se procesan todos los grupos encontrados.",
    )
    return parser.parse_args()


def project_root_from_script() -> Path:
    return Path(__file__).resolve().parents[4]


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def derive_names(grupo: str) -> tuple[str, str]:
    partes = grupo.split("-")
    sufijo = "".join(partes[:-1]) + "_" + partes[-1] if len(partes) > 1 else grupo
    return f"Recursos_{sufijo}", f"corrector_{sufijo}"


def is_supported_archive(path: Path) -> bool:
    lower_name = path.name.lower()
    return any(lower_name.endswith(suffix) for suffix in ARCHIVE_SUFFIXES)


def extract_archive(archive_path: Path, destination: Path) -> None:
    lower_name = archive_path.name.lower()
    if lower_name.endswith(".zip"):
        with zipfile.ZipFile(archive_path) as zip_file:
            zip_file.extractall(destination)
        return

    with tarfile.open(archive_path, "r:*") as tar_file:
        tar_file.extractall(destination)


def chmod_recursive(path: Path, mode: int = 0o777) -> None:
    os.chmod(path, mode)
    for current_root, dirnames, filenames in os.walk(path):
        for dirname in dirnames:
            os.chmod(Path(current_root) / dirname, mode)
        for filename in filenames:
            os.chmod(Path(current_root) / filename, mode)


def create_backup(entregas_dir: Path, backup_root: Path) -> Path:
    ensure_dir(backup_root)
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    backup_path = backup_root / f"ENTREGAS_{timestamp}"
    shutil.copytree(entregas_dir, backup_path)
    chmod_recursive(backup_path)
    return backup_path


def collect_groups(entregas_dir: Path, base_dir: Path) -> list[Path]:
    known_groups = get_known_groups(base_dir)
    return sorted(path for path in entregas_dir.iterdir() if path.is_dir() and not path.name.startswith(".") and path.name in known_groups)


def get_known_groups(base_dir: Path) -> set[str]:
    corrector_dir = base_dir / "CORRECTOR"
    if not corrector_dir.exists():
        return set()
    return {p.name for p in corrector_dir.iterdir() if p.is_dir()}


def prepare_entregas_directory(entregas_dir: Path, base_dir: Path) -> None:
    ensure_dir(entregas_dir)
    archives = sorted(path for path in entregas_dir.iterdir() if path.is_file() and is_supported_archive(path))
    for archive_path in archives:
        extract_archive(archive_path, entregas_dir)
        
    known_groups = get_known_groups(base_dir)
    
    for item in list(entregas_dir.iterdir()):
        if item.is_dir() and not item.name.startswith("."):
            if item.name not in known_groups:
                for sub in list(item.iterdir()):
                    if sub.is_dir() and sub.name in known_groups:
                        grupo = sub.name
                        grupo_dir = entregas_dir / grupo
                        ensure_dir(grupo_dir)
                        target_dni_dir = grupo_dir / item.name
                        if not target_dni_dir.exists():
                            shutil.move(str(sub), str(target_dni_dir))
                try:
                    if not list(item.iterdir()):
                        item.rmdir()
                except OSError:
                    pass

    chmod_recursive(entregas_dir)


def import_module_from_path(module_path: Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"No se pudo cargar el módulo desde {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def strip_points_prefix(doc: str) -> str:
    doc = (doc or "").strip()
    doc = re.sub(r"^\[[\d.]+ puntos?]\s*", "", doc)
    return doc.strip() or "Sin descripción"


def extract_points(doc: str) -> float:
    match = re.search(r"\[([\d.]+) puntos?]", doc or "")
    return float(match.group(1)) if match else 0.0


def flatten_suite(test_suite: unittest.TestSuite) -> list[unittest.case.TestCase]:
    items: list[unittest.case.TestCase] = []
    for test in test_suite:
        if isinstance(test, unittest.TestSuite):
            items.extend(flatten_suite(test))
        else:
            items.append(test)
    return items


def load_test_metadata(corrector_path: Path) -> list[TestMeta]:
    module_name = f"corrector_metadata_{corrector_path.stem}_{int(time.time() * 1000)}"
    module = import_module_from_path(corrector_path, module_name)
    suite = unittest.TestLoader().loadTestsFromModule(module)
    tests = flatten_suite(suite)
    metadata: list[TestMeta] = []
    for test in tests:
        raw_id = test.id()
        normalized_id = "__main__." + raw_id.split(".", 1)[1] if "." in raw_id else raw_id
        method = getattr(test, test._testMethodName)
        doc = method.__doc__ or test._testMethodDoc or ""
        metadata.append(
            TestMeta(
                test_id=normalized_id,
                puntos=extract_points(doc),
                descripcion=strip_points_prefix(doc),
            )
        )
    return metadata


def latest_solution_path(student_dir: Path) -> Path | None:
    candidates = [
        path
        for path in student_dir.rglob("solucion.py")
        if path.is_file() and "__pycache__" not in path.parts
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda item: item.stat().st_mtime)


def copy_solution_to_root(student_dir: Path, solution_path: Path) -> Path:
    target_path = student_dir / "solucion.py"
    if solution_path.resolve() != target_path.resolve():
        shutil.copy2(solution_path, target_path)
        os.chmod(target_path, 0o777)
    return target_path


def copy_corrector_to_student(student_dir: Path, corrector_path: Path) -> Path:
    target_path = student_dir / corrector_path.name
    shutil.copy2(corrector_path, target_path)
    os.chmod(target_path, 0o777)
    return target_path


def placeholder_result(grupo: str, dni: str, test_metadata: list[TestMeta]) -> StudentResult:
    return StudentResult(
        grupo=grupo,
        dni=dni,
        test_statuses={meta.test_id: "NO_RUN" for meta in test_metadata},
        nota_total=0.0,
    )


def write_placeholder_csv(student_dir: Path, result: StudentResult, test_metadata: list[TestMeta]) -> None:
    csv_path = student_dir / "test_results.csv"
    headers = ["dni"] + [meta.test_id for meta in test_metadata] + ["nota_total"]
    row = [result.dni] + [result.test_statuses[meta.test_id] for meta in test_metadata] + [result.nota_total]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        writer.writerow(row)


def read_result_csv(csv_path: Path, grupo: str, fallback_dni: str, test_metadata: list[TestMeta]) -> StudentResult:
    with csv_path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        first_row = next(reader, None)

    if not first_row:
        return placeholder_result(grupo, fallback_dni, test_metadata)

    statuses = {meta.test_id: first_row.get(meta.test_id, "NO_RUN") or "NO_RUN" for meta in test_metadata}
    try:
        nota_total = float(first_row.get("nota_total", 0.0) or 0.0)
    except ValueError:
        nota_total = 0.0

    return StudentResult(
        grupo=grupo,
        dni=first_row.get("dni", fallback_dni) or fallback_dni,
        test_statuses=statuses,
        nota_total=nota_total,
    )


def execute_corrector(student_dir: Path, corrector_filename: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, corrector_filename],
        cwd=student_dir,
        text=True,
        capture_output=True,
        check=False,
    )


def process_student_directory(
    grupo: str,
    student_dir: Path,
    corrector_path: Path,
    test_metadata: list[TestMeta],
) -> StudentResult:
    dni = student_dir.name
    solution_path = latest_solution_path(student_dir)
    if solution_path is None:
        result = placeholder_result(grupo, dni, test_metadata)
        write_placeholder_csv(student_dir, result, test_metadata)
        return result

    target_solution = copy_solution_to_root(student_dir, solution_path)
    
    zip_path = student_dir / "solucion.zip"
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.write(target_solution, "solucion.py")

    copied_corrector = copy_corrector_to_student(student_dir, corrector_path)
    execute_corrector(student_dir, copied_corrector.name)
    csv_path = student_dir / "test_results.csv"
    if not csv_path.exists():
        result = placeholder_result(grupo, dni, test_metadata)
        write_placeholder_csv(student_dir, result, test_metadata)
        return result
    return read_result_csv(csv_path, grupo, dni, test_metadata)


def percentage(part: int, total: int) -> float:
    return round((part / total) * 100, 2) if total else 0.0


def autosize_columns(worksheet) -> None:
    for column_cells in worksheet.columns:
        lengths = [len(str(cell.value)) for cell in column_cells if cell.value is not None]
        max_length = max(lengths, default=0)
        worksheet.column_dimensions[column_cells[0].column_letter].width = min(max(max_length + 2, 12), 60)


def dlsi_headers(test_metadata: list[TestMeta]) -> list[str]:
    return ["dni", *[meta.test_id for meta in test_metadata], "nota_total"]


def write_dlsi_export(output_path: Path, results: list[StudentResult], test_metadata: list[TestMeta]) -> None:
    ensure_dir(output_path.parent)
    headers = dlsi_headers(test_metadata)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(":".join(headers) + "\n")
        for result in sorted(results, key=lambda item: (item.grupo, item.dni)):
            values = [result.dni]
            values.extend(result.test_statuses.get(meta.test_id, "NO_RUN") for meta in test_metadata)
            values.append(f"{result.nota_total:.1f}")
            handle.write(":".join(values) + "\n")


def build_results_sheet(workbook: Workbook, results: list[StudentResult], test_metadata: list[TestMeta]) -> None:
    worksheet = workbook.active
    worksheet.title = "Resultados"

    points_row = ["", ""] + [meta.puntos for meta in test_metadata] + [round(sum(meta.puntos for meta in test_metadata), 2)]
    # Replace dots in headers because Excel tables don't like some characters, but dots are usually fine.
    # Actually, openpyxl sometimes raises an error if headers have special chars. Let's try it.
    header_row = ["grupo", "dni"] + [meta.test_id for meta in test_metadata] + ["nota_total"]
    worksheet.append(points_row)
    worksheet.append(header_row)

    for result in sorted(results, key=lambda item: (item.grupo, item.dni)):
        row: list[Any] = [result.grupo, result.dni]
        row.extend(result.test_statuses.get(meta.test_id, "NO_RUN") for meta in test_metadata)
        row.append(result.nota_total)
        worksheet.append(row)

    worksheet.freeze_panes = "A3"
    autosize_columns(worksheet)
    
    max_row = worksheet.max_row
    max_col = worksheet.max_column
    col_letter = get_column_letter(max_col)
    
    if max_row > 1:
        tab = Table(displayName="TablaResultados", ref=f"A2:{col_letter}{max_row}")
        style = TableStyleInfo(name="TableStyleMedium9", showFirstColumn=False, showLastColumn=False, showRowStripes=True, showColumnStripes=True)
        tab.tableStyleInfo = style
        worksheet.add_table(tab)


def build_descriptions_sheet(workbook: Workbook, test_metadata: list[TestMeta]) -> None:
    worksheet = workbook.create_sheet("Descripcion_tests")
    worksheet.append(["test_id", "puntos", "descripcion"])
    for meta in test_metadata:
        worksheet.append([meta.test_id, meta.puntos, meta.descripcion])
    worksheet.freeze_panes = "A2"
    autosize_columns(worksheet)


def build_stats_sheet(workbook: Workbook, results: list[StudentResult], test_metadata: list[TestMeta]) -> None:
    worksheet = workbook.create_sheet("Estadisticas")

    worksheet.append(["Estadísticas globales de notas"])
    worksheet.append(["n_alumnos", "=COUNT(TablaResultados[nota_total])"])
    worksheet.append(["media", "=IFERROR(AVERAGE(TablaResultados[nota_total]), 0)"])
    worksheet.append(["mediana", "=IFERROR(MEDIAN(TablaResultados[nota_total]), 0)"])
    worksheet.append(["nota_minima", "=IFERROR(MIN(TablaResultados[nota_total]), 0)"])
    worksheet.append(["nota_maxima", "=IFERROR(MAX(TablaResultados[nota_total]), 0)"])
    worksheet.append(["aprobados", '=COUNTIF(TablaResultados[nota_total], ">=5")'])
    worksheet.append(["suspensos", '=COUNTIF(TablaResultados[nota_total], "<5")'])
    worksheet.append([])
    worksheet.append(["Estadísticas por test"])
    worksheet.append([
        "test_id",
        "puntos",
        "descripcion",
        "n_alumnos",
        "ok",
        "fail",
        "error",
        "no_run",
        "porcentaje_ok",
    ])

    start_row = 12
    for i, meta in enumerate(test_metadata):
        current_row = start_row + i
        # The test_id might have dots or other chars, wrap in brackets.
        # But openpyxl formulas don't automatically escape column names. 
        # Actually, in Excel, if a column name has dots, it might need single quotes around it.
        # e.g., TablaResultados['__main__.Ej1_TestFastQ.test_Ej1_T01_basico_A']
        # No, in Excel it's usually brackets: TablaResultados[[__main__.Ej1_TestFastQ.test_Ej1_T01_basico_A]]
        # Wait, the column name is exactly meta.test_id
        col_ref = f"TablaResultados[[{meta.test_id}]]"
        worksheet.append([
            meta.test_id,
            meta.puntos,
            meta.descripcion,
            f'=COUNTA({col_ref})',
            f'=COUNTIF({col_ref}, "OK")',
            f'=COUNTIF({col_ref}, "FAIL")',
            f'=COUNTIF({col_ref}, "ERROR")',
            f'=COUNTIF({col_ref}, "NO_RUN")',
            f'=IF(D{current_row}>0, ROUND(E{current_row}/D{current_row}*100, 2), 0)',
        ])

    autosize_columns(worksheet)


def write_workbook(group_name: str, results: list[StudentResult], test_metadata: list[TestMeta], output_path: Path) -> None:
    workbook = Workbook()
    build_results_sheet(workbook, results, test_metadata)
    build_descriptions_sheet(workbook, test_metadata)
    build_stats_sheet(workbook, results, test_metadata)
    ensure_dir(output_path.parent)
    workbook.save(output_path)


def process_group(base_dir: Path, entregas_dir: Path, calificaciones_dir: Path, grupo_dir: Path) -> tuple[Path, Path, Path]:
    grupo = grupo_dir.name
    _, corrector_name = derive_names(grupo)
    corrector_path = base_dir / "CORRECTOR" / grupo / f"{corrector_name}.py"
    if not corrector_path.exists():
        raise FileNotFoundError(f"No existe el corrector esperado para {grupo}: {corrector_path}")

    test_metadata = load_test_metadata(corrector_path)
    student_dirs = sorted(path for path in grupo_dir.iterdir() if path.is_dir() and not path.name.startswith("."))
    results = [
        process_student_directory(grupo, student_dir, corrector_path, test_metadata)
        for student_dir in student_dirs
    ]

    group_output_dir = calificaciones_dir / grupo
    provisional_path = group_output_dir / "notas_provisionales.xlsx"
    definitive_path = group_output_dir / "notas_definitivas.xlsx"
    dlsi_path = group_output_dir / "notas_provisionales_dlsi.txt"

    write_workbook(grupo, results, test_metadata, provisional_path)
    ensure_dir(group_output_dir)
    shutil.copy2(provisional_path, definitive_path)
    write_dlsi_export(dlsi_path, results, test_metadata)
    return provisional_path, definitive_path, dlsi_path


def main() -> int:
    args = parse_args()
    base_dir = Path(args.base_dir).resolve() if args.base_dir else project_root_from_script()
    entregas_dir = base_dir / "ENTREGAS"
    calificaciones_dir = base_dir / "CALIFICACIONES"
    backup_root = base_dir / "ENTREGAS_BACKUP"

    ensure_dir(entregas_dir)
    ensure_dir(calificaciones_dir)

    prepare_entregas_directory(entregas_dir, base_dir)
    groups = collect_groups(entregas_dir, base_dir)
    if args.grupo:
        groups = [group for group in groups if group.name == args.grupo]

    if not groups:
        print(
            "No se han encontrado grupos dentro de ENTREGAS/. Copia dentro el fichero descargado del servidor o descomprímelo allí.",
            file=sys.stderr,
        )
        return 1

    backup_path = create_backup(entregas_dir, backup_root)
    print(f"Copia de seguridad creada en: {backup_path}")

    outputs: list[tuple[Path, Path, Path]] = []
    for group_dir in groups:
        output_paths = process_group(base_dir, entregas_dir, calificaciones_dir, group_dir)
        outputs.append(output_paths)
        provisional_path, definitive_path, dlsi_path = output_paths
        print(f"Excel provisional generado: {provisional_path}")
        print(f"Excel definitivo inicial generado: {definitive_path}")
        print(f"Export DLSI generado: {dlsi_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

