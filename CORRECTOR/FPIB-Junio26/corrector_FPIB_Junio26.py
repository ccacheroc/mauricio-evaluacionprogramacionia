#!/usr/bin/python3
# coding: utf-8

import importlib
import sys
import unittest
import os
import csv
import signal
import re
import tempfile
from functools import wraps
from collections import defaultdict

# Configuración
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PRINT_TEST_NAME = False
NOMBRE_MODULO = "solucion"
FICHERO_CSV = os.path.join(SCRIPT_DIR, "test_results.csv")
FICHERO_LOG = os.path.join(SCRIPT_DIR, "log_fallos.txt")
FICHERO_INFORME = os.path.join(SCRIPT_DIR, "informe_profesor.txt")


def descripcion_caso_sanitizada(class_name, method_name):
    """Devuelve una descripcion pedagógica sin exponer datos concretos de prueba."""
    etiquetas = {
        "Ej1_TestFastQ": {
            "test_Ej1_T01_basico_A": "procesamiento basico de calidades",
            "test_Ej1_T02_basico_T": "procesamiento basico y ausencia de bases no presentes",
            "test_Ej1_T03_mezcla_bases": "procesamiento de lecturas con mezcla de bases",
            "test_Ej1_T04_acumulacion_lecturas": "acumulacion de calidades en varias lecturas",
            "test_Ej1_T05_bases_invalidas_N": "gestion de bases no validas",
            "test_Ej1_T06_desajuste_longitud": "gestion de desajuste entre secuencia y calidad",
            "test_Ej1_T07_fichero_vacio": "gestion de fichero vacio",
            "test_Ej1_T08_independencia": "independencia entre llamadas consecutivas",
            "test_Ej1_T09_fichero_inexistente": "gestion de fichero inexistente",
            "test_Ej1_T10_fichero_mal_formado": "gestion de lectura incompleta o mal formada",
            "test_Ej1_T11_una_sola_base": "procesamiento de lectura minima",
            "test_Ej1_T12_formato_salida_dict": "formato de salida requerido",
            "test_Ej1_T13_redondeo_precision": "redondeo a precision requerida",
        },
        "Ej2_TestMasa": {
            "test_Ej2_T13_basico_NH3": "calculo basico de masa molecular",
            "test_Ej2_T14_basico_C6H10O5": "calculo basico con varios componentes",
            "test_Ej2_T15_un_solo_atomo": "calculo con un unico atomo",
            "test_Ej2_T16_atomos_dos_caracteres": "calculo con simbolos atomicos de dos letras",
            "test_Ej2_T17_redondeo_precision": "redondeo a precision requerida",
            "test_Ej2_T18_independencia_llamadas": "independencia entre llamadas consecutivas",
            "test_Ej2_T19_molecula_extensa": "calculo con molecula de varios componentes",
            "test_Ej2_T20_error_repetido": "deteccion de atomos repetidos",
            "test_Ej2_T21_error_desconocido": "deteccion de atomos desconocidos",
            "test_Ej2_T22_error_formato_sin_guiones": "gestion de formato molecular incorrecto",
            "test_Ej2_T23_error_formato_caracter_invalido": "gestion de caracteres no validos en la molecula",
            "test_Ej2_T24_error_formato_guion_final": "gestion de separadores en posicion incorrecta",
        },
    }
    return etiquetas.get(class_name, {}).get(method_name, "validacion funcional general")

def cargar_modulo_solucion():
    # Fuerza la carpeta del corrector en sys.path para que la importacion
    # de solucion.py no dependa del directorio desde el que se lanza Python.
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

    if NOMBRE_MODULO in sys.modules:
        importlib.reload(sys.modules[NOMBRE_MODULO])
    else:
        importlib.import_module(NOMBRE_MODULO)
    return sys.modules[NOMBRE_MODULO]

# --- Timeout ---
class TimeoutException(Exception):
    pass

def timeout(seconds=2):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            def handler(signum, frame):
                raise TimeoutException(f"Prueba excedió el tiempo límite de {seconds} segundos.")
            signal.signal(signal.SIGALRM, handler)
            signal.alarm(seconds)
            try:
                return func(*args, **kwargs)
            except AssertionError:
                # Modo sanitizado: evita filtrar valores esperados/reales en el traceback.
                raise AssertionError("El resultado no cumple el comportamiento requerido para este caso.") from None
            except TimeoutException:
                raise
            except Exception as exc:
                # Modo sanitizado: evita traza detallada de errores de ejecución.
                raise type(exc)("Se produjo un error en tiempo de ejecución para este caso.") from None
            finally:
                signal.alarm(0)
        return wrapper
    return decorator

class TimedTestCase(unittest.TestCase):
    def _descripcion_caso(self):
        return descripcion_caso_sanitizada(self.__class__.__name__, self._testMethodName)

    def _pista_caso(self):
        return f"Pista: {self._descripcion_caso()}."

    def _fallo_sanitizado(self):
        return f"{self._pista_caso()} No se ha gestionado correctamente este comportamiento."

    def shortDescription(self):
        """Descripcion sanitizada para salida de unittest/IDE."""
        return self._pista_caso()

    # Sobrescritura de aserciones para evitar Expected/Actual en IDEs.
    def assertEqual(self, first, second, msg=None):
        if first != second:
            self.fail(msg or self._fallo_sanitizado())

    def assertIsInstance(self, obj, cls, msg=None):
        if not isinstance(obj, cls):
            self.fail(msg or self._fallo_sanitizado())

    def assertNotIn(self, member, container, msg=None):
        if member in container:
            self.fail(msg or self._fallo_sanitizado())

    def run(self, result=None):
        test_method = getattr(self, self._testMethodName)
        setattr(self, self._testMethodName, timeout(2)(test_method))
        return super().run(result)

# --- Gestión de Resultados ---
class CSVTestResult(unittest.TestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.resultados_tests = {}  # {nombre_test: status}
        self.valores_tests = {}     # {nombre_test: (esperado, recibido)}
        self.puntos_obtenidos = 0.0
        self.puntos_totales_clase = defaultdict(float)
        self.fallos_detalle = []
        self.funciones_faltantes = []

    def _get_puntos(self, test):
        doc = test._testMethodDoc or ""
        match = re.search(r"\[([\d.]+) puntos?]", doc)
        return float(match.group(1)) if match else 0.0

    def _descripcion_test(self, test):
        """Obtiene una descripcion sanitizada sin datos concretos del test."""
        return descripcion_caso_sanitizada(test.__class__.__name__, test._testMethodName)

    def _pista_test(self, test):
        return f"Pista: {self._descripcion_test(test)}"

    def _mensaje_error_ejecucion(self, exc_type_name):
        if exc_type_name == "TimeoutException":
            return "La funcion tarda demasiado en responder para este caso."
        if exc_type_name == "TypeError":
            return "La funcion devuelve un tipo no valido o usa datos con formato incorrecto."
        if exc_type_name == "KeyError":
            return "Faltan claves requeridas en la salida."
        if exc_type_name == "AttributeError":
            return "Se intenta usar un atributo o metodo que no existe."
        return "Se produjo un error en tiempo de ejecucion para este caso."

    def registrar_funciones_faltantes(self, funciones):
        """Registra funciones faltantes y marca todos los tests como FAIL"""
        self.funciones_faltantes = funciones
        self.fallos_detalle.append(f"FUNCIONES FALTANTES: {', '.join(funciones)}")

    def addSuccess(self, test):
        super().addSuccess(test)
        puntos = self._get_puntos(test)
        self.puntos_obtenidos += puntos
        self.resultados_tests[test.id()] = "OK"
        self.valores_tests[test.id()] = (getattr(test, "_esperado", "N/A"), getattr(test, "_recibido", "N/A"))
        self.puntos_totales_clase[test.__class__.__name__] += puntos

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.resultados_tests[test.id()] = "FAIL"
        self.valores_tests[test.id()] = (getattr(test, "_esperado", "N/A"), getattr(test, "_recibido", "N/A"))
        detalle = (
            f"FAIL: {test.id()}\n"
            f"{self._pista_test(test)}\n"
            "Motivo: El resultado no cumple el comportamiento requerido para este caso."
        )
        self.fallos_detalle.append(detalle)

    def addError(self, test, err):
        super().addError(test, err)
        self.resultados_tests[test.id()] = "ERROR"
        self.valores_tests[test.id()] = (getattr(test, "_esperado", "N/A"), getattr(test, "_recibido", "N/A"))
        exc_type_name = err[0].__name__ if err and err[0] else "Error"
        detalle = (
            f"ERROR: {test.id()}\n"
            f"{self._pista_test(test)}\n"
            f"Tipo: {exc_type_name}\n"
            f"Motivo: {self._mensaje_error_ejecucion(exc_type_name)}"
        )
        self.fallos_detalle.append(detalle)

class CSVTestRunner:
    def __init__(self, verbosity=1):
        self.verbosity = verbosity

    def _validar_funciones_requeridas(self):
        """Valida que todas las funciones requeridas existan en solucion.py"""
        try:
            solucion = cargar_modulo_solucion()
        except ModuleNotFoundError:
            return [
                "No se puede importar solucion.py. Revisa nombre/ubicacion del archivo y carpeta de ejecucion."
            ], []
        except Exception:
            return [
                "solucion.py existe, pero tiene un error de sintaxis o de importacion interna."
            ], []

        funciones_requeridas = ["procesaCalidadFastQ", "calcula_masa_atomica"]
        funciones_faltantes = []

        for func_name in funciones_requeridas:
            if not hasattr(solucion, func_name):
                funciones_faltantes.append(func_name)

        return funciones_faltantes, solucion

    def _extraer_todos_los_tests(self, test_suite):
        """Extrae recursivamente todos los test IDs de una suite"""
        tests = []
        try:
            for test in test_suite:
                if isinstance(test, unittest.TestSuite):
                    tests.extend(self._extraer_todos_los_tests(test))
                else:
                    tests.append(test.id())
        except:
            pass
        return tests

    def _marcar_todos_tests_como_fail(self, test_suite, result):
        """Marca todos los tests de la suite como FAIL sin ejecutarlos"""
        todos_los_tests = self._extraer_todos_los_tests(test_suite)
        for test_id in todos_los_tests:
            result.resultados_tests[test_id] = "FAIL"

    def run(self, test):
        result = CSVTestResult()

        # Validar funciones requeridas
        funciones_faltantes, solucion = self._validar_funciones_requeridas()

        if funciones_faltantes:
            # No ejecutar tests, marcar todos como FAIL
            result.registrar_funciones_faltantes(funciones_faltantes)
            self._marcar_todos_tests_como_fail(test, result)
        else:
            # Ejecutar tests normalmente
            test(result)

        # Identificador (DNI)
        carpetas = SCRIPT_DIR.split(os.sep)
        identificador = carpetas[-1]
        
        # Generar CSV
        with open(FICHERO_CSV, "w", newline="") as f:
            writer = csv.writer(f)
            headers = ["dni"] + list(result.resultados_tests.keys()) + ["nota_total"]
            writer.writerow(headers)
            row = [identificador] + list(result.resultados_tests.values()) + [round(result.puntos_obtenidos, 2)]
            writer.writerow(row)

        # Generar Log de Fallos
        with open(FICHERO_LOG, "w") as f:
            if result.funciones_faltantes:
                f.write(f"FUNCIONES FALTANTES: {', '.join(result.funciones_faltantes)}\n")
                f.write("Todas las pruebas han sido marcadas como FAIL.\n\n")
            else:
                if result.fallos_detalle:
                    f.write("\n".join(result.fallos_detalle))

        # Generar Informe Textual
        with open(FICHERO_INFORME, "w") as f:
            f.write(f"Informe de Corrección - Identificador: {identificador}\n")
            f.write("-" * 60 + "\n")
            if result.funciones_faltantes:
                f.write(f"ADVERTENCIA: Funciones faltantes: {', '.join(result.funciones_faltantes)}\n")
                f.write("-" * 60 + "\n")
            for i, (t_id, res) in enumerate(result.resultados_tests.items(), 1):
                esperado, recibido = result.valores_tests.get(t_id, ("N/A", "N/A"))
                f.write(f"{i:2}. {t_id:60} Esperado: {esperado}\tRecibido: {recibido}\tResultado: {res}\n")
            f.write("-" * 60 + "\n")
            f.write(f"NOTA TOTAL: {result.puntos_obtenidos:.2f} / 10.00\n")
        
        return result

# ============================================================
# TESTS EJERCICIO 1: procesaCalidadFastQ (5 puntos)
# ============================================================

class Ej1_TestFastQ(TimedTestCase):
    """Tests para procesaCalidadFastQ (Ejercicio 1, 5 puntos)"""

    def setUp(self):
        self.solucion = cargar_modulo_solucion()


    def check_present(self, res, base, expected):
        self.assertIsInstance(res, dict, "El resultado debe ser un diccionario")
        val = res.get(base)
        self.assertIsNotNone(val, f"Se esperaba un valor numérico para la base {base}, pero falta la clave o es None")
        self.assertAlmostEqual(val, expected, places=2)

    def check_absent(self, res, base):
        self.assertIsInstance(res, dict, "El resultado debe ser un diccionario")
        val = res.get(base, None)
        if val is not None:
            self.assertAlmostEqual(val, 0.0, places=2, msg=f"La base {base} no debería estar o debería ser 0.0")

    def test_Ej1_T01_basico_A(self):
        """[0.6 puntos] Caso crítico: Procesa correctamente lectura de bases A"""
        contenido = "@L1\nAAAA\n+\nIIII\n" # I=40
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(contenido)
            fname = f.name
        try:
            res = self.solucion.procesaCalidadFastQ(fname)
            self._esperado = {"A": 40.0}
            self._recibido = res
            self.check_present(res, "A", 40.0)
        finally:
            os.remove(fname)

    def test_Ej1_T02_basico_T(self):
        """[0.8 puntos] Caso crítico: Procesa correctamente lectura de bases T y la ausencia de otras bases"""
        contenido = "@L1\nTTTT\n+\nHHHH\n" # H=39
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(contenido)
            fname = f.name
        try:
            res = self.solucion.procesaCalidadFastQ(fname)
            self._esperado = {"A": None, "T": 39.0, "C": None, "G": None}
            self._recibido = res
            self.check_present(res, "T", 39.0)
            self.check_absent(res, "A")
            self.check_absent(res, "C")
            self.check_absent(res, "G")
        finally:
            os.remove(fname)

    def test_Ej1_T03_mezcla_bases(self):
        """[0.6 puntos] Caso alto: Procesa lectura con mezcla de bases A, T, C, G"""
        contenido = "@L1\nATCG\n+\nI!I!\n" # 40, 0, 40, 0
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(contenido)
            fname = f.name
        try:
            res = self.solucion.procesaCalidadFastQ(fname)
            self._esperado = {"A": 40.0, "T": 0.0, "C": 40.0, "G": 0.0}
            self._recibido = res
            self.check_present(res, "A", 40.0)
            self.check_present(res, "T", 0.0)
            self.check_present(res, "C", 40.0)
            self.check_present(res, "G", 0.0)
        finally:
            os.remove(fname)

    def test_Ej1_T04_acumulacion_lecturas(self):
        """[0.5 puntos] Caso alto: Acumula correctamente calidades de varias lecturas"""
        contenido = "@L1\nAA\n+\nII\n@L2\nAA\n+\n!!\n" # (40+40+0+0)/4 = 20.0
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(contenido)
            fname = f.name
        try:
            res = self.solucion.procesaCalidadFastQ(fname)
            self._esperado = {"A": 20.0}
            self._recibido = res
            self.check_present(res, "A", 20.0)
        finally:
            os.remove(fname)

    def test_Ej1_T05_bases_invalidas_N(self):
        """[0.5 puntos] Caso alto: Ignora bases desconocidas (N) y sus calidades"""
        contenido = "@L1\nANTG\n+\nI#I!\n" # A=40, T=40, G=0. N ignorada.
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(contenido)
            fname = f.name
        try:
            res = self.solucion.procesaCalidadFastQ(fname)
            self._esperado = {"A": 40.0, "T": 40.0, "G": 0.0}
            self._recibido = res
            self.check_present(res, "A", 40.0)
            self.check_present(res, "T", 40.0)
            self.check_present(res, "G", 0.0)
            self.assertNotIn("N", res)
        finally:
            os.remove(fname)

    def test_Ej1_T06_desajuste_longitud(self):
        """[0.4 puntos] Caso medio: Ignora lecturas con desajuste de longitud secuencia/calidad"""
        contenido = "@L1\nAAA\n+\nIIII\n@L2\nCCCC\n+\nJJJJ\n" # L1 ignorada, L2 procesada
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(contenido)
            fname = f.name
        try:
            res = self.solucion.procesaCalidadFastQ(fname)
            self._esperado = {"A": None, "C": 41.0}
            self._recibido = res
            self.check_absent(res, "A")
            self.check_present(res, "C", 41.0)
        finally:
            os.remove(fname)

    def test_Ej1_T07_fichero_vacio(self):
        """[0.4 puntos] Caso medio: Devuelve diccionario con Nones para fichero vacío"""
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            fname = f.name
        try:
            res = self.solucion.procesaCalidadFastQ(fname)
            self._esperado = {"A": None, "C": None, "T": None, "G": None}
            self._recibido = res
            self.check_absent(res, "A")
            self.check_absent(res, "T")
            self.check_absent(res, "C")
            self.check_absent(res, "G")
        finally:
            os.remove(fname)

    def test_Ej1_T08_independencia(self):
        """[0.4 puntos] Caso medio: Verifica independencia entre llamadas sucesivas (reinicia acumuladores)"""
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f1, \
             tempfile.NamedTemporaryFile(mode="w+", delete=False) as f2:
            f1.write("@L1\nAAAA\n+\nIIII\n")
            f2.write("@L1\nGGGG\n+\n!!!!\n")
            fname1, fname2 = f1.name, f2.name
        try:
            res1 = self.solucion.procesaCalidadFastQ(fname1)
            res2 = self.solucion.procesaCalidadFastQ(fname2)
            self._esperado = "res1={'A': 40.0, 'G': None}, res2={'G': 0.0, 'A': None}"
            self._recibido = f"res1={res1}, res2={res2}"
            self.check_present(res1, "A", 40.0)
            self.check_absent(res1, "G")
            self.check_present(res2, "G", 0.0)
            self.check_absent(res2, "A")
        finally:
            os.remove(fname1)
            os.remove(fname2)

    def test_Ej1_T09_fichero_inexistente(self):
        """[0.2 puntos] Caso bajo: Control de errores para fichero inexistente"""
        res = self.solucion.procesaCalidadFastQ("no_existe_archivo.fastq")
        self._esperado = {"A": None, "T": None, "C": None, "G": None}
        self._recibido = res
        self.check_absent(res, "A")
        self.check_absent(res, "T")
        self.check_absent(res, "C")
        self.check_absent(res, "G")

    def test_Ej1_T10_fichero_mal_formado(self):
        """[0.2 puntos] Caso bajo: Control de errores para fichero con líneas insuficientes"""
        contenido = "@L1\nAAAA\n+\n" # Falta línea 4
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(contenido)
            fname = f.name
        try:
            res = self.solucion.procesaCalidadFastQ(fname)
            self._esperado = {"A": None}
            self._recibido = res
            # Debería ignorar la lectura incompleta
            self.check_absent(res, "A")
        finally:
            os.remove(fname)

    def test_Ej1_T11_una_sola_base(self):
        """[0.1 puntos] Caso bajo: Procesa lectura de un solo nucleótido"""
        contenido = "@L1\nA\n+\nI\n"
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(contenido)
            fname = f.name
        try:
            res = self.solucion.procesaCalidadFastQ(fname)
            self._esperado = {"A": 40.0}
            self._recibido = res
            self.check_present(res, "A", 40.0)
        finally:
            os.remove(fname)

    def test_Ej1_T12_formato_salida_dict(self):
        """[0.1 puntos] Caso bajo: Verifica que la salida es estrictamente un diccionario con las 4 bases y usa None"""
        contenido = "@L1\nA\n+\nI\n"
        import tempfile, os
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(contenido)
            fname = f.name
        try:
            res = self.solucion.procesaCalidadFastQ(fname)
            self._esperado = {"A": 40.0, "T": None, "C": None, "G": None}
            self._recibido = res
            self.assertIsInstance(res, dict)
            self.assertEqual(set(res.keys()), {"A", "T", "C", "G"})
            # Aquí somos estrictos: exigimos None (no 0.0) para las bases que no están
            self.assertIsNone(res["T"])
            self.assertIsNone(res["C"])
            self.assertIsNone(res["G"])
        finally:
            os.remove(fname)


    def test_Ej1_T13_redondeo_precision(self):
        """[0.2 puntos] Caso medio: Redondeo correcto a 2 decimales"""
        # (40 + 40 + 0) / 3 = 26.666... -> 26.67
        contenido = "@L1\nAAA\n+\nII!\n" 
        import tempfile, os
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(contenido)
            fname = f.name
        try:
            res = self.solucion.procesaCalidadFastQ(fname)
            self._esperado = {"A": 26.67}
            self._recibido = res
            self.assertEqual(res["A"], 26.67)
        finally:
            os.remove(fname)

# ============================================================
# TESTS EJERCICIO 2: calcula_masa_atomica (5 puntos)
# ============================================================


class Ej2_TestMasa(TimedTestCase):
    """Tests para calcula_masa_atomica (Ejercicio 2, 5 puntos)"""

    def setUp(self):
        self.solucion = cargar_modulo_solucion()

    def test_Ej2_T13_basico_NH3(self):
        """[0.8 puntos] Caso crítico: Masa de N-H3"""
        res = self.solucion.calcula_masa_atomica("N-H3")
        self._esperado = 17.03
        self._recibido = res
        self.assertAlmostEqual(res, 17.03, places=2)

    def test_Ej2_T14_basico_C6H10O5(self):
        """[0.8 puntos] Caso crítico: Masa de C6-H10-O5"""
        res = self.solucion.calcula_masa_atomica("C6-H10-O5")
        self._esperado = 162.14
        self._recibido = res
        self.assertAlmostEqual(res, 162.14, places=2)

    def test_Ej2_T15_un_solo_atomo(self):
        """[0.5 puntos] Caso alto: Masa de un solo átomo sin número (O)"""
        res = self.solucion.calcula_masa_atomica("O")
        self._esperado = 16.0
        self._recibido = res
        self.assertAlmostEqual(res, 16.0, places=2)

    def test_Ej2_T16_atomos_dos_caracteres(self):
        """[0.5 puntos] Caso alto: Átomos con símbolos de dos caracteres (Fe, Na)"""
        # Fe: 55.845, Na2: 2*22.9897 = 45.9794 -> 55.845 + 45.9794 = 101.8244 -> 101.82
        res = self.solucion.calcula_masa_atomica("Fe-Na2")
        self._esperado = 101.82
        self._recibido = res
        self.assertAlmostEqual(res, 101.82, places=2)

    def test_Ej2_T17_redondeo_precision(self):
        """[0.5 puntos] Caso medio: Redondeo correcto a 2 decimales"""
        # H3: 3*1.0079 = 3.0237 -> 3.02
        res = self.solucion.calcula_masa_atomica("H3-O2")
        self._esperado = 35.02
        self._recibido = res
        self.assertEqual(res, 35.02)

    def test_Ej2_T18_independencia_llamadas(self):
        """[0.4 puntos] Caso medio: Independencia entre llamadas sucesivas átmos multiplicadores varios dígitos"""
        res1 = self.solucion.calcula_masa_atomica("C100-H200")
        res2 = self.solucion.calcula_masa_atomica("C2-H2-O2")
        self._esperado = "(1402.58, 58.03)"
        self._recibido = (res1, res2)
        self.assertAlmostEqual(res1,  1402.58, places=2)
        self.assertAlmostEqual(res2, 58.03, places=2)

    def test_Ej2_T19_molecula_extensa(self):
        """[0.4 puntos] Caso medio: Molécula con muchos componentes (C9-H8-O4)"""
        res = self.solucion.calcula_masa_atomica("C9-H8-O4")
        self._esperado = 180.15
        self._recibido = res
        self.assertAlmostEqual(res, 180.15, places=2)

    def test_Ej2_T20_error_repetido(self):
        """[0.3 puntos] Caso bajo: Error -1 por átomo repetido"""
        res = self.solucion.calcula_masa_atomica("C2-H6-C1")
        self._esperado = -1
        self._recibido = res
        self.assertEqual(res, -1)

    def test_Ej2_T21_error_desconocido(self):
        """[0.3 puntos] Caso bajo: Error -2 por átomo no en diccionario"""
        res = self.solucion.calcula_masa_atomica("C-H4-X2")
        self._esperado = -2
        self._recibido = res
        self.assertEqual(res, -2)

    def test_Ej2_T22_error_formato_sin_guiones(self):
        """[0.2 puntos] Caso bajo: Error -3 por formato sin guiones (H2O)"""
        res = self.solucion.calcula_masa_atomica("H2O")
        self._esperado = -3
        self._recibido = res
        self.assertEqual(res, -3)

    def test_Ej2_T23_error_formato_caracter_invalido(self):
        """[0.2 puntos] Caso bajo: Error -3 por formato con carácter inválido (N_H3)"""
        res = self.solucion.calcula_masa_atomica("N_H3")
        self._esperado = -3
        self._recibido = res
        self.assertEqual(res, -3)

    def test_Ej2_T24_error_formato_guion_final(self):
        """[0.1 puntos] Caso bajo: Error -3 por formato con guion al final (C1-)"""
        res = self.solucion.calcula_masa_atomica("C1-")
        self._esperado = -3
        self._recibido = res
        self.assertEqual(res, -3)

if __name__ == "__main__":
    runner = CSVTestRunner(verbosity=0)
    suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
    runner.run(suite)
    sys.exit(0)
