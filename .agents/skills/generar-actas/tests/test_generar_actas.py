from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

import xlrd
from openpyxl import Workbook


PROJECT_ROOT = Path(__file__).resolve().parents[4]
SCRIPT_PATH = PROJECT_ROOT / ".agents" / "skills" / "generar-actas" / "scripts" / "generar_actas.py"


class GenerarActasScriptTests(unittest.TestCase):
    def test_genera_xls_cumplimentado(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base_dir = Path(tmpdir)
            actas_dir = base_dir / "ACTAS"
            calificaciones_dir = base_dir / "CALIFICACIONES" / "FPIB-Junio26"
            actas_dir.mkdir(parents=True, exist_ok=True)
            calificaciones_dir.mkdir(parents=True, exist_ok=True)

            self._crear_acta(actas_dir / "Acta-FPIB-Junio26.xlsx")
            self._crear_notas_provisionales(calificaciones_dir / "notas_provisionales.xlsx")

            completed = subprocess.run(
                [
                    str(Path(__import__("sys").executable)),
                    str(SCRIPT_PATH),
                    "--base-dir",
                    str(base_dir),
                    "--grupo",
                    "FPIB-Junio26",
                ],
                text=True,
                capture_output=True,
                check=False,
            )

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)

            output_path = actas_dir / "Acta-FPIB-Junio26-Cumplimentadas.xls"
            self.assertTrue(output_path.exists())

            workbook = xlrd.open_workbook(output_path)
            sheet = workbook.sheet_by_index(0)
            self.assertEqual(sheet.cell_value(0, 0), "Nombre del estudiante")
            self.assertEqual(sheet.cell_value(1, 2), 9.7)
            self.assertEqual(sheet.cell_value(1, 3), "MH")
            self.assertEqual(sheet.cell_value(2, 2), 4.2)
            self.assertEqual(sheet.cell_value(2, 3), "")
            self.assertEqual(sheet.cell_value(3, 2), "")
            self.assertEqual(sheet.cell_value(3, 3), "SP")

    @staticmethod
    def _crear_acta(path: Path) -> None:
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Acta"
        worksheet.append(["Nombre del estudiante", "Número de identificación", "Nota numérica", "Calificación del alumno"])
        worksheet.append(["Ana", "12345678A", "", ""])
        worksheet.append(["Luis", "87654321B", "", ""])
        worksheet.append(["Eva", "11111111C", "", ""])
        workbook.save(path)

    @staticmethod
    def _crear_notas_provisionales(path: Path) -> None:
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Resultados"
        worksheet.append(["", "", 1.0, 10.0])
        worksheet.append(["grupo", "dni", "test_demo", "nota_total"])
        worksheet.append(["FPIB-Junio26", "12345678A", "OK", 9.7])
        worksheet.append(["FPIB-Junio26", "87654321B", "FAIL", 4.2])
        workbook.save(path)


if __name__ == "__main__":
    unittest.main()

