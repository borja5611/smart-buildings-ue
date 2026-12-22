"""Política v3: v2 con otra hora de arranque y otro mínimo nocturno.

Hereda de v2 todo lo demás (modelo térmico, retardo del sensor y búsqueda de la acción más
barata). Solo cambia dos cosas, cada una apagada por defecto:

- **Arranque.** v2 se prepara para abrir cuando faltan `R = 12 + 2·D` pasos o menos, con D el
  déficit medio en kelvin. v3 lo desplaza `k` pasos: se activa cuando faltan `R − k`. Con k > 0
  arranca más tarde. `k` se decide una vez al día, 48 pasos antes de abrir, con un modelo
  entrenado con resultados del simulador (`start_mode="learned"`).
- **Mínimo nocturno.** Temperatura a la que se protege el edificio vacío.

Sin configurar nada, v3 da exactamente las mismas acciones que v2.
"""

import json
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from sbue.paths import MODELS_V3
from sbue.policy_v2 import Parametros, PoliticaV2

T0_STEPS = 48          # la decisión se toma 4 h antes de abrir
TREND_STEPS = 36       # la tendencia exterior se mide en 3 h
STATE = ("D_calor", "D_frio", "D_media", "Text", "dText", "lunes", "geom", "R_v2")


@dataclass(frozen=True)
class ConfigV3:
    """Configuración de v3. Los valores por defecto reproducen v2."""

    start_mode: str = "v2"               # "v2", "shift" o "learned"
    start_shift: int = 0                 # k fijo, con start_mode="shift"
    night_floor_K: float = 285.0
    night_ceiling_K: float = 305.0
    learned_model_path: str | None = None
    schedule_override: dict | None = None  # día -> k; solo para el oráculo y el Montecarlo


class PolicyV3(PoliticaV2):
    """v2 con arranque desplazable y mínimo nocturno configurable."""

    name = "v3"

    def __init__(self, building_meta_data, action_spec=None, config: ConfigV3 | None = None,
                 params: Parametros | None = None, coef: np.ndarray | None = None) -> None:
        self.cfg = config or ConfigV3()
        if self.cfg.start_mode not in ("v2", "shift", "learned"):
            raise ValueError(f"start_mode desconocido: {self.cfg.start_mode}")
        self.start_model = None
        if self.cfg.start_mode == "learned":
            from sbue.start_model import StartModel

            self.start_model = StartModel.load(Path(self.cfg.learned_model_path))
        p = replace(params or Parametros(), noche_min=self.cfg.night_floor_K,
                    noche_max=self.cfg.night_ceiling_K)
        super().__init__(building_meta_data, action_spec, p, coef)
        from sbue.policy_v2 import geometria

        self.area = geometria(building_meta_data, self.om)[0]
        self.geom = float((1e3 / self.area).mean())

    def reset(self) -> None:
        super().reset()
        self.day = 0              # medianoches pasadas desde el principio
        self.last_hour = None
        self.last_dow = None
        self.prev_working = False  # ¿fue laborable el día anterior?
        self.ext_hist: tuple = ()
        self.k_today = 0
        self.morning = None       # estado de la última mañana decidida
        self.fallback = None      # motivo por el que se usó la regla de v2

    # --------------------------------------------------------------- arranque
    def morning_state(self, t: np.ndarray) -> dict[str, float]:
        """Variables con las que se decide el arranque, calculadas 48 pasos antes de abrir."""
        p = self.p
        hist = self.ext_hist
        return {
            "D_calor": float(np.maximum(self.lo + p.margen_frio - t, 0.0).max()),
            "D_frio": float(np.maximum(t - (self.hi - p.margen_calor), 0.0).max()),
            "D_media": float(np.average(np.maximum(np.maximum(
                self.lo + p.margen_frio - t, t - (self.hi - p.margen_calor)), 0.0),
                weights=self.area)),
            "Text": hist[-1],
            "dText": hist[-1] - hist[0],
            "lunes": float(not self.prev_working),
            "geom": self.geom,
            "R_v2": self._threshold(t),
        }

    def _threshold(self, t) -> float:
        """Antelación de la regla de v2, en pasos, con las temperaturas `t`."""
        out = np.maximum(self.lo - t, t - self.hi).mean()
        return self.p.antelacion + self.p.antelacion_K * max(out, 0.0)

    def _decide(self, t) -> int:
        self.morning = self.morning_state(t)
        self.fallback = None
        if self.cfg.schedule_override is not None:
            return int(self.cfg.schedule_override.get(self.day, 0))
        if self.cfg.start_mode == "shift":
            return self.cfg.start_shift
        if self.start_model is not None:
            k, self.fallback = self.start_model.decide(self.morning)
            return k
        return 0

    def _calendar(self, obs, hour: int) -> None:
        dow = self.om.dow(obs)
        if self.last_hour is not None and hour < self.last_hour:
            self.day += 1
            self.prev_working = self.last_dow < 5
        self.last_hour, self.last_dow = hour, dow
        self.ext_hist = (*self.ext_hist[-TREND_STEPS:], float(obs[self.i_ext]))

    def _banda(self, obs, t):
        # Igual que v2._banda, salvo el desplazamiento k en la regla de arranque.
        p = self.p
        now = obs[self.i_now] > 0.5
        # Mismo fallo que v2 (D69): siempre cierto, porque `num_occupants` no está normalizado.
        people = obs[self.i_occ] * 126.0 + 125.0 > 0.5
        if now:
            self.abierto = -1 if people or self.abierto < 0 else self.abierto + 1
        else:
            self.abierto = 0
        hour = self.om.hour(obs)
        self._calendar(obs, hour)
        active = now and (people or (hour < 12 and self.abierto < 24))
        left = self._faltan(obs, hour)
        if left > T0_STEPS:
            self.k_today = 0
        elif left == T0_STEPS:
            self.k_today = self._decide(t)
        active = active or left <= self._threshold(t) - self.k_today
        if active:
            return self.lo + p.margen_frio, self.hi - p.margen_calor, p.peso_confort
        return p.noche_min, p.noche_max, p.peso_noche


def config_for(variant: str, fold: str | None = None) -> ConfigV3:
    """Configuración de las variantes que se miden en el simulador.

    `models/v3/config.json` dice qué piezas se han elegido. `fold` es el grupo cuyo modelo se
    usa en "v3_fold": el entrenado sin ese grupo.
    """
    chosen = json.loads((MODELS_V3 / "config.json").read_text(encoding="utf-8"))
    floor = 285.0 if variant == "v3_start" else chosen["night_floor_K"]
    if variant == "v3_floor" or not chosen["learned_start"]:
        return ConfigV3(night_floor_K=floor)
    model = f"start_fold_{fold}.npz" if variant == "v3_fold" else "start_final.npz"
    return ConfigV3("learned", night_floor_K=floor, learned_model_path=str(MODELS_V3 / model))
