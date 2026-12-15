"""Features para los modelos de P4 y P5, sin fuga de información.

Solo usa columnas de t o anteriores. Los identificadores (edificio, clima, zona…)
quedan fuera a propósito: un modelo que los memorice no sirve en un edificio nuevo.
"""

import numpy as np
import pandas as pd

BINARIAS = ["comfort_now", "comfort_soon", "is_weekday", "ahu_on_cmd", "hw_pump_cmd"]
CONTINUAS = [
    "outside_temp_c", "zone_temp_c", "band_low_c", "band_high_c", "dist_to_band_c",
    "delta_out_c", "occupants", "hour_sin", "hour_cos", "dow_sin", "dow_cos",
    "damper_obs_frac", "reheat_obs_frac", "damper_cmd_frac", "reheat_cmd_frac",
    "ahu_sat_cmd_c", "ahu_pressure_cmd_frac", "ahu_recirc_cmd_frac", "ahu_supply_temp_c",
    "hw_temp_cmd_c", "supply_minus_zone_c", "ahu_zone_count",
    "zone_temp_lag1_c", "zone_temp_lag3_c", "dT_prev",
]
ESTATICAS = ["passive_drift_c_per_h", "passive_coupling", "drift_std"]
# El sensor de zona va un paso por detrás: lo que se nota ahora es la orden anterior.
# Estas columnas vienen en data/sample/p4_trainval.parquet y p5_test.parquet.
FISICAS = ["aire_prev_c", "aire_prev2_c", "caudal_prev_w_k", "superficie_m2"]
META = ["building", "weather", "station", "policy", "episode_id", "vav_id", "ahu_id",
        "timestamp", "step", "split", "cv_group", "valid_cls"]
OBJETIVOS = ["dT_next", "out_of_band_next_1h", "zone_temp_next_c"]
LAGS = (1, 3)


def anadir_retardos(df: pd.DataFrame) -> pd.DataFrame:
    """Temperatura de 1 y 3 pasos antes, en el mismo episodio y zona.

    Si falta algún paso entre medias, el retardo queda nulo en lugar de coger un
    paso que no toca.
    """
    df = df.sort_values(["episode_id", "vav_id", "step"], kind="stable")
    g = df.groupby(["episode_id", "vav_id"], observed=True, sort=False)
    for k in LAGS:
        valor = g["zone_temp_c"].shift(k)
        df[f"zone_temp_lag{k}_c"] = valor.where(g["step"].shift(k) == df["step"] - k)
    return df


def construir_features(df_zona: pd.DataFrame, df_estatica: pd.DataFrame | None = None):
    """Devuelve (X, y_reg, y_cls, groups, meta_cols), alineados por índice.

    - Las filas sin retardos (los 3 primeros pasos de cada episodio) se eliminan.
    - `y_cls` es nulo en la última hora de cada episodio: filtra con `y_cls.notna()`.
    - `meta_cols` lleva los identificadores, para analizar resultados; no son features.

    Necesita episodios con pasos consecutivos. Una muestra de filas sueltas no tiene
    los retardos, así que hay que calcular las features antes de muestrear, o pasarle
    una muestra que ya traiga `zone_temp_lag1_c` y `zone_temp_lag3_c`.
    """
    df = df_zona.copy()
    if not {f"zone_temp_lag{k}_c" for k in LAGS} <= set(df.columns):
        df = anadir_retardos(df)
    df = df.dropna(subset=[f"zone_temp_lag{k}_c" for k in LAGS])
    df["dT_prev"] = df["zone_temp_c"] - df["zone_temp_lag1_c"]
    df["delta_out_c"] = df["outside_temp_c"] - df["zone_temp_c"]
    df["supply_minus_zone_c"] = df["ahu_supply_temp_c"] - df["zone_temp_c"]
    for col, periodo in (("hour", 24), ("dow", 7)):
        ang = 2 * np.pi * df[col].astype("float32") / periodo
        df[f"{col}_sin"], df[f"{col}_cos"] = np.sin(ang), np.cos(ang)

    columnas = CONTINUAS + BINARIAS
    if df_estatica is not None:
        firma = df_estatica[["building", "vav_id", *ESTATICAS]].astype(
            {"building": str, "vav_id": str})
        claves = df[["building", "vav_id"]].astype(str)
        unida = claves.merge(firma, on=["building", "vav_id"], how="left", validate="many_to_one")
        for c in ESTATICAS:
            df[c] = unida[c].to_numpy(dtype="float32")
        columnas = CONTINUAS + ESTATICAS + BINARIAS

    if set(FISICAS) <= set(df.columns):
        columnas = FISICAS + columnas

    X = df[columnas].astype({c: "float32" for c in columnas if c not in BINARIAS}
                            | {c: "int8" for c in BINARIAS})
    meta = df[[c for c in META if c in df.columns]]
    return X, df["dT_next"], df["out_of_band_next_1h"], df["building"].astype(str), meta


def make_preprocessor(columnas=None):
    """Escala las continuas y deja las binarias igual. Se ajusta solo con train.

    Úsalo dentro de un `Pipeline`, para que cada pliegue aprenda su propia escala.
    `columnas`: las de X; por defecto, las que hay sin la firma térmica.
    """
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import StandardScaler

    columnas = list(columnas) if columnas is not None else CONTINUAS + BINARIAS
    return ColumnTransformer(
        [("continuas", StandardScaler(), [c for c in columnas if c not in BINARIAS]),
         ("binarias", "passthrough", [c for c in columnas if c in BINARIAS])],
        verbose_feature_names_out=False)
