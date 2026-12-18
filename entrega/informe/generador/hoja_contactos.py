"""Junta varias páginas ya renderizadas en una sola imagen, para revisarlas de un vistazo.

Uso: python hoja_contactos.py <carpeta> <primera> <última> <salida.png> [columnas]
"""
import struct
import sys
import zlib
from pathlib import Path


def leer(ruta: Path):
    datos = ruta.read_bytes()
    ancho, alto = struct.unpack(">II", datos[16:24])
    i, comprimido = 8, b""
    while i < len(datos):
        n = struct.unpack(">I", datos[i:i + 4])[0]
        if datos[i + 4:i + 8] == b"IDAT":
            comprimido += datos[i + 8:i + 8 + n]
        i += 12 + n
    bruto = zlib.decompress(comprimido)
    return ancho, alto, [bruto[y * (1 + ancho * 3) + 1:(y + 1) * (1 + ancho * 3)] for y in range(alto)]


def escribir(ruta: Path, ancho: int, filas: list[bytes]):
    def bloque(tipo, x):
        return struct.pack(">I", len(x)) + tipo + x + struct.pack(">I", zlib.crc32(tipo + x) & 0xFFFFFFFF)
    cuerpo = zlib.compress(b"".join(b"\x00" + f for f in filas), 6)
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + bloque(b"IHDR", struct.pack(">IIBBBBB", ancho, len(filas), 8, 2, 0, 0, 0)) + bloque(b"IDAT", cuerpo) + bloque(b"IEND", b""))


def hoja(carpeta: Path, primera: int, ultima: int, salida: Path, columnas: int = 4, paso: int = 2):
    paginas = [leer(carpeta / f"pag_{n:02d}.png") for n in range(primera, ultima + 1) if (carpeta / f"pag_{n:02d}.png").exists()]
    ancho, alto = paginas[0][0] // paso, paginas[0][1] // paso
    reducidas = [[bytes(b"".join(f[x * 3 * paso:x * 3 * paso + 3] for x in range(ancho))) for f in p[2][::paso]][:alto] for p in paginas]
    filas = []
    for r in range(0, len(reducidas), columnas):
        grupo = reducidas[r:r + columnas]
        grupo += [[b"\xff" * (ancho * 3)] * alto] * (columnas - len(grupo))
        filas += [b"".join(g[y] + b"\x80\x80\x80" for g in grupo) for y in range(alto)]
        filas.append(b"\x80" * ((ancho + 1) * 3 * columnas))
    escribir(salida, (ancho + 1) * columnas, filas)


if __name__ == "__main__":
    hoja(Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 4)
