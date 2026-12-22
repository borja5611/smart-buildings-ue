"""Política v2: control predictivo con un modelo térmico ya entrenado.

Qué hace en cada paso (5 min), para cada climatizadora:

1. Estima la temperatura actual. El sensor de zona devuelve la del principio del paso
   anterior, así que la orden que se acaba de dar todavía no se ve. v2 la tiene en cuenta
   con el modelo; las reglas (v1 y los baselines) no, y por eso se pasan y oscilan.
2. Predice a qué temperatura quedará cada zona con cada combinación de presión, aire
   impulsado y recirculación, abriendo cada compuerta o batería solo lo necesario para
   que la zona entre en la banda.
3. Elige la combinación más barata según la propia puntuación del reto: confort (0,6),
   coste (0,2) y emisiones (0,2). Apagar es una opción más.

El modelo (`models/termico_v2.json`) da los coeficientes de cada zona a partir de su
superficie y su fachada, que se leen del plano. Un término de sesgo por zona corrige en
marcha lo que el modelo no sepa.
"""

import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from sbue import termico as tm
from sbue.gemelo import X_W, planta
from sbue.obsmap import OUTSIDE_FIELD, ObsMap
from sbue.paths import REPO_ROOT

MODELO = REPO_ROOT / "models" / "termico_v2.json"
_P = np.array([200.0, 350.0, 600.0, 1000.0, 2000.0])
_S = np.arange(285.0, 306.0, 2.5)
_R = np.array([0.0, 0.2, 0.4, 0.55, 0.7])
REJILLA = np.array([(p, s, r) for p in _P for s in _S for r in _R])


@dataclass(frozen=True)
class Parametros:
    """Lo que se ajusta. Las unidades son kelvin salvo que se diga otra cosa."""

    margen_frio: float = 0.3    # distancia que se guarda del límite inferior de la banda
    margen_calor: float = 0.3   # y del superior
    antelacion: float = 12.0    # pasos de 5 min antes de la apertura en que empieza a actuar…
    antelacion_K: float = 2.0   # …y pasos de más por cada K que falte para llegar a la banda
    noche_min: float = 285.0    # sin nadie, solo se actúa por debajo de esto…
    noche_max: float = 305.0    # …o por encima de esto
    sesgo: float = 0.3          # rapidez con la que se corrige el modelo (0 = nunca)
    peso_confort: float = 1.0   # 1 = el de la puntuación
    peso_noche: float = 0.3     # peso de la banda nocturna
    presion_agua: float = 10.0  # presión diferencial de la bomba, en bar (0–20)
    sin_retardo: bool = False   # ablación: cree que el sensor da la temperatura de ahora
    sin_plano: bool = False     # ablación: el mismo modelo medio para todas las zonas


# Variantes del bloque M6. Se comparan solo en los edificios de entrenamiento.
VARIANTES = {
    "v2": Parametros(),
    "v2_sin_retardo": Parametros(sin_retardo=True),
    "v2_sin_plano": Parametros(sin_plano=True),
    "v2_prudente": Parametros(margen_frio=0.6, margen_calor=0.6, noche_min=288.0),
    "v2_ajustada": Parametros(margen_frio=0.15, margen_calor=0.15),
    # Solo probada en el gemelo. Para lanzar una variante en el simulador: bloque M7 (jobs.py).
    "v2_arranque": Parametros(antelacion=24.0, antelacion_K=6.0),
}


def geometria(meta: Mapping[str, Any], om: ObsMap) -> tuple[np.ndarray, np.ndarray]:
    """(celdas de superficie, celdas pegadas a la fachada) de cada zona, según el plano."""
    import cv2

    from smart_buildings.smart_control.simulator import building_utils as bu

    salas, _, _, fuera, _ = bu.construct_building_data_types(
        np.asarray(meta["floor_plan"]), np.asarray(meta["zone_map"]))
    dist = cv2.distanceTransform((np.asarray(fuera) == 0).astype(np.uint8), cv2.DIST_L2, 3)
    area, borde = [], []
    for z in om.zones:
        q = np.asarray(salas[z.room_id])
        area.append(len(q))
        borde.append(int((dist[q[:, 0], q[:, 1]] < 6).sum()))
    return np.array(area, float), np.array(borde, float)


def variables(area: np.ndarray, borde: np.ndarray) -> np.ndarray:
    """Entradas del modelo: todo entra dividido por la superficie."""
    return np.column_stack([np.ones_like(area), 1e3 / area, borde / area])


class PoliticaV2:
    """Control predictivo de un paso con retardo de medida."""

    name = "v2"

    def __init__(self, building_meta_data, action_spec=None, parametros: Parametros | None = None,
                 coef: np.ndarray | None = None, modelo: Path = MODELO) -> None:
        self.p = parametros or Parametros()
        self.om = om = ObsMap(building_meta_data)
        if coef is None:
            m = json.loads(Path(modelo).read_text(encoding="utf-8"))
            coef = variables(*geometria(building_meta_data, om)) @ np.array(m["pesos"])
            if self.p.sin_plano:
                coef = np.tile(np.array(m["media"]), (om.V, 1))
        self.c = np.asarray(coef, float)
        self.kappa = np.maximum(self.c[:, 0], 0.3) * X_W
        self.lo, self.hi = (float(x) for x in building_meta_data["comfort_temp_window"])
        self.abre = int(building_meta_data["morning_start_hour"])
        self.i_tw = om.idx("hws_supply_water_temperature_sensor")
        b = om.building
        self.i_ext, self.i_now, self.i_occ = (
            b[OUTSIDE_FIELD], b["comfort_mode_now"], b["num_occupants"])
        pos = om.zone_array("ahu_pos")
        self.grupos = [np.flatnonzero(pos == a.pos) for a in om.ahus]
        # Puntos de puntuación por W, con precios y emisiones medios del kit.
        self.w_elec = 0.2 * 0.177 / (80 * 0.177 + 205 * 0.0262) / 1e3 / om.K
        self.w_elec += 0.2 * 0.097 / (80 * 0.097 + 205 * 0.181) / 1e3 / om.K
        self.w_gas = 0.2 * 0.0262 / (80 * 0.177 + 205 * 0.0262) / 1e3 / om.K
        self.w_gas += 0.2 * 0.181 / (80 * 0.097 + 205 * 0.181) / 1e3 / om.K
        self.reset()

    def reset(self) -> None:
        self.sesgo = np.zeros(self.om.V)
        self.s_ant = self.pred = self.acc = self.amb = None
        self.g = np.zeros(self.om.V)
        self.ts = np.zeros(self.om.V)
        self.minuto = 0      # pasos desde que cambió la hora (la obs. solo trae la hora)
        self.hora_ant = None
        self.abierto = 0

    # ------------------------------------------------------------------ modelo
    def _deriva(self, t, y, x, ext, conf):
        c = self.c
        return (t + c[:, 1] * y + c[:, 2] * x + c[:, 3] * (t - 295.0) + c[:, 4] * (ext - 295.0)
                + c[:, 5] + c[:, 6] * conf + self.sesgo)

    def _estado(self, s, ext, conf):
        """Temperatura estimada ahora y la que tendría cada zona sin aire dentro de 5 min."""
        if self.acc is None or self.p.sin_retardo:
            return s, self._deriva(s, 0.0, 0.0, ext, conf)
        if self.pred is not None:
            error = (s - self.pred) * (1.0 + self.kappa * self.g)
            self.sesgo = np.clip(self.sesgo + self.p.sesgo * error, -1.5, 1.5)
        y = s - self.s_ant if self.s_ant is not None else 0.0
        x = self.g * (self.ts - s) * X_W if self.s_ant is not None else 0.0
        ext0, tw0, conf0 = self.amb
        g, ts, _ = planta(self.om, s, ext0, tw0, *self.acc)
        g, ts = g[0], ts[0]
        resto = self._deriva(s, y, x, ext0, conf0)
        t = (resto + self.kappa * g * ts) / (1.0 + self.kappa * g)
        self.pred, self.g, self.ts = t, g, ts
        return t, self._deriva(t, t - s, g * (ts - t) * X_W, ext, conf)

    # ---------------------------------------------------------------- horario
    def _faltan(self, obs, hora: int) -> float:
        """Pasos que faltan para la próxima apertura de un día laborable (inf si no hay hoy)."""
        self.minuto = self.minuto + 1 if hora == self.hora_ant else 0
        self.hora_ant = hora
        if self.om.dow(obs) >= 5 or hora >= self.abre:
            return float("inf")
        return (self.abre - hora) * 12 - min(self.minuto, 11)

    def _banda(self, obs, t):
        """(límite bajo, límite alto, peso del confort) para el próximo paso."""
        p = self.p
        ahora = obs[self.i_now] > 0.5
        # Fallo conocido (D69): `num_occupants` llega en personas, sin normalizar, así que esta
        # expresión vale siempre más de 125 y `gente` es siempre cierto. En horario de confort la
        # política climatiza aunque no haya nadie: sigue el horario, no la ocupación. Se deja como
        # se evaluó; scripts/energia_politicas.py mide lo que cuesta (4 % del coste de v2 en el kit).
        gente = obs[self.i_occ] * 126.0 + 125.0 > 0.5
        if ahora:
            self.abierto = -1 if gente or self.abierto < 0 else self.abierto + 1
        else:
            self.abierto = 0
        hora = self.om.hour(obs)
        # Ocupado: hay gente o está por llegar. Festivo: dos horas abierto y nadie ha venido.
        activo = ahora and (gente or (hora < 12 and self.abierto < 24))
        fuera = np.maximum(self.lo - t, t - self.hi).mean()
        activo = activo or self._faltan(obs, hora) <= p.antelacion + p.antelacion_K * max(fuera, 0.0)
        if activo:
            return self.lo + p.margen_frio, self.hi - p.margen_calor, p.peso_confort
        return p.noche_min, p.noche_max, p.peso_noche

    # ----------------------------------------------------------------- control
    def _resolver(self, z, t, libre, ext, tw, lo, hi, peso):
        """Mejor combinación para una climatizadora. None = apagarla."""
        k = self.kappa[z][None, :]
        f0 = libre[z][None, :]
        coste_conf = lambda temp: peso * 0.6 / self.om.V * self._falta(temp, lo, hi).sum(-1)
        apagada = float(coste_conf(f0)[0])
        if apagada <= 0.0:
            return None, 0.0
        pa, cons, rec = REJILLA.T
        mezcla = rec * t[z].mean() + (1 - rec) * ext
        aire = np.minimum(mezcla, cons)[:, None]
        gmin = (tm.MIN_DAMPER * tm.VAV_FLOW * np.sqrt(pa / tm.DESIGN_PA) * tm.RHO_CP)[:, None]
        gmax = 10.0 * gmin
        cw = tm.WATER_RHO_CP * tm.REHEAT_FACTOR * np.sqrt(self.p.presion_agua) / 3600.0
        t0 = (f0 + k * gmin * aire) / (1 + k * gmin)

        # Zonas frías: el aire más caliente posible y solo el caudal necesario.
        tope = lambda g: np.clip(aire + np.minimum(1.0, cw / g) * (tw - aire), aire, tm.MAX_DISCHARGE_K)
        g_c = gmin * np.ones_like(t0)
        for _ in range(2):
            td = tope(g_c)
            g_c = np.clip((lo - f0) / (k * np.maximum(td - lo, 0.5)), gmin, gmax)
        td = np.clip((lo * (1 + k * g_c) - f0) / (k * g_c), aire, tope(g_c))
        # Zonas calientes: caudal justo para llegar al límite.
        g_f = np.where(aire < hi - 0.2, np.clip(
            (f0 - hi) / (k * np.maximum(hi - aire, 0.2)), gmin, gmax), gmin)

        frio, calor = t0 < lo, t0 > hi
        g = np.where(frio, g_c, np.where(calor, g_f, gmin))
        ts = np.where(frio, td, aire)
        tn = (f0 + k * g * ts) / (1 + k * g)
        q = g / tm.RHO_CP
        caudal = q.sum(1)
        elec = caudal * pa / tm.FAN_EFF * (2 - rec)
        elec = elec + caudal * tm.RHO_CP * (mezcla - aire[:, 0]) / tm.COP
        gas = (g * (ts - aire)).sum(1)
        coste = coste_conf(tn) + self.w_elec * elec + self.w_gas * gas
        coste = coste + np.where(caudal > tm.AHU_MAX_FLOW, 1.0, 0.0)
        i = int(np.argmin(coste))
        if coste[i] >= apagada:
            return None, 0.0
        ef = np.where(ts[i] > aire[i] + 1e-6, (ts[i] - aire[i]) / max(tw - aire[i, 0], 1e-6), 0.0)
        valvula = np.clip(ef * g[i] / cw, 0.0, 1.0)
        # Agua necesaria para poder dar el aire más caliente permitido a la zona más fría.
        agua = 0.0
        if frio[i].any():
            falta = np.maximum(td[i], 305.0) if (tn[i] < lo - 0.05).any() else td[i]
            agua = float((aire[i, 0] + (falta - aire[i, 0]) / np.minimum(1.0, cw / g[i]))[frio[i]].max())
        return (pa[i], cons[i], rec[i], g[i] / gmax[i, 0], valvula), agua

    @staticmethod
    def _falta(t, lo, hi):
        d = np.maximum(np.maximum(lo - t, t - hi), 0.0)
        return np.where(d <= 5.0, d / 5.0, 1.0 + ((d - 5.0) / 5.0) ** 2)

    def get_action(self, obs: np.ndarray) -> dict[str, np.ndarray]:
        om = self.om
        obs = np.asarray(obs, dtype=np.float64)
        s, ext, tw = om.zone_temps_K(obs), float(obs[self.i_ext]), float(obs[self.i_tw])
        conf = float(obs[self.i_now] > 0.5)
        t, libre = self._estado(s, ext, conf)
        lo, hi, peso = self._banda(obs, t)

        c = np.full(om.n_cont, -1.0, dtype=np.float32)
        d = np.zeros(om.n_disc, dtype=np.int32)
        agua, bomba = 310.0, False
        for a, z in zip(om.ahus, self.grupos):
            c[a.act_recirc] = 1.0
            sol, necesita = self._resolver(z, t, libre, ext, tw, lo, hi, peso)
            if sol is None:
                continue
            pa, cons, rec, comp, valv = sol
            d[a.disc_run] = 1
            c[a.act_temp] = (cons - 285.0) / 10.0 - 1.0
            c[a.act_pressure] = pa / 1000.0 - 1.0
            c[a.act_recirc] = 2.0 * rec - 1.0
            for i, v in enumerate(z):
                c[om.zones[v].act_damper] = 2.0 * comp[i] - 1.0
                c[om.zones[v].act_reheat] = 2.0 * valv[i] - 1.0
            bomba = bomba or bool((valv > 0).any())
            agua = max(agua, necesita + 1.0)
        if bomba:
            d[om.water_run] = 1
            c[om.water_pressure] = self.p.presion_agua / 10.0 - 1.0
        c[om.water_temp] = (min(agua, 350.0) - 310.0) / 20.0 - 1.0
        c = np.clip(c, -1.0, 1.0)
        self.s_ant, self.acc, self.amb = s, (c.astype(np.float64), d), (ext, tw, conf)
        return {"continuous_action": c, "discrete_action": d}

    def json(self) -> dict:
        return asdict(self.p)
