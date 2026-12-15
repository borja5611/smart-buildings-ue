"""Carga de escenarios igual que `evaluate.evaluate_policy_for_config`."""

import os

import yaml

from sbue.paths import KIT_SCENARIOS, REPO_ROOT


def list_scenarios() -> list[tuple[str, str]]:
    """Los 30 pares (edificio, clima) de training_set.yaml, en su orden."""
    ruta = REPO_ROOT / "smart_buildings" / "training_set.yaml"
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    return [(s["building"], s["weather"]) for s in datos["scenarios"]]


def parse_scenario(texto: str) -> tuple[str, str]:
    """Convierte 'edificio/clima' en un par y comprueba que existe."""
    par = tuple(texto.split("/"))
    if par not in list_scenarios():
        raise ValueError(f"Escenario desconocido: {texto}")
    return par


def load_scenario(building: str, weather: str):
    """Devuelve (env, tracker, meta) listos para `tracker.reset()`.

    Los config.gin usan rutas relativas a la raíz del repo, así que se cambia el
    directorio de trabajo a ella. `capture_snapshots=False` es obligatorio: con
    True la memoria crece decenas de GB en 30 días.
    """
    from smart_buildings.evaluate import create_building_meta_data, load_hybrid_environment
    from smart_buildings.smart_control.utils.scenario_generator import SimulationTracker

    os.chdir(REPO_ROOT)
    scenario_dir = KIT_SCENARIOS / building / weather
    env = load_hybrid_environment(scenario_dir / "config.gin")
    tracker = SimulationTracker(env, vmin=280, vmax=310, capture_snapshots=False)
    env.metrics_path = None
    env._occupancy_normalization_constant = 125.0  # igual que evaluate.py
    meta = create_building_meta_data(env, scenario_dir)
    return env, tracker, meta
