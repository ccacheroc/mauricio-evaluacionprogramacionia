---
description: Flujo para contrastar el enunciado y el corrector, identificando discrepancias de evaluación. Invocar con /01c-verificar-alineacion-corrector-examen.
---

# Workflow: Verificar Alineación Corrector-Examen

Guía al agente para contrastar el enunciado original del examen con el corrector generado, identificando discrepancias entre lo que se pide al alumno y lo que realmente se evalúa.

**Alcance de este workflow:**
- Analizar el fichero de enunciado (`MAT_PROF/<Grupo>/enunciado.md`).
- Analizar el fichero del corrector (`CORRECTOR/<Grupo>/<corrector_nombre>.py`).
- Generar un informe de discrepancias en `CORRECTOR/<Grupo>/informe_alineacion.md`.

---

## Paso 1 — Localizar ficheros de enunciado y corrector

**Acción:** 
- Solicitar al profesor el nombre del grupo si no es evidente por el contexto.
- Leer el contenido de `MAT_PROF/<Grupo>/enunciado.md`.
- Leer el contenido del corrector principal en `CORRECTOR/<Grupo>/` (típicamente `corrector_<Grupo>.py` u otro nombre de fichero `.py` que actúe como corrector).

**Condición de parada:** Si alguno de los ficheros no existe, informar al profesor y detener el proceso hasta que estén disponibles.

---

## Paso 2 — Contrastar Enunciado vs Corrector

**Acción:** Analizar detenidamente ambos documentos de forma cruzada para identificar:

1. **Evaluado pero no pedido (Exceso del corrector):** Aspectos, restricciones, casos límite o formatos que se están evaluando y penalizando en el corrector, pero que NO se han aclarado, pedido o especificado explícitamente en el enunciado.
2. **Pedido pero no evaluado (Lagunas del corrector):** Requisitos, funcionalidades o reglas que se exigen explícitamente en el enunciado pero que NO tienen una prueba correspondiente en el corrector.
3. **Ambigüedades en las salidas esperadas:** Casos donde el enunciado pide implementar una función pero no especifica claramente el tipo de dato devuelto, el formato exacto de las salidas (ej. redondeos, mayúsculas/minúsculas, tipo de estructura o listas, tuplas, etc.) o el comportamiento deseado ante casos de error o borde, frente a un corrector que asume y evalúa un comportamiento concreto.
4. **Falta de precedencia en errores:** Identificar situaciones donde la entrada podría desencadenar múltiples condiciones de error simultáneamente (ej. fallos de formato y valores inválidos a la vez) pero el enunciado no especifica qué error, excepción o valor de retorno tiene prioridad sobre los demás.
5. **Casos frontera y formatos implícitos omitidos:** Detectar casos límite o formatos simplificados (ej. colecciones vacías, entradas de un solo elemento, moléculas de un solo átomo) que el corrector prueba, asume y evalúa, pero que el enunciado no menciona de forma explícita ni incluye en sus ejemplos.
6. **Falta de ejemplos representativos:** Comprobar que todos los formatos o estructuras de entrada principales que el corrector prueba disponen de ejemplos ilustrativos parecidos (pero no idénticos) en el texto del enunciado. Si se evalúa una variante de formato sin que haya un ejemplo equivalente en el enunciado, se debe indicar y sugerir su adición para guiar mejor al alumno.

---

## Paso 3 — Generar Informe de Alineación

**Acción:** 
- Crear un informe detallado llamado `informe_alineacion.md`.
- Guardarlo en la carpeta `CORRECTOR/<Grupo>/informe_alineacion.md`.
- El informe debe estructurarse claramente en seis secciones principales correspondientes a los seis puntos analizados en el paso anterior.
- Incluir referencias concretas (ej. líneas de código del corrector, fragmentos del enunciado) para justificar cada punto.
- Proporcionar recomendaciones sobre cómo resolver cada discrepancia (ej. "Añadir aclaración en el enunciado" o "Eliminar el test X del corrector").

---

## Paso 4 — Notificar al profesor

**Acción:** 
- Informar al profesor de que el informe ha sido generado y mostrarle un resumen de los hallazgos más críticos.
- Sugerir los siguientes pasos:
  - Si el corrector debe ajustarse, recomendar ejecutar `/01b-modificar-corrector`.
  - Si el enunciado debe aclararse, recordar al profesor que modifique `MAT_PROF/<Grupo>/enunciado.md`.
