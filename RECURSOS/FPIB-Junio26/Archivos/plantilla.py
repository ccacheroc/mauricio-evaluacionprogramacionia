# dni: xxxxxxxx-X
# nombre: Nombre Apellido1 Apellido2

# ============================================================
# Funciones auxiliares proporcionadas (NO modificar)
# ============================================================

def ascii2Q(caracter):
    """Convierte un carácter ASCII de calidad Phred+33 a su valor numérico."""
    return ord(caracter) - 33


def Q2ascii(valor):
    """Convierte un valor numérico de calidad Phred+33 a su carácter ASCII."""
    return chr(valor + 33)


# ============================================================
# Diccionario de masas atómicas (proporcionado, NO modificar)
# ============================================================

MASAS_ATOMICAS = {
    "H": 1.0079, "C": 12.01, "O": 15.9994, "N": 14.0067,
    "S": 31.972071, "P": 30.9738, "He": 4.0026, "Li": 6.941,
    "Be": 9.0122, "Bo": 10.811, "F": 18.9984, "Ne": 20.1797,
    "Na": 22.9897, "Mg": 24.305, "Al": 26.9815, "Si": 28.0855,
    "Cl": 35.453, "K": 39.0983, "Ar": 39.948, "Ca": 40.078,
    "Sc": 44.9559, "Ti": 47.867, "V": 50.9415, "Cr": 51.9961,
    "Mn": 54.938, "Fe": 55.845, "Ni": 58.6934, "Co": 58.9332,
    "Cu": 63.546, "Zn": 65.39, "Ga": 69.723, "Ge": 72.64,
    "As": 74.9216, "Se": 78.96, "Br": 79.904, "Kr": 83.8,
    "Rb": 85.4678, "Sr": 87.62, "Y": 88.9059, "Zr": 91.224,
    "Nb": 92.9064, "Mo": 95.94, "Tc": 98, "Ru": 101.07,
    "Rh": 102.9055, "Pd": 106.42, "Ag": 107.8682, "Cd": 112.411,
    "In": 114.818, "Sn": 118.71, "Sb": 121.76, "I": 126.9045,
    "Te": 127.6, "Xe": 131.293, "Cs": 132.9055, "Ba": 137.327,
    "La": 138.9055, "Ce": 140.116, "Pr": 140.9077, "Nd": 144.24,
    "Pm": 145, "Sm": 150.36, "Eu": 151.964, "Gd": 157.25,
    "Tb": 158.9253, "Dy": 162.5, "Ho": 164.9303, "Er": 167.259,
    "Tu": 168.9342, "Yb": 173.04, "Lu": 174.967, "Hf": 178.49,
    "W": 183.84, "Re": 186.207, "Os": 190.23, "Ir": 192.217,
    "Pt": 195.078, "Au": 196.9665, "Hg": 200.59, "Ta": 204.3833,
    "Pb": 207.2, "Bi": 208.9804, "Po": 209, "At": 210, "Rd": 222,
    "Fr": 223, "Ra": 226, "Ac": 227, "Pa": 231.0359, "Th": 232.0381,
    "Np": 237, "U": 238.0289, "Am": 243, "Pu": 244, "Bk": 247,
    "Cf": 251, "Es": 252, "Fm": 257, "Md": 258, "No": 259,
    "Rf": 261, "Lr": 262, "Db": 262, "Bh": 264, "Sg": 266,
    "Mt": 268, "Hs": 277,
}


# ============================================================
# Ejercicio 1: implementar esta función (5 puntos)
# ============================================================

def procesaCalidadFastQ(nombre_fichero):
    """
    Lee un fichero FASTQ y devuelve un diccionario con la calidad media
    de lectura para cada tipo de base nitrogenada (A, T, C, G),
    redondeada a 2 decimales.

    Parámetros:
        nombre_fichero (str): ruta al fichero FASTQ.

    Retorna:
        dict: {"A": float, "T": float, "C": float, "G": float}
              con la calidad media redondeada a 2 decimales.
              Si ocurre cualquier error, devuelve
              {"A": None, "T": None, "C": None, "G": None}.

    Notas:
        - Cada lectura ocupa 4 líneas: @id, secuencia, +, calidades.
        - Usar ascii2Q(caracter) para convertir cada carácter de calidad.
        - Si la longitud de la secuencia no coincide con la de la cadena
          de calidad, ignorar esa lectura completa.
        - Si una base no es A/T/C/G, ignorar esa base y su calidad.
    """
    pass


# ============================================================
# Ejercicio 2: implementar esta función (5 puntos)
# ============================================================

def calcula_masa_atomica(molecula):
    """
    Calcula la masa atómica de una molécula dada en formato 'C9-H8-O4'.

    Parámetros:
        molecula (str): molécula en formato <Atomo><Número>-<Atomo><Número>-...
                        El número puede omitirse (equivale a 1).
                        Ejemplo válido: 'N-H3', 'C6-H10-O5'.

    Retorna:
        float: masa atómica redondeada a 2 decimales, si la molécula es válida.
        -1: si un tipo de átomo aparece más de una vez (e.g. 'H3-H2').
        -2: si un átomo no está en el diccionario MASAS_ATOMICAS (e.g. 'Tz1-H3').
        -3: si el formato es incorrecto (e.g. 'H2O' o 'N_H3').

    Notas:
        - Usar el diccionario MASAS_ATOMICAS proporcionado en este fichero.
        - El orden de comprobación de errores queda a criterio del alumno.
    """
    pass


# ============================================================
# Bloque de prueba (valores distintos a los del corrector)
# ============================================================

if __name__ == "__main__":
    # --- Ejercicio 1: prueba con un fichero FASTQ de ejemplo ---
    # Usa el fichero calidad_lectura.fastq incluido en los recursos.
    resultado_fastq = procesaCalidadFastQ("calidad_lectura.fastq")
    print("procesaCalidadFastQ:", resultado_fastq)
    # Resultado esperado: {'A': 39.33, 'T': 40.0, 'C': 40.0, 'G': 40.0}

    # --- Ejercicio 2: pruebas de calcula_masa_atomica ---
    print("calcula_masa_atomica('N-H3'):", calcula_masa_atomica("N-H3"))
    # Resultado esperado: 17.03

    print("calcula_masa_atomica('C6-H10-O5'):", calcula_masa_atomica("C6-H10-O5"))
    # Resultado esperado: 162.14

    print("calcula_masa_atomica('H3-H2'):", calcula_masa_atomica("H3-H2"))
    # Resultado esperado: -1  (átomo repetido)

    print("calcula_masa_atomica('Tz1-H3'):", calcula_masa_atomica("Tz1-H3"))
    # Resultado esperado: -2  (átomo no en diccionario)

    print("calcula_masa_atomica('H2O'):", calcula_masa_atomica("H2O"))
    # Resultado esperado: -3  (formato incorrecto)
