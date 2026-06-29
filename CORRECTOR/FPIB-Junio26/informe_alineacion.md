# Informe de Alineación: Enunciado vs Corrector

Este informe analiza las discrepancias entre el enunciado original (`MAT_PROF/FPIB-Junio26/enunciado.md`) y el corrector generado (`CORRECTOR/FPIB-Junio26/corrector_FPIB_Junio26.py`).

## 1. Evaluado pero no pedido (Exceso del corrector)

- **Ej1 (Presencia estricta de claves):** El enunciado indica que "Si algún nucleótido no aparece en el fichero, su calidad será None" y luego añade "devolverá un diccionario con todos los valores a None". El corrector en `test_Ej1_T12_formato_salida_dict` obliga rígidamente a que las 4 claves (`"A"`, `"T"`, `"C"`, `"G"`) existan siempre en el diccionario devuelto, incluso si la base no aparece (`self.assertEqual(set(res.keys()), {"A", "T", "C", "G"})`). Si un alumno optase por no incluir la clave en el diccionario (sabiendo que un `.get("T")` devuelve `None`), el test fallaría. El enunciado podría ser más preciso sobre este requisito de formato.
- **Ej2 (Validación de guion final):** El corrector comprueba explícitamente en `test_Ej2_T24_error_formato_guion_final` que una cadena con un guion al final (`"C1-"`) devuelva `-3`. Aunque esto lógicamente es un formato incorrecto, el enunciado no detalla este caso límite concreto (solo pone de ejemplos "H2O o N_H3"). 

## 2. Pedido pero no evaluado (Lagunas del corrector)

- **Ej1 (Captura de excepciones genéricas):** El enunciado insiste (incluso la frase está duplicada en el texto) en que: *"Cualquier otro error que se produzca deberá capturarse mediante una excepción genérica, que no imprimirá nada y devolverá un diccionario con todos los valores a None"*. Sin embargo, el corrector solo comprueba un caso de error específico en `test_Ej1_T09_fichero_inexistente` (que normalmente levanta un `FileNotFoundError`). No hay ningún test que pruebe qué pasa si se produce una excepción realmente inesperada (por ejemplo, un fallo de codificación de caracteres al leer el archivo, o pasar un entero en vez de una ruta de string). Falta un test que fuerce un `TypeError` o `ValueError` y verifique que el bloque `except` del alumno actúa.

## 3. Ambigüedades en las salidas esperadas

- **Ej1 y Ej2 (Tipo de dato del redondeo):** Ambos enunciados piden que el valor se devuelva "redondeado a dos decimales" o "a 2 cifras decimales". El corrector asume estrictamente que la salida será un número de tipo `float` (usa `self.assertEqual(res["A"], 26.67)` en el Ej1 y `self.assertEqual(res, 3.02)` en el Ej2). Si un alumno devolviese un `str` formateado como `"26.67"` en lugar de hacer `round(x, 2)`, el corrector lo daría por malo.
- **Ej2 (Tipos de retorno heterogéneos):** El Ejercicio 2 pide devolver la masa atómica (que es un número real, `float`) en caso de éxito, pero códigos de error (`-1`, `-2`, `-3`) en caso de fallo. El enunciado no especifica explícitamente si estos códigos deben ser devueltos como números enteros (`int`) o pueden ser flotantes (`-1.0`). El corrector comprueba con `self.assertEqual(res, -1)`, lo cual exige que el valor se pueda evaluar matemáticamente como entero, pero puede llevar a confusión de tipos estáticos en la mentalidad de los alumnos.

## 4. Falta de precedencia en errores

- **Ej2 (Prioridad de errores -1, -2, -3):** El enunciado lista los errores `-1` (átomo repetido), `-2` (átomo desconocido) y `-3` (formato incorrecto), pero no aclara qué ocurre si una molécula tiene más de un error simultáneo. Por ejemplo, en `"C2-H6-X1-"` o `"H2O-C2-C2"`, hay un fallo de formato y un átomo desconocido o repetido. ¿Debe devolverse el primer error encontrado de izquierda a derecha, o hay una jerarquía de errores? El corrector puede estar asumiendo un orden de comprobación concreto que los alumnos desconocen.

## 5. Casos frontera y formatos implícitos omitidos

- **Ej2 (Moléculas de un solo tipo de átomo):** El enunciado da como ejemplos `C9-H8-O4` y `N-H3`, dando a entender que siempre habrá al menos dos elementos separados por guiones. Sin embargo, el corrector evalúa el caso `test_Ej2_T15_un_solo_atomo` (por ejemplo, molécula `"O"`). Este formato sin guiones es lógicamente válido pero no está ilustrado, lo que podría causar que las soluciones de los alumnos (que asuman `split("-")` devolviendo siempre >1 elementos) fallen.

---

## Recomendaciones de siguientes pasos

- **Aclarar el enunciado (`MAT_PROF/FPIB-Junio26/enunciado.md`):**
  - En el Ejercicio 1, añadir la frase: *"El diccionario devuelto debe contener siempre exactamente las 4 claves ('A', 'T', 'C', 'G')."*
  - En ambos ejercicios, especificar explícitamente: *"El resultado redondeado debe devolverse como un valor numérico (float), no como una cadena de texto (string)."*
  - En el Ejercicio 2, especificar explícitamente la prioridad de errores (p. ej., "Si concurren múltiples errores, el orden de prioridad para devolver el código es -3, luego -1, luego -2").
  - En el Ejercicio 2, incluir un ejemplo de un solo tipo de átomo (p. ej., `"O2"` o `"N"`) para que quede claro que los guiones no son estrictamente obligatorios si no hay más elementos.
- **Ajustar el corrector (Ejecutar `/01b-modificar-corrector`):**
  - Se recomienda añadir al menos un test adicional en el Ejercicio 1 (por ejemplo, probar a invocar `procesaCalidadFastQ(123)`) para provocar una excepción inesperada y verificar que el código del alumno realmente tiene un bloque `except Exception:` genérico tal y como se exige insistentemente en el enunciado.
