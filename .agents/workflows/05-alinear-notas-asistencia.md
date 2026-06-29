---
name: 05-alinear-notas-asistencia
description: Flujo para cruzar la asistencia de las clases con las notas provisionales del grupo. Invocar con /05-alinear-notas-asistencia <Grupo>.
---

# Workflow: Alinear Notas y Asistencia

Guía al agente y al profesor para generar un Excel integrado que contiene tanto el número de asistencias a clase como la nota provisional de los alumnos, unificando esta información para un fácil análisis en la evaluación continua.

**Alcance de este workflow:**
- Este documento especifica **qué hacer y en qué orden**.
- La lógica del cruce de datos (lectura de ficheros y normalización de nombres) reside en la skill `alinear-notas-asistencia`.

---

## Paso 1 — Verificar los prerrequisitos

**Acción:** Validar la existencia de los ficheros de datos necesarios.

- Asegurarse de que en la carpeta `LISTADOS-ASISTENCIA/` existen ficheros `.xlsx` de asistencia. Si no los hay, avisar al profesor.
- Asegurarse de que en `CALIFICACIONES/<Grupo>/` existe `notas_provisionales.xlsx`. Si no existe, invitar al profesor a ejecutar `/02-corregir-entrega`.
- Asegurarse de que existe la carpeta `ENTREGAS/<Grupo>/` con las entregas para hacer el mapeo Nombre-DNI.

**Resultado esperado:** Todos los ficheros base están listos.
**Condición de parada:** Falta el archivo de notas o no hay hojas de asistencia.

---

## Paso 2 — Ejecutar la skill

**Acción:** Invocación de la skill de procesamiento.

1. El agente carga y ejecuta la skill `alinear-notas-asistencia` para el `<Grupo>`.
2. La skill se encarga de ejecutar el script en Python que realiza las heurísticas de mapeo de nombres y agregación de conteos.

**Resultado esperado:** Creación del fichero `Resumen_Asistencia_Notas_<Grupo>.xlsx` en la carpeta `LISTADOS-ASISTENCIA/`.
**Condición de parada:** El script lanza alguna excepción grave de Python.

---

## Paso 3 — Entrega al usuario

**Acción:** Reporte final y entrega.

1. Proporcionar al profesor el enlace directo (con formato Markdown file://) al fichero `Resumen_Asistencia_Notas_<Grupo>.xlsx` generado.
2. Hacer un pequeño resumen de que los alumnos han sido macheados usando sus firmas en los ficheros `solucion.py`.

**Resultado esperado:** El profesor descarga o abre el Excel.
