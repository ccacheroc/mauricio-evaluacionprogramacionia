---
description: Flujo para localizar el Excel de actas descargado, completarlo con notas de la asignatura y generar fichero .xlsx terminado en -Cumplimentadas. Invocar con /03-generar-actas cuando profesor quiera preparar actas a partir de las calificaciones.
---

# Workflow: Generar Actas

Guía al agente y al profesor por el flujo completo para completar las actas descargadas del campus virtual.

**Alcance de este workflow:**
- Este documento describe **qué hacer y en qué orden**.
- Toda la lógica operativa (directorios, comprobaciones, interacciones y creación de ficheros) vive en la skill `generar-actas` (`.agents/skills/generar-actas/SKILL.md`).

---

## Paso 1 — Activar la skill de generación de actas

**Acción:** Activar la skill `generar-actas`. El agente se encargará de seguir estrictamente el procedimiento definido en el contrato de dicha skill para:
1. Asegurar la estructura esperada (`CALIFICACIONES/<Grupo>/ConsolidacionNotas/`).
2. Interactuar con el profesor para confirmar la presencia de los ficheros Excel/CSV necesarios y crear el archivo `consolidacion.md` si no existiera, gestionando las ponderaciones, notas mínimas opcionales, y ubicación específica de las notas (hoja y columna) si difieren del estándar.
3. Ejecutar el script automático que cruzará los DNIs de todos los ficheros, realizará el cálculo de la nota final ponderada con restricciones, y cumplimentará el acta original generando una versión terminada en `-Cumplimentadas.xlsx`. Además, generará un segundo archivo `notas-consolidadas.xlsx` como respaldo.

**Resultado esperado:** Se generan con éxito el ficheros terminado en `-Cumplimentadas.xlsx` y el fichero `notas-consolidadas.xlsx` en la carpeta de consolidación.
**Condición de parada:** Faltan ficheros, no se pueden resolver las ponderaciones, o el script falla.

---

## Paso 2 — Validación del profesor

**Acción:** Pedir al profesor que revise los ficheros `-Cumplimentadas.xlsx` y `notas-consolidadas.xlsx` generados.

**Validar expresamente:**
- nota numérica con un decimal,
- `MH` solo para notas `>= 9.5`,
- `SP` solo para alumnado sin nota,
- el resto de la columna de calificación en blanco.

**Resultado esperado:** El profesor confirma que el fichero de actas está listo para subir al campus virtual.