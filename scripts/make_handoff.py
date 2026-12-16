#!/usr/bin/env python3
"""Muestras que caben en git, para que P4 y P5 trabajen sin el dataset completo. No simula.

- data/sample/p4_trainval.parquet: 300.000 filas de los cinco edificios de entrenamiento.
- data/sample/p5_test.parquet: 100.000 filas de building_train_7. Solo para el final.
- data/sample/firma_termica.parquet: la tabla de zonas completa (323 zonas).
- data/sample/p4_edificios_nuevos.parquet: 200.000 filas de seis edificios que no son del kit.
- data/sample/p5_edificios_nuevos.parquet: 80.000 filas de test: dos edificios nuevos y el clima
  de Minneapolis, que no aparece en ningún entrenamiento.

Las muestras de filas ya llevan los retardos y el efecto de la orden anterior, que es la que se
nota en `dT_next` (el sensor de zona va un paso por detrás). Se hacen a partir de
data/processed, data/raw y data/raw_ext.

Con `--ampliado CARPETA` crea solo las dos de entrenamiento, con 1.000.000 y 500.000 filas.
Las que hay en data/ampliado se hicieron así.
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sbue.dataset import write_row_sample
from sbue.gemelo import X_W, cargar, planta
from sbue.obsmap import OUTSIDE_FIELD
from sbue.paths import (DATA_PROCESSED, DATA_RAW, DATA_RAW_EXT, DATA_SAMPLE, EXTRA_SCENARIOS,
                        KIT_SCENARIOS)
from sbue.policy_v2 import geometria

KAPPA = 1.1  # K por cada 10 kW en una zona de 10.000 celdas: solo fija la escala


def anadir_fisicas(ruta: Path, raw: Path, escenarios: Path) -> None:
    """Añade las columnas `features.FISICAS`, calculadas solo con datos de t o anteriores.

    aire_prev_c: grados que debería mover el aire ordenado en t-1, según la física y la
    superficie. aire_prev2_c: lo mismo con la orden de t-2 (inercia de muebles y paredes).
    """
    df = pd.read_parquet(ruta)
    partes, area = [], {}
    claves = ["building", "weather", "policy"]
    for (b, w, p), d in df.groupby(claves, observed=True, sort=False):
        meta, om, obs, cont, disc, _ = cargar(str(b), str(w), str(p), raw)
        if b not in area:
            for k in ("floor_plan", "zone_map"):
                meta[k] = np.load(escenarios / str(b) / str(w) / f"{k}.npy")
            area[b] = geometria(meta, om)[0]
        s = om.zone_temps_K(obs)
        g, ts, _ = planta(om, s[1:-1], obs[:-2, om.building[OUTSIDE_FIELD]],
                          obs[:-2, om.idx("hws_supply_water_temperature_sensor")],
                          cont[:-1], disc[:-1])
        # g[i] es la orden i, que actúa a partir de la temperatura que se ve en i+1.
        v = d["vav_id"].astype(str).map({z: i for i, z in enumerate(om.zone_ids)}).to_numpy()
        t = d["step"].to_numpy()
        k = KAPPA * 1e4 / area[b][v] * X_W
        g1, ts1 = g[np.maximum(t - 1, 0), v], ts[np.maximum(t - 1, 0), v]
        g2, ts2 = g[np.maximum(t - 2, 0), v], ts[np.maximum(t - 2, 0), v]
        partes.append(pd.DataFrame({
            "aire_prev_c": k * g1 * (ts1 - s[t, v]) / (1 + k * g1),
            "aire_prev2_c": k * g2 * (ts2 - s[t, v]),
            "caudal_prev_w_k": g1, "superficie_m2": area[b][v] * 0.04}, index=d.index))
    nuevas = pd.concat(partes).astype("float32")
    nuevas.loc[df["step"] < 2] = np.nan
    pd.concat([df.drop(columns=nuevas.columns, errors="ignore"), nuevas], axis=1).to_parquet(
        ruta, compression="zstd", index=False)


def main() -> int:
    kit = DATA_PROCESSED / "zona_paso.parquet", DATA_RAW, KIT_SCENARIOS
    nuevos = DATA_PROCESSED / "nuevos" / "zona_paso.parquet", DATA_RAW_EXT, EXTRA_SCENARIOS
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ampliado", type=Path, metavar="CARPETA")
    grande = ap.parse_args().ampliado
    muestras = (("p4_trainval", 300_000, "trainval", kit), ("p5_test", 100_000, "test", kit),
                ("p4_edificios_nuevos", 200_000, "trainval", nuevos),
                ("p5_edificios_nuevos", 80_000, "test", nuevos))
    if grande:
        grande = grande.resolve()
        grande.mkdir(parents=True, exist_ok=True)
        muestras = (("p4_trainval_1M", 1_000_000, "trainval", kit),
                    ("p4_edificios_nuevos_500k", 500_000, "trainval", nuevos))
    for nombre, filas, parte, (tabla, raw, escenarios) in muestras:
        destino = (grande or DATA_SAMPLE) / f"{nombre}.parquet"
        n = write_row_sample(tabla, destino, filas, filtro=parte, con_retardos=True)
        anadir_fisicas(destino, raw, escenarios)
        print(f"{destino}: {n:,} filas, {destino.stat().st_size / 1024**2:.1f} MB")
    if not grande:
        shutil.copyfile(DATA_PROCESSED / "zona_estatica.parquet",
                        DATA_SAMPLE / "firma_termica.parquet")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
