---
description: Flujo para volver a copiar el corrector modificado y re-ejecutarlo sobre las carpetas de alumnos ya existentes. Invocar con /02b-recopiar-reejecutar-corrector <Grupo>.
---

# Workflow: Recopiar y Re-ejecutar Corrector

Guía al agente por el flujo de actualización de un corrector modificado a posteriori y su re-ejecución masiva.

**Cuándo usar este workflow:**
- Cuando ya se ha ejecutado la corrección masiva (`02-corregir-entrega.md`).
- El profesor se da cuenta de que había un error en el corrector.
- El profesor modifica y arregla el corrector en `CORRECTOR/<Grupo>/`.
- Se requiere actualizar el corrector en todas las carpetas de alumnos en `ENTREGAS/<Grupo>/` y re-ejecutarlo.

**Alcance de este workflow:**
- Este documento describe **qué hacer, en qué orden y cuándo detenerse**.
- La lógica operativa vive en la skill `corregir-entrega`.

---

## Paso 1 — Verificar el directorio `ENTREGAS/<Grupo>` y el corrector

**Acción:** Comprobar si existe la carpeta del grupo dentro de `ENTREGAS/` y si existe el corrector en `CORRECTOR/<Grupo>/`.
- Si **no existen**, detenerse e informar al usuario de que faltan los directorios esperados.

**Resultado esperado:** Las carpetas de las entregas y el corrector actualizado están disponibles.

---

## Paso 2 — Re-ejecutar la corrección masiva

**Acción:** Activar la skill `corregir-entrega` para ejecutar el script de corrección (`.agents/skills/corregir-entrega/scripts/corregir_entregas.py --grupo <Grupo>`).
- Este script es idempotente: buscará las carpetas de los alumnos, sobreescribirá el corrector antiguo con el nuevo de la carpeta `CORRECTOR/`, lo volverá a ejecutar y actualizará el fichero `test_results.csv` e `informe_profesor.txt`.
- Además, generará una nueva copia de seguridad en `ENTREGAS_BACKUP/` por precaución.

**Resultado esperado:** Cada alumno tiene su corrección re-ejecutada con el nuevo corrector.

---

## Paso 3 — Re-consolidar calificaciones

**Acción:** El script de corrección (`corregir_entregas.py`) ya se encarga automáticamente de re-generar los ficheros Excel en `CALIFICACIONES/<Grupo>/notas_provisionales.xlsx` usando los nuevos resultados de los tests.
- Asegurarse de que el script ha finalizado correctamente.

**Resultado esperado:** Existe `CALIFICACIONES/<Grupo>/notas_provisionales.xlsx` con los resultados actualizados.

---

## Paso 4 — Validación del profesor

**Acción:** Pedir al profesor que revise los nuevos Excel para confirmar que las modificaciones del corrector han tenido el efecto deseado sobre las notas provisionales.
