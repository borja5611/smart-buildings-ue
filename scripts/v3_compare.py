#!/usr/bin/env python3
"""Compara v3 con v2, escenario a escenario, con episodios completos del simulador.

Uso: python scripts/v3_compare.py --set D_new --policy v3
TEST solo se lee si se pide con `--set TEST`.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import pandas as pd

from sbue import jobs as J
from sbue.obsmap import ObsMap
from sbue.paths import DATA_RAW_V2, DATA_RAW_V3, RESULTS_V3

SETS = {"D_kit": J.D_KIT, "D_new": J.D_NEW, "D": J.D_KIT + J.D_NEW, "TEST": J.TEST}


def episode(folder: Path) -> dict:
    """Puntuación, componentes y tiempo a más de 0,5 °C de la banda con gente."""
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    om, t = ObsMap(meta), pd.read_parquet(folder / "tracker.parquet")
    obs = np.load(folder / "obs.npy", mmap_mode="r")
    temp = om.zone_temps_K(obs[1:])
    busy = (t.total_occupancy.to_numpy() > 0) & (obs[1:, om.building["comfort_mode_now"]] > 0.5)
    off = np.maximum(np.maximum(294.0 - temp, temp - 297.0), 0.0)[busy]
    n, on = len(t), np.load(folder / "act_disc.npy")[:, :om.K].any(1)
    hour, dow = om.hour(obs[:-1]), om.dow(obs[:-1])
    early = on & (hour >= 2) & (hour < 6) & (dow < 5)
    return {"puntuacion": abs(meta["total_reward"]) / n,
            "malestar": 0.6 * t.normalized_productivity_regret.abs().sum() / n,
            "energia": 0.2 * t.normalized_energy_cost.abs().sum() / n,
            "emisiones": 0.2 * t.normalized_carbon_emission.abs().sum() / n,
            "fuera_05_pct": 100 * float((off > 0.5).mean()),
            "arranque_h": early.sum() / 12 / max(((hour == 2) & (dow < 5)).sum() / 12, 1)}


def paired(d: pd.DataFrame) -> dict:
    """Diferencia v3 - v2 con intervalo bootstrap de escenarios."""
    dif = (d.puntuacion_v3 - d.puntuacion_v2).to_numpy()
    rng = np.random.default_rng(42)
    ci = np.percentile(dif[rng.integers(0, len(dif), (10000, len(dif)))].mean(1), (2.5, 97.5))
    out = {"n": len(d), "v2": d.puntuacion_v2.mean(), "v3": d.puntuacion_v3.mean(),
           "mejora_relativa": -dif.mean() / d.puntuacion_v2.mean(),
           "diferencia": dif.mean(), "ic95": list(ci), "gana": int((dif < 0).sum()),
           "empata": int((dif == 0).sum()),
           "peor_v2": d.puntuacion_v2.max(), "peor_v3": d.puntuacion_v3.max()}
    for c in ("malestar", "energia", "emisiones", "fuera_05_pct", "arranque_h"):
        out |= {f"{c}_v2": d[f"{c}_v2"].mean(), f"{c}_v3": d[f"{c}_v3"].mean()}
    return {k: ([float(x) for x in v] if isinstance(v, list) else float(v)) for k, v in out.items()}


def table(scenarios, policy: str) -> pd.DataFrame:
    rows = []
    for b, w in scenarios:
        x, y = episode(DATA_RAW_V2 / b / w / "v2"), episode(DATA_RAW_V3 / b / w / policy)
        rows.append({"edificio": b, "clima": w, "ciudad": w.split("_")[0],
                     **{f"{k}_v2": v for k, v in x.items()}, **{f"{k}_v3": v for k, v in y.items()}})
    return pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", choices=list(SETS), required=True)
    ap.add_argument("--policy", choices=J.V3_VARIANTS, default="v3")
    a = ap.parse_args()
    if a.set == "D":
        # Conjunto: en D_kit, con la política que no ha visto el edificio.
        fold = "v3_fold" if a.policy == "v3" else a.policy
        d = pd.concat([table(J.D_KIT, fold), table(J.D_NEW, a.policy)])
    else:
        d = table(SETS[a.set], a.policy)
    res = {"conjunto": a.set, "politica": a.policy, "origen": "simulador", "total": paired(d),
           "por_ciudad": {c: paired(x) for c, x in d.groupby("ciudad")}}
    out = RESULTS_V3 / f"comparacion_{a.set}_{a.policy}"
    d.to_csv(out.with_suffix(".csv"), index=False, float_format="%.6f", lineterminator="\n")
    out.with_suffix(".json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8",
                                        newline="\n")
    t = res["total"]
    print(f"{a.policy} frente a v2 en {a.set} ({t['n']:.0f} escenarios, simulador): "
          f"{t['v3']:.5f} / {t['v2']:.5f}, mejora {100 * t['mejora_relativa']:+.2f} %, "
          f"IC95 de la diferencia [{t['ic95'][0]:+.5f}, {t['ic95'][1]:+.5f}], "
          f"gana {t['gana']:.0f}")
    print(pd.DataFrame(res["por_ciudad"]).T[["n", "v2", "v3", "mejora_relativa", "gana"]]
          .round(5).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
