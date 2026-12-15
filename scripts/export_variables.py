#!/usr/bin/env python3
"""Exporta el catálogo de variables y el mapa zona↔equipo de los 6 edificios."""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sbue.kitenv import list_scenarios, load_scenario
from sbue.obsmap import DAMPER, REHEAT, ObsMap
from sbue.paths import METRICS
from sbue.recorder import meta_serializable
from sbue.registry import append_row, contexto, iniciar_log, write_csv

RAW = "sin verificar: se conserva en obs.npy y no se usa como feature"
K_A_C = "K − 273,15"
MITAD = "(x + 1) / 2"
# (patrón, nivel, escala, unidades, cómo obtener unidades físicas, en el dataset, columna)
OBSERVACIONES = [
    ("VAV_<n>_zone_air_temperature_sensor", "zona", "normalizada", "K", "x·5 + 295", "sí", "zone_temp_c"),
    ("VAV_<n>_zone_air_heating_temperature_setpoint_sensor", "zona", "sin normalizar", "K", K_A_C, "sí", "band_low_c"),
    ("VAV_<n>_zone_air_cooling_temperature_setpoint_sensor", "zona", "sin normalizar", "K", K_A_C, "sí", "band_high_c"),
    ("VAV_<n>_supply_air_damper_percentage_command", "zona", "normalizada [-1, 1]", "fracción", MITAD, "sí", "damper_obs_frac"),
    ("VAV_<n>_reheat_valve_percentage_command", "zona", "normalizada [-1, 1]", "fracción", MITAD, "sí", "reheat_obs_frac"),
    ("VAV_<n>_supply_air_flowrate_setpoint", "zona", "sin verificar", "", RAW, "no", "supply_air_flowrate_setpoint_raw"),
    ("ahs_ahu_<k>_outside_air_temperature_sensor", "AHU", "sin normalizar", "K", K_A_C + " (se usa la de ahu_1)", "sí", "outside_temp_c"),
    ("ahs_ahu_<k>_supply_air_temperature_sensor", "AHU", "sin normalizar", "K", K_A_C, "no", ""),
    ("ahs_ahu_<k>_supply_air_temperature_setpoint", "AHU", "sin normalizar", "K", K_A_C, "no", ""),
    ("ahs_ahu_<k>_recirculation_percentage_command", "AHU", "fracción sin normalizar", "fracción", "directo", "no", ""),
    ("ahs_ahu_<k>_supervisor_run_command", "AHU", "sin verificar", "", RAW, "no", "supervisor_run_command_raw"),
    ("ahs_ahu_<k>_<resto>", "AHU", "sin verificar", "", RAW, "no", "<resto>_raw"),
    ("hws_supply_water_temperature_sensor", "agua caliente", "sin normalizar", "K", K_A_C, "no", ""),
    ("hws_supply_water_temperature_setpoint", "agua caliente", "sin normalizar", "K", K_A_C, "no", ""),
    ("hws_<resto>", "agua caliente", "sin verificar", "", RAW, "no", "<resto>_raw"),
    ("hod_sin_<i>, hod_cos_<i>", "tiempo", "seno y coseno", "", "hora = floor(24·θ/2π), θ = atan2(hod_sin_000, hod_cos_000)", "sí", "hour"),
    ("dow_sin_<i>, dow_cos_<i>", "tiempo", "seno y coseno", "", "día = floor(7·θ/2π); 0–4 laborable", "sí", "dow"),
    ("comfort_mode_now", "edificio", "0/1", "", "directo", "sí", "comfort_now"),
    ("comfort_mode_soon", "edificio", "0/1", "", "directo (confort dentro de 60 min)", "sí", "comfort_soon"),
    ("num_occupants", "edificio", "recuento sin normalizar", "personas", "directo", "sí", "occupants"),
]


def a_regex(patron: str) -> re.Pattern:
    partes = []
    for p in patron.split(", "):
        p = re.escape(p)
        for marca, exp in (("<n>", r"\d+"), ("<k>", r"\d+"), ("<i>", r"\d{3}"), ("<resto>", r".+")):
            p = p.replace(re.escape(marca), exp)
        partes.append(p)
    return re.compile("|".join(partes))


def tabla_observaciones(nombres: list[str]) -> list[dict]:
    """Una fila por patrón; los '<resto>' se despliegan. Falla si sobra algún campo."""
    cols = ("campo_patron", "nivel", "escala", "unidades", "como_desnormalizar",
            "se_usa_en_dataset", "nombre_columna_dataset")
    regex = [(a_regex(f[0]), f) for f in OBSERVACIONES]
    vistos: dict[str, dict] = {}
    for n in nombres:
        for rx, f in regex:
            if not rx.fullmatch(n):
                continue
            fila = dict(zip(cols, f))
            if "<resto>" in f[0]:
                patron = re.sub(r"^ahs_ahu_\d+_", "ahs_ahu_<k>_", n)
                resto = patron.removeprefix(f[0].replace("<resto>", ""))
                fila |= {"campo_patron": patron, "nombre_columna_dataset": f"{resto}_raw"}
            vistos.setdefault(fila["campo_patron"], fila)
            break
        else:
            raise ValueError(f"Campo de observación sin catalogar: {n}")
    return list(vistos.values())


def tabla_acciones(om: ObsMap) -> list[dict]:
    def rango(nombre):
        return f"[{float(om.to_native(nombre, -1)):g}, {float(om.to_native(nombre, 1)):g}]"

    a = om.ahus[0].ahu_id
    filas = [
        ("temperatura de impulsión de AHU", "AHU", rango(f"{a}_supply_air_temperature_setpoint"), "K", 'meta["temp_indices"]', "La AHU solo enfría: impulsión = min(aire mezclado, consigna)"),
        ("presión estática de AHU", "AHU", rango(f"{a}_supply_air_static_pressure_setpoint"), "Pa", 'meta["pressure_indices"][:K]', "Mínimo de 200 Pa en marcha"),
        ("recirculación de AHU", "AHU", rango(f"{a}_recirculation_percentage_command"), "fracción", 'meta["recirculation_indices"]', "Tope del 70 %"),
        ("temperatura del agua caliente", "agua caliente", rango("supply_water_temperature_setpoint"), "K", 'meta["water_indices"][0]', ""),
        ("presión diferencial del agua", "agua caliente", rango("differential_pressure_setpoint"), "sin verificar", 'meta["pressure_indices"][K]', "Es el último elemento de pressure_indices"),
        ("compuerta de VAV", "zona", rango(DAMPER), "fracción", f'meta["zone_action_indices"][vav]["{DAMPER}"]', "Suelo del 10 %"),
        ("válvula de recalentamiento de VAV", "zona", rango(REHEAT), "fracción", f'meta["zone_action_indices"][vav]["{REHEAT}"]', "Única fuente de calor"),
        ("marcha de AHU (discreta)", "AHU", "{0, 1}", "", "posiciones 0..K-1 de discrete_action", "En el orden de ahu_zone_assignments"),
        ("bomba de agua caliente (discreta)", "agua caliente", "{0, 1}", "", "posición K de discrete_action", ""),
    ]
    cols = ("accion", "nivel", "rango_nativo", "unidades", "indice_desde", "nota")
    return [dict(zip(cols, f)) for f in filas]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--log-dir")
    args = ap.parse_args()
    iniciar_log("export_variables", args.log_dir)

    primeros: dict[str, str] = {}
    for b, w in list_scenarios():
        primeros.setdefault(b, w)
    edificios, nombres = [], {}
    for b, w in primeros.items():
        _, _, meta = load_scenario(b, w)
        om = ObsMap(meta)
        nombres |= dict.fromkeys(om.names)
        write_csv(METRICS / f"zona_equipo_{b}.csv", [
            {"vav_id": z.vav_id, "room_id": z.room_id, "ahu_id": z.ahu_id, "ahu_pos": z.ahu_pos,
             "obs_idx_temp": z.obs_temp, "act_idx_damper": z.act_damper,
             "act_idx_reheat": z.act_reheat} for z in om.zones])
        m = meta_serializable(meta)
        edificios.append({
            "edificio": b, "K": om.K, "V": om.V, "n_obs": om.n_obs, "n_cont": om.n_cont,
            "n_disc": om.n_disc, "comfort_temp_window": tuple(m["comfort_temp_window"]),
            "eco_temp_window": tuple(m["eco_temp_window"]),
            "morning_start_hour": m["morning_start_hour"],
            "evening_start_hour": m["evening_start_hour"],
            "num_floors": m["num_floors"], "time_zone": m["time_zone"]})
        if b == "building_train_8":
            write_csv(METRICS / "variables_accion.csv", tabla_acciones(om))
            fixture = ROOT / "tests" / "fixtures" / f"meta_{b}.json"
            fixture.parent.mkdir(parents=True, exist_ok=True)
            fixture.write_text(json.dumps(m, indent=1), encoding="utf-8")
        print(f"{b}: K={om.K}, V={om.V}, n_obs={om.n_obs}")
    write_csv(METRICS / "variables_observacion.csv", tabla_observaciones(list(nombres)))
    append_row(METRICS / "export_variables.csv", {**contexto(), "edificios": len(edificios)})
    # El último: es la señal de trabajo hecho.
    write_csv(METRICS / "edificios.csv", edificios)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
