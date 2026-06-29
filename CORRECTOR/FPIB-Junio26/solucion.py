#!/usr/bin/python3
# coding: utf-8
"""
solucion.py — Implementación de referencia del profesor.
Examen: FPIB-Junio26

USO INTERNO. Este fichero NO se distribuye a los alumnos
y NO se incluye en el .tgz del corrector.
"""




# ============================================================
# Funciones auxiliares (copiadas de plantilla.py)
# ============================================================

def ascii2Q(caracter):
    """Convierte un carácter ASCII de calidad Phred+33 a su valor numérico."""
    return ord(caracter) - 33


def Q2ascii(valor):
    """Convierte un valor numérico de calidad Phred+33 a su carácter ASCII."""
    return chr(valor + 33)


# ============================================================
# Diccionario de masas atómicas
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
# Ejercicio 1: procesaCalidadFastQ
# ============================================================

def procesaCalidadFastQ(nombre_fichero):
    """
    Lee un fichero FASTQ y devuelve la calidad media por base (A, T, C, G)
    redondeada a 2 decimales.

    Formato FASTQ (4 líneas por lectura):
        Línea 1: @identificador
        Línea 2: secuencia de nucleótidos
        Línea 3: +
        Línea 4: cadena de calidades (mismo número de caracteres que la secuencia)

    Reglas:
    - Si longitud(secuencia) != longitud(calidades): ignorar esa lectura.
    - Si una base no es A/T/C/G: ignorar esa base y su calidad.
    - Si ocurre cualquier error: devolver {"A": None, "T": None, "C": None, "G": None}.

    Retorna:
        dict: {"A": float|None, "T": float|None, "C": float|None, "G": float|None}
    """
    resultado_error = {"A": None, "T": None, "C": None, "G": None}
    acumulado = {"A": [], "T": [], "C": [], "G": []}
    BASES_VALIDAS = {"A", "T", "C", "G"}

    try:
        with open(nombre_fichero, "r", encoding="utf-8") as f:
            lineas = [l.rstrip("\n") for l in f.readlines()]

        i = 0
        while i + 3 < len(lineas):
            # Línea 1: @id (ignorar)
            # Línea 2: secuencia
            secuencia = lineas[i + 1]
            # Línea 3: + (ignorar)
            # Línea 4: calidades
            calidades = lineas[i + 3]

            # Regla: ignorar lectura si longitudes no coinciden
            if len(secuencia) != len(calidades):
                i += 4
                continue

            for base, cal_char in zip(secuencia, calidades):
                if base in BASES_VALIDAS:
                    acumulado[base].append(ascii2Q(cal_char))
                # Si la base no es válida, ignorar esa base y su calidad

            i += 4

        resultado = {}
        for base in ("A", "T", "C", "G"):
            if acumulado[base]: #la lista acumulado(base) no está vacía
                resultado[base] = round(
                    sum(acumulado[base]) / len(acumulado[base]), 2
                )
            else:
                resultado[base] = None

        return resultado

    except Exception:
        return resultado_error


# ============================================================
# Ejercicio 2: calcula_masa_atomica
# ============================================================

def calcula_masa_atomica(molecula):
    """
    Calcula la masa atómica de una molécula en formato 'C9-H8-O4'.

    Retorna:
        float: masa redondeada a 2 decimales.
        -1: átomo repetido (e.g. 'H3-H2').
        -2: átomo no en MASAS_ATOMICAS (e.g. 'Tz1-H3').
        -3: formato incorrecto (e.g. 'H2O', 'N_H3').
    """
    if not molecula:
        return -3

    terminos = molecula.split("-")

    atomos_vistos = []
    masa_total = 0.0

    for termino in terminos:
        if not termino:
            return -3
        
        if not termino[0].isupper():
            return -3

        simbolo = termino[0]
        i = 1
        
        # Extraer minúsculas opcionales
        while i < len(termino) and termino[i].islower():
            simbolo += termino[i]
            i += 1
            
        # Extraer números opcionales
        cantidad_str = ""
        while i < len(termino) and termino[i].isdigit():
            cantidad_str += termino[i]
            i += 1
            
        # Si hay caracteres extra que no encajan en el patrón (ej. otra mayúscula o símbolos)
        if i < len(termino):
            return -3

        cantidad = int(cantidad_str) if cantidad_str else 1

        # Comprobar átomo repetido
        if simbolo in atomos_vistos:
            return -1
        atomos_vistos.append(simbolo)

        # Comprobar átomo en diccionario
        if simbolo not in MASAS_ATOMICAS:
            return -2

        masa_total += MASAS_ATOMICAS[simbolo] * cantidad

    return round(masa_total, 2)


# ============================================================
# Pruebas de la solución de referencia
# ============================================================

if __name__ == "__main__":
    # Ejercicio 1
    print("procesaCalidadFastQ — pruebas:")
    print(" Fichero ejemplo enunciado:", procesaCalidadFastQ("calidad_lectura.fastq"))
    # Esperado: {"A": 39.33, "T": 40.0, "C": 40.0, "G": 40.0}

    # Ejercicio 2
    print("\ncalcula_masa_atomica — pruebas:")
    print(" C2-H2-O2:    ", calcula_masa_atomica("C100-H200"))      # 35.02
    print(" N-H3:     ", calcula_masa_atomica("N-H3"))      # 17.03
    print(" C6-H10-O5:", calcula_masa_atomica("C6-H10-O5"))  # 162.14
    print(" C9-H8-O4: ", calcula_masa_atomica("C9-H8-O4"))   # 180.16
    print(" H3-H2:    ", calcula_masa_atomica("H3-H2"))      # -1
    print(" Tz1-H3:   ", calcula_masa_atomica("Tz1-H3"))     # -2
    print(" H2O:      ", calcula_masa_atomica("H2O"))        # -3
    print(" N_H3:     ", calcula_masa_atomica("N_H3"))       # -3
