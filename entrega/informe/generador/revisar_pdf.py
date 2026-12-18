"""Revisa el PDF del informe: páginas de contenido, marcadores sin resolver e imágenes de cada página.

Uso: python revisar_pdf.py <informe.pdf> [carpeta_de_imágenes]
Las páginas de contenido van de «1. INTRODUCCIÓN…» al final de la sección 7; tienen que ser entre 9 y 11, y el total, 15 o menos.
"""
import re
import sys
from pathlib import Path

from pypdf import PdfReader

from render_pdf import renderizar


def revisar(pdf: Path, carpeta: Path | None = None) -> dict:
    lector = PdfReader(str(pdf))
    textos = [re.sub(r"\s+", " ", pagina.extract_text() or "") for pagina in lector.pages]
    indice = next((i for i, t in enumerate(textos) if "Tabla de contenido" in t), 0)
    inicio = next((i for i, t in enumerate(textos) if i > indice and re.search(r"1\. ?INTRODUCCIÓN", t)), None)
    biblio = next((i for i, t in enumerate(textos) if i > indice and re.search(r"8\. ?BIBLIOGRAFÍA", t)), None)
    contenido = (biblio - inicio) if inicio is not None and biblio is not None else None
    problemas = []
    if contenido is None:
        problemas.append("no se encuentran los títulos de la sección 1 o de la 8")
    elif not 9 <= contenido <= 11:
        problemas.append(f"el contenido ocupa {contenido} páginas (tiene que estar entre 9 y 11)")
    if len(textos) > 15:
        problemas.append(f"el PDF tiene {len(textos)} páginas (máximo 15)")
    for i, t in enumerate(textos, 1):
        if "{{" in t or "}}" in t:
            problemas.append(f"marcador sin resolver en la página {i}")
        if "Error!" in t or "¡Error!" in t:
            problemas.append(f"campo roto en la página {i}")
        if i > 1 and len(t.strip()) < 40:
            problemas.append(f"la página {i} está casi en blanco")
    secciones = {n: next((i + 1 for i, t in enumerate(textos) if i > indice and re.search(rf"(^| ){n}\. ?[A-ZÁÉÍÓÚ]{{4}}", t)), None) for n in range(1, 9)}
    imagenes = renderizar(pdf, carpeta, "pag", 80) if carpeta else []
    return {"paginas": len(textos), "contenido": contenido, "pagina_de_cada_seccion": secciones, "problemas": problemas,
            "palabras": sum(len(t.split()) for t in textos[inicio:biblio]) if contenido else None, "imagenes": len(imagenes)}


if __name__ == "__main__":
    resultado = revisar(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
    for clave, valor in resultado.items():
        print(f"{clave}: {valor}")
    sys.exit(1 if resultado["problemas"] else 0)
