"""Pruebas de la política v1: casos sintéticos (puros) y edificios reales (sim)."""

import copy
import json
import time
from pathlib import Path

import numpy as np
import pytest
from helpers import meta_sintetico, obs_sintetica

from smart_buildings.baselines.transfer_policy import TransferPolicy
from smart_buildings.baselines.transfer_policy_original import TransferPolicy as Original

META_REAL = Path(__file__).parent / "fixtures" / "meta_building_train_8.json"
EDIFICIOS = ("building_train_1/atlanta_2", "building_train_2/atlanta_3",
             "building_train_4/atlanta_5", "building_train_5/atlanta_6",
             "building_train_7/atlanta_8", "building_train_8/atlanta_1")


@pytest.fixture(params=["sintetico", "real"])
def meta(request):
    """El meta sintético y, cuando M1 lo haya exportado, el de building_train_8."""
    if request.param == "sintetico":
        return meta_sintetico()
    if not META_REAL.exists():
        pytest.skip("El fixture real lo genera M1-03")
    return json.loads(META_REAL.read_text(encoding="utf-8"))


def accion(meta, **kw):
    a = TransferPolicy(meta, None).get_action(obs_sintetica(meta, **kw))
    return a["continuous_action"], a["discrete_action"]


def indices(meta, vav):
    z = meta["zone_action_indices"][vav]
    return z["supply_air_damper_percentage_command"], z["reheat_valve_percentage_command"]


def ahu_de(meta, vav):
    room = vav.replace("VAV_", "room_")
    return next(i for i, r in enumerate(meta["ahu_zone_assignments"].values()) if room in r)


def comprobar_forma(a, n_cont, n_disc):
    c, d = a["continuous_action"], a["discrete_action"]
    assert c.shape == (n_cont,) and c.dtype == np.float32
    assert d.shape == (n_disc,) and d.dtype == np.int32
    assert (np.abs(c) <= 1).all() and set(np.unique(d)) <= {0, 1}


def test_todo_en_banda_todo_apagado(meta):
    c, d = accion(meta, temps_K=295.5)
    k = len(meta["temp_indices"])
    assert not d.any()
    for vav in meta["zone_action_indices"]:
        damper, reheat = indices(meta, vav)
        assert c[damper] == -1 and c[reheat] == -1
    assert (c[meta["temp_indices"]] == -1).all()
    assert (c[meta["pressure_indices"]] == -1).all()
    assert (c[meta["recirculation_indices"]] == 1).all()
    assert c[meta["water_indices"][0]] == -1 and len(d) == k + 1


def test_zona_fria(meta):
    c, d = accion(meta, temps_K={"VAV_1": 285.0})
    damper, reheat = indices(meta, "VAV_1")
    k = len(meta["temp_indices"])
    assert c[damper] == 1 and c[reheat] == 1
    assert d[k] == 1 and c[meta["water_indices"][0]] == 1 and c[meta["pressure_indices"][k]] == 1


def test_zona_caliente(meta):
    c, d = accion(meta, temps_K={"VAV_1": 302.0})
    a = ahu_de(meta, "VAV_1")
    assert d[a] == 1 and c[meta["temp_indices"][a]] < 0
    assert c[indices(meta, "VAV_1")[1]] == -1


def test_valores_intermedios():
    """Una zona 1 K por debajo y otra en banda en la misma AHU."""
    c, d = accion(meta_sintetico(), temps_K={"VAV_1": 293.0})
    # error medio -0,5 K → u = 0,25; presión 2·0,25-1; agua a medias; compuerta a medias
    np.testing.assert_allclose(c[[0, 1, 2, 6, 7, 8, 9]], [0.25, -0.5, 1, 0, 1, 0, 1], atol=1e-5)
    assert list(d) == [1, 0, 1]


def test_errores_que_se_cancelan():
    m = meta_sintetico()
    m["observation_normalization_metadata"]["zone_air_temperature_sensor"].update(
        sample_mean=295.5, sample_std=1.0)
    # Desviaciones simétricas exactas de la banda (294, 297): ±1,5 K de error.
    c, d = accion(m, temps_K={"VAV_1": 292.5, "VAV_10": 298.5})
    assert d[0] == 1 and c[0] == 0.75  # manda el primero de los dos: la zona fría


def test_de_noche_se_deja_enfriar_pero_no_calentar():
    m = meta_sintetico()
    _, d = accion(m, temps_K=290.0, now=0, soon=0)  # dentro de (289, 298)
    assert not d.any()
    _, d = accion(m, temps_K=297.5, now=0, soon=0)  # bajo 298, pero sobre el tope de confort
    assert d[:2].all()
    _, d = accion(m, temps_K=290.0, now=0, soon=1)  # el confort empieza pronto
    assert d.all()


def test_no_depende_del_orden_de_los_indices():
    """Se intercambian dos zonas en el vector de acción y la decisión las sigue."""
    m = meta_sintetico()
    m2 = copy.deepcopy(m)
    z = m2["zone_action_indices"]
    z["VAV_1"], z["VAV_2"] = z["VAV_2"], z["VAV_1"]
    c, _ = accion(m, temps_K={"VAV_1": 285.0})
    c2, _ = accion(m2, temps_K={"VAV_1": 285.0})
    assert c[9] == 1 and c2[13] == 1 and c2[9] == -1


def test_rapidez_y_forma(meta):
    pol, obs = TransferPolicy(meta, None), obs_sintetica(meta, temps_K=285.0)
    comprobar_forma(pol.get_action(obs), meta["n_continuous_action"], meta["n_discrete_action"])
    t0 = time.perf_counter()
    for _ in range(50):
        pol.get_action(obs)
    assert (time.perf_counter() - t0) / 50 < 0.005


def test_original_intacta(meta):
    a = Original(meta, None).get_action(obs_sintetica(meta))
    assert not a["continuous_action"].any() and not a["discrete_action"].any()


@pytest.mark.sim
@pytest.mark.parametrize("escenario", EDIFICIOS)
def test_edificios_reales(escenario):
    from sbue.kitenv import load_scenario
    from smart_buildings.evaluate import validate_action

    env, tracker, meta = load_scenario(*escenario.split("/"))
    spec = env.action_spec()
    tracker.reset()
    obs = tracker.last_obs
    pol = TransferPolicy(meta, spec)
    a = pol.get_action(obs)
    comprobar_forma(a, spec["continuous_action"].shape[0], spec["discrete_action"].shape[0])
    validate_action(a, spec)
    t0 = time.perf_counter()
    for _ in range(50):
        pol.get_action(obs)
    assert (time.perf_counter() - t0) / 50 < 0.005
    tracker.step(a)  # el entorno la acepta
    assert np.isfinite(tracker.rewards[-1])
