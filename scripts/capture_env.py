#!/usr/bin/env python3
"""Guarda en results/env/ las versiones con las que se ejecuta el proyecto."""

import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sbue.paths import RESULTS
from sbue.registry import kit_commit


def salida(*cmd: str) -> str:
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise RuntimeError(f"Falló {' '.join(cmd)}: {r.stderr.strip()}")
    return r.stdout.strip()


def main() -> None:
    destino = RESULTS / "env"
    destino.mkdir(parents=True, exist_ok=True)
    ficheros = {
        "python.txt": f"{sys.version}\n{platform.platform()}",
        "pip_freeze.txt": salida(sys.executable, "-m", "pip", "freeze"),
        "kit_commit.txt": kit_commit(),
        "repo_commit.txt": salida("git", "rev-parse", "HEAD"),
    }
    for nombre, texto in ficheros.items():
        (destino / nombre).write_text(texto + "\n", encoding="utf-8", newline="\n")
        print(f"results/env/{nombre}")


if __name__ == "__main__":
    main()
