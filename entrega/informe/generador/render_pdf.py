"""Convierte páginas de un PDF en imágenes PNG para revisarlas a ojo.

Uso: python render_pdf.py <pdf> <carpeta> [prefijo] [ppp] [páginas, p. ej. 1-5]
Solo usa pypdfium2 y la biblioteca estándar.
"""
import struct
import sys
import zlib
from pathlib import Path

import pypdfium2 as pdfium


def png(ruta: Path, ancho: int, alto: int, filas_rgb: bytes) -> None:
    def bloque(tipo: bytes, datos: bytes) -> bytes:
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos) & 0xFFFFFFFF)

    cabecera = struct.pack(">IIBBBBB", ancho, alto, 8, 2, 0, 0, 0)
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + bloque(b"IHDR", cabecera) + bloque(b"IDAT", zlib.compress(filas_rgb, 6)) + bloque(b"IEND", b""))


def renderizar(pdf: Path, carpeta: Path, prefijo: str = "pag", ppp: int = 80, paginas: range | None = None) -> list[Path]:
    carpeta.mkdir(parents=True, exist_ok=True)
    documento = pdfium.PdfDocument(str(pdf))
    salida = []
    for i in paginas or range(len(documento)):
        if i >= len(documento):
            break
        mapa = documento[i].render(scale=ppp / 72, rev_byteorder=True)   # RGB o RGBA
        ancho, alto, paso, canales = mapa.width, mapa.height, mapa.stride, mapa.n_channels
        datos = bytes(mapa.buffer)
        filas = bytearray()
        for y in range(alto):
            fila = datos[y * paso: y * paso + ancho * canales]
            if canales == 4:
                fila = b"".join(fila[x:x + 3] for x in range(0, len(fila), 4))
            elif canales == 1:
                fila = b"".join(bytes([v, v, v]) for v in fila)
            filas += b"\x00" + fila
        destino = carpeta / f"{prefijo}_{i + 1:02d}.png"
        png(destino, ancho, alto, bytes(filas))
        salida.append(destino)
    return salida


if __name__ == "__main__":
    pdf, carpeta = Path(sys.argv[1]), Path(sys.argv[2])
    prefijo = sys.argv[3] if len(sys.argv) > 3 else "pag"
    ppp = int(sys.argv[4]) if len(sys.argv) > 4 else 80
    paginas = None
    if len(sys.argv) > 5:
        a, _, b = sys.argv[5].partition("-")
        paginas = range(int(a) - 1, int(b or a))
    for ruta in renderizar(pdf, carpeta, prefijo, ppp, paginas):
        print(ruta)
