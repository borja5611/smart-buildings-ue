#!/usr/bin/env python3
"""Crea los notebooks 08 (modelos) y 09 (evaluación) a partir de listas de celdas.

Uso:  python scripts/planb/generar_notebooks.py [08] [09]

Si el notebook ya existe y está ejecutado, las celdas de código que no han cambiado
conservan su salida. Así se puede retocar un texto sin volver a ejecutarlo todo.
Para ejecutarlos:  python -m jupyter nbconvert --to notebook --execute --inplace <notebook>
"""

import sys
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

KERNEL = {"kernelspec": {"display_name": "Python (sbue)", "language": "python", "name": "sbue"},
          "language_info": {"name": "python"}}


def construir(celdas) -> nbformat.NotebookNode:
    nb = new_notebook(metadata=KERNEL)
    for tipo, texto in celdas:
        texto = texto.strip("\n")
        nb.cells.append(new_markdown_cell(texto) if tipo == "md" else new_code_cell(texto))
    for i, c in enumerate(nb.cells):
        c["id"] = f"celda-{i:03d}"
    return nb


def conservar_salidas(nuevo, ruta: Path) -> int:
    """Copia la salida de las celdas de código idénticas del notebook que ya estaba ejecutado."""
    if not ruta.exists():
        return 0
    viejas = {c.source: c for c in nbformat.read(ruta, 4).cells if c.cell_type == "code" and c.outputs}
    n = 0
    for c in nuevo.cells:
        if c.cell_type == "code" and c.source in viejas:
            c.outputs, c.execution_count = viejas[c.source].outputs, viejas[c.source].execution_count
            n += 1
    return n


def main() -> int:
    from celdas_08 import CELDAS as c08
    from celdas_09 import CELDAS as c09

    pedidos = sys.argv[1:] or ["08", "09"]
    for clave, nombre, celdas in (("08", "08_modelos", c08), ("09", "09_evaluacion", c09)):
        if clave not in pedidos:
            continue
        ruta = ROOT / "notebooks" / f"{nombre}.ipynb"
        nb = construir(celdas)
        n = conservar_salidas(nb, ruta)
        nbformat.validate(nb)
        nbformat.write(nb, ruta)
        print(f"notebooks/{nombre}.ipynb: {len(nb.cells)} celdas, {n} con la salida conservada")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
