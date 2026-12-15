#!/usr/bin/env python3
"""¿Reproduce la primera versión del kit los totales de baseline_returns.json?

El fichero es del commit 3bb6c32 (13/10/2026) y no se ha regenerado, pero después el
kit cambió el simulador (9567419, 1a2ec6b y 1fb7560). Este script extrae aquel commit
en una carpeta temporal, sin tocar el repo, y repite allí unas baselines de 30 días.
Simula: lo lanza Borja. Con --solo-preparar comprueba la extracción sin simular.
"""

import argparse
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sbue.paths import METRICS
from sbue.registry import append_row, contexto, evaluar, iniciar_log, read_csv

KIT_OCTUBRE = "3bb6c32"
CASOS = (
    ("building_train_8", "atlanta_1", ("pid_water", "fixed_setpoint", "pid", "bang_bang")),
    ("building_train_1", "fairbanks_1", ("pid_water",)),
)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--solo-preparar", action="store_true")
    args = ap.parse_args()
    ref = json.loads((ROOT / "baseline_returns.json").read_text(encoding="utf-8"))
    actual = {(f["escenario"], f["politica"]): float(f["total_reward"])
              for f in read_csv(METRICS / "baselines_reproducidas.csv")}

    with tempfile.TemporaryDirectory(prefix="kit_octubre_") as tmp:
        kit = Path(tmp) / "kit"
        datos = subprocess.run(["git", "archive", KIT_OCTUBRE], cwd=ROOT, check=True,
                               stdout=subprocess.PIPE).stdout
        with tarfile.open(fileobj=io.BytesIO(datos)) as tar:
            tar.extractall(kit, filter="data")
        # PYTHONPATH va antes que la instalación editable del kit actual.
        env = {**os.environ, "PYTHONPATH": str(kit), "PYTHONUTF8": "1", "MPLBACKEND": "Agg"}
        usado = subprocess.run(
            [sys.executable, "-c", "import smart_buildings.evaluate as e; print(e.__file__)"],
            cwd=kit, env=env, check=True, capture_output=True, text=True).stdout.strip()
        if not Path(usado.splitlines()[-1]).resolve().is_relative_to(kit.resolve()):
            raise SystemExit(f"Se importaría otro kit: {usado}")
        print(f"Kit de octubre listo: {usado}", flush=True)
        if args.solo_preparar:
            return 0

        iniciar_log("version_kit")
        iguales = total = 0
        for b, w, politicas in CASOS:
            salida = Path(tmp) / "resultados"
            subprocess.run([sys.executable, "-m", "smart_buildings.evaluate", "--policies",
                            *politicas, "--buildings", b, "--weathers", w, "--steps", "8640",
                            "--results-dir", str(salida)], cwd=kit, env=env, check=True)
            for p in politicas:
                s = json.loads((salida / b / w / p / "summary.json").read_text(encoding="utf-8"))
                publicado = ref[f"{b}/{w}"][p]
                dif, veredicto = evaluar(s["total_reward"], publicado, relativo=True)
                append_row(METRICS / "version_kit.csv", {
                    **contexto(), "kit": KIT_OCTUBRE, "escenario": f"{b}/{w}", "politica": p,
                    "pasos": s["total_steps"], "publicado": publicado,
                    "kit_octubre": s["total_reward"], "kit_actual": actual[f"{b}/{w}", p],
                    "diferencia_relativa": dif, "evaluacion": veredicto})
                total += 1
                iguales += veredicto != "FALLO"
                print(f"{b}/{w} {p}: publicado {publicado:.3f} | kit de octubre "
                      f"{s['total_reward']:.3f} | kit actual {actual[f'{b}/{w}', p]:.3f} "
                      f"→ {veredicto}", flush=True)
    print(f"\n{iguales} de {total} coinciden con lo publicado usando el kit de octubre.")
    return 0 if iguales == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
