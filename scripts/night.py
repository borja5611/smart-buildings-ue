"""Una terminal de la noche: bloques M5, M3, M4 y M6, en ese orden, y al acabar el cierre.

    python scripts/night.py --worker 1 --of 8
    python scripts/night.py --cerrar          (resumen de los cuatro bloques)

Cada bloque se salta lo que ya esté hecho, así que se puede cortar y relanzar igual.
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLOQUES = ("M5", "M3", "M4", "M6")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--worker", type=int, default=1)
    ap.add_argument("--of", type=int, default=1)
    ap.add_argument("--cerrar", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    codigos = []
    for b in BLOQUES:
        if a.cerrar:
            cmd = ["scripts/block_status.py", b, "--finalize"]
        else:
            cmd = ["scripts/run_block.py", b, "--worker", str(a.worker), "--of", str(a.of)]
            cmd += ["--dry-run"] if a.dry_run else []
        print(f"\n===== {b} =====", flush=True)
        codigos.append(subprocess.run([sys.executable, *cmd], cwd=ROOT).returncode)
    if a.cerrar:
        print("\nAhora Siguiente paso: «La noche ha terminado, reanuda».")
    elif not a.dry_run:
        print("\nEsta terminal ha terminado. Cuando acaben todas: python scripts/night.py --cerrar")
    return max(codigos)


if __name__ == "__main__":
    sys.exit(main())
