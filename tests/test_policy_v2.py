"""Política v2 y su modelo térmico, sin simular."""

import json

import numpy as np
import pytest

from sbue import termico as tm
from sbue.gemelo import COLS
from sbue.paths import DATA_RAW, KIT_SCENARIOS
from sbue.policy_v2 import MODELO, VARIANTES, PoliticaV2, variables

EPISODIO = DATA_RAW / "building_train_7" / "atlanta_8" / "v1"


def test_siguiente_es_coherente_con_el_balance():
    t, g, ts, k, d = 296.0, 500.0, 286.0, 4e-4, 0.1
    tn = tm.siguiente(t, g, ts, k, d)
    assert tn - t == pytest.approx(d + k * g * (ts - tn))
    assert tm.siguiente(t, 0.0, ts, k, d) == pytest.approx(t + d)


def test_descarga_no_pasa_de_los_limites():
    assert tm.temp_descarga(280.0, 350.0, 1.0, 50.0, 4.0) == pytest.approx(tm.MAX_DISCHARGE_K)
    assert tm.temp_descarga(280.0, 300.0, 1.0, 50.0, 4.0) == pytest.approx(300.0)
    assert tm.temp_descarga(280.0, 350.0, 0.0, 50.0, 4.0) == pytest.approx(280.0)


def test_modelo_guardado():
    m = json.loads(MODELO.read_text(encoding="utf-8"))
    assert tuple(m["columnas"]) == COLS
    assert "building_train_7" not in m["entrenado_con"]
    coef = variables(np.array([1000.0, 4000.0]), np.array([0.0, 400.0])) @ np.array(m["pesos"])
    assert coef[0, 0] > coef[1, 0] > 0  # una sala pequeña responde más


@pytest.mark.skipif(not EPISODIO.exists(), reason="hace falta data/raw")
@pytest.mark.parametrize("variante", list(VARIANTES))
def test_acciones_validas_y_prediccion(variante):
    meta = json.loads((EPISODIO / "meta.json").read_text(encoding="utf-8"))
    for k in ("floor_plan", "zone_map"):
        meta[k] = np.load(KIT_SCENARIOS / "building_train_7" / "atlanta_8" / f"{k}.npy")
    obs = np.load(EPISODIO / "obs.npy", mmap_mode="r")
    pol = PoliticaV2(meta, None, VARIANTES[variante])
    encendida = 0
    for t in range(0, 2 * 288):
        a = pol.get_action(obs[t])
        c, d = a["continuous_action"], a["discrete_action"]
        assert c.dtype == np.float32 and c.shape == (meta["n_continuous_action"],)
        assert np.isfinite(c).all() and np.abs(c).max() <= 1.0
        assert d.dtype == np.int32 and set(np.unique(d)) <= {0, 1}
        encendida += int(d.any())
    assert 0 < encendida < 2 * 288
