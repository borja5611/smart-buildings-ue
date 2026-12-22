"""Gemelo rápido de un escenario, aprendido de los episodios ya grabados.

No usa el simulador del kit. Combina la física conocida de la planta (`termico`) con
la respuesta de cada zona, ajustada por mínimos cuadrados con los 8 episodios del
escenario:

    y(t) = T(t+1) - T(t) = k·x(t) + rho·y(t-1) + eta·x(t-1) + a·T(t) + b·Text(t) + c + g·confort
    x(t) = G·(Ts - T(t+1))     calor que entrega el aire, en 10 kW

El término y(t-1), x(t-1) es la inercia de muebles y paredes. Sirve para probar miles de
variantes de una política en minutos; los resultados que se entregan salen siempre del
simulador del kit.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from sbue import termico as tm
from sbue.obsmap import OUTSIDE_FIELD, ObsMap
from sbue.paths import DATA_RAW, DATA_RAW_EXT, EXTRA_SCENARIOS, KIT_SCENARIOS

X_W = 1e-4
POLITICAS = ("v1", "pid_water", "explorer", "explorer_v1", "fixed_setpoint", "pid",
             "bang_bang", "all_off")
TANQUE_J_K = 4180.0 * 1000.0 * 1.5
TANQUE_R = 0.160  # K/W, aislamiento y convección del depósito
COLS = ("k", "rho", "eta", "a", "b", "c", "g")


def planta(om: ObsMap, t, ext, tw, cont, disc):
    """G (W/K) y Ts (K) de cada zona, y lo necesario para facturar la energía.

    Admite un paso (vectores) o un episodio (matrices con el tiempo delante).
    """
    t, cont, disc = np.atleast_2d(t), np.atleast_2d(cont), np.atleast_2d(disc)
    ext, tw = np.atleast_1d(ext), np.atleast_1d(tw)
    n = len(t)
    marcha = disc[:, om.K] > 0
    dp = np.clip((cont[:, om.water_pressure] + 1) * 10.0, 0, 20) * marcha     # presión diferencial del agua, en bar
    val = np.clip((cont[:, om.zone_array("act_reheat")] + 1) / 2, 0, 1)
    com = np.clip((cont[:, om.zone_array("act_damper")] + 1) / 2, 0, 1)
    pos = om.zone_array("ahu_pos")
    g, ts = np.zeros((n, om.V)), np.zeros((n, om.V))
    caudal, pa, rec, cons = (np.zeros((n, om.K)) for _ in range(4))
    pesos = np.zeros((n, om.V))
    for a in om.ahus:
        z = np.flatnonzero(pos == a.pos)
        on = disc[:, a.disc_run] > 0
        p = np.where(on, np.maximum((cont[:, a.act_pressure] + 1) * 1000.0, tm.MIN_PA), 0.0)
        f = tm.caudal(com[:, z], p[:, None])
        tot = f.sum(1)
        w = np.where(tot[:, None] > 0, f / np.maximum(tot, 1e-12)[:, None], 1.0 / len(z))
        f = f * np.minimum(1.0, tm.AHU_MAX_FLOW / np.maximum(tot, 1e-12))[:, None]
        r = np.clip((cont[:, a.act_recirc] + 1) / 2, 0, tm.MAX_RECIRC)
        s = 285.0 + (cont[:, a.act_temp] + 1) * 10.0
        _, sal = tm.temp_impulsion(r, (w * t[:, z]).sum(1), ext, np.where(on, s, 1e9))
        g[:, z] = f * tm.RHO_CP
        ts[:, z] = tm.temp_descarga(sal[:, None], tw[:, None], val[:, z], g[:, z],
                                    np.sqrt(dp)[:, None])
        q = np.where(g[:, z] > 0, g[:, z] * (ts[:, z] - sal[:, None]), 0.0)
        pesos[:, z] = w
        caudal[:, a.pos], pa[:, a.pos], rec[:, a.pos], cons[:, a.pos] = f.sum(1), p, r, s
        ts[:, z] = np.where(g[:, z] > 0, ts[:, z], t[:, z])
        if a.pos == 0:
            bateria = np.zeros(n)
        bateria += q.sum(1)
    agua = (tm.REHEAT_FACTOR * val).sum(1) * np.sqrt(dp) / 3600.0
    return g, ts, {"caudal": caudal, "pa": pa, "rec": rec, "cons": cons, "pesos": pesos,
                   "bateria": bateria, "agua": agua, "dp": dp}


def potencia(om: ObsMap, p: dict, t_fin, ext_fin):
    """Electricidad (W) de ventiladores, frío y bomba al acabar el paso."""
    t_fin = np.atleast_2d(t_fin)
    pos = om.zone_array("ahu_pos")
    vent = (p["caudal"] * p["pa"] / tm.FAN_EFF * (2.0 - p["rec"])).sum(1)
    frio = np.zeros(len(t_fin))
    for a in om.ahus:
        z = np.flatnonzero(pos == a.pos)
        ret = (p["pesos"][:, z] * t_fin[:, z]).sum(1)
        mz = p["rec"][:, a.pos] * ret + (1 - p["rec"][:, a.pos]) * np.atleast_1d(ext_fin)
        frio += p["caudal"][:, a.pos] * tm.RHO_CP * np.maximum(mz - p["cons"][:, a.pos], 0) / tm.COP
    bomba = p["agua"] * p["dp"] * 1e5 / 0.98     # m³/s · bar · 1e5 Pa/bar / rendimiento = W
    return vent + frio + bomba, vent, frio


def cargar(b: str, w: str, pol: str, raw: Path = DATA_RAW):
    d = Path(raw) / b / w / pol
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    return (meta, ObsMap(meta), np.load(d / "obs.npy").astype(np.float64),
            np.load(d / "act_cont.npy").astype(np.float64), np.load(d / "act_disc.npy"),
            pd.read_parquet(d / "tracker.parquet"))


def regresores(om: ObsMap, obs, cont, disc):
    """Matrices (pasos, zonas) de y, x y las señales comunes de un episodio.

    El sensor de zona da la temperatura del principio del paso: la orden de la fila t
    actúa sobre la temperatura que se ve en t+1 y su efecto aparece en t+2.
    """
    s = om.zone_temps_K(obs)
    ext = obs[:-2, om.building[OUTSIDE_FIELD]]
    tw = obs[:-2, om.idx("hws_supply_water_temperature_sensor")]
    g, ts, _ = planta(om, s[1:-1], ext, tw, cont[:-1], disc[:-1])
    y = s[2:] - s[1:-1]
    x = g * (ts - s[2:]) * X_W
    return y, x, s[1:-1] - 295.0, ext - 295.0, obs[:-2, om.building["comfort_mode_now"]]


def matriz(y, x, t, ext, conf, v: int):
    """(X, Y) de la zona v, con las columnas en el orden de COLS."""
    n = len(y) - 1
    return np.column_stack([x[1:, v], y[:-1, v], x[:-1, v], t[1:, v], ext[1:], np.ones(n),
                            conf[1:]]), y[1:, v]


def ajustar(b: str, w: str, politicas=POLITICAS, raw: Path = DATA_RAW) -> np.ndarray:
    """Coeficientes (zonas, 7) del escenario con los episodios de `politicas`."""
    xtx = xty = None
    for pol in politicas:
        _, om, obs, cont, disc, _ = cargar(b, w, pol, raw)
        r = regresores(om, obs, cont, disc)
        if xtx is None:
            xtx, xty = np.zeros((om.V, 7, 7)), np.zeros((om.V, 7))
        for v in range(om.V):
            m, yy = matriz(*r, v)
            xtx[v] += m.T @ m
            xty[v] += m.T @ yy
    return np.linalg.solve(xtx + 1e-6 * np.eye(7), xty[..., None])[..., 0]


class Precios:
    """Pesos de la recompensa para la electricidad y el gas, por W y hora."""

    def __init__(self, n_ahu: int, mes: int):
        from smart_buildings.smart_control.reward import electricity_energy_cost as e
        from smart_buildings.smart_control.reward.natural_gas_energy_cost import NaturalGasEnergyCost

        gas = NaturalGasEnergyCost()
        ce = {True: np.array(e.WEEKDAY_PRICE_BY_HOUR) / 3.6e8,
              False: np.array(e.WEEKEND_PRICE_BY_HOUR) / 3.6e8}
        co = np.array(e.CARBON_EMISSION_BY_HOUR) / 3.6e9
        cg, kg = float(gas._month_gas_price[mes - 1]), float(gas._carbon_rate)
        pe, pg = 80000.0 * n_ahu, 205000.0 * n_ahu
        self.elec, self.gas = {}, {}
        for lab in (True, False):
            nc, nk = ce[lab] * pe + cg * pg, co * pe + kg * pg
            self.elec[lab] = 0.2 * ce[lab] / nc + 0.2 * co / nk
            self.gas[lab] = 0.2 * cg / nc + 0.2 * kg / nk


class Gemelo:
    """Escenario aprendido. `correr(politica)` devuelve la puntuación y su desglose."""

    def __init__(self, b: str, w: str, coef: np.ndarray | None = None):
        self.b, self.w = b, w
        # Los edificios y climas nuevos (M4) tienen solo tres políticas para aprender.
        nuevo = not (DATA_RAW / b / w).exists()
        raw, planos = (DATA_RAW_EXT, EXTRA_SCENARIOS) if nuevo else (DATA_RAW, KIT_SCENARIOS)
        self.meta, self.om, self.obs, _, _, tr = cargar(b, w, "v1", raw)
        for k in ("zone_map", "floor_plan"):
            self.meta[k] = np.load(planos / b / w / f"{k}.npy")
        if coef is None:
            grabadas = [p for p in POLITICAS if (raw / b / w / p / "meta.json").exists()]
            coef = ajustar(b, w, grabadas, raw)
        self.coef = coef
        self.ocup = tr.total_occupancy.to_numpy() > 0
        ts = pd.to_datetime(tr.timestamp)
        self.hora, self.lab = ts.dt.hour.to_numpy(), (ts.dt.weekday < 5).to_numpy()
        self.precios = {m: Precios(self.om.K, m) for m in ts.dt.month.unique()}
        self.mes = ts.dt.month.to_numpy()

    def correr(self, pol, pasos: int = 8640, detalle: bool = False):
        om, c = self.om, self.coef
        i_ext, i_tw = om.building[OUTSIDE_FIELD], om.idx("hws_supply_water_temperature_sensor")
        i_c = om.building["comfort_mode_now"]
        s = om.zone_temps_K(self.obs[0]); t = om.zone_temps_K(self.obs[0]).copy()
        yp, xp = np.zeros(om.V), np.zeros(om.V)
        tw = float(self.obs[0, i_tw])
        pasos = min(pasos, len(self.obs) - 1)
        res = np.zeros((pasos, 5)); hist = np.zeros((pasos, om.V)) if detalle else None
        fin = np.zeros(pasos) if detalle else None
        for i in range(pasos):
            o = self.obs[i].astype(np.float32)
            o[om.i_temp] = (s - om.temp_mean) / om.temp_std
            o[i_tw] = tw
            a = pol.get_action(o)
            ext = self.obs[i, i_ext]
            g, ts, p = planta(om, t, ext, tw, a["continuous_action"].astype(float),
                              a["discrete_action"])
            g, ts = g[0], ts[0]
            resto = (t + c[:, 1] * yp + c[:, 2] * xp + c[:, 3] * (t - 295) + c[:, 4] * (ext - 295)
                     + c[:, 5] + c[:, 6] * self.obs[i, i_c])
            kg = c[:, 0] * g * X_W
            tn = (resto + kg * ts) / (1 + kg)
            yp, xp = tn - t, g * (ts - tn) * X_W
            s, t = t, tn
            # Agua caliente: el quemador cubre el consumo y sube como mucho 2,5 K por paso.
            cons = 310.0 + (float(a["continuous_action"][om.water_temp]) + 1) * 20.0
            q, perd = float(p["bateria"][0]), (tw - ext) / TANQUE_R
            quema = min(max(TANQUE_J_K * (cons - tw) / 300 + q + perd, 0.0),
                        max(q, 0.0) + perd + TANQUE_J_K * 0.5 / 60)
            tw += (quema - q - perd) * 300 / TANQUE_J_K
            el, vent, frio = potencia(om, p, t, self.obs[i + 1, i_ext])
            pr, h, lab = self.precios[self.mes[i]], self.hora[i], bool(self.lab[i])
            conf = 0.0
            if self.ocup[i]:
                lo, hi = (294.0, 297.0) if self.obs[i + 1, i_c] > 0.5 else (289.0, 298.0)
                dev = np.maximum(np.maximum(lo - t, t - hi), 0.0)
                conf = 0.6 * float(np.where(dev <= 5, dev / 5, 1 + ((dev - 5) / 5) ** 2).mean())
            e = float(el[0]) * pr.elec[lab][h]
            gas = quema * pr.gas[lab][h]
            res[i] = conf, e, gas, vent[0] * pr.elec[lab][h], frio[0] * pr.elec[lab][h]
            if detalle:
                hist[i], fin[i] = t, tw
        m = res.mean(0)
        out = {"puntuacion": m[0] + m[1] + m[2], "confort": m[0], "electricidad": m[1],
               "gas": m[2], "ventilador": m[3], "frio": m[4]}
        return (out, hist, fin, res) if detalle else out
