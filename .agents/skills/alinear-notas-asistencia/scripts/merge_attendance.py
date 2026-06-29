#!/usr/bin/env python3
import sys
import os
import glob
import unicodedata
import openpyxl

def normalize(s):
    if not s: return ""
    s = str(s).strip().lower()
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')

def main():
    if len(sys.argv) < 2:
        print("Uso: python3 merge_attendance.py <Grupo>")
        sys.exit(1)

    grupo = sys.argv[1]
    dir_entregas = f"ENTREGAS/{grupo}"
    dir_calificaciones = f"CALIFICACIONES/{grupo}"
    notas_file = f"{dir_calificaciones}/notas_provisionales.xlsx"
    out_file = f"LISTADOS-ASISTENCIA/Resumen_Asistencia_Notas_{grupo}.xlsx"

    print(f"Cruzar notas y asistencia para el grupo {grupo}...")

    if not os.path.exists(dir_entregas):
        print(f"Error: No existe el directorio de entregas {dir_entregas}")
        sys.exit(1)

    if not os.path.exists(notas_file):
        print(f"Error: No existe el fichero de notas {notas_file}")
        sys.exit(1)

    # 1. Map Name -> DNI
    name_to_dni = {}
    dni_to_name = {}
    solucion_files = glob.glob(f"{dir_entregas}/*/solucion.py")
    
    for path in solucion_files:
        dni = os.path.basename(os.path.dirname(path))
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if line.startswith("# nombre:"):
                    name = line.split(":", 1)[1].strip()
                    norm_name = normalize(name)
                    name_to_dni[norm_name] = dni
                    dni_to_name[dni] = norm_name
                    break

    # 2. Parse Attendance
    attendance = {} # name -> count
    files = glob.glob("LISTADOS-ASISTENCIA/Asistencia *.xlsx")
    if not files:
        print("Aviso: No se encontraron listados de asistencia en LISTADOS-ASISTENCIA/")

    for f in files:
        try:
            wb = openpyxl.load_workbook(f)
            ws = wb.active
            # Buscar fila de cabecera
            header_row = 1
            for r in range(1, 20):
                if ws.cell(row=r, column=1).value == "Usuario":
                    header_row = r
                    break
            
            for r in range(header_row + 1, ws.max_row + 1):
                nombre = ws.cell(row=r, column=2).value
                apellidos = ws.cell(row=r, column=3).value
                if not nombre: continue
                full_name = normalize(f"{nombre} {apellidos}")
                
                # Intentar machear
                matched_dni = None
                for n_name, d in name_to_dni.items():
                    if all(part in n_name for part in full_name.split()) or all(part in full_name for part in n_name.split()):
                        matched_dni = d
                        break
                        
                if matched_dni:
                    attendance[matched_dni] = attendance.get(matched_dni, 0) + 1
                else:
                    attendance[full_name] = attendance.get(full_name, 0) + 1
        except Exception as e:
            print(f"Aviso: Error procesando el fichero de asistencia {f}: {e}")

    # 3. Read Provisional Grades
    grades = {}
    try:
        wb_notas = openpyxl.load_workbook(notas_file)
        ws_notas = wb_notas["Resultados"]
        header = [ws_notas.cell(row=2, column=c).value for c in range(1, ws_notas.max_column + 1)]
        
        if "dni" in header and "nota_total" in header:
            dni_idx = header.index("dni") + 1
            nota_idx = header.index("nota_total") + 1

            for r in range(3, ws_notas.max_row + 1):
                d = ws_notas.cell(row=r, column=dni_idx).value
                g = ws_notas.cell(row=r, column=nota_idx).value
                if d:
                    grades[str(d).strip()] = g
    except Exception as e:
        print(f"Error procesando el fichero de notas {notas_file}: {e}")
        sys.exit(1)

    # 4. Write Output
    out_wb = openpyxl.Workbook()
    out_ws = out_wb.active
    out_ws.title = "Asistencia y Notas"
    out_ws.append(["DNI/Nombre", "Clases Asistidas", "Nota Provisional"])

    for identifier, count in sorted(attendance.items(), key=lambda x: -x[1]):
        g = grades.get(identifier, "No entregado/No evaluado")
        out_ws.append([identifier, count, g])

    out_wb.save(out_file)
    print(f"Exito: Fichero generado en {out_file}")

if __name__ == '__main__':
    main()
