---
description: Flujo para empaquetar la entrega final y obtener los datos para el DLSI (pasos 6 y 7). Invocar con /01d-empaquetar-entrega.
---

# Workflow: Empaquetar Entrega de Examen (Fase 3: Cierre)

Guía al agente y al profesor por los pasos finales para empaquetar los recursos y prepararlos para el DLSI.

**Alcance de este workflow:**
- Este documento cubre los pasos finales (antiguos pasos 6 y 7).
- Asume que los recursos y el corrector ya han sido generados y validados (flujos `01a` y `01b`).

---

## Paso 6 — Empaquetar con el script

**Acción:** Ejecutar el script de empaquetado:
```bash
python .agents/skills/empaquetar-entrega/scripts/empaquetar_entrega.py <Grupo>
```

**Resultado esperado:** Existencia de los siguientes ficheros:
- `RECURSOS/<Grupo>/<recursos_nombre>.tgz`
- `DIRALUMNOS/<Grupo>.tgz`
- `CORRECTOR/<Grupo>/<corrector_nombre>.tgz`

**Referencia:** La skill `preparar-entrega-examen` contiene los requisitos previos del empaquetado; este workflow solo orquesta la ejecución final. La generación de `enunciado.pdf` a partir del `enunciado.md` editable de `MAT_PROF/<Grupo>/` se realiza automáticamente en este paso.

**Condición de parada:** Si el script falla, mostrar el error y pedir al profesor que revise los directorios de entrada.

---

## Paso 7 — Mostrar cadena de DNIs y recordatorio DLSI

**Acción:** Generar el fichero `MAT_PROF/<Grupo>/dnis_dlsi.txt` con la cadena de DNIs.
Mostrar al profesor dicha cadena (alumnado + profesorado) separados por `;` para el campo "Alumnos" del lliurament. Luego mostrar al usuario el checklist de pasos manuales en el DLSI:

- [ ] Crear la entrega (`lliurament`) con el nombre del grupo, fechas y aulas.
- [ ] En "Alumnos": pegar la cadena de DNIs generada por el script.
- [ ] Crear el enunciado (`nou informe/enunciat`) y subir `<recursos_nombre>.tgz`.
- [ ] (Opcional) Subir `<corrector_nombre>.tgz` como comprobador.

**Resultado esperado:** El profesor confirma que ha completado los pasos en DLSI.
