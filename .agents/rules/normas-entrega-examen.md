---
trigger: always_on
description: Normas obligatorias de nomenclatura y estructura del proyecto Creador de Exámenes
---

# Reglas del Proyecto: Creador de Exámenes

## Convención de Nombres

Dado el nombre de grupo `<Asignatura>-<Convocatoria>` (ej: `FP-IB-Junio25`), se DEBE derivar:

| Variable | Patrón | Ejemplo |
|---|---|---|
| `recursos_nombre` | `Recursos_<AsignaturaSinGuiones>_<Convocatoria>` | `Recursos_FPIB_Junio25` |
| `corrector_nombre` | `corrector_<AsignaturaSinGuiones>_<Convocatoria>` | `corrector_FPIB_Junio25` |

## Estructura de Entrada (`MAT_PROF`)

El profesor DEBE depositar el material en `MAT_PROF/<Grupo>/` antes de iniciar el workflow. Los ficheros OBLIGATORIOS son:

- **Enunciado**: un `.md` con el texto del examen (en formato Markdown).
- **`alumnado.md`**: DNIs de los alumnos matriculados (obtenidos del DLSI).
- **`profesores.md`**: DNIs del profesorado y técnicos (añadidos a mano).
- **`contratos-aprendizaje.md`**: DNIs y nombre de las personas con contratos de aprendizaje activos, y las condiciones de dichos contratos (añadidos a mano).

Si falta alguno de esos ficheros, el agente debe parar y pedírselos al usuario antes de continuar. 

## Estructura de Salida

El agente DEBE generar la siguiente estructura a partir de `MAT_PROF`:

- **`RECURSOS/<Grupo>/Archivos/`**: PDF del enunciado + `plantilla.py` + ficheros de ejemplo para el alumno.
- **`RECURSOS/<Grupo>/<recursos_nombre>.tgz`**: comprimido de los anteriores, listo para subir al DLSI.
- **`DIRALUMNOS/<Grupo>/<DNI>/`**: una carpeta por cada DNI (alumnos + profesores) con el `.tgz` de recursos en su interior.
- **`DIRALUMNOS/<Grupo>.tgz`**: comprimido del directorio completo, listo para subir.
- **`CORRECTOR/<Grupo>/<corrector_nombre>.py`**: corrector generado por el agente.
- **`CORRECTOR/<Grupo>/<corrector_nombre>.tgz`**: corrector + ficheros auxiliares del profesor, empaquetados.


