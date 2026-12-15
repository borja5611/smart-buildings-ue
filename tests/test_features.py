"""Pruebas puras de las features, sobre una tabla sintética."""

import numpy as np
import pandas as pd
import pytest

from sbue import features as F


@pytest.fixture
def tabla():
    filas = []
    for b, v0 in (("building_train_1", 20.0), ("building_train_8", 22.0)):
        for vav in ("VAV_1", "VAV_10"):
            for t in range(20):
                filas.append({
                    "building": b, "weather": "atlanta_1", "station": "atlanta", "policy": "v1",
                    "episode_id": f"{b}/atlanta_1/v1", "vav_id": vav, "ahu_id": "ahu_1",
                    "timestamp": pd.Timestamp("2023-01-02") + pd.Timedelta(minutes=5 * t),
                    "step": t, "split": "trainval", "cv_group": 0, "valid_cls": t < 8,
                    "hour": 6, "dow": 0, "zone_temp_c": v0 + t * 0.5,
                    "zone_temp_next_c": v0 + (t + 1) * 0.5, "dT_next": 0.5,
                    "out_of_band_next_1h": 1 if t < 8 else None})
    df = pd.DataFrame(filas)
    for c in F.CONTINUAS + F.BINARIAS:
        if c not in df and not c.startswith(("zone_temp_lag", "dT_prev", "delta_", "supply_minus",
                                             "hour_", "dow_")):
            df[c] = 1
    df["outside_temp_c"], df["ahu_supply_temp_c"] = 10.0, 15.0
    df["algo_raw"] = 9.0
    return df.sample(frac=1, random_state=0)  # desordenada a propósito


def test_columnas_y_alineacion(tabla):
    X, y_reg, y_cls, groups, meta = F.construir_features(tabla)
    assert list(X.columns) == F.CONTINUAS + F.BINARIAS
    assert not set(X.columns) & (set(F.META) | set(F.OBJETIVOS) | {"algo_raw"})
    assert len(X) == 4 * 17 and X.notna().all().all()
    for s in (y_reg, y_cls, groups, meta):
        assert s.index.equals(X.index)
    assert set(groups) == {"building_train_1", "building_train_8"}
    assert y_cls.isna().sum() == 4 * 12


def test_retardos_no_cruzan_zonas(tabla):
    X, _, _, _, meta = F.construir_features(tabla)
    np.testing.assert_allclose(X["dT_prev"], 0.5, atol=1e-5)
    np.testing.assert_allclose(X["zone_temp_c"] - X["zone_temp_lag3_c"], 1.5, atol=1e-5)
    assert meta["step"].min() == 3


def test_retardo_nulo_si_falta_un_paso(tabla):
    X, _, _, _, meta = F.construir_features(tabla[tabla["step"] != 10])
    assert set(meta["step"]) == set(range(3, 20)) - {10, 11, 12, 13}


def test_derivadas(tabla):
    X, *_ = F.construir_features(tabla)
    np.testing.assert_allclose(X["delta_out_c"], 10 - X["zone_temp_c"], atol=1e-5)
    np.testing.assert_allclose(X["hour_sin"], 1.0, atol=1e-6)
    np.testing.assert_allclose(X["dow_cos"], 1.0, atol=1e-6)


def test_firma_y_preprocesador(tabla):
    est = tabla[["building", "vav_id"]].drop_duplicates()
    est = est.assign(passive_drift_c_per_h=range(4), passive_coupling=0.1, drift_std=0.2)
    X, _, _, groups, meta = F.construir_features(tabla, est)
    esperado = {tuple(k): v for *k, v in est[["building", "vav_id", "passive_drift_c_per_h"]].values}
    real = [esperado[k] for k in zip(meta["building"], meta["vav_id"])]
    np.testing.assert_array_equal(X["passive_drift_c_per_h"], real)
    pre = F.make_preprocessor(X.columns).fit(X)
    Z = pd.DataFrame(pre.transform(X), columns=pre.get_feature_names_out())
    assert abs(Z["zone_temp_c"].mean()) < 1e-4 and Z["zone_temp_c"].std() == pytest.approx(1, abs=0.02)
    assert (Z["ahu_on_cmd"] == 1).all()
