---
description: Flujo para generar los recursos de una entrega de examen y preparar el corrector preliminar (pasos 1 a 5). Invocar con /01a-generar-entrega.
---

# Workflow: Generar Entrega de Examen (Fase 1: Preparación)

Guía al agente y al profesor por el flujo para generar los recursos iniciales y el primer borrador del corrector.

**Alcance de este workflow:**
- Este documento describe **qué hacer, en qué orden y cuándo detenerse**.
- La lógica operativa vive en la skill `preparar-entrega-examen`.
- La especificación técnica del corrector vive exclusivamente en
  `.agents/skills/preparar-entrega-examen/resources/guia_corrector.md`.

---

## Paso 1 — Identificar el grupo y verificar `MAT_PROF`

**Acción:** Pedir al profesor el nombre del grupo (ej: `FP-IB-Junio25`).

**Verificar** que existe `MAT_PROF/<Grupo>/` y contiene:
- `enunciado.md` (enunciado en formato Markdown)
- `alumnado.md` (DNIs del DLSI)
- `profesorado.md` (DNIs del profesorado)

**Resultado esperado:** Confirmación de que los tres ficheros existen.
**Condición de parada:** Si falta alguno, indicar al profesor qué falta y esperar a que lo añada.

---

## Paso 2 — Preparar recursos con IA

**Acción:** Activar la skill `preparar-entrega-examen` para:
1. Validar el enunciado en Markdown (ambigüedades) — **detener si hay problemas o si falta el fichero**. El enunciado editable (`enunciado.md`) solo debe vivir en `MAT_PROF/<Grupo>/` y nunca en `RECURSOS/<Grupo>/`.
2. Generar `plantilla.py` en `RECURSOS/<Grupo>/Archivos/` — **pedir validación al profesor**.
3. Generar ficheros de ejemplo en `RECURSOS/<Grupo>/Archivos/` — **pedir validación al profesor**.

**Nota:** La generación de `enunciado.pdf` a partir del `enunciado.md` editable de `MAT_PROF/<Grupo>/` se realiza automáticamente en el **Paso 6** al ejecutar el script de empaquetado.

**Referencia:** La skill contiene el procedimiento operativo detallado de estos pasos.

**Resultado esperado:** El profesor ha validado la plantilla y los ejemplos.
**Condición de parada:** Cualquier ambigüedad no resuelta o validación rechazada.

---

## Paso 3 — Generar el corrector

**Acción:** Activar la skill `preparar-entrega-examen` para:
1. Generar `CORRECTOR/<Grupo>/<corrector_nombre>.py`.
2. Verificar que el corrector cumple la guía técnica del corrector.
3. Generar una posible solución al examen en la misma carpeta del corrector llamada `solucion.py`.
4. Generar `CORRECTOR/<Grupo>/plantilla-correccion.py`. Este fichero contendrá todo lo que aparece en `plantilla.py`, y además, dentro del bloque `if __name__ == "__main__":`, todas las pruebas del corrector como llamadas a las funciones y prints con resultado esperado y obtenido, para que el profesor pueda copiar el código del alumno arriba y ejecutar una traza de su código.
5. Mostrar el corrector y la plantilla de corrección al profesor y pedir **validación explícita** de los mismos. El profesor deberá probar y validar manualmente el corrector. 

**Fuente de verdad técnica:**
`.agents/skills/preparar-entrega-examen/resources/guia_corrector.md`

**Validar expresamente:**
- consistencia de puntuación,
- cobertura de todos los casos especificados en el enunciado del examen,
- sanitización de mensajes con pista pedagógica,
- ejecución correcta del corrector.

**Resultado esperado:** `CORRECTOR/<Grupo>/<corrector_nombre>.py` existe y ha sido validado.
**Condición de parada:** El profesor rechaza el corrector, se detectan errores en los casos de prueba o hay dudas no resueltas sobre la puntuación.

---

## Paso 4 — Registrar contratos de aprendizaje

**Acción:** Preguntar al profesor si hay alumnos con adaptaciones activas (tiempo extra, sitio, etc.).

Si los hay, añadir al fichero `MAT_PROF/<Grupo>/contratos_aprendizaje.md`:
```markdown
## Contratos de Aprendizaje - <Grupo>
- DNI: Apellido Nombre: adaptación requerida
```

**Resultado esperado:** `contratos_aprendizaje.md` actualizado o confirmación de que no hay contratos.