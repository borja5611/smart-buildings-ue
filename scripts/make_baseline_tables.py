#!/usr/bin/env python3
"""Tablas de referencia de las baselines a partir de baseline_returns.json."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sbue.dataset import STATIONS
from sbue.jobs import FULL_STEPS
from sbue.paths import METRICS
from sbue.registry import write_csv

BASELINES = ("bang_bang", "fixed_setpoint", "pid", "pid_water")


def main() -> int:
    ref = json.loads((ROOT / "baseline_returns.json").read_text(encoding="utf-8"))
    filas = []
    for escenario, retornos in ref.items():
        edificio, clima = escenario.split("/")
        for pol in BASELINES:
            filas.append({"edificio": edificio, "clima": clima, "estacion": clima.split("_")[0],
                          "politica": pol, "duracion_pasos": FULL_STEPS,
                          "total_reward": retornos[pol],
                          "puntuacion_escenario": abs(retornos[pol]) / FULL_STEPS,
                          "comparable_con_baselines": True})
    write_csv(METRICS / "baselines_referencia.csv", filas)

    resumen = []
    for pol in BASELINES:
        suyas = [f for f in filas if f["politica"] == pol]
        peor = max(suyas, key=lambda f: f["puntuacion_escenario"])

        def media(fs):
            return sum(f["puntuacion_escenario"] for f in fs) / len(fs)

        resumen.append({
            "politica": pol, "puntuacion_media": media(suyas),
            "peor_escenario": f"{peor['edificio']}/{peor['clima']}",
            "peor_puntuacion": peor["puntuacion_escenario"],
            **{e: media([f for f in suyas if f["estacion"] == e]) for e in STATIONS}})
    write_csv(METRICS / "baselines_resumen.csv", resumen)
    for r in resumen:
        print(f"{r['politica']:15} {r['puntuacion_media']:.5f}  peor: {r['peor_escenario']} "
              f"({r['peor_puntuacion']:.5f})  "
              + "  ".join(f"{e} {r[e]:.5f}" for e in STATIONS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
