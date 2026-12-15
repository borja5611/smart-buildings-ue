"""Política exploradora: `pid_water` con perturbaciones aleatorias.

Con un solo controlador la acción es función del estado, y los datos no permiten
separar el efecto de la acción del efecto del estado. Las perturbaciones rompen
esa confusión. Se mantienen una hora para que la zona tenga tiempo de responder.
"""

import zlib

import numpy as np

from sbue.obsmap import ObsMap

HOLD_STEPS = 12
AHU_TEMP = 0.4
DAMPER = 0.3
REHEAT_FLIP_P = 0.1
WATER = 0.3


def explorer_seed(building: str | None, weather: str | None) -> int:
    """Semilla propia de cada escenario; 42 si no se conoce."""
    if not building or not weather:
        return 42
    return 42 + zlib.crc32(f"{building}/{weather}".encode()) % 10_000


class ExplorerPolicy:
    """Envuelve a `PIDWaterResetPolicy` (u otra `base`) y perturba sus consignas."""

    name = "explorer"

    def __init__(self, building_meta_data, action_spec, building=None, weather=None, base=None):
        if base is None:
            from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
            base = PIDWaterResetPolicy(building_meta_data, action_spec)
        self.base = base
        self.om = ObsMap(building_meta_data)
        self.seed = explorer_seed(building, weather)
        self.rng = np.random.default_rng(self.seed)
        self._i_ahu = np.array([a.act_temp for a in self.om.ahus])
        self._i_damper = self.om.zone_array("act_damper")
        self._i_reheat = self.om.zone_array("act_reheat")
        self._t = 0

    def _sample(self) -> None:
        self._d_ahu = self.rng.uniform(-AHU_TEMP, AHU_TEMP, self.om.K)
        self._d_damper = self.rng.uniform(-DAMPER, DAMPER, self.om.V)
        self._flip = self.rng.random(self.om.V) < REHEAT_FLIP_P
        self._d_water = self.rng.uniform(-WATER, WATER)

    def get_action(self, obs):
        if self._t % HOLD_STEPS == 0:
            self._sample()
        self._t += 1
        accion = self.base.get_action(obs)
        c = np.array(accion["continuous_action"], dtype=np.float32)
        c[self._i_ahu] += self._d_ahu
        c[self._i_damper] += self._d_damper
        c[self._i_reheat] = np.where(self._flip, -c[self._i_reheat], c[self._i_reheat])
        c[self.om.water_temp] += self._d_water
        return {"continuous_action": np.clip(c, -1.0, 1.0).astype(np.float32),
                "discrete_action": np.array(accion["discrete_action"], dtype=np.int32)}
