# Creador de Exámenes — FP-IB

**Asignatura:** Fundamentos de Programación (FP-IB) · Código UA: 33608

Este proyecto automatiza la preparación, generación y empaquetado de las entregas de examen para el sistema DLSI del departamento.

---

## Arquitectura documental de `.agents`

La documentación operativa del proyecto dentro de `.agents/` está separada por niveles para evitar duplicidades e inconsistencias:

- **Workflow** → `/.agents/workflows/01a-generar-entrega.md`

  - Describe el **flujo inicial**: análisis del enunciado y generación preliminar del corrector y recursos.
- **Workflow** → `/.agents/workflows/01b-modificar-corrector.md`

  - Describe el **flujo de refinamiento**: modificación y ajuste del corrector en base a pruebas del profesor.
- **Workflow** → `/.agents/workflows/01c-verificar-alineacion-corrector-examen.md`

  - Describe el **flujo de verificación**: contrasta el enunciado y el corrector para detectar ambigüedades, excesos de validación, falta de precedencia de errores o asunciones de formatos implícitos.
- **Workflow** → `/.agents/workflows/01d-empaquetar-entrega.md`

  - Describe el **flujo de empaquetado final**: compresión de los archivos para subirlos al servidor de prácticas del DLSI.
- **Workflow** → `/.agents/workflows/02-corregir-entrega.md`

  - Describe el **flujo global de corrección**: preparación de `ENTREGAS/`, copia de seguridad, ejecución masiva y consolidación provisional.
  - No debe contener detalles técnicos internos de la consolidación a Excel.
- **Workflow** → `/.agents/workflows/02b-recopiar-reejecutar-corrector.md`

  - Describe el **flujo de re-ejecución**: volver a copiar y lanzar el corrector tras detectar y arreglar un error a posteriori.
- **Workflow** → `/.agents/workflows/03-generar-actas.md`

  - Describe el **flujo global de generación de actas**: localización del fichero descargado del campus virtual y cumplimentación final del `.xlsx`.
  - No debe contener detalles internos de lectura/escritura de Excel.
- **Workflow** → `/.agents/workflows/04-generar-informe-profesor.md`

  - Describe el **flujo global para generar el informe de errores comunes**.
  - No debe contener detalles de qué ficheros analizar, de ello se encarga la skill asociada.
- **Workflow** → `/.agents/workflows/05-alinear-notas-asistencia.md`

  - Describe el **flujo de integración** de listados de asistencia y calificaciones provisionales.
- **Skill** → `/.agents/skills/preparar-entrega-examen/SKILL.md`

  - Define el **contrato operativo** de la preparación preliminar.
- **Skill** → `/.agents/skills/empaquetar-entrega/SKILL.md`

  - Define la lógica determinista para empaquetar los ficheros `.tgz`.
- **Skill** → `/.agents/skills/corregir-entrega/SKILL.md`

  - Define el **contrato operativo de corrección** y consolidación provisional.
- **Skill** → `/.agents/skills/generar-actas/SKILL.md`

  - Define el **contrato operativo de actas**.
- **Skill** → `/.agents/skills/analizar-errores-comunes/SKILL.md`

  - Lógica para analizar heurísticamente las entregas fallidas.
- **Skill** → `/.agents/skills/alinear-notas-asistencia/SKILL.md`

  - Lógica para cruzar listas de asistencia con notas.
- **Guía técnica del corrector** → `/.agents/skills/preparar-entrega-examen/resources/guia_corrector.md`

  - Es la **fuente única de verdad técnica** del corrector.
  - Aquí viven la estructura del corrector, la política de puntuación, la sanitización de mensajes, las plantillas de tests y el checklist técnico.
- **Scripts** → `/.agents/skills/preparar-entrega-examen/scripts/`

  - Contienen automatizaciones deterministas, por ejemplo `empaquetar_entrega.py` para generar los `.tgz`.
- **Scripts** → `/.agents/skills/corregir-entrega/scripts/`

  - Contienen automatizaciones deterministas para preparar `ENTREGAS/`, ejecutar correctores y generar `CALIFICACIONES/<Grupo>/notas_provisionales.xlsx`.
- **Scripts** → `/.agents/skills/generar-actas/scripts/`

  - Contienen automatizaciones deterministas para localizar el acta descargada del campus virtual, cruzarla con `CALIFICACIONES/<Grupo>/notas_provisionales.xlsx` y generar el `.xlsx` final cumplimentado.

### Regla de mantenimiento

Si una regla aparece resumida en varios documentos:

- el **workflow** manda sobre el orden del proceso,
- la **skill** manda sobre la operación de la skill,
- la **guía del corrector** manda sobre cualquier detalle técnico del corrector.

En caso de conflicto sobre el corrector, prevalece siempre `guia_corrector.md`.

---

## Buenas Prácticas de Uso del Agente (Gestión del Contexto)

Ciertos flujos de este proyecto requieren que el agente analice grandes volúmenes de código o redacte lógicas complejas desde cero. Esto consume rápidamente la memoria ("ventana de contexto") del agente, reduciendo su capacidad de razonamiento o provocando alucinaciones si el chat es demasiado largo.

**Se recomienda ENCARECIDAMENTE abrir una conversación nueva en el agente (limpiar contexto) y seleccionar un modelo avanzado (como Claude 3.5 Sonnet o Gemini 1.5 Pro)** antes de ejecutar los siguientes flujos:

1. `/01a-generar-entrega`: El agente debe asimilar el enunciado desde cero, procesar casos límite y programar un corrector robusto.
2. `/01b-modificar-corrector`: El agente necesita leer el corrector actual de principio a fin, analizar fallos reportados y reescribir tests.
3. `/04-generar-informe-profesor`: El agente debe examinar múltiples scripts de Python de distintos alumnos, cruzar la información con varios logs de errores y extraer conclusiones heurísticas de todo ese código combinado.

---

## Fase 1: Pasos para Preparar una Entrega de Examen

### Paso 0 — Tareas previas (primera convocatoria del curso)

Solo es necesario hacerlo la **primera vez** de cada curso académico:

- [ ] **Añadir a todos los profesores** como alumnos de la asignatura en el DLSI (para que puedan ver y modificar las entregas): https://pracdlsi.dlsi.ua.es/Depto/alu_assig.cgi?assig=FPGIB
- [ ] **Reservar aulas** para el examen y pedir la **instalación de PyCharm** (o el IDE acordado) en todos los laboratorios donde se realice. Toda la información sobre aulas está en `MAT_PROF/<Grupo>/aulas.md`.

> **Si el examen se divide en grupos de prácticas:** extraer de Moodle la lista de DNIs de cada grupo, duplicar este proyecto tantas veces como grupos haya y asignar a cada uno su conjunto de alumnos y recursos.

---

### Paso 1 — Depositar material del examen en `MAT_PROF/<Grupo>/`

Crea el directorio `MAT_PROF/<Grupo>/` y revisa/deposita allí:

| Fichero                      | Contenido                                                                         |
| ---------------------------- | --------------------------------------------------------------------------------- |
| `enunciado.docx`           | Texto del examen                                                                  |
| `alumnado.md`              | DNIs del alumnado (copia del DLSI — ver instrucciones en el propio fichero)      |
| `profesorado.md`           | DNIs del profesorado y técnicos (ver tabla abajo)                                |
| `contratos_aprendizaje.md` | Contratos de aprendizaje de la asignatura (desde la app Apoyo Estudiantes del CV) |

---

### Paso 2 — Generar la entrega (Workflow 01a)

Abre el chat con el agente y ejecuta:

```text
/01a-generar-entrega <Grupo>
```

El agente realizará automáticamente, con tu validación en cada paso:

1. **Validación del enunciado** — se detiene si detecta ambigüedades.
2. **Conversión a PDF** — convierte el `.docx` a PDF en `RECURSOS/<Grupo>/enunciado.pdf`.
3. **Generación de código** — crea la `plantilla.py` y ficheros de ejemplo.
4. **Generación del corrector y plantilla de corrección** — genera el corrector preliminar (`<corrector_nombre>.py`) y la `plantilla-correccion.py` (para que puedas depurar fácilmente código de alumnos) dentro de `CORRECTOR/<Grupo>/`.

> Documentación detallada: [workflow](.agents/workflows/01a-generar-entrega.md)

---

### Paso 2.5 — (Opcional) Probar y Ajustar el Corrector (Workflow 01b)

Tras generar la entrega, puedes usar la solución generada por el agente o crear tu propia solución del examen y probar manualmente el corrector usando el archivo `plantilla-correccion.py` generado en la carpeta `CORRECTOR/`. En base a tus conclusiones y resultados, puedes invocar el flujo `/01b-modificar-corrector` siempre que lo consideres para que el agente flexibilice, mejore o ajuste los tests a lo que pides exactamente en cada ejercicio.

---

### Paso 2.7 — Verificar la Alineación (Workflow 01c)

Antes de empaquetar, asegúrate de que el enunciado no contenga asunciones que el corrector penaliza injustamente (o viceversa), ejecutando:

```text
/01c-verificar-alineacion-corrector-examen <Grupo>
```

El agente contrastará ambos ficheros y generará un `informe_alineacion.md` resaltando discrepancias, casos frontera ocultos o precedencias no definidas, sugiriéndote cambios.

---

### Paso 2.8 — Empaquetar la entrega (Workflow 01d)

Cuando estés conforme con el corrector y el enunciado, ejecuta:

```text
/01d-empaquetar-entrega <Grupo>
```

El agente:

1. Empaquetará la entrega, generando los archivos comprimidos `.tgz`.
2. Generará la cadena de alumnos para copiar en el DLSI.

---

### Paso 3 — Crear el lliurament en el DLSI

Entra en [pracdlsi.dlsi.ua.es](https://pracdlsi.dlsi.ua.es) y crea la entrega:

- **Directorio:** nombre único por entrega (ej: `FPIB-Junio26`)
- **Título:** ej: `Examen FP-IB Junio 2026 (C3)`
- **Fichero (solución del alumno):** cómo se llamará el fichero que suba el alumno. **Debe llamarse `solucion.py`**, que es lo que espera el corrector.
- **Necesita:** dejar vacío
- **Fechas:** rellenar y aceptar

Se abrirá una nueva ventana:

- **DNIs aceptados:** pegar la cadena de DNIs generada por el script, separada por `;`.
- **Redes de Aulas:** guardar la entrega, volver a abrirla y activar solo las redes de las aulas asignadas. El informe de aulas posibles y capacidades está en `MAT_PROF/<Grupo>/`.
  - Las aulas se reservan a través de los EServices de la EPS. Se pueden consultar aulas finalmente asignadas en: [Guía Docente](https://cvnet.cpd.ua.es/Guia-Docente/GuiaDocente/Index?wlengua=es&wcodasi=33608&scaca=2025-26) o en el [DLSI](https://www.dlsi.ua.es/local/examens/?id=cas)

---

### Paso 4 — Crear el enunciado (nou informe/enunciat) en el DLSI

Entra ahora en la opción de Nou informe/enunciat:

- **Título:** ej: `Recursos FPIB-Examen Junio 2026`
- **Fitxer per a l'alumne:** nombre del `.tgz` de recursos (ej: `recursos_FPIB_Junio26.tgz`)
  > ⚠️ Asegúrate de que el comprimido **no contiene archivos ocultos** (los que empiezan por `.` o `_`). El script ya los excluye automáticamente.
  >
- **Comprimit:** subir el `.tgz` generado en `DIRALUMNOS/<Grupo>/`
  - Estructura: `PREDIR` → nombre de la carpeta de grupo dentro de DIRALUMNOS · `SUBDIR` → vacío · `Fitxer` → mismo nombre que *Fitxer per a l'alumne*
- El enunciado se asociará automáticamente a la entrega.

---

### Paso 5 — (Opcional) Subir el corrector

Si quieres que los alumnos dispongan del corrector durante el examen (**⚠️ puede liarlos**):

1. Editar la entrega en el DLSI.
2. En **Comprobador**, subir `<corrector_nombre>.tgz`.
   > ⚠️ El `.tgz` del corrector **debe incluir todos los ficheros necesarios** para ejecutar el corrector. Usa un nombre diferente en cada convocatoria para evitar confusiones al subirlos.
   >
3. Cerrar la ventana y seleccionarlo en la pestaña desplegable.

---

## Fase 2: Pasos para Corregir una Entrega (Generación de Notas)

Cuando los alumnos hayan realizado el examen y necesites evaluarlo:

1. **Descargar Entregas**: Descarga las soluciones desde el servidor de prácticas. Tienes una guía detallada en `MAT_PROF/descargar-entregas-dlsi.md`.
2. **Depositar Fichero**: Coloca el fichero comprimido descargado en la carpeta `ENTREGAS/`.
3. **Lanzar Workflow**: Ejecuta `/02-corregir-entrega <Grupo>` en el chat. El agente automatizará la descompresión segura, empaquetará el fichero `solucion.py` de cada alumno en su propio `solucion.zip` como resguardo, ejecutará el corrector masivo y generará las `notas_provisionales.xlsx` en la carpeta de calificaciones.
4. **Re-ejecutar Corrector (si es necesario)**: Si detectas que el corrector tenía un error después de haber corregido, arréglalo en la carpeta `CORRECTOR/<Grupo>/` y lanza `/02b-recopiar-reejecutar-corrector <Grupo>`. El agente se encargará de re-copiarlo a los alumnos, re-ejecutarlo y actualizar los Excel.

### Significado de los Resultados de Corrección

En los ficheros `test_results.csv` e `informe_profesor.txt` (así como en el Excel de notas provisionales), cada prueba puede tener uno de los siguientes estados:

- **`OK`**: El test ha pasado correctamente y el alumno obtiene los puntos correspondientes a esa prueba.
- **`FAIL`**: El test se ha ejecutado, pero el resultado devuelto por el alumno no es el esperado, o se ha fallado una aserción de comprobación (`AssertionError`).
- **`ERROR`**: El código del alumno ha lanzado una excepción inesperada durante la ejecución de la prueba (ej: `TypeError`, `KeyError`, `IndexError`) que ha provocado que aborte.
- **`NO_RUN`**: La prueba no ha llegado a ejecutarse. Esto ocurre habitualmente cuando el fichero `solucion.py` del alumno no existe, o si tiene errores de sintaxis o importación globales que impiden que el corrector siquiera pueda cargarlo.

---

## Fase 3: Pasos para Generar Actas

Cuando ya tengas todas las notas (examen, prácticas, evaluación continua, etc.) y quieras calcular la nota final y exportarla al formato de actas de la Universidad (descargado del Campus Virtual):

1. **Descargar el Acta**: Entra al Campus Virtual y descarga el archivo original de actas para tu grupo (habitualmente un Excel).
2. **Agrupar Notas y Acta**: Crea la carpeta `CALIFICACIONES/<Grupo>/ConsolidacionNotas/`. Coloca allí el archivo original del acta junto con todos los Excels o CSVs de calificaciones que compongan la nota de la asignatura.
3. **Lanzar Workflow**: Ejecuta `/03-generar-actas` en el chat.
4. **Validar Resultados**: El agente interactuará contigo para confirmar los ficheros. Si falta el fichero `consolidacion.md`, te pedirá las ponderaciones de cada parte y lo generará por ti. Puedes configurar explícitamente en qué "Hoja" y "Columna" buscar la nota de cada fichero si no sigue el formato habitual.
5. A continuación, el agente ejecutará un script que cruzará los DNIs en todos los ficheros, sumará las notas ponderadas y te generará dos archivos en la carpeta `ConsolidacionNotas/`:
   - `ACTAS-Cumplimentadas.xlsx`: Una copia exacta del acta original (conservando todo su formato y estilos) con las notas numéricas ajustadas a **un decimal** y la columna de calificación rellenada (`MH` a las notas >= 9.5 y `SP` a quienes no tengan entrega).
   - `notas-consolidadas.xlsx`: Un fichero de respaldo formateado como tabla de Excel que incluye el desglose de todas las notas por alumno y la fórmula dinámica que calcula la nota final.
6. Sube el fichero resultante `-Cumplimentadas.xlsx` de vuelta al Campus Virtual.

---

## Fase 4: Análisis Cualitativo de Errores

Si detectas que las notas de un grupo son inusualmente bajas o simplemente quieres saber con qué conceptos están teniendo más dificultades los alumnos, puedes pedir al agente que analice de forma cualitativa el código de sus entregas.

1. **Asegurar corrección**: Debes haber ejecutado previamente el workflow `/02-corregir-entrega <Grupo>` para que existan los logs de fallos.
2. **Lanzar Workflow**: Ejecuta `/04-generar-informe-profesor <Grupo>` en el chat.
3. **Revisar Informe**: El agente examinará de manera autónoma las entregas de los estudiantes y generará el archivo `MAT_PROF/<Grupo>/informe_errores.md`. Este documento agrupará los errores encontrados no por test, sino por concepto de programación mal asimilado (e.g. mal uso de bucles, impresión vs retorno), ilustrándolos con pequeños fragmentos de código real extraídos de las entregas de los propios alumnos.

---

## Fase 5: Alineación de Asistencia y Calificaciones

Si llevas un control de asistencia en Excel (e.g. descargas de Google Meet o Moodle) y deseas ver cómo correlaciona con la nota del examen, puedes pedir al agente que cruce ambos orígenes de datos.

1. **Depositar Listados**: Coloca tus ficheros Excel de asistencia dentro de la carpeta `LISTADOS-ASISTENCIA/`. Asegúrate de que incluyen columnas de Nombre/Apellidos.
2. **Asegurar corrección**: Debes haber ejecutado `/02-corregir-entrega <Grupo>` para tener las notas generadas.
3. **Lanzar Workflow**: Ejecuta `/05-alinear-notas-asistencia <Grupo>` en el chat.
4. **Resultados**: El agente extraerá de forma inteligente la identidad de los alumnos desde su código, contará las asistencias, y generará un fichero integrado en `LISTADOS-ASISTENCIA/Resumen_Asistencia_Notas_<Grupo>.xlsx`.

---

## Profesorado Permanente de la Asignatura

Incluir siempre en `profesorado.md` de cada convocatoria a los profesores de la asignatura y al personal técnico del departamento que colaboren habitualmente en la corrección de exámenes.

---

## Convención de Nombres

El agente deriva los nombres automáticamente a partir del nombre de grupo:

| Grupo            | `recursos_nombre`       | `corrector_nombre`       |
| ---------------- | ------------------------- | -------------------------- |
| `FPIB-Junio26` | `recursos_FPIB_Junio26` | `corrector_FPIB_Junio26` |
| `FPIB-Julio26` | `recursos_FPIB_Julio26` | `corrector_FPIB_Julio26` |

---
