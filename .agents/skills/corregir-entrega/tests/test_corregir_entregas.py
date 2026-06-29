from __future__ import annotations

import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

from openpyxl import load_workbook


PROJECT_ROOT = Path(__file__).resolve().parents[4]
SCRIPT_PATH = PROJECT_ROOT / ".agents" / "skills" / "corregir-entrega" / "scripts" / "corregir_entregas.py"


CORRECTOR_CONTENT = textwrap.dedent(
    '''
    import csv
    import importlib
    import os
    import re
    import sys
    import unittest
    from collections import defaultdict

    class CSVTestResult(unittest.TestResult):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.resultados_tests = {}
            self.puntos = 0.0

        def _get_puntos(self, test):
            doc = test._testMethodDoc or ""
            match = re.search(r"\\[([\\d.]+) puntos?]", doc)
            return float(match.group(1)) if match else 0.0

        def addSuccess(self, test):
            super().addSuccess(test)
            self.resultados_tests[test.id()] = "OK"
            self.puntos += self._get_puntos(test)

        def addFailure(self, test, err):
            super().addFailure(test, err)
            self.resultados_tests[test.id()] = "FAIL"

        def addError(self, test, err):
            super().addError(test, err)
            self.resultados_tests[test.id()] = "ERROR"

    class CSVTestRunner:
        def run(self, suite):
            result = CSVTestResult()
            suite(result)
            with open("test_results.csv", "w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                headers = ["dni"] + list(result.resultados_tests.keys()) + ["nota_total"]
                writer.writerow(headers)
                writer.writerow([os.path.basename(os.getcwd())] + list(result.resultados_tests.values()) + [round(result.puntos, 2)])
            return result

    class DummyTests(unittest.TestCase):
        def setUp(self):
            if "solucion" in sys.modules:
                importlib.reload(sys.modules["solucion"])
            else:
                importlib.import_module("solucion")
            self.solucion = sys.modules["solucion"]

        def test_T01_suma(self):
            """[0.5 puntos] Suma correctamente dos enteros"""
            self.assertEqual(self.solucion.valor() + 1, 2)

        def test_T02_tipo(self):
            """[0.5 puntos] Devuelve un entero"""
            self.assertIsInstance(self.solucion.valor(), int)

    if __name__ == "__main__":
        suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
        CSVTestRunner().run(suite)
    '''
)


class CorregirEntregasScriptTests(unittest.TestCase):
    def test_genera_excel_con_tres_hojas(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base_dir = Path(tmpdir)
            entregas_dir = base_dir / "ENTREGAS" / "FPIB-Junio26"
            alumno_ok = entregas_dir / "12345678A"
            alumno_fail = entregas_dir / "87654321B"
            corrector_dir = base_dir / "CORRECTOR" / "FPIB-Junio26"

            alumno_ok.mkdir(parents=True, exist_ok=True)
            alumno_fail.mkdir(parents=True, exist_ok=True)
            corrector_dir.mkdir(parents=True, exist_ok=True)

            (alumno_ok / "solucion.py").write_text("def valor():\n    return 1\n", encoding="utf-8")
            (alumno_fail / "solucion.py").write_text("def valor():\n    return 'x'\n", encoding="utf-8")
            (corrector_dir / "corrector_FPIB_Junio26.py").write_text(CORRECTOR_CONTENT, encoding="utf-8")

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

            workbook_path = base_dir / "CALIFICACIONES" / "FPIB-Junio26" / "notas_provisionales.xlsx"
            self.assertTrue(workbook_path.exists())

            workbook = load_workbook(workbook_path)
            self.assertEqual(workbook.sheetnames, ["Resultados", "Descripcion_tests", "Estadisticas"])

            resultados = workbook["Resultados"]
            self.assertEqual(resultados[2][0].value, "grupo")
            self.assertEqual(resultados[2][1].value, "dni")
            self.assertEqual(resultados.max_row, 4)

            descripciones = workbook["Descripcion_tests"]
            self.assertEqual(descripciones.max_row, 3)

            estadisticas = workbook["Estadisticas"]
            header_row = None
            for row in estadisticas.iter_rows(values_only=True):
                if list(row[:3]) == ["test_id", "puntos", "descripcion"]:
                    header_row = row
                    break
            self.assertIsNotNone(header_row)


if __name__ == "__main__":
    unittest.main()

