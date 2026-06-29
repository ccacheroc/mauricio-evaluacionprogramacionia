---
description: Flujo completo para generar un informe cualitativo de los errores más comunes cometidos por los alumnos, basándose en sus entregas de código y logs de error. Invocar con /04-generar-informe-profesor <Grupo>.
---

# Workflow: Generar Informe del Profesor

Guía al agente y al profesor por el flujo para analizar cualitativamente las entregas de los estudiantes y entender qué patrones de código están causando los fallos en las pruebas.

**Alcance de este workflow:**
- Este documento describe **qué hacer, en qué orden y cuándo detenerse**.
- La lógica operativa vive en la skill `analizar-errores-comunes`.

---

## Paso 1 — Verificar los prerrequisitos

**Acción:** Comprobar si existe la carpeta `ENTREGAS/<Grupo>/` y si contiene carpetas de alumnos con entregas corregidas.

- Si no existe el directorio del grupo, detenerse y pedir confirmación del nombre.
- Si dentro de las carpetas de los alumnos no existen ficheros como `informe_profesor.txt` y `log_fallos.txt`, detenerse y pedir al profesor que ejecute primero el flujo `/02-corregir-entrega`.

**Resultado esperado:** Existe la estructura de carpetas de las entregas y están los informes de corrección.
**Condición de parada:** Faltan las correcciones masivas de las entregas.

---

## Paso 2 — Ejecutar el análisis cualitativo

**Acción:** Activar la skill `analizar-errores-comunes` sobre el grupo especificado.

La skill guiará al agente a:
1. Inspeccionar el código de los alumnos: leer sus códigos fuente (`solucion.py`) y sus reportes de errores.
2. Extraer los **patrones de error comunes** (fallos lógicos, confusión de sintaxis, no retorno de valores, etc.).
3. Generar el documento final estructurado en `MAT_PROF/<Grupo>/informe_errores.md` con los snippets de código correspondientes.

**Resultado esperado:** Creación exitosa del archivo `informe_errores.md`.
**Condición de parada:** No se puede acceder a los códigos de los alumnos o falla la lectura de los logs.

---

## Paso 3 — Validación del profesor

**Acción:** Resumir en el chat los dos o tres patrones de error más graves encontrados y facilitar al profesor el enlace directo al artefacto `MAT_PROF/<Grupo>/informe_errores.md`.

**Resultado esperado:** El profesor revisa el informe generado y decide si las recomendaciones pedagógicas aportadas son útiles para las siguientes clases teóricas/prácticas.