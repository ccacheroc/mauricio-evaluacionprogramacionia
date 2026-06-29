---
description: Flujo para modificar y mejorar el corrector a partir de las pruebas manuales del profesor. Invocar con /01b-modificar-corrector.
---

# Workflow: Modificar Corrector (Fase 2: Refinamiento)

Guía al agente para ayudar al profesor a mejorar el corrector a partir de las pruebas manuales realizadas.

**Alcance de este workflow:**
- Este documento describe los pasos para refinar la especificación del corrector y regenerar el script.
- La especificación técnica del corrector vive exclusivamente en `.agents/skills/preparar-entrega-examen/resources/guia_corrector.md`.

---

## Paso 1 — Recopilar mejoras del profesor

**Acción:** Preguntar al profesor por los resultados de sus pruebas manuales y qué mejoras desea introducir (ej. modificar pruebas existentes, añadir nuevas pruebas, mejorar los mensajes de feedback o pistas pedagógicas, ajustar puntuaciones).

---

## Paso 2 — Actualizar la guía del corrector

**Acción:** Modificar el fichero `.agents/skills/preparar-entrega-examen/resources/guia_corrector.md` para reflejar las mejoras indicadas por el profesor.

**Verificar:**
- Que las nuevas reglas sean consistentes con las reglas existentes.
- Que la puntuación siga siendo coherente.

---

## Paso 3 — Regenerar el corrector

**Acción:** Regenerar los ficheros `CORRECTOR/<Grupo>/<corrector_nombre>.py` y `CORRECTOR/<Grupo>/plantilla-correccion.py` basándose en la versión actualizada de `guia_corrector.md` y en las nuevas pruebas añadidas al corrector.

**Explicación obligatoria:** Explicar detalladamente al profesor cada uno de los cambios introducidos en el código del corrector para implementar las mejoras solicitadas.

---

## Paso 4 — Validación iterativa

**Acción:** Pedir al profesor que vuelva a validar el nuevo corrector generado.

**Condición de parada:** Si el profesor solicita más cambios, volver al Paso 1 de este workflow. Si el profesor da el visto bueno, finalizar el workflow e indicar que se puede proceder a verificar la alineación (flujo `01c`) o empaquetar la entrega (flujo `01d`).
