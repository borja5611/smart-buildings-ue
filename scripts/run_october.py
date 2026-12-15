#!/usr/bin/env python3
"""Ejecuta otro script del proyecto con el simulador del kit de octubre (3bb6c32).

    python scripts/run_october.py scripts/generate_dataset.py --scenario ... --policy v1 ...
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "data" / "kit_octubre"


def main() -> int:
    if not (KIT / "smart_buildings" / "evaluate.py").exists():
        raise SystemExit("Falta el kit de octubre: ejecuta antes scripts/prepare_extension.py")
    # PYTHONPATH va antes que la instalación editable; sbue.kitenv lo comprueba.
    env = {**os.environ, "PYTHONPATH": str(KIT), "SBUE_KIT_DIR": str(KIT),
           "SBUE_KIT_COMMIT": "3bb6c32"}
    return subprocess.run([sys.executable, *sys.argv[1:]], cwd=ROOT, env=env).returncode


if __name__ == "__main__":
    raise SystemExit(main())
