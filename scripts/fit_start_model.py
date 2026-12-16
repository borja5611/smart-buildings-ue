#!/usr/bin/env python3
"""Aprende cuándo arrancar a partir de los retornos medidos en el simulador (bloque S1).

1. Techo real: lo que se ganaría eligiendo siempre la mejor k de cada mañana.
2. Compara 3 modelos x 3 cuantiles con validación cruzada dejando fuera un edificio. La
   mejora del edificio excluido es exacta: S1 tiene el retorno real de todas las k.
3. Guarda una política por fold (sin ese edificio) y la final, con los cinco.

No simula. La rejilla está fijada y no se amplía si el resultado no gusta.
Uso: python scripts/fit_start_model.py
     python scripts/fit_start_model.py --audit   (gemelo frente a simulador, mismas mañanas)
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import pandas as pd

from sbue.policy_v3 import STATE
from sbue.start_model import KINDS, SEED, StartModel

QS = (0.5, 0.2, 0.1)
KEY = ["escenario", "edificio", "ciudad", "manana"]
MIN_CEILING = 0.015  # techo real mínimo, como fracción del coste del tramo
MAX_FALLBACK = 0.5


def load(folder: Path) -> tuple[pd.DataFrame, list[int]]:
    """Una fila por mañana: estado, G0, malestar y ganancia de cada k."""
    d = pd.concat([pd.read_parquet(f) for f in sorted(folder.glob("*.parquet"))])
    ks = sorted(int(k) for k in d.k.unique() if k)
    base = d[d.k == 0].set_index(KEY)
    out = base[list(STATE)].copy()
    out["G0"], out["mal0"] = base.G, base.malestar
    for k in ks:
        x = d[d.k == k].set_index(KEY)
        out[f"g{k}"], out[f"mal{k}"] = x.G - base.G, x.malestar
    return out.reset_index(), ks


def bootstrap(d: pd.DataFrame, value: np.ndarray, n: int = 10000) -> list[float]:
    """IC del 95 % de la media: se remuestrean edificios y, dentro de cada uno, mañanas."""
    rng = np.random.default_rng(SEED)
    rows = [value[(d.edificio == b).to_numpy()] for b in d.edificio.unique()]
    out = np.empty(n)
    for i in range(n):
        pick = [rows[j] for j in rng.integers(0, len(rows), len(rows))]
        out[i] = np.concatenate([x[rng.integers(0, len(x), len(x))] for x in pick]).mean()
    return [float(x) for x in np.percentile(out, (2.5, 97.5))]


def realized(model: StartModel, d: pd.DataFrame) -> pd.DataFrame:
    """k elegida, ganancia real y malestar real de cada mañana."""
    rows = []
    for _, r in d.iterrows():
        k, why = model.decide({c: r[c] for c in STATE})
        rows.append({"k": k, "motivo": why, "ganancia": r[f"g{k}"] if k else 0.0,
                     "malestar": r[f"mal{k}"]})
    return pd.DataFrame(rows, index=d.index)


def fit(d, ks, kind, q) -> StartModel:
    return StartModel.fit(d[list(STATE)], d[[f"g{k}" for k in ks]], d.escenario, ks, kind, q)


def audit() -> int:
    """¿Habría servido el gemelo para aprender el arranque? Se compara con S1."""
    real, ks = load(ROOT / "results/v3/s1")
    twin = load(ROOT / "results/v3/s1_gemelo")[0].set_index(KEY).loc[
        pd.MultiIndex.from_frame(real[KEY])].reset_index()
    cols, cost = [f"g{k}" for k in ks], -real.G0.mean()
    gr, gt = real[cols].to_numpy(), twin[cols].to_numpy()
    pick = np.where(gt.max(1) > 0, gt.argmax(1), -1)  # k que elegiría el gemelo; -1 es v2
    got = np.where(pick < 0, 0.0, gr[np.arange(len(gr)), pick])
    res = {"mananas": len(real), "ks": ks,
           "spearman": float(pd.Series(gr.ravel()).corr(pd.Series(gt.ravel()), "spearman")),
           "spearman_por_k": {str(k): float(real[f"g{k}"].corr(twin[f"g{k}"], "spearman"))
                              for k in ks},
           "spearman_por_ciudad": {c: float(pd.Series(gr[m].ravel()).corr(
               pd.Series(gt[m].ravel()), "spearman")) for c in sorted(real.ciudad.unique())
               for m in [(real.ciudad == c).to_numpy()]},
           "coste_v2_gemelo_sobre_simulador": float(twin.G0.mean() / real.G0.mean()),
           "sesgo_medio_por_k": {str(k): float((twin[f"g{k}"] - real[f"g{k}"]).mean() / cost)
                                 for k in ks},
           "elige_distinto_de_v2": float((pick >= 0).mean()),
           "elige_peor_que_v2": float((got < 0).mean()),
           "mejor_k_coincide": float((pick == np.where(gr.max(1) > 0, gr.argmax(1), -1)).mean()),
           "ganancia_prometida": float(np.maximum(gt.max(1), 0).mean() / -twin.G0.mean()),
           "ganancia_real": float(got.mean() / cost)}
    # El mismo modelo elegido, entrenado con cada fuente y medido en el simulador.
    win = json.loads((ROOT / "results/v3/arranque.json").read_text(encoding="utf-8"))["elegido"]
    for name, src in (("simulador", real), ("gemelo", twin)):
        out = pd.concat([realized(fit(src[src.edificio != b], ks, win["modelo"], win["q"]),
                                  real[real.edificio == b]) for b in sorted(real.edificio.unique())])
        g = out.ganancia.loc[real.index].to_numpy()
        res[f"modelo_entrenado_en_{name}"] = {
            "mejora_relativa": float(g.mean() / cost), "ic95": [x / cost for x in bootstrap(real, g)],
            "mananas_peor_que_v2": float((g < 0).mean())}
    txt = json.dumps(res, indent=1, ensure_ascii=False)
    (ROOT / "results/v3/auditoria_gemelo.json").write_text(txt + "\n", encoding="utf-8",
                                                           newline="\n")
    print(txt)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="results/v3/s1")
    ap.add_argument("--models", default="models/v3")
    ap.add_argument("--out", default="results/v3/arranque.json")
    ap.add_argument("--audit", action="store_true", help="compara el gemelo con el simulador")
    a = ap.parse_args()
    if a.audit:
        return audit()
    d, ks = load(ROOT / a.data)
    cost = -d.G0.mean()
    best = np.maximum(d[[f"g{k}" for k in ks]].max(axis=1), 0.0).to_numpy()
    lo, hi = bootstrap(d, best)
    res = {"datos": a.data, "mananas": len(d), "ks": ks, "coste_medio_tramo": cost,
           "techo_real": {"ganancia": best.mean(), "relativo": best.mean() / cost,
                          "ic95_relativo": [lo / cost, hi / cost],
                          "por_ciudad": (pd.Series(best).groupby(d.ciudad).mean()
                                         / -d.groupby("ciudad").G0.mean()).to_dict(),
                          "por_edificio": (pd.Series(best).groupby(d.edificio).mean()
                                           / -d.groupby("edificio").G0.mean()).to_dict()},
           "k_fija": {str(k): d[f"g{k}"].mean() / cost for k in ks}}
    print(f"{len(d)} mañanas · techo real {100 * best.mean() / cost:.2f} % del coste del tramo "
          f"[{100 * lo / cost:.2f}, {100 * hi / cost:.2f}]")
    print("k fija para todas:", {k: f"{100 * v:+.2f} %" for k, v in res["k_fija"].items()})

    buildings, grid = sorted(d.edificio.unique()), []
    for kind in KINDS:
        for q in QS:
            parts = [realized(fit(d[d.edificio != b], ks, kind, q), d[d.edificio == b])
                     for b in buildings]
            folds = [float(x.ganancia.mean() / -d.loc[x.index].G0.mean()) for x in parts]
            r = pd.concat(parts).loc[d.index]
            ic = [x / cost for x in bootstrap(d, r.ganancia.to_numpy())]
            mal, mal0 = r.malestar.sum(), d.mal0.sum()
            grid.append({"modelo": kind, "q": q, "media_folds": float(np.mean(folds)),
                         "desviacion": float(np.std(folds, ddof=1)),
                         "folds": dict(zip(buildings, folds)),
                         "mejora_relativa": float(r.ganancia.mean() / cost), "ic95": ic,
                         "malestar_sobre_v2": float(mal / mal0) if mal0 else None,
                         "malestar": float(mal), "malestar_v2": float(mal0),
                         "anomalas": float((r.motivo == "anomala").mean()),
                         "k_cero": float((r.k == 0).mean()),
                         "reparto_k": {str(k): int(v) for k, v in r.k.value_counts().items()}})
            g = grid[-1]
            print(f"{kind:8} q={q:.1f}  mejora {100 * g['media_folds']:+.2f} % "
                  f"± {100 * g['desviacion']:.2f}  IC [{100 * ic[0]:+.2f}, {100 * ic[1]:+.2f}]  "
                  f"anómalas {100 * g['anomalas']:.0f} %  k=0 {100 * g['k_cero']:.0f} %")
    win = min(grid, key=lambda g: (-round(g["media_folds"], 6), round(g["desviacion"], 6),
                                   KINDS.index(g["modelo"])))
    checks = {"techo_suficiente": bool(best.mean() / cost >= MIN_CEILING),
              "mejora_ic_excluye_0": bool(win["media_folds"] > 0 and win["ic95"][0] > 0),
              "malestar": bool(win["malestar"] <= 2 * win["malestar_v2"]),
              "fallback": bool(win["anomalas"] <= MAX_FALLBACK)}
    res |= {"rejilla": grid, "elegido": win, "requisitos": checks, "pasa": all(checks.values())}
    print(f"\nElegido: {win['modelo']} q={win['q']} · {checks} · "
          f"{'PASA a M9' if res['pasa'] else 'NO pasa: arranque abandonado'}")
    if res["pasa"]:
        out = ROOT / a.models
        for b in buildings:
            fit(d[d.edificio != b], ks, win["modelo"], win["q"]).save(
                out / f"start_fold_{b}.npz")
        fit(d, ks, win["modelo"], win["q"]).save(out / "start_final.npz")
    (ROOT / a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n",
                              encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
