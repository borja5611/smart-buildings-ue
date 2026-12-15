"""Hace importable `sbue` (src/) y los ayudantes de tests/ sin instalar nada."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for ruta in (ROOT / "src", ROOT / "tests"):
    if str(ruta) not in sys.path:
        sys.path.insert(0, str(ruta))
