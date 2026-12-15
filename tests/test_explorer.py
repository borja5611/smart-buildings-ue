"""Pruebas puras del explorador y de la comprobación de alineación."""

import numpy as np
import pytest
from helpers import meta_sintetico, obs_sintetica

from sbue.explorer import ExplorerPolicy, ExplorerV1Policy, explorer_seed
from sbue.obsmap import ObsMap
from sbue.recorder import comprobar_alineacion, meta_serializable


class Falsa:
    """Acción constante: así toda variación viene de las perturbaciones."""

    def get_action(self, obs):
        return {"continuous_action": np.full(14, 0.5, dtype=np.float32),
                "discrete_action": np.array([1, 0, 1], dtype=np.int32)}


def rollout(pasos=60, **kw):
    meta = meta_sintetico()
    pol, obs = ExplorerPolicy(meta, None, base=Falsa(), **kw), obs_sintetica(meta)
    acc = [pol.get_action(obs) for _ in range(pasos)]
    return (np.stack([a["continuous_action"] for a in acc]),
            np.stack([a["discrete_action"] for a in acc]))


def test_perturbaciones_acotadas():
    c, d = rollout(600)
    om = ObsMap(meta_sintetico())
    assert (np.abs(c) <= 1).all() and (d == [1, 0, 1]).all()
    delta = c - 0.5
    assert 0.2 < np.abs(delta[:, [a.act_temp for a in om.ahus]]).max() <= 0.4 + 1e-6
    assert np.abs(delta[:, om.zone_array("act_damper")]).max() <= 0.3 + 1e-6
    assert np.abs(delta[:, om.water_temp]).max() <= 0.3 + 1e-6
    reheat = c[::12, om.zone_array("act_reheat")]
    assert set(np.unique(reheat)) == {-0.5, 0.5}
    assert 0.02 < (reheat == -0.5).mean() < 0.25
    fijas = [a.act_pressure for a in om.ahus] + [a.act_recirc for a in om.ahus] + [om.water_pressure]
    assert (delta[:, fijas] == 0).all()


def test_se_mantienen_12_pasos():
    c, _ = rollout(48)
    bloques = c.reshape(4, 12, -1)
    assert (bloques == bloques[:, :1]).all()
    assert not np.array_equal(bloques[0, 0], bloques[1, 0])


def test_reproducible_por_escenario():
    esc = {"building": "building_train_8", "weather": "atlanta_1"}
    a, b = rollout(**esc)[0], rollout(**esc)[0]
    otro = rollout(building="building_train_8", weather="phoenix_4")[0]
    np.testing.assert_array_equal(a, b)
    assert not np.array_equal(a, otro)
    assert explorer_seed(None, None) == 42


def test_explorer_v1_perturba_tambien_marcha_y_presion():
    meta = meta_sintetico()
    om = ObsMap(meta)
    esc = {"building": "building_train_8", "weather": "atlanta_1", "base": Falsa()}
    pol, obs = ExplorerV1Policy(meta, None, **esc), obs_sintetica(meta)
    acc = [pol.get_action(obs) for _ in range(2400)]
    c = np.stack([a["continuous_action"] for a in acc])
    d = np.stack([a["discrete_action"] for a in acc])
    assert (np.abs(c) <= 1).all() and set(np.unique(d)) == {0, 1}
    assert (d[:, om.water_run] == 1).all()  # la bomba no se toca
    assert 0.03 < (d[:, : om.K] != [1, 0]).mean() < 0.2
    assert np.ptp(c[:, [a.act_pressure for a in om.ahus]]) > 0.5
    assert pol.seed != ExplorerPolicy(meta, None, **esc).seed
    bloques = d.reshape(-1, 12, d.shape[1])
    assert (bloques == bloques[:, :1]).all()


def test_explorer_v1_envuelve_a_v1():
    meta = meta_sintetico()
    a = ExplorerV1Policy(meta, None).get_action(obs_sintetica(meta))
    assert a["continuous_action"].dtype == np.float32 and a["discrete_action"].dtype == np.int32


def test_alineacion_une_por_vav():
    meta = meta_sintetico()
    om = ObsMap(meta)
    obs = np.stack([obs_sintetica(meta, {"VAV_1": 290 + t, "VAV_10": 295, "VAV_2": 300 - t})
                    for t in range(4)])
    orden = ["VAV_2", "VAV_1", "VAV_10"]  # otro orden que la observación
    tracker = np.array([[300 - t, 290 + t, 295] for t in range(1, 4)], dtype=float)
    assert comprobar_alineacion(obs, tracker, orden, om) < 1e-4
    assert comprobar_alineacion(obs, tracker[::-1], orden, om) > 0.5
    with pytest.raises(ValueError):
        comprobar_alineacion(obs, tracker, ["VAV_2", "VAV_1", "VAV_3"], om)


def test_meta_serializable():
    meta = meta_sintetico() | {"holidays": {7, 1}, "floor_plan": np.zeros(3), "x": np.int64(3)}
    m = meta_serializable(meta)
    assert "floor_plan" not in m and m["holidays"] == [1, 7] and m["x"] == 3
