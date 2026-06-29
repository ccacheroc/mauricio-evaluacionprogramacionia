# Guía para generar correctores automáticos de ejercicios Python funcionales

## Objetivo

Generar un corrector automático en Python para evaluar ejercicios de programación basados en funciones, sin programación orientada a objetos en la solución del estudiante.

El corrector debe evaluar si el archivo `solucion.py` cumple el enunciado del ejercicio. No debe exigir que la solución sea idéntica a una solución modelo, salvo que el enunciado imponga explícitamente una estrategia concreta.

El corrector debe:

- importar dinámicamente el archivo `solucion.py`;
- comprobar la existencia de las funciones obligatorias;
- ejecutar pruebas unitarias organizadas por ejercicio, apartado o función;
- asignar puntuación parcial a cada prueba en función de la complejidad relativa de la misma;
- aplicar timeout para evitar bloqueos;
- generar un fichero `test_results.csv`;
- generar un informe textual `informe_<identificador>.txt`;
- generar un fichero `log_fallos.txt` con detalles de errores y fallos;
- devolver una nota total acumulada;
- **incluir un mínimo de 20 pruebas unitarias** para asegurar una cobertura exhaustiva de casos normales, límite, de error y de robustez.
- Asegurar que las pruebas unitarias son lo más independientes posibles, es decir, que un mismo fallo no causa que fallen muchas pruebas.
- Asegurar que las pruebas unitarias cubre todos los casos explicados en el enunciado, y solo esos casos (si un tipo de error no se nombra en el enunciado, no se debe penalizar al alumno por no tratar ese tipo de error).
- Ser flexible y tolerante con pequeños errores de formato (e.g. espacio extra en strings devueltos, número de decimales mayor de lo que se pide en el enunciado, etc.). No se debe penalizar al alumno por errores de formato que no se nombran en el enunciado.
- No se debe penalizar al alumno por el uso de librerías o estructuras de datos alternativas si no se especifica en el enunciado su prohibición.
- No se debe penalizar al alumno por el uso de algoritmos alternativos si no se especifica en el enunciado una estrategia o algoritmo concreto.

## Alcance de este documento

Este documento es la **fuente única de verdad técnica** para cualquier corrector generado con la skill `preparar-entrega-examen`.

- Si `SKILL.md` o un workflow resumen alguna regla del corrector, la versión válida es siempre la de esta guía.
- Los otros documentos deben limitarse a resumir, referenciar y orquestar; no deben duplicar  los detalles técnicos explicados aquí.

---

## 1. Principios generales del corrector

El corrector debe basarse en los requisitos observables del enunciado.

Debe comprobar:

- qué funciones deben existir;
- qué parámetros reciben y su carácter obligatorio u optativo (con valores por defecto);
- qué devuelve cada función;
- qué formato debe tener la salida;
- qué casos normales debe resolver;
- qué casos límite debe contemplar;
- qué errores o entradas inválidas debe gestionar;
- qué restricciones de implementación impone el enunciado;
- si el resultado se devuelve o solo se imprime;
- si el código usa correctamente los parámetros recibidos;
- si evita soluciones hardcoded;
- si funciona con datos distintos a los ejemplos del enunciado.

**Regla central:** Cada caso normal, límite y error o entrada inválida del enunciado debe transformarse en al menos una prueba.

**Regla de Cobertura:** El corrector debe cubrir todos los casos normales, límite y errores especificados en el enunciado, y contener **al menos 20 pruebas individuales**. Esto obliga al agente a pensar en múltiples variantes de datos, casos límite y combinaciones de errores.

**Regla de Puntuación Ponderada:** La nota de cada prueba no debe ser uniforme. Se debe asignar el peso en función de la **importancia crítica** del caso o requisito evaluado. Los errores o casos no contemplados en el enunciado no deben penalizarse.

**Segunda regla:** Solo deben comprobarse detalles internos de implementación si el enunciado los exige explícitamente.

---

## 2. Formato general del corrector

El corrector debe seguir esta estructura general:

1. Importaciones.
2. Constantes de configuración.
3. Función para cargar o recargar `solucion.py`.
4. Decorador de timeout.
5. Clase base `TimedTestCase`.
6. Clase `CSVTestResult`.
7. Clase `CSVTestRunner`.
8. Funciones auxiliares de normalización, si son necesarias.
9. Clases de tests agrupadas por ejercicio, apartado o función.
10. Bloque final de ejecución.

La estructura recomendada es:

```python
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
import inspect
from functools import wraps
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FICHERO_CSV = os.path.join(SCRIPT_DIR, "test_results.csv")
FICHERO_LOG = os.path.join(SCRIPT_DIR, "log_fallos.txt")
FICHERO_INFORME = os.path.join(SCRIPT_DIR, "informe_profesor.txt")

PRINT_TEST_NAME = False

def cargar_modulo_solucion():
    nombre_modulo = "solucion"
    if nombre_modulo in sys.modules:
        importlib.reload(sys.modules[nombre_modulo])
    else:
        importlib.import_module(nombre_modulo)
    return sys.modules[nombre_modulo]
```

El archivo evaluado debe llamarse siempre `solucion.py`, salvo que se indique otra cosa.

---

## 3. Timeout obligatorio

El corrector debe incluir un timeout para evitar que una solución con bucles infinitos bloquee la corrección. Debe aplicarse a cada test individual.

```python
class TimeoutException(Exception):
    pass

def timeout(seconds=2):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            def handler(signum, frame):
                raise TimeoutException(
                    f"Prueba excedió el tiempo límite de {seconds} segundos."
                )
            signal.signal(signal.SIGALRM, handler)
            signal.alarm(seconds)
            try:
                return func(*args, **kwargs)
            finally:
                signal.alarm(0)
        return wrapper
    return decorator

class TimedTestCase(unittest.TestCase):
    def run(self, result=None):
        if PRINT_TEST_NAME:
            print(f"Ejecutando test: {self._testMethodName}")
        test_method = getattr(self, self._testMethodName)
        setattr(self, self._testMethodName, timeout(2)(test_method))
        return super().run(result)
```

**Recomendación de tiempos:**

- 2 segundos por test para ejercicios sencillos.
- 5 segundos si hay procesamiento de ficheros grandes, algoritmos más complejos o generación de estructuras extensas.
- No usar timeouts excesivos en exámenes masivos.

---

## 4. Resultado personalizado con puntuación

El corrector debe extraer el objetivo y la puntuación de cada prueba desde el docstring del test.

**Formato obligatorio del docstring:**

```
"""[0.25 puntos] Descripción breve del caso normal, límite o error que comprueba el test"""
```

La clase de resultado debe:

- registrar los tests ejecutados;
- distinguir `OK`, `FAIL`, `ERROR` y `NO_RUN`;
- sumar la puntuación de los tests superados;
- registrar la puntuación máxima por clase;
- escribir los fallos en `log_fallos.txt`.

**Comportamiento esperado:**

- Si el test pasa: suma la puntuación indicada.
- Si el test falla: suma 0.
- Si el test da error: suma 0.
- Si no llega a ejecutarse: resultado `NO_RUN` y suma 0.

La puntuación debe extraerse con una expresión regular que detecte formatos como:

- `[0.25 puntos]`
- `[1 punto]`
- `0.5 puntos`

---

## 5. Informe CSV y textual

### 5.1. Archivo CSV

Nombre recomendado: `test_results.csv`

Columnas:

- `dni` o identificador del estudiante;
- una columna por cada test (con valores `OK`, `FAIL`, `ERROR`, `NO_RUN`);
- `nota_total`.

```
dni,test_clase.test_1,test_clase.test_2,nota_total
12345678A,OK,FAIL,7.25
```

### 5.2. Informe textual

Nombre recomendado: `informe_<identificador>.txt`

Debe incluir:

- identificador del estudiante;
- listado numerado de todos los tests;
- resultado de cada test;
- resultado esperado y recibido de cada test (obtenidos de los atributos `self._esperado` y `self._recibido` de la instancia del test);
- nota obtenida en cada test;
- nota total;
- puntuación máxima por clase de tests.

```
Resumen de ejecución de pruebas:
------------------------------
 1. Ej1A_TestFuncion.test_T1_caso_basico              Esperado: {A:30.0} Recibido: {A:30.0} Resultado: OK      Nota: 0.25
 2. Ej1A_TestFuncion.test_T2_caso_limite              Esperado: -1 Recibido: -3 Resultado: FAIL    Nota: 0.0
...
Nota total: 6.75

Puntuación máxima por clase de tests:
- Ej1A_TestFuncion        : 3.0
- Ej1B_TestFuncion        : 2.0
```

---

## 6. Organización de las clases de tests

El corrector debe organizar los tests por ejercicio, apartado o función.

**Formato recomendado para nombres de clase:**

```python
class Ej1A_TestNombreFuncion(TimedTestCase):
    """Tests para nombre_funcion (Ejercicio 1A, X puntos)"""
```

Cada clase debe tener un método `setUp` que:

- cargue `solucion.py`;
- capture errores de importación;
- verifique que existen las funciones obligatorias correspondientes a esa clase;
- prepare datos comunes para los tests, si procede.

```python
def setUp(self):
    try:
        self.solucion = cargar_modulo_solucion()
    except Exception as e:
        self.fail(
            f"Error al importar el archivo solucion.py: {type(e).__name__}: {e}"
        )

    if not hasattr(self.solucion, "nombre_funcion"):
        self.fail("La función 'nombre_funcion' no está implementada en solucion.py")
```

---

## 7. Nombres de los tests

Los tests deben tener nombres claros, numerados y trazables.

**Formato recomendado:**

```python
def test_Ej1A_T1_caso_basico(self):
def test_Ej1A_T2_entrada_vacia(self):
def test_Ej1A_T3_valores_invalidos(self):
def test_Ej1A_T4_caso_limite(self):
def test_Ej1A_T5_datos_distintos_al_enunciado(self):
```

El nombre debe permitir entender qué ha fallado sin abrir el código del test.

---

## 8. Puntuación Ponderada de los tests

**Regla de Oro:** La suma de las puntuaciones indicadas en los docstrings de todos los tests de un ejercicio DEBE coincidir EXACTAMENTE con la puntuación total del ejercicio. El agente debe asignar los puntos siguiendo esta jerarquía de importancia:

| Nivel de Importancia | Tipo de Prueba                                                                                  | Peso Recomendado            |
| -------------------- | ----------------------------------------------------------------------------------------------- | --------------------------- |
| **Crítico**   | Funcionalidad básica, casos normales del enunciado, formato de salida correcto.                | Alto (0.5 - 1.0 pts)        |
| **Alto**       | Casos de acumulación, lógica principal compleja, integración entre funciones.                | Medio-Alto (0.4 - 0.75 pts) |
| **Medio**      | Casos límite (vacíos, umbrales), independencia entre llamadas, robustez ante datos distintos. | Medio (0.25 - 0.5 pts)      |
| **Bajo**       | Gestión de errores específicos, validaciones secundarias, firmas de función.                 | Bajo (0.1 - 0.25 pts)       |
| **Mínimo**    | Existencia de funciones, imports correctos, mensajes informativos.                              | Muy Bajo (0.05 - 0.1 pts)   |

**Distribución por categorías:**

```python
"""[0.25 puntos] Devuelve diccionario vacío si el fichero no existe"""
"""[0.5 puntos] Procesa correctamente datos válidos con varios registros"""
"""[1 punto] Procesa correctamente un fichero largo con líneas válidas e inválidas"""
```

---

## 9. Tipos de pruebas que debe generar el agente

Para cada función del enunciado, el agente debe generar pruebas  de las siguientes categorías.

### 9.1. Existencia de la función

Debe comprobarse en `setUp`.

```python
if not hasattr(self.solucion, "funcion"):
    self.fail("La función 'funcion' no está implementada en solucion.py")
self.assertTrue(callable(self.solucion.funcion))
```

### 9.2. Firma de la función

Si el enunciado especifica claramente los parámetros, comprobar con `inspect`:

```python
firma = inspect.signature(self.solucion.funcion)
self.assertEqual(len(firma.parameters), 2)
```

### 9.3. Caso básico

Al menos un caso pequeño, claro y verificable manualmente.

### 9.4. Datos distintos a los del enunciado

Siempre incluir en todas las pruebas datos distintos de los que se dan como ejemplo en el enunciado. Objetivo: evitar que se pueda obtener la solución correcta basándose únicamente en los ejemplos. Es decir, los casos de prueba no deben ser una copia literal de los ejemplos del enunciado, sino que deben usar datos diferentes para verificar la funcionalidad general del código.

### 9.5. Casos límite

Según el tipo de problema: lista vacía, diccionario vacío, fichero inexistente, fichero vacío, una sola línea válida, valor justo en el umbral, valores repetidos, cadenas vacías, valores no numéricos, valores negativos si procede, etc.

### 9.6. Casos inválidos

Si el enunciado especifica cómo tratar datos erróneos, debe comprobarse (ignorar líneas mal formadas, devolver `{}`, devolver `-1`/`-2`/`-3`, lanzar `ValueError`, devolver `None`, etc.). Solo deben comprobarse los casos o requisitos relativos a datos o situaciones erróneas que estén especificados en el enunciado.

### 9.7. Casos de acumulación

Cuando la función acumule datos, comprobar que no sobrescribe valores previos, acumula correctamente y mantiene separadas las categorías.

### 9.8. Casos de redondeo o precisión numérica

Para decimales, medias, porcentajes o ratios, es **obligatorio usar `self.assertAlmostEqual(resultado, esperado, places=2)`** (o el número de decimales que toque) en TODAS las pruebas funcionales de cálculo numérico (ya sea que devuelva un float directamente o cualquier estructura de datos con valores float). Esto asegura que si el resultado es matemáticamente correcto pero el alumno no ha redondeado, la prueba no falle repetidamente.
Sin embargo, **debe existir un único test dedicado por ejercicio** que verifique estrictamente el redondeo utilizando `self.assertEqual(resultado, esperado)`. De este modo, la falta de redondeo se penalizará exactamente en una sola prueba.

### 9.9. Diccionarios y Prevención de KeyError

Cuando se exija devolver un diccionario, las pruebas de cálculo general deben acceder a los valores usando `res.get("clave")` (o métodos auxiliares) en lugar de `res["clave"]`. Esto evita que un `KeyError` provoque un fallo en cadena en múltiples pruebas. Además, en las pruebas de cálculo se debe aceptar con flexibilidad la ausencia de una clave o un valor de `0.0` si el enunciado pedía `None` o inicializar las claves. La comprobación estricta de que el diccionario tiene exactamente las claves requeridas y que usa el valor nulo exacto pedido (ej. `None`) debe aislarse en **una única prueba dedicada a evaluar el formato de salida estricto**.

### 9.10. Tests Múltiples para detectar el uso de variables globales mal usadas o acumuladores que no se reinician.

El corrector debe comprobar en algún test que dos llamadas sucesivas a la misma función con datos distintos devuelven resultados independientes, para detectar el uso de variables globales mal usadas o acumuladores que no se reinician.

```python
resultado1 = self.solucion.funcion(datos1)
resultado2 = self.solucion.funcion(datos2)
self.assertEqual(resultado1, esperado1)
self.assertEqual(resultado2, esperado2)
```

---

## 10. Pruebas con ficheros

Cuando el enunciado trabaje con ficheros, el corrector debe crear siempre ficheros temporales propios. No debe depender de ficheros externos ni de nombres fijos.

```python
with tempfile.NamedTemporaryFile(mode="w+", delete=False, encoding="utf-8") as f:
    f.write(contenido)
    nombre_fichero = f.name

try:
    resultado = self.solucion.funcion(nombre_fichero)
    self.assertEqual(resultado, esperado)
finally:
    os.remove(nombre_fichero)
```

Para detectar nombres de fichero hardcoded, usar un fichero temporal con nombre aleatorio. Si la función usa un nombre fijo, fallará.

---

## 11. Normalización de resultados

El corrector puede incluir funciones auxiliares de normalización para evitar penalizar diferencias irrelevantes de formato. **Criterio:** la normalización debe hacer el corrector más justo, no más débil. No debe normalizarse un error que contradice explícitamente el enunciado.

Documentar las flexibilizaciones al inicio del corrector:

```python
"""
Pruebas flexibilizadas:
- Se aceptan listas vacías [] y listas [''] para representar ausencia de síntomas.
- Se acepta que los valores numéricos se almacenen como cadenas si son convertibles a float.
- Se aceptan claves con listas vacías si no contradicen el enunciado.
"""
```

---

## 12. Flexibilidad del corrector

### Requisitos obligatorios

Son los que aparecen claramente en el enunciado. Deben comprobarse estrictamente.

### Decisiones de implementación no obligatorias

No deben penalizarse si el resultado es correcto (usar `for` o `while`, comprensión de listas, funciones auxiliares adicionales, estrategia distinta a la solución modelo).

### Ejemplos de flexibilizaciones permitidas

- Aceptar `[]` y `[""]` como representación de ausencia de síntomas.
- Aceptar `6.5` y `"6.5"` si la salida puede normalizarse.
- Aceptar diferencias pequeñas de redondeo.

---

## 13. Restricciones de implementación

Si el enunciado impone una restricción de implementación, el corrector debe comprobarla.

### 13.1. Comprobación dinámica

Pasar fichero temporal con nombre aleatorio, diccionario personalizado, llamar dos veces con datos distintos, usar mock si el uso es obligatorio.

### 13.2. Comprobación estática

```python
codigo = inspect.getsource(self.solucion)
self.assertNotIn("pandas", codigo)
```

Usar con prudencia, puede ser frágil.

### 13.3. Comprobación de llamada obligatoria

Solo si el enunciado exige que una función use otra:

```python
from unittest.mock import patch

with patch("solucion.funcion_auxiliar", return_value=valor) as mock_aux:
    self.solucion.funcion_principal(datos)
    self.assertTrue(mock_aux.called)
```

---

## 14. Pruebas sobre funciones auxiliares

Para cada función obligatoria: prueba de existencia, caso básico, datos distintos al enunciado, caso límite, formato de salida, errores si procede. Además, al menos una prueba de integración de la función principal.

---

## 15. Pruebas de impresión frente a devolución

Si el enunciado dice que la función debe devolver un valor, comprobar el valor devuelto. No aceptar como correcto que la función solo haga `print`.

---

## 16. Pruebas contra soluciones hardcoded

Estrategias:

- usar datos distintos a los del enunciado;
- usar ficheros temporales con nombres aleatorios;
- usar diccionarios de configuración distintos al diccionario por defecto;
- usar varias llamadas consecutivas;
- comprobar que no aparecen valores imposibles o categorías fijas no esperadas.

---

## 17. Criterios de comparación

| Situación                         | Método                                                                                        |
| ---------------------------------- | ---------------------------------------------------------------------------------------------- |
| Resultado exacto                   | `assertEqual(resultado, esperado)`                                                           |
| Varias representaciones aceptables | `assertIn(resultado, [esperado1, esperado2])`                                                |
| Decimales                          | `assertAlmostEqual(resultado, esperado, places=2)`                                           |
| Diccionarios numéricos            | `assertEqual(set(resultado.keys()), set(esperado.keys()))` + `assertAlmostEqual` por clave |
| Orden irrelevante                  | `assertEqual(set(resultado), set(esperado))` o `sorted`                                    |

---

## 18. Diseño de datos de prueba

Los datos de prueba deben ser pequeños, claros y verificables. Deben incluir:

- un caso mínimo válido;
- un caso normal;
- un caso con varios registros;
- un caso con todas las categorías;
- un caso con valores frontera;
- un caso con datos inválidos;
- un caso más largo para comprobar acumulación;
- un caso distinto a los ejemplos del enunciado.

---

## 19. Casos límite frecuentes según tipo de ejercicio

### Ficheros

Fichero inexistente · vacío · línea con campos incompletos · valor no numérico · categoría inválida · varias líneas válidas · mezcla válidas/inválidas · saltos de línea finales · campos vacíos.

### Diccionarios

Diccionario vacío · claves esperadas · claves inválidas · claves con listas vacías · acumulación por clave.

### Listas

Lista vacía · un elemento · varios elementos · elementos inválidos · valores repetidos · valores frontera.

### Números

Cero · negativos · decimales · valores exactos en el umbral · redondeo.

### Cadenas

Cadena vacía · mayúsculas/minúsculas · espacios · separadores.

---

## 20. Proceso del agente al generar el corrector

1. Identificar todos los ejercicios y apartados.
2. Identificar todas las funciones obligatorias.
3. Extraer para cada función: nombre, parámetros, tipo entrada/salida, comportamiento esperado, casos inválidos, restricciones, puntuación.
4. Diseñar una clase de tests por ejercicio, apartado o función.
5. Crear `setUp` para importar `solucion.py` y comprobar funciones.
6. Distribuir la puntuación entre tests.
7. Crear tests básicos, tests con datos distintos de los incluidos en el enunciado, tests límite, tests de errores, tests de integración, siguiendo el patrón Arrange-Act-Assert (AAA) para mejorar comprensión y mantenimiento de los casos de prueba.
8. Añadir normalización siempre que sea razonable.
9. Añadir tests contra soluciones hardcoded.
10. Añadir generación de CSV, informe y log.
11. Verificar que la suma de puntos coincide EXACTAMENTE con la puntuación total de cada ejercicio. **En caso de duda sobre el valor de un ejercicio o apartado, el agente DEBE detenerse y preguntar al profesor.**
12. Verificar que el corrector puede ejecutarse directamente.
13. **Revisión crítica de flexibilización**: Como paso final, el agente DEBE revisar de manera crítica el corrector generado para evaluar si puede flexibilizarlo más. Debe asegurar de forma proactiva que pequeños fallos del alumno (como por ejemplo no redondear correctamente un número a N decimales, espacios adicionales, o pequeños errores de formato) solo provoquen el fallo de la prueba específica que evalúa dicho requisito, en lugar de arrastrar un fallo masivo ("efecto dominó") en el resto de pruebas de ese ejercicio si la lógica funcional es correcta.

---

## 21. Formato obligatorio de salida del corrector

```python
if __name__ == "__main__":
    runner = CSVTestRunner(verbosity=0)
    result = unittest.main(testRunner=runner, exit=False)
    sys.exit(0)
```

El corrector debe poder ejecutarse con `python3 corrector.py` y asumir que existe `solucion.py` en el mismo entorno. Los ficheros generados se deben guardar siempre en la misma carpeta física donde resida el script del corrector (`SCRIPT_DIR`). Genera:

- `test_results.csv`
- `informe_profesor.txt` (este fichero DEBE llamarse siempre así)
- `log_fallos.txt`

## 22. Sanitización estricta de mensajes (Anti-copia)

Para evitar que los alumnos "hardcodeen" soluciones basándose en los mensajes de error, el corrector **no debe filtrar ni mostrar datos concretos de entrada/salida (como literales esperados, `Expected: X`, `Actual: Y`, o trazas crudas de aserciones)** en `log_fallos.txt` ni en las salidas genéricas del IDE.

Sin embargo, para el uso del profesorado, el **`informe_<identificador>.txt` SÍ debe mostrar el resultado esperado y el recibido**.

Para lograr esto, al generar cualquier corrector:

1. **Nunca usar docstrings** directamente para mensajes de error si contienen valores concretos.
2. Definir una función `descripcion_caso_sanitizada(class_name, method_name)` que mapee cada test a un nombre pedagógico genérico (ej: `"gestión de formato molecular incorrecto"` en lugar de `"Error -3 por formato sin guiones (H2O)"`).
3. **Los mensajes al alumno deben incluir expresamente ese valor sanitizado como pista**, por ejemplo con el formato `Pista: gestión de formato molecular incorrecto.`.
4. Sobrescribir en `TimedTestCase` los métodos de aserción (`assertEqual`, `assertIsInstance`, etc.) para que emitan `self.fail(f"Pista: {descripcion_caso_sanitizada(...)}. No se ha gestionado correctamente este comportamiento.")`, bloqueando los mensajes estándar del IDE y evitando que se filtren a `log_fallos.txt`.
5. Sobrescribir `shortDescription(self)` devolviendo la descripción sanitizada para enmascarar la cabecera en modos `unittest` o IDE.
6. Gestionar en `timeout(wrapper)` la limpieza de tipos de error para que no filtren trazas profundas o valores devueltos en tiempo de ejecución.
7. En el `addFailure` y `addError` del `CSVTestResult`, usar exclusivamente esta descripción sanitizada para emitir los mensajes en `log_fallos.txt`, precedida por `Pista:`.
8. **En cada test**, guardar explícitamente `self._esperado = esperado` y `self._recibido = resultado` antes de las aserciones. El método que genera el `informe_<identificador>.txt` leerá estas variables de la instancia del test para imprimirlas.

---

## 23. Identificador del estudiante

```python
script_dir = os.path.dirname(os.path.abspath(__file__))
carpetas = script_dir.split(os.sep)
identificador = carpetas[-1] # DNI del alumno u origen
```

En el CSV, usar la columna `dni` (o `identificador` si el sistema de evaluación lo espera así).

---

## 24. Buenas prácticas para evitar errores en el corrector

- Eliminar ficheros temporales tras cada test con `try/finally`.
- No depender de rutas absolutas ni de ficheros de ejemplo externos.
- Capturar errores de importación de `solucion.py`.
- No detener toda la corrección por el fallo de una función.
- Asignar 0 puntos a tests con error.
- Registrar detalles de fallos en `log_fallos.txt`.
- Usar datos de prueba pequeños pero suficientes.
- Incluir al menos una prueba larga o de acumulación cuando el ejercicio procese colecciones o ficheros.

---

## 25. Checklist de calidad del corrector generado

Antes de entregar el corrector, comprobar:

- [ ] El corrector importa `solucion.py`.
- [ ] El corrector recarga `solucion.py` si ya estaba importado.
- [ ] Existe un timeout por test.
- [ ] Todas las clases de test heredan de `TimedTestCase`.
- [ ] Cada clase tiene `setUp`.
- [ ] Cada función obligatoria se comprueba con `hasattr`.
- [ ] Cada test tiene docstring con puntuación.
- [ ] La suma de puntuaciones coincide con la puntuación total.
- [ ] Hay pruebas con datos distintos a los del enunciado.
- [ ] Hay pruebas de casos límite.
- [ ] Hay pruebas de errores si el enunciado los especifica.
- [ ] Hay pruebas de formato de salida.
- [ ] Hay pruebas de integración cuando hay varias funciones relacionadas.
- [ ] Se usan ficheros temporales si el ejercicio trabaja con ficheros.
- [ ] No se depende de ficheros externos.
- [ ] Se detectan soluciones hardcoded.
- [ ] Se usan comparaciones aproximadas para floats cuando procede.
- [ ] Se normalizan resultados solo cuando es razonable.
- [ ] Se genera `test_results.csv`.
- [ ] Se genera `informe_<identificador>.txt`.
- [ ] Se genera `log_fallos.txt`.
- [ ] El corrector se puede ejecutar con `python3 corrector.py`.
- [ ] El corrector contiene **al menos 20 pruebas unitarias**.
- [ ] La puntuación está **ponderada** según la importancia de cada test.
- [ ] Cada test guarda explícitamente `self._esperado` y `self._recibido` para el informe textual.

---

## 26. Criterios para decidir si una prueba debe ser estricta o flexible

**Debe ser estricta cuando:** el enunciado especifica exactamente el formato, el valor de retorno, los códigos de error, la estructura de datos, el uso de un parámetro, el tratamiento de datos inválidos o el redondeo.

**Puede ser flexible cuando:** hay varias representaciones equivalentes, el orden no está fijado, hay diferencias irrelevantes entre `int` y `float`, o hay pequeñas diferencias de precisión decimal. También cuando ya se ha comprobado de manera estricta en otra prueba (para no penalizar varias veces por el mismo error)

**No debe flexibilizarse:** una función que no existe, salida solo impresa cuando debe devolverse, cálculo incorrecto, uso de fichero hardcoded, ignorar parámetros obligatorios, aceptar datos inválidos que el enunciado exige rechazar.

---

## 27. Plantilla conceptual de cada clase de test

```python
class EjXA_TestNombreFuncion(TimedTestCase):
    """Tests para nombre_funcion (Ejercicio XA, N puntos)"""

    def setUp(self):
        try:
            self.solucion = cargar_modulo_solucion()
        except Exception as e:
            self.fail(
                f"Error al importar el archivo solucion.py: {type(e).__name__}: {e}"
            )
        if not hasattr(self.solucion, "nombre_funcion"):
            self.fail("La función 'nombre_funcion' no está implementada en solucion.py")

    def test_EjXA_T1_caso_basico(self):
        """[0.25 puntos] Descripción del caso básico"""
        entrada = ...
        esperado = ...
        resultado = self.solucion.nombre_funcion(entrada)
        self._esperado = esperado
        self._recibido = resultado
        self.assertEqual(resultado, esperado)

    def test_EjXA_T2_caso_limite(self):
        """[0.25 puntos] Descripción del caso límite"""
        ...
        self._esperado = esperado
        self._recibido = resultado
        self.assertEqual(resultado, esperado)

    def test_EjXA_T3_datos_invalidos(self):
        """[0.25 puntos] Descripción del caso inválido"""
        ...
        self._esperado = esperado
        self._recibido = resultado
        self.assertEqual(resultado, esperado)
```

---

## 28. Plantilla para tests con ficheros

```python
def test_EjXA_TX_procesa_fichero_temporal(self):
    """[0.5 puntos] Procesa correctamente un fichero temporal con datos válidos e inválidos"""
    contenido = (
        "linea 1\n"
        "linea 2\n"
        "linea invalida\n"
    )
    with tempfile.NamedTemporaryFile(mode="w+", delete=False, encoding="utf-8") as f:
        f.write(contenido)
        nombre_fichero = f.name
    try:
        resultado = self.solucion.nombre_funcion(nombre_fichero)
        esperado = ...
        self._esperado = esperado
        self._recibido = resultado
        self.assertEqual(resultado, esperado)
    finally:
        os.remove(nombre_fichero)
```

---

## 29. Plantilla para tests de diccionarios numéricos

```python
def test_EjXA_TX_diccionario_con_decimales(self):
    """[0.5 puntos] Calcula correctamente valores decimales por categoría"""
    datos = ...
    esperado = {"categoria1": 33.33, "categoria2": 50.0}
    resultado = self.solucion.nombre_funcion(datos)
    self._esperado = esperado
    self._recibido = resultado
    self.assertEqual(set(resultado.keys()), set(esperado.keys()))
    for clave in esperado:
        self.assertAlmostEqual(resultado[clave], esperado[clave], places=2)
```

---

## 30. Plantilla para tests de códigos de error

```python
def test_EjXA_TX_parametro_invalido(self):
    """[0.25 puntos] Devuelve -1 si el parámetro principal es inválido"""
    resultado = self.solucion.nombre_funcion(parametro_invalido)
    self._esperado = -1
    self._recibido = resultado
    self.assertEqual(resultado, -1)

def test_EjXA_TX_lanza_excepcion(self):
    """[0.25 puntos] Lanza ValueError si la entrada es inválida"""
    self._esperado = "ValueError"
    self._recibido = "Dependerá de si lanza o no la excepción"
    with self.assertRaises(ValueError):
        self.solucion.nombre_funcion(entrada_invalida)
```

No mezclar códigos de error y excepciones salvo que el enunciado lo permita.

---

## 31. Plantilla para detectar independencia entre llamadas

```python
def test_EjXA_TX_independencia_entre_llamadas(self):
    """[0.25 puntos] No conserva estado indebido entre llamadas sucesivas"""
    resultado1 = self.solucion.nombre_funcion(datos1)
    resultado2 = self.solucion.nombre_funcion(datos2)
    self._esperado = (esperado1, esperado2)
    self._recibido = (resultado1, resultado2)
    self.assertEqual(resultado1, esperado1)
    self.assertEqual(resultado2, esperado2)
```

---

## 32. Plantilla para detectar parámetros ignorados

```python
def test_EjXA_TX_usa_parametro_personalizado(self):
    """[0.5 puntos] Usa correctamente el parámetro de configuración recibido"""
    configuracion_custom = ...
    datos = ...
    esperado = ...
    resultado = self.solucion.nombre_funcion(datos, configuracion_custom)
    self._esperado = esperado
    self._recibido = resultado
    self.assertEqual(resultado, esperado)
```

Especialmente importante cuando el enunciado permite pasar diccionarios, listas de categorías, umbrales, nombres de fichero o configuraciones externas.

---

## 33. Recomendación final para el agente

El corrector debe ser exigente con el comportamiento especificado, pero no debe convertirse en una copia rígida de la solución modelo.

**Debe premiar:** corrección funcional, generalización, uso correcto de parámetros, tratamiento de casos límite, formato de salida correcto, robustez ante datos inválidos, cumplimiento de restricciones explícitas.

**Debe evitar penalizar:** estilos de programación diferentes, funciones auxiliares adicionales, orden interno no especificado, pequeñas diferencias de representación que no afecten al resultado, soluciones alternativas correctas, diferencias de redondeo que no afecten al resultado y que ya se han comprobado de manera estricta en otra prueba.

**La prioridad del corrector debe ser detectar con precisión tres tipos de soluciones:**

1. Soluciones correctas y generalizables.
2. Soluciones parcialmente correctas, que merecen puntuación parcial.
3. Soluciones hardcoded o frágiles, que solo funcionan para el ejemplo.

El corrector debe producir siempre una salida trazable, reproducible y fácil de revisar por la persona docente.
