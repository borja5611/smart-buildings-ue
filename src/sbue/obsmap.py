"""Mapa de observaciones y acciones de un edificio, construido por nombres.

Ningún índice está escrito a mano: todo sale de los metadatos, de modo que el
mismo código sirve para edificios de cualquier tamaño.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np

DAMPER = "supply_air_damper_percentage_command"
REHEAT = "reheat_valve_percentage_command"
OUTSIDE_FIELD = "ahs_ahu_1_outside_air_temperature_sensor"
BUILDING_FIELDS = (
    "comfort_mode_now", "comfort_mode_soon", "num_occupants", OUTSIDE_FIELD,
    "hod_sin_000", "hod_cos_000", "dow_sin_000", "dow_cos_000",
)
# Margen para el redondeo de float32: a las 6:00 en punto el ángulo puede quedar
# en 5,9999999 h. Es muy inferior a un paso (5 min), así que no altera el resto.
_EPS = 1e-4


@dataclass(frozen=True)
class ZoneIdx:
    """Índices de una zona (caja VAV) y la climatizadora que la sirve."""

    vav_id: str
    room_id: str
    ahu_id: str
    ahu_pos: int
    obs_temp: int
    obs_heat_sp: int
    obs_cool_sp: int
    obs_damper: int
    obs_reheat: int
    obs_flow: int
    act_damper: int
    act_reheat: int


@dataclass(frozen=True)
class AhuIdx:
    """Índices de acción de una climatizadora y las cajas que sirve."""

    ahu_id: str
    pos: int
    act_temp: int
    act_pressure: int
    act_recirc: int
    disc_run: int
    vavs: tuple[str, ...]


class ObsMap:
    """Índices por nombre y conversiones a unidades físicas de un edificio."""

    def __init__(self, meta: Mapping[str, Any]) -> None:
        self.names = list(meta["observation_field_names"])
        self._pos = {n: i for i, n in enumerate(self.names)}
        self.n_obs = len(self.names)
        self.n_cont = int(meta["n_continuous_action"])
        self.n_disc = int(meta["n_discrete_action"])
        self.K = len(meta["temp_indices"])

        press = list(meta["pressure_indices"])
        if len(press) != self.K + 1:
            raise ValueError(f"pressure_indices tiene {len(press)} elementos; se esperaban "
                             f"{self.K + 1} (uno por AHU y el del agua caliente)")
        asignacion = meta["ahu_zone_assignments"]
        if len(asignacion) != self.K:
            raise ValueError(f"{len(asignacion)} AHU con zonas frente a {self.K} con acciones")

        zonas: dict[str, ZoneIdx] = {}
        self.ahus: list[AhuIdx] = []
        for i, (ahu_id, rooms) in enumerate(asignacion.items()):
            vavs = tuple(r.replace("room_", "VAV_") for r in rooms)
            self.ahus.append(AhuIdx(
                ahu_id, i, int(meta["temp_indices"][i]), int(press[i]),
                int(meta["recirculation_indices"][i]), i, vavs))
            for room, vav in zip(rooms, vavs):
                if vav in zonas:
                    raise ValueError(f"{vav} aparece en más de una AHU")
                if vav not in meta["zone_action_indices"]:
                    raise KeyError(f"{vav} no tiene índices de acción")
                acc = meta["zone_action_indices"][vav]
                zonas[vav] = ZoneIdx(
                    vav, room, ahu_id, i,
                    self.idx(f"{vav}_zone_air_temperature_sensor"),
                    self.idx(f"{vav}_zone_air_heating_temperature_setpoint_sensor"),
                    self.idx(f"{vav}_zone_air_cooling_temperature_setpoint_sensor"),
                    self.idx(f"{vav}_{DAMPER}"),
                    self.idx(f"{vav}_{REHEAT}"),
                    self.idx(f"{vav}_supply_air_flowrate_setpoint"),
                    int(acc[DAMPER]), int(acc[REHEAT]))

        # Orden de las zonas: el de zone_temp_indices (VAV_1, VAV_10, VAV_11…).
        sufijo = "_zone_air_temperature_sensor"
        self.zone_ids = [self.names[i].removesuffix(sufijo) for i in meta["zone_temp_indices"]]
        if set(self.zone_ids) != set(zonas):
            raise ValueError("Las zonas con sensor y las asignadas a una AHU no coinciden")
        self.zones = [zonas[v] for v in self.zone_ids]
        self.V = len(self.zones)

        self.water_temp = int(meta["water_indices"][0])
        self.water_pressure = int(press[self.K])
        self.water_run = self.K

        self.building = {f: self.idx(f) for f in BUILDING_FIELDS}
        norm = meta["observation_normalization_metadata"]["zone_air_temperature_sensor"]
        self.temp_mean = float(norm["sample_mean"])
        self.temp_std = float(norm["sample_std"])
        self._act_norm = meta["action_normalization_metadata"]

        self.i_temp = np.array([z.obs_temp for z in self.zones])

    def idx(self, campo: str) -> int:
        """Posición de un campo de la observación; error claro si no existe."""
        try:
            return self._pos[campo]
        except KeyError:
            raise KeyError(f"La observación no tiene el campo '{campo}'") from None

    def zone_array(self, atributo: str) -> np.ndarray:
        """Un índice por zona, en el orden de `zone_ids`."""
        return np.array([getattr(z, atributo) for z in self.zones])

    def zone_temps_K(self, obs: np.ndarray) -> np.ndarray:
        """Temperaturas de zona en kelvin. Admite una obs o una matriz (pasos, n_obs)."""
        return np.asarray(obs, dtype=np.float64)[..., self.i_temp] * self.temp_std + self.temp_mean

    def _ciclo(self, obs, sin: str, cos: str, periodo: int):
        o = np.asarray(obs, dtype=np.float64)
        theta = np.arctan2(o[..., self.building[sin]], o[..., self.building[cos]]) % (2 * np.pi)
        r = np.floor(periodo * theta / (2 * np.pi) + _EPS).astype(int) % periodo
        return int(r) if r.ndim == 0 else r

    def hour(self, obs):
        """Hora del día (0–23)."""
        return self._ciclo(obs, "hod_sin_000", "hod_cos_000", 24)

    def dow(self, obs):
        """Día de la semana (0–6); 0–4 son laborables."""
        return self._ciclo(obs, "dow_sin_000", "dow_cos_000", 7)

    def to_native(self, name: str, x):
        """Acción normalizada [-1, 1] → unidades físicas.

        `name` es el de la consigna tal como aparece en
        `action_normalization_metadata` (p. ej. 'ahu_1_supply_air_temperature_setpoint').
        """
        if name not in self._act_norm:
            raise KeyError(f"No hay normalización para la acción '{name}'")
        n = self._act_norm[name]
        lo, hi = n["min_native_value"], n["max_native_value"]
        a, b = n["min_normalized_value"], n["max_normalized_value"]
        return lo + (np.asarray(x, dtype=np.float64) - a) / (b - a) * (hi - lo)
