"""Carga de escenarios igual que `evaluate.evaluate_policy_for_config`."""

import os
from pathlib import Path

import yaml

from sbue.paths import EXTRA_SCENARIOS, KIT_SCENARIOS, REPO_ROOT


def list_scenarios() -> list[tuple[str, str]]:
    """Los 30 pares (edificio, clima) de training_set.yaml, en su orden."""
    ruta = REPO_ROOT / "smart_buildings" / "training_set.yaml"
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    return [(s["building"], s["weather"]) for s in datos["scenarios"]]


def scenario_path(building: str, weather: str) -> Path:
    """Carpeta del escenario: la del kit o, si no es suyo, la de los nuevos."""
    ruta = KIT_SCENARIOS / building / weather
    return ruta if ruta.exists() else EXTRA_SCENARIOS / building / weather


def comprobar_kit() -> None:
    """Con SBUE_KIT_DIR, exige que el simulador importado sea el de esa carpeta."""
    import smart_buildings.evaluate as kit

    if (pedido := os.environ.get("SBUE_KIT_DIR")) and not Path(
            kit.__file__).resolve().is_relative_to(Path(pedido).resolve()):
        raise RuntimeError(f"Se pidió el kit de {pedido} y se ha importado {kit.__file__}")


def parse_scenario(texto: str) -> tuple[str, str]:
    """Convierte 'edificio/clima' en un par y comprueba que existe."""
    par = tuple(texto.split("/"))
    if par not in list_scenarios() and not (len(par) == 2 and scenario_path(*par).exists()):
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

    comprobar_kit()
    os.chdir(REPO_ROOT)
    scenario_dir = scenario_path(building, weather)
    env = load_hybrid_environment(scenario_dir / "config.gin")
    tracker = SimulationTracker(env, vmin=280, vmax=310, capture_snapshots=False)
    env.metrics_path = None
    env._occupancy_normalization_constant = 125.0  # igual que evaluate.py
    meta = create_building_meta_data(env, scenario_dir)
    return env, tracker, meta


def simulate(building: str, weather: str, policy: str, steps: int, ver=lambda obs: obs):
    """Ejecuta una política de POLICY_MAP desde cero. Devuelve (tracker, s/paso).

    `ver` transforma lo que ve la política, sin tocar el simulador.
    """
    import time

    from smart_buildings.evaluate import POLICY_MAP, initialize_policy, validate_action

    env, tracker, meta = load_scenario(building, weather)
    spec = env.action_spec()
    pol = initialize_policy(POLICY_MAP[policy], meta, spec)
    tracker.reset()
    obs = tracker.last_obs
    t0 = time.perf_counter()
    for _ in range(steps):
        obs, _, terminated, truncated, _ = tracker.step(validate_action(pol.get_action(ver(obs)), spec))
        if terminated or truncated:
            break
    segundos = (time.perf_counter() - t0) / steps
    if len(tracker.rewards) != steps:
        raise RuntimeError(f"El episodio duró {len(tracker.rewards)} pasos, no {steps}")
    return tracker, segundos
