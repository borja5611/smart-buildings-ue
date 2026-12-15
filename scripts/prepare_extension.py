#!/usr/bin/env python3
"""Prepara el bloque M4: escenarios nuevos y copia del kit de octubre. No simula.

- data/escenarios/: cruza los edificios de data/edificios/ y los climas del kit según
  sbue.jobs. Los edificios se generaron con
  `python -m smart_buildings.run_floor_generator --start-seed 500 --count 40 --no-pdf`.
- data/kit_octubre/: commit 3bb6c32 del kit, el que generó baseline_returns.json, con
  nuestra política v1 en lugar de la de ejemplo.
"""

import io
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sbue.jobs import NEW_SCENARIOS, ZONES
from sbue.paths import EXTRA_BUILDINGS, EXTRA_SCENARIOS, KIT_OCTUBRE

COMMIT = "3bb6c32"


def corregir_rutas(gin: Path) -> None:
    """En Windows el kit escribe rutas con barra invertida y gin lee «\\b» como un escape."""
    texto = gin.read_text(encoding="utf-8")
    if "\\" in texto:
        gin.write_text(texto.replace("\\", "/"), encoding="utf-8", newline="\n")


def escenarios() -> None:
    from smart_buildings.smart_control.utils.scenario_generator import (
        generate_scenario_from_config, load_scenario_from_parts)

    # Rutas relativas a la raíz: se escriben tal cual en config.gin.
    os.chdir(ROOT)
    salida = EXTRA_SCENARIOS.relative_to(ROOT).as_posix()
    for b, w in NEW_SCENARIOS:
        if (EXTRA_SCENARIOS / b / w / "config.yaml").exists():
            corregir_rutas(EXTRA_SCENARIOS / b / w / "config.gin")
            continue
        origen = "smart_buildings/buildings" if b in ZONES else EXTRA_BUILDINGS.relative_to(ROOT).as_posix()
        r = generate_scenario_from_config(load_scenario_from_parts(
            f"{origen}/{b}.yaml", f"smart_buildings/weather/{w}.yaml", output_base_dir=salida))
        corregir_rutas(EXTRA_SCENARIOS / b / w / "config.gin")
        print(f"{b}/{w}: {r['num_rooms']} zonas, {r['num_ahus']} AHU")


def kit_octubre() -> None:
    politica = Path("smart_buildings/baselines/transfer_policy.py")
    if not (KIT_OCTUBRE / politica).exists():
        datos = subprocess.run(["git", "archive", COMMIT, "smart_buildings"], cwd=ROOT,
                               check=True, stdout=subprocess.PIPE).stdout
        with tarfile.open(fileobj=io.BytesIO(datos)) as tar:
            tar.extractall(KIT_OCTUBRE, filter="data")
    shutil.copyfile(ROOT / politica, KIT_OCTUBRE / politica)


def main() -> int:
    escenarios()
    kit_octubre()
    print(f"Listos {len(NEW_SCENARIOS)} escenarios nuevos y el kit {COMMIT}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
