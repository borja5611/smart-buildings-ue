#!/usr/bin/env python3
"""Prueba de humo: run_environment + evaluate de 288 pasos (transfer y pid).

El valor de pid se compara con el de referencia. El de transfer (v1) solo se
registra. 288 pasos NO son comparables con episodios completos.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sbue.paths import LOGS, METRICS
from sbue.registry import append_row, contexto, ejecutar, evaluar, iniciar_log

PID_ESPERADO = -0.17494160309433937
EDIFICIO, CLIMA, PASOS = "building_train_1", "fairbanks_1", 288
SALIDA = "smart_buildings/results/smoke"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--log-dir")
    args = ap.parse_args()
    iniciar_log("smoke_test", args.log_dir)

    texto = ejecutar([sys.executable, "-m", "smart_buildings.run_environment",
                      "--building", EDIFICIO, "--weather", CLIMA])
    # Copia versionable: la leen el notebook 01 y REGISTRO_SIMULACION.md.
    copia = LOGS / "M1" / "run_environment.txt"
    copia.parent.mkdir(parents=True, exist_ok=True)
    copia.write_text(texto, encoding="utf-8")

    ejecutar([sys.executable, "-m", "smart_buildings.evaluate",
              "--policies", "transfer", "pid", "--buildings", EDIFICIO, "--weathers", CLIMA,
              "--steps", str(PASOS), "--results-dir", SALIDA])

    ok = True
    for pol in ("transfer", "pid"):
        ruta = ROOT / SALIDA / EDIFICIO / CLIMA / pol / "summary.json"
        s = json.loads(ruta.read_text(encoding="utf-8"))
        fila = {**contexto(), "escenario": f"{EDIFICIO}/{CLIMA}", "politica": pol,
                "pasos": s["total_steps"], "total_reward": s["total_reward"],
                "esperado": "", "diferencia": "", "evaluacion": "sin valor esperado",
                "resultado": "OK", "s_paso": s["seconds_per_step"]}
        if pol == "pid":
            dif, veredicto = evaluar(s["total_reward"], PID_ESPERADO)
            fila |= {"esperado": PID_ESPERADO, "diferencia": dif, "evaluacion": veredicto,
                     "resultado": "FALLO" if veredicto == "FALLO" else "OK"}
        ok &= fila["resultado"] == "OK" and s["total_steps"] == PASOS
        append_row(METRICS / "smoke.csv", fila)
        print(f"{pol}: total_reward = {s['total_reward']} → {fila['evaluacion']}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
