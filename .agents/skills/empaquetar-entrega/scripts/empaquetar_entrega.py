"""
empaquetar_entrega.py
=====================
Script de empaquetado para la entrega de examen.

Uso:
    python empaquetar_entrega.py <Grupo>

Ejemplo:
    python empaquetar_entrega.py FP-IB-Junio25

El script asume que el agente ya ha generado previamente los recursos en
RECURSOS/<Grupo>/Archivos/ y que el corrector está en CORRECTOR/<Grupo>/.

Lee los DNIs de:
    MAT_PROF/<Grupo>/alumnado.md    (alumnos del DLSI)
    MAT_PROF/<Grupo>/profesorado.md (profesorado y técnicos)

Genera:
    RECURSOS/<Grupo>/<recursos_nombre>.tgz
    DIRALUMNOS/<Grupo>/<DNI>/<recursos_nombre>.tgz   (uno por DNI)
    DIRALUMNOS/<Grupo>.tgz
    CORRECTOR/<Grupo>/<corrector_nombre>.tgz
"""

import tarfile
import logging
import shutil
import subprocess
import argparse
from pathlib import Path
import markdown
from fpdf import FPDF

logger = logging.getLogger(__name__)


def generar_pdf_enunciado(base_dir: Path, grupo: str) -> Path:
    """
    Convierte MAT_PROF/<grupo>/enunciado.md a PDF y lo guarda en RECURSOS/<grupo>/Archivos/enunciado.pdf.
    Usa la librería fpdf2 con soporte para fuentes TrueType de macOS para caracteres Unicode.
    Asegura que ningún enunciado editable (.md) viva en RECURSOS.
    """
    md_path = base_dir / "MAT_PROF" / grupo / "enunciado.md"
    if not md_path.exists():
        raise FileNotFoundError(f"No se encontró el enunciado en Markdown: {md_path}")

    dir_dest = base_dir / "RECURSOS" / grupo / "Archivos"
    dir_dest.mkdir(parents=True, exist_ok=True)
    pdf_path = dir_dest / "enunciado.pdf"

    logger.info("Generando PDF desde %s en %s", md_path, pdf_path)

    # Limpieza estricta: asegurar que ningún enunciado editable (.md) viva en RECURSOS
    for ext in ("*.md", "*.markdown"):
        for md_file in (base_dir / "RECURSOS" / grupo).rglob(ext):
            try:
                md_file.unlink()
                logger.info("Eliminado enunciado editable de RECURSOS: %s", md_file)
            except Exception as e:
                logger.warning("No se pudo eliminar %s: %s", md_file, e)

    # Leer Markdown y convertir a HTML
    md_content = md_path.read_text(encoding="utf-8")
    html_content = markdown.markdown(md_content)

    # Crear PDF
    pdf = FPDF()
    
    # Intentar usar fuentes del sistema macOS para soporte Unicode completo (español, comillas, etc.)
    fuentes_intentadas = False
    rutas_fuentes = [
        ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Italic.ttf", "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf"),
        ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf", "/Library/Fonts/Arial Italic.ttf", "/Library/Fonts/Arial Bold Italic.ttf")
    ]
    
    for regular, bold, italic, bi in rutas_fuentes:
        if Path(regular).exists():
            try:
                pdf.add_font("Arial", "", regular)
                if Path(bold).exists():
                    pdf.add_font("Arial", "B", bold)
                if Path(italic).exists():
                    pdf.add_font("Arial", "I", italic)
                if Path(bi).exists():
                    pdf.add_font("Arial", "BI", bi)
                pdf.set_font("Arial", size=11)
                fuentes_intentadas = True
                break
            except Exception as e:
                logger.warning("Error cargando fuentes Arial TrueType: %s. Reintentando...", e)
                
    if not fuentes_intentadas:
        logger.warning("No se pudieron cargar fuentes TrueType con soporte Unicode. Usando Helvetica estándar (pueden aparecer errores con caracteres especiales).")
        pdf.set_font("helvetica", size=11)

    pdf.add_page()
    pdf.write_html(html_content)
    pdf.output(str(pdf_path))
    logger.info("PDF generado correctamente: %s", pdf_path)
    return pdf_path


def crear_lista_dnis(texto: str) -> list[str]:
    """Parsea una cadena de DNIs y elimina duplicados, ignorando comentarios y cabeceras."""
    import re
    # Eliminar comentarios HTML <!-- ... -->
    texto = re.sub(r'<!--.*?-->', '', texto, flags=re.DOTALL)
    # Eliminar líneas que empiezan por #
    lineas = texto.splitlines()
    lineas_limpias = [l for l in lineas if not l.strip().startswith('#')]
    texto_limpio = " ".join(lineas_limpias)

    tokens = texto_limpio.strip().split()
    dnis = []
    for t in tokens:
        # Limpiar puntuación común
        t = t.strip(";,.<>!:-")
        if not t:
            continue
        # Patrón DNI: Al menos 6 caracteres alfanuméricos, con al menos 3 dígitos
        if re.match(r'^[A-Z0-9]{6,12}$', t, re.IGNORECASE) and len(re.findall(r'\d', t)) >= 3:
            dnis.append(t)
    return list(dict.fromkeys(dnis))


def crear_cadena_dnis(lista: list[str]) -> str:
    """Une lista de DNIs con punto y coma (formato DLSI)."""
    return ";".join(lista)


def crear_recursos_tgz(path_recursos: Path, nombre_salida: str) -> Path:
    """
    Comprime todo lo que hay en path_recursos/Archivos/ en un .tgz.
    Excluye archivos ocultos. Devuelve la ruta al tgz generado.
    """
    dir_archivos = path_recursos / "Archivos"
    if not dir_archivos.is_dir():
        raise FileNotFoundError(f"El directorio {dir_archivos} no existe.")
    tgz_path = path_recursos / f"{nombre_salida}.tgz"
    if tgz_path.exists():
        tgz_path.unlink()
    logger.info("Empaquetando recursos en %s", tgz_path)
    with tarfile.open(tgz_path, "w:gz") as tar:
        for item in dir_archivos.rglob("*"):
            if item.name.startswith('.'):
                continue
            tar.add(item, arcname=item.relative_to(dir_archivos))
            logger.debug("Añadido %s", item)
    logger.info("TGZ de recursos creado: %s", tgz_path)
    return tgz_path


def crear_estructura_directorios(lista_dnis: list[str], recurso_tgz: Path, base_dir: Path, grupo: str) -> Path:
    """
    Crea una carpeta por DNI en DIRALUMNOS/<grupo>/ y copia el recurso_tgz en cada una.
    Luego empaqueta toda la estructura en DIRALUMNOS/<grupo>.tgz.
    """
    dir_alumnos = base_dir / "DIRALUMNOS" / grupo
    shutil.rmtree(dir_alumnos, ignore_errors=True)
    for dni in lista_dnis:
        directorio = dir_alumnos / dni
        directorio.mkdir(parents=True, exist_ok=True)
        shutil.copy(recurso_tgz, directorio / recurso_tgz.name)
        logger.debug("Copiado %s a %s", recurso_tgz, directorio)
    tgz_grupo = base_dir / "DIRALUMNOS" / f"{grupo}.tgz"
    cmd = ["tar", "--exclude=.*", "-czvf", str(tgz_grupo), "-C", str(base_dir / "DIRALUMNOS"), grupo]
    logger.info("Generando TGZ de grupo: %s", " ".join(cmd))
    subprocess.run(cmd, check=True)
    logger.info("TGZ de grupo creado: %s", tgz_grupo)
    return tgz_grupo


def crear_corrector_tgz(base_dir: Path, grupo: str, nombre_corrector: str, archivos_adicionales: list[str]) -> Path:
    """
    Comprime nombre_corrector.py y archivos_adicionales en CORRECTOR/<grupo>/<nombre_corrector>.tgz.
    Excluye siempre solucion.py (fichero de uso interno del profesor, no debe distribuirse).
    """
    dir_corr = base_dir / "CORRECTOR" / grupo
    if not dir_corr.is_dir():
        raise FileNotFoundError(f"El directorio {dir_corr} no existe.")
    fichero_py = dir_corr / f"{nombre_corrector}.py"
    if fichero_py.exists():
        # Normalizar saltos de línea
        texto = fichero_py.read_text(encoding="utf-8").replace("\r\n", "\n")
        fichero_py.write_text(texto, encoding="utf-8")
    tgz_corr = dir_corr / f"{nombre_corrector}.tgz"
    if tgz_corr.exists():
        tgz_corr.unlink()
    cmd = ["tar", "--exclude=.*", "--exclude=solucion.py", "-czvf", str(tgz_corr), "-C", str(dir_corr), f"{nombre_corrector}.py"] + archivos_adicionales
    logger.info("Ejecutando: %s", " ".join(cmd))
    subprocess.run(cmd, check=True)
    logger.info("TGZ de corrector creado: %s", tgz_corr)
    return tgz_corr


def main():
    parser = argparse.ArgumentParser(
        description="Empaqueta los recursos de una entrega de examen.",
        epilog="Ejecutar desde la raíz del proyecto."
    )
    parser.add_argument("grupo", help="Nombre del grupo (ej: FPIB-Junio26)")
    parser.add_argument("--print-dnis", action="store_true",
                        help="Imprimir la cadena de DNIs en formato DLSI (separados por ';') y salir")
    args = parser.parse_args()

    grupo = args.grupo
    partes = grupo.split('-')
    sufijo = "".join(partes[:-1]) + "_" + partes[-1] if len(partes) > 1 else grupo

    recursos_dir = Path("RECURSOS") / grupo
    recursos_nombre = f"Recursos_{sufijo}"
    corrector_nombre = f"corrector_{sufijo}"
    corrector_adic: list[str] = []
    base_dir = Path(__file__).parent.parent.parent.parent.parent.resolve()  # raíz del proyecto (sube desde .agents)
    mat_prof_dir = base_dir / "MAT_PROF" / grupo

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")

    # Leer DNIs desde MAT_PROF
    lista_dnis: list[str] = []
    for fichero in ("alumnado.md", "profesorado.md"):
        path = mat_prof_dir / fichero
        if path.exists():
            lista_dnis.extend(crear_lista_dnis(path.read_text(encoding="utf-8")))
        else:
            logger.warning("No se encontró %s", path)

    lista_dnis = list(dict.fromkeys(lista_dnis))  # eliminar duplicados
    logger.info("Total DNIs: %d", len(lista_dnis))

    if not lista_dnis:
        logger.error("Sin DNIs. Comprueba que MAT_PROF/%s/alumnado.md y profesorado.md existen.", grupo)
        return

    # Generar fichero dnis_dlsi.txt para el profesor
    cadena = crear_cadena_dnis(lista_dnis)
    fichero_dnis = mat_prof_dir / "dnis_dlsi.txt"
    fichero_dnis.write_text(cadena, encoding="utf-8")
    logger.info("Fichero de DNIs creado en %s", fichero_dnis)

    # Modo --print-dnis: mostrar cadena para el DLSI y salir
    if args.print_dnis:
        print("\n=== Cadena de DNIs para el campo 'Alumnos' del DLSI ===")
        print(cadena)
        print(f"Total: {len(lista_dnis)} DNIs")
        return

    # Generar el PDF del enunciado a partir de MAT_PROF
    generar_pdf_enunciado(base_dir, grupo)

    tgz_recursos = crear_recursos_tgz(base_dir / recursos_dir, recursos_nombre)
    crear_estructura_directorios(lista_dnis, tgz_recursos, base_dir, grupo)
    crear_corrector_tgz(base_dir, grupo, corrector_nombre, corrector_adic)
    logger.info("✅ Empaquetado completado para el grupo '%s'.", grupo)
    logger.info("📎 Cadena DLSI: %s", cadena)


if __name__ == "__main__":
    main()
