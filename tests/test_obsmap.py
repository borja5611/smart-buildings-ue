"""Pruebas de ObsMap: puras (metadatos sintéticos) y con simulador (6 edificios)."""

import numpy as np
import pytest
from helpers import meta_sintetico, obs_sintetica

from sbue.obsmap import ObsMap

# edificio: (clima, K, V, nº de observaciones, continuas, discretas)
EDIFICIOS = {
    "building_train_1": ("atlanta_2", 4, 39, 352, 92, 5),
    "building_train_2": ("atlanta_3", 9, 85, 703, 199, 10),
    "building_train_4": ("atlanta_5", 6, 54, 472, 128, 7),
    "building_train_5": ("atlanta_6", 8, 79, 652, 184, 9),
    "building_train_7": ("atlanta_8", 4, 36, 334, 86, 5),
    "building_train_8": ("atlanta_1", 3, 30, 283, 71, 4),
}


def test_indices_por_nombre():
    meta = meta_sintetico()
    om = ObsMap(meta)
    assert om.zone_ids == ["VAV_1", "VAV_10", "VAV_2"]
    assert (om.K, om.V) == (2, 3)
    z = om.zones[2]
    assert (z.ahu_id, z.ahu_pos, z.room_id) == ("ahu_2", 1, "room_2")
    assert om.names[z.obs_heat_sp] == "VAV_2_zone_air_heating_temperature_setpoint_sensor"
    assert om.names[z.obs_cool_sp] == "VAV_2_zone_air_cooling_temperature_setpoint_sensor"
    assert (z.act_damper, z.act_reheat) == (12, 13)
    assert om.ahus[0].vavs == ("VAV_1", "VAV_10")
    assert (om.ahus[1].act_temp, om.ahus[1].act_pressure, om.ahus[1].act_recirc) == (3, 4, 5)
    assert (om.water_temp, om.water_pressure, om.water_run) == (6, 7, 2)


def test_desnormalizacion():
    meta = meta_sintetico()
    om = ObsMap(meta)
    obs = obs_sintetica(meta, {"VAV_1": 290.0, "VAV_10": 295.0, "VAV_2": 301.5})
    np.testing.assert_allclose(om.zone_temps_K(obs), [290.0, 295.0, 301.5], atol=1e-4)
    assert om.zone_temps_K(np.stack([obs, obs])).shape == (2, 3)
    assert om.to_native("ahu_1_supply_air_temperature_setpoint", 0.0) == 295.0
    assert om.to_native("supply_water_temperature_setpoint", 1.0) == 350.0
    assert om.to_native("supply_air_damper_percentage_command", -0.8) == pytest.approx(0.1)


@pytest.mark.parametrize("hora", [0, 5.9, 6, 12, 18.5, 23.9])
@pytest.mark.parametrize("dia", [0, 3.5, 4.99, 5, 6.9])
def test_hora_y_dia(hora, dia):
    meta = meta_sintetico()
    om = ObsMap(meta)
    obs = obs_sintetica(meta, hora=hora, dia=dia)
    assert om.hour(obs) == int(hora)
    assert om.dow(obs) == int(dia)


def test_todas_las_horas_en_punto():
    meta = meta_sintetico()
    om = ObsMap(meta)
    m = np.stack([obs_sintetica(meta, hora=h) for h in range(24)])
    assert list(om.hour(m)) == list(range(24))


def test_error_claro_si_falta_un_campo():
    meta = meta_sintetico()
    i = meta["observation_field_names"].index("comfort_mode_soon")
    meta["observation_field_names"][i] = "otra_cosa"
    with pytest.raises(KeyError, match="comfort_mode_soon"):
        ObsMap(meta)


@pytest.mark.sim
@pytest.mark.parametrize("edificio", EDIFICIOS)
def test_edificios_reales(edificio):
    from sbue.kitenv import load_scenario

    clima, k, v, n_obs, n_cont, n_disc = EDIFICIOS[edificio]
    _, tracker, meta = load_scenario(edificio, clima)
    om = ObsMap(meta)
    assert (om.K, om.V, om.n_obs, om.n_cont, om.n_disc) == (k, v, n_obs, n_cont, n_disc)
    assert n_cont == 3 * k + 2 + 2 * v and n_disc == k + 1
    assert len(meta["pressure_indices"]) == k + 1
    assert meta["pressure_indices"][k] == meta["water_indices"][0] + 1
    assert sorted(x for a in om.ahus for x in a.vavs) == sorted(om.zone_ids)
    usados = [i for a in om.ahus for i in (a.act_temp, a.act_pressure, a.act_recirc)]
    usados += [om.water_temp, om.water_pressure]
    usados += [i for z in om.zones for i in (z.act_damper, z.act_reheat)]
    assert sorted(usados) == list(range(n_cont))
    tracker.reset()
    temps = om.zone_temps_K(tracker.last_obs)
    assert temps.shape == (v,) and ((temps > 280) & (temps < 310)).all()
