# EXAMEN FINAL FUNDAMENTOS PROGRAMACIÓN

## JUNIO 2025/2026

## Normas

- Duración prevista del examen: 2 h.
- El fichero entregado debe ser un fichero válido de Python (NO una sesión interactiva de Jupyter), es decir, debe tener la extensión `.py`.
- Debéis subir todas las funciones de los ejercicios en un solo fichero. El nombre del fichero da igual. Si tenéis una `plantilla.py`, os recomendamos utilizar esa, porque tendrá ya partes de código hechas.
- Las funciones implementadas deben respetar la signatura definida en el examen (nombre, parámetros y valores de retorno correctos). Aseguraos de probar esto con el código de prueba que se os entrega en el fichero `plantilla.py` para evitar errores ‘tontos’ que perjudiquen vuestra evaluación. **NO SE ARREGLARÁ NINGÚN ERROR DURANTE LA REVISIÓN DEL EXAMEN.**
- La entrega se encuentra abierta en <https://pracdlsi.dlsi.ua.es/>. Está prohibido acceder a cualquier otra URL durante el examen.
- Recordad que la red puede ir lenta, y que el servidor se cierra exactamente a la hora de finalización del examen: reservad al menos 5 minutos al final del examen para la entrega.
- No olvidéis indicar al inicio del fichero vuestro dni y nombre mediante un comentario Python.
- En el cuerpo de las funciones no debe haber ninguna sentencia de tipo `input` ni `print`. Si queréis que el ejercicio incluya vuestro código de prueba, lo debéis poner al final del archivo `.py`, dentro del bloque, incluido en la plantilla del examen:

```python
if __name__ == "__main__":
    # aquí vuestro código de prueba
```

  Notad como tanto `name` como `main` van precedidos y sucedidos de DOS guiones bajos.

- No entreguéis código que contenga errores sintácticos o código de prueba que haga abortar el corrector (e.g. bucles infinitos) fuera del bloque `main`: abortará el corrector y eso supondrá un 0 en el examen.
- Para evitar pérdidas de código por bloqueo de los ordenadores del laboratorio, trabajad en la unidad D: o E: (cambia según el ordenador usado). De este modo, si se os reiniciase la máquina por cualquier motivo, no se perderá vuestro trabajo. No te olvides de borrar todo el contenido de esa unidad al acabar el examen. Si decidís trabajar en C:, recordad que, si se bloqueara el ordenador, no podréis recuperar vuestro trabajo, y el profesorado de la asignatura no podrá hacer nada al respecto.
- Si se detecta que el código entregado ha sido plagiado o ha sido generado con IA se procederá a actuar según el artículo 14 del Reglamento vigente para la Evaluación de los Aprendizajes de la Universidad de Alicante.
- Queda explícitamente prohibido llevarse el enunciado del examen ni realizar copia de cualquier fichero entregado. Los alumnos que así lo deseen tendrán acceso a su código cuando se realice la revisión del examen. Los alumnos tendrán que entregar a la salida cualquier documentación que hayan usado de apoyo para realizar el examen.
- También está totalmente prohibida la tenencia de cualquier dispositivo electrónico (teléfonos, relojes inteligentes, etc.) durante el examen. Si se descubre a alguien con un dispositivo de estas características en su poder, se le expulsará automáticamente del examen y se procederá a actuar según indica el Reglamento vigente para la Evaluación de los Aprendizajes de la Universidad de Alicante.
- Importante: El primer listado de notas que se publique deberá considerarse como meramente orientativo, ya que el corrector podrá sufrir modificaciones tras las oportunas revisiones en base a las correcciones realizadas sobre vuestro código para garantizar su total fiabilidad. La lista definitiva de calificaciones se hará pública una vez concluido dicho proceso de verificación.

---

## Ejercicio 1: Análisis de la calidad media de lectura en ficheros FASTQ (5 puntos)

Implementar una función en Python llamada `procesaCalidadFastQ(nombre_fichero)` que lea un fichero FASTQ pasado como parámetro y devuelva un diccionario con la calidad media de lectura para cada tipo de base nitrogenada: `A`, `T`, `C` y `G`, redondeada a dos decimales.

Cada lectura de un fichero FASTQ está formada por cuatro líneas:

1. Una línea de identificación, que empieza por `@`.
2. Una línea con la secuencia de ADN, formada por las bases `A`, `T`, `C` y `G`.
3. Una línea separadora, que empieza por `+`.
4. Una línea con los caracteres ASCII que codifican la calidad de cada base.

El programa deberá acumular, para cada base, la suma de sus valores de calidad y el número de veces que aparece en todas las lecturas del fichero. Finalmente, deberá calcular la calidad media de cada base.

Si la cadena de ADN contiene algún carácter distinto de A,T,C,G, se debe ignorar esa base y el carácter de la cadena de calidad correspondiente. Si la longitud de la secuencia de nucleótidos no coincide con la longitud de la cadena de calidad, se debe ignorar esa lectura completa. Si algún nucleótido no aparece en el fichero, su calidad será None, porque no se ha podido determinar. Cualquier otro error que se produzca deberá capturarse mediante una excepción genérica, que no imprimirá nada y devolverá un diccionario con todos los valores a None. 

Cualquier otro error que se produzca deberá capturarse mediante una excepción genérica, que no imprimirá nada y devolverá un diccionario con todos los valores a `None`.

En el fichero `plantilla.py` se os proporcionan ya implementadas las funciones `ascii2Q` y `Q2ascii`, y en los recursos tenéis un fichero llamado `calidad_lectura.fastq` para probar vuestra función.

### Ejemplo: fichero `calidad_lectura.fastq`

```text
@lectura1
ATCG
+
IIII
@lectura2
AAGC
+
HHII
```

Solución: los valores de calidad son `I -> 40` y `H -> 39`.

La base `A` aparece 3 veces, con calidades 40, 39 y 39. La base `T` aparece 1 vez, con calidad 40. La base `C` aparece 2 veces, con calidades 40 y 40. La base `G` aparece 2 veces, con calidades 40 y 40.

Así, el diccionario resultante debería ser:

```python
{"A": 39.33, "T": 40, "C": 40, "G": 40}
```

---

## Ejercicio 2: Cálculo de masa atómica (5 puntos)

Dada una molécula representada por un `str` de átomos del estilo `C9-H8-O4`, crea una función `calcula_masa_atomica(molecula)` que reciba como parámetro dicha molécula y te devuelva su masa atómica.

Para ello, te proporcionamos un diccionario donde tienes como clave cada tipo de átomo, y como valor su masa atómica. Dicho diccionario se encuentra en la `plantilla.py` que se os ha proporcionado como recurso.

La función `calcula_masa_atomica` devolverá:

- La masa atómica redondeada a 2 cifras decimales si la molécula se ha especificado correctamente (e.g. `N-H3`).
- `-1` si un tipo de átomo ha sido especificado más de una vez. Por ejemplo, `H3-H2`.
- `-2` si un tipo de átomo no aparece en el diccionario de masas. Por ejemplo, `Tz1-H3`.
- `-3` si la molécula ha sido especificada en un formato incorrecto. Por ejemplo, `H2O` o `N_H3`.
