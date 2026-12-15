"""Metadatos sintéticos (2 AHU, 3 VAV) con los nombres reales de los campos."""

import numpy as np

AHU_ZONAS = {"ahu_1": ["room_1", "room_10"], "ahu_2": ["room_2"]}


def meta_sintetico() -> dict:
    """Imita `create_building_meta_data`, con el orden continuo entrelazado."""
    vavs = ["VAV_1", "VAV_10", "VAV_2"]
    campos_vav = [
        "reheat_valve_percentage_command", "supply_air_damper_percentage_command",
        "supply_air_flowrate_setpoint", "zone_air_cooling_temperature_setpoint_sensor",
        "zone_air_heating_temperature_setpoint_sensor", "zone_air_temperature_sensor",
    ]
    nombres = [f"{v}_{c}" for v in vavs for c in campos_vav]
    nombres += [f"ahs_{a}_outside_air_temperature_sensor" for a in AHU_ZONAS]
    nombres += [f"{p}_{t}_000" for p in ("hod", "dow") for t in ("sin", "cos")]
    nombres += ["comfort_mode_now", "comfort_mode_soon", "num_occupants"]

    def rango(lo, hi):
        return {"min_native_value": lo, "max_native_value": hi,
                "min_normalized_value": -1.0, "max_normalized_value": 1.0}

    normas = {"supply_water_temperature_setpoint": rango(310.0, 350.0),
              "differential_pressure_setpoint": rango(0.0, 20.0),
              "supply_air_damper_percentage_command": rango(0.0, 1.0),
              "reheat_valve_percentage_command": rango(0.0, 1.0)}
    for a in AHU_ZONAS:
        normas[f"{a}_supply_air_temperature_setpoint"] = rango(285.0, 305.0)
        normas[f"{a}_supply_air_static_pressure_setpoint"] = rango(0.0, 2000.0)
        normas[f"{a}_recirculation_percentage_command"] = rango(0.0, 1.0)

    return {
        "n_discrete_action": 3,
        "n_continuous_action": 14,
        "temp_indices": [0, 3],
        "pressure_indices": [1, 4, 7],
        "recirculation_indices": [2, 5],
        "water_indices": [6],
        "zone_action_indices": {
            v: {"supply_air_damper_percentage_command": 8 + 2 * i,
                "reheat_valve_percentage_command": 9 + 2 * i}
            for i, v in enumerate(vavs)},
        "zone_temp_indices": [i for i, n in enumerate(nombres) if "zone_air_temperature" in n],
        "observation_field_names": nombres,
        "ahu_zone_assignments": {a: list(z) for a, z in AHU_ZONAS.items()},
        "comfort_temp_window": (294.0, 297.0),
        "eco_temp_window": (289.0, 298.0),
        "morning_start_hour": 6,
        "evening_start_hour": 19,
        "num_floors": 1,
        "time_zone": "US/Pacific",
        "holidays": [],
        "floor_plan": None,
        "zone_map": None,
        "observation_normalization_metadata": {
            "zone_air_temperature_sensor": {
                "sample_mean": 295.0, "sample_variance": 25.0, "sample_std": 5.0}},
        "action_normalization_metadata": normas,
    }


def obs_sintetica(meta: dict, temps_K=295.5, banda=(289.0, 298.0), now=1, soon=1,
                  hora=10.0, dia=2.0) -> np.ndarray:
    """Observación coherente con `meta`. `temps_K`: un valor o {vav: valor}."""
    nombres = meta["observation_field_names"]
    norm = meta["observation_normalization_metadata"]["zone_air_temperature_sensor"]
    obs = np.zeros(len(nombres), dtype=np.float32)
    for i, n in enumerate(nombres):
        if n.endswith("_zone_air_temperature_sensor"):
            vav = n.removesuffix("_zone_air_temperature_sensor")
            t = temps_K.get(vav, 295.5) if isinstance(temps_K, dict) else temps_K
            obs[i] = (t - norm["sample_mean"]) / norm["sample_std"]
        elif n.endswith("_heating_temperature_setpoint_sensor"):
            obs[i] = banda[0]
        elif n.endswith("_cooling_temperature_setpoint_sensor"):
            obs[i] = banda[1]
        elif n.endswith("outside_air_temperature_sensor"):
            obs[i] = 280.0
        elif n.startswith("VAV_") and n.endswith("_percentage_command"):
            obs[i] = -0.8
    fijos = {
        "hod_sin_000": np.sin(2 * np.pi * hora / 24), "hod_cos_000": np.cos(2 * np.pi * hora / 24),
        "dow_sin_000": np.sin(2 * np.pi * dia / 7), "dow_cos_000": np.cos(2 * np.pi * dia / 7),
        "comfort_mode_now": now, "comfort_mode_soon": soon, "num_occupants": 12,
    }
    for campo, valor in fijos.items():
        obs[nombres.index(campo)] = valor
    return obs
