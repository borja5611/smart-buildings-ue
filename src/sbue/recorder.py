"""Registrador de episodios: observación completa, acción y salida del tracker.

`evaluate.py` no guarda ni la observación ni las acciones, y sin ellas no hay
dataset. La fila t de todo lo que se escribe aquí corresponde a (obs_t, acción_t,
recompensa_t) y obs[t+1] es el estado siguiente. Ojo: el `timestamp` del tracker
se toma al acabar el paso, así que el de la fila t es la hora de obs_{t+1}.
"""

import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

from sbue.kitenv import load_scenario
from sbue.obsmap import ObsMap
from sbue.paths import REPO_ROOT
from sbue.registry import ahora, kit_commit, ram_pico_mb, repo_commit

ALIGN_TOL_K = 1e-4
META_EXCLUIDA = ("floor_plan", "zone_map")


def _a_json(x):
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, np.generic):
        return x.item()
    if isinstance(x, (set, frozenset)):
        return sorted(x)
    if hasattr(x, "keys"):
        return {str(k): x[k] for k in x.keys()}
    if hasattr(x, "__iter__"):
        return list(x)
    return str(x)


def meta_serializable(meta: dict) -> dict:
    """Los metadatos sin los planos, convertidos a tipos de JSON."""
    limpio = {k: v for k, v in meta.items() if k not in META_EXCLUIDA}
    return json.loads(json.dumps(limpio, default=_a_json))


def crear_politica(clave_o_clase, meta, spec, building: str, weather: str):
    """Devuelve (nombre en el dataset, política). 'v1' es `transfer`."""
    from smart_buildings.evaluate import POLICY_MAP, initialize_policy

    from sbue.explorer import ExplorerPolicy, ExplorerV1Policy

    if clave_o_clase in ("explorer", ExplorerPolicy):
        return "explorer", ExplorerPolicy(meta, spec, building, weather)
    if clave_o_clase in ("explorer_v1", ExplorerV1Policy):
        return "explorer_v1", ExplorerV1Policy(meta, spec, building, weather)
    if isinstance(clave_o_clase, str) and clave_o_clase.startswith("v2"):
        from sbue.policy_v2 import VARIANTES, PoliticaV2

        return clave_o_clase, PoliticaV2(meta, spec, VARIANTES[clave_o_clase])
    if isinstance(clave_o_clase, str) and clave_o_clase.startswith("v3"):
        from sbue.policy_v3 import PolicyV3, config_for

        return clave_o_clase, PolicyV3(meta, spec, config_for(clave_o_clase, building))
    if isinstance(clave_o_clase, str):
        clase = POLICY_MAP["transfer" if clave_o_clase == "v1" else clave_o_clase]
        return clave_o_clase, initialize_policy(clase, meta, spec)
    pol = initialize_policy(clave_o_clase, meta, spec)
    return str(getattr(pol, "name", clave_o_clase.__name__)), pol


def comprobar_alineacion(obs: np.ndarray, zone_temps: np.ndarray, orden: list[str],
                         om: ObsMap) -> float:
    """Diferencia máxima (K) entre obs_{t+1} y la fila t del tracker, unidas por VAV."""
    if sorted(orden) != sorted(om.zone_ids):
        raise ValueError("Las VAV del tracker y las de la observación no coinciden")
    cols = [orden.index(v) for v in om.zone_ids]
    return float(np.abs(om.zone_temps_K(obs[1:]) - zone_temps[:, cols]).max())


def record_episode(building: str, weather: str, policy_key_or_class, steps: int,
                   out_dir: Path, seed: int | None = None) -> dict:
    """Ejecuta un episodio, lo comprueba y lo guarda. Devuelve su meta.json."""
    from smart_buildings.evaluate import validate_action

    env, tracker, meta = load_scenario(building, weather)
    spec = env.action_spec()
    om = ObsMap(meta)
    nombre, pol = crear_politica(policy_key_or_class, meta, spec, building, weather)
    if seed is not None and hasattr(pol, "rng"):
        pol.seed, pol.rng = seed, np.random.default_rng(seed)

    tracker.reset()
    obs = tracker.last_obs
    m_obs = np.empty((steps + 1, om.n_obs), dtype=np.float32)
    m_cont = np.empty((steps, om.n_cont), dtype=np.float32)
    m_disc = np.empty((steps, om.n_disc), dtype=np.int8)
    t0 = time.perf_counter()
    for t in range(steps):
        accion = validate_action(pol.get_action(obs), spec)
        m_obs[t], m_cont[t], m_disc[t] = obs, accion["continuous_action"], accion["discrete_action"]
        obs, _, terminated, truncated, _ = tracker.step(accion)
        if (terminated or truncated) and t < steps - 1:
            raise RuntimeError(f"El episodio terminó en el paso {t + 1} de {steps}")
    m_obs[steps] = obs
    s_paso = (time.perf_counter() - t0) / steps

    ids = [str(a.device_id()) for a in tracker.ahus]
    if ids != [a.ahu_id for a in om.ahus]:
        raise ValueError(f"Orden de AHU distinto: tracker {ids}")
    assert list(tracker.zone_ids) == om.zone_ids, "Orden de VAV distinto al de zone_temp_indices"
    longitudes = {len(x) for x in (tracker.rewards, tracker.reward_components,
                                   tracker.zone_temps, tracker.ahu_log, tracker.timestamps)}
    if longitudes != {steps}:
        raise ValueError(f"Longitudes incoherentes en el tracker: {longitudes}")

    tabla = pd.DataFrame(tracker.reward_components)
    tabla.insert(1, "reward", np.asarray(tracker.rewards, dtype=np.float64))
    tabla["outside_air"] = [f["outside_air"] for f in tracker.ahu_log]
    tabla["recirculation_temp"] = [f["recirculation_temp"] for f in tracker.ahu_log]
    for campo, col in (("ahu_supply_temps", "ahu_supply_temp"), ("ahu_run_cmds", "ahu_run_cmd"),
                       ("ahu_flow_rates", "ahu_flow_rate")):
        valores = np.array([f[campo] for f in tracker.ahu_log], dtype=np.float64)
        for i, a in enumerate(ids):
            tabla[f"{col}_{a.removeprefix('ahu_')}"] = valores[:, i]

    for etiqueta, m in (("obs", m_obs), ("acciones", m_cont),
                        ("tracker", tabla.drop(columns="timestamp").to_numpy(dtype=np.float64))):
        if not np.isfinite(m).all():
            raise ValueError(f"Hay valores no finitos en {etiqueta}")
    desvio = comprobar_alineacion(m_obs, np.asarray(tracker.zone_temps), list(tracker.zone_ids), om)
    if desvio >= ALIGN_TOL_K:
        raise ValueError(f"Desalineación de {desvio:.2e} K entre obs y tracker")

    destino = Path(out_dir) / building / weather / nombre
    if not destino.is_absolute():
        destino = REPO_ROOT / destino
    destino.mkdir(parents=True, exist_ok=True)
    np.save(destino / "obs.npy", m_obs)
    np.save(destino / "act_cont.npy", m_cont)
    np.save(destino / "act_disc.npy", m_disc)
    tabla.to_parquet(destino / "tracker.parquet", compression="zstd", index=False)
    info = {
        **meta_serializable(meta),
        "building": building, "weather": weather, "policy": nombre, "steps": steps,
        "seed": getattr(pol, "seed", None), "seconds_per_step": s_paso,
        "total_reward": float(np.sum(tracker.rewards)), "max_misalignment_K": desvio,
        "ram_pico_mb": ram_pico_mb(), "fecha": ahora(),
        "repo_commit": repo_commit(), "kit_commit": kit_commit(),
    }
    # meta.json se escribe el último y de golpe: es la señal de episodio completo.
    tmp = destino / "meta.json.tmp"
    tmp.write_text(json.dumps(info, indent=1), encoding="utf-8")
    os.replace(tmp, destino / "meta.json")
    return info
