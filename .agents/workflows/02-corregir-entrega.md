---
description: Flujo completo para preparar, descomprimir, asegurar, corregir y consolidar entregas descargadas del servidor. Invocar con /02-corregir-entrega cuando el profesor quiera corregir una convocatoria ya entregada.
---

# Workflow: Corregir Entrega

Guía al agente y al profesor por el flujo completo de corrección de entregas descargadas del servidor.

**Alcance de este workflow:**
- Este documento describe **qué hacer, en qué orden y cuándo detenerse**.
- La lógica operativa vive en la skill `corregir-entrega`.
- La generación del Excel consolidado se apoya en un script auxiliar dentro de la skill.

---

## Paso 1 — Verificar el directorio `ENTREGAS`

**Acción:** Comprobar si existe `ENTREGAS/` en la raíz del proyecto.

- Si **no existe**, crearlo.
- Pedir al profesor que copie dentro el fichero descargado del servidor con todas las entregas.
- Detenerse hasta que el fichero esté disponible.

**Resultado esperado:** Existe `ENTREGAS/` y dentro hay un fichero comprimido descargado del servidor o una estructura ya descomprimida por grupos.
**Condición de parada:** No existe ningún fichero de entregas descargado ni estructura válida de grupos.

---

## Paso 2 — Preparar las entregas para la corrección

**Acción:** Activar la skill `corregir-entrega` para:
1. tener en cuenta que la descarga del DLSI genera un archivo con la estructura `<DNI>/<Grupo>/solucion.py`;
2. descomprimir los ficheros de entregas dentro de `ENTREGAS/`;
3. reestructurar de manera automática el contenido descomprimido para que cumpla con el formato exigido: `ENTREGAS/<Grupo>/<DNI>/solucion.py` (creando la carpeta del `<Grupo>` si no existía);
4. aplicar `chmod 777` a todos los ficheros y directorios dentro de `ENTREGAS/`;
5. crear una copia de seguridad completa de `ENTREGAS/` antes de ejecutar la corrección.

**Resultado esperado:** Existe una estructura corregible por grupos y DNIs, con permisos normalizados y copia de seguridad creada.
**Condición de parada:** La descompresión falla, la estructura no es reconocible o no se puede crear la copia de seguridad.

---

## Paso 3 — Ejecutar la corrección masiva

**Acción:** Activar la skill `corregir-entrega` para:
1. localizar la última entrega válida de cada alumno (`solucion.py`);
2. copiar el corrector correspondiente del grupo en cada carpeta de alumno;
3. ejecutar el corrector dentro de cada carpeta;
4. comprobar que existe `test_results.csv` e `informe_profesor.txt` por alumno;
5. empaquetar el fichero `solucion.py` en un `solucion.zip` dentro de la carpeta de cada alumno.

**Referencia técnica:** La lógica concreta de ejecución y consolidación vive en
`.agents/skills/corregir-entrega/scripts/corregir_entregas.py`.

**Resultado esperado:** Cada alumno tiene su corrección ejecutada o un resultado provisional equivalente si no hay entrega válida.
**Condición de parada:** Falta el corrector de un grupo o la ejecución falla de forma masiva.

---

## Paso 4 — Consolidar calificaciones provisionales

**Acción:** Comprobar si existe `CALIFICACIONES/` en la raíz del proyecto. Si **no existe**, crearlo. 
**Acción:** Dentro de `CALIFICACIONES/`, crear un Excel `notas_provisionales.xlsx` por grupo usando la información de los ficheros `test_results.csv` que hay dentro del directorio de cada alumno.

**Cada Excel debe contener:**
- **Hoja 1 — `Resultados`:**
  - fila 1: puntuación de cada test;
  - fila 2: cabeceras;
  - filas siguientes: resultados de cada alumno y nota final.
- **Hoja 2 — `Descripcion_tests`:**
  - identificador del test,
  - puntuación,
  - descripción detallada.
- **Hoja 3 — `Estadisticas`:**
  - estadísticas globales de notas,
  - estadísticas por test,
  - porcentaje de alumnos que han superado cada prueba.

**Resultado esperado:** Existe `CALIFICACIONES/<Grupo>/notas_provisionales.xlsx` para cada grupo procesado.
**Condición de parada:** Faltan CSVs necesarios, el formato no es consistente o falla la generación del Excel.

---

## Paso 5 — Validación del profesor

**Acción:** Pedir al profesor que revise:
- la copia de seguridad de `ENTREGAS/`,
- varias carpetas de alumnos al azar,
- los Excel `CALIFICACIONES/<Grupo>/notas_provisionales.xlsx`.

**Resultado esperado:** El profesor confirma que la corrección provisional es válida.