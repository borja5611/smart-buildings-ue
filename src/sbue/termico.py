"""Física conocida de la planta y respuesta térmica de cada zona.

La caja VAV entrega a la zona un caudal de capacidad G (W/K) a la temperatura Ts.
El simulador acopla ese aire con la temperatura del final del paso, así que

    T' - T = d + k · G · (Ts - T')      ->      T' = (T + d + k·G·Ts) / (1 + k·G)

`k` (K/W) resume lo ligera que es la zona y `d` (K) lo que cambiaría sola en 5 min
(fachada, sol, personas, zonas vecinas). G y Ts salen de las acciones con las mismas
fórmulas del kit; k y d son lo que se aprende de los datos.
"""

import numpy as np

RHO_CP = 1.2 * 1006.0        # aire, J/(m³·K)
WATER_RHO_CP = 1000.0 * 4180.0
VAV_FLOW = 2.0               # caudal máximo de una caja, m³/s
DESIGN_PA = 2000.0           # presión con la que se alcanza ese caudal
MIN_PA = 200.0               # mínimo con la climatizadora en marcha
MIN_DAMPER = 0.1
MAX_RECIRC = 0.7
AHU_MAX_FLOW = 20.0          # m³/s
MAX_DISCHARGE_K = 308.15
REHEAT_FACTOR = 0.108
FAN_EFF = 0.9
COP = 3.5


def caudal(damper, pa):
    """Caudal (m³/s) que pide una caja con la compuerta `damper` y la presión `pa`."""
    return np.maximum(damper, MIN_DAMPER) * VAV_FLOW * np.sqrt(np.asarray(pa) / DESIGN_PA)


def temp_impulsion(recirc, t_retorno, t_ext, consigna):
    """(temperatura de la mezcla, temperatura que sale de la climatizadora)."""
    r = np.minimum(recirc, MAX_RECIRC)
    mezcla = r * t_retorno + (1.0 - r) * t_ext
    return mezcla, np.minimum(mezcla, consigna)


def temp_descarga(t_aire, t_agua, valvula, g, raiz_dp):
    """Temperatura del aire tras la batería. `raiz_dp` es la raíz de la presión diferencial del agua, en bar
    (`hot_water_system.py`: Q = Kv·√ΔP). No incluye la resistencia del colector del kit."""
    cw = WATER_RHO_CP * REHEAT_FACTOR * valvula * raiz_dp / 3600.0
    ef = np.minimum(1.0, cw / np.maximum(g, 1e-9))
    salto = t_agua - t_aire
    return np.where(salto > 0, t_aire + np.minimum(
        ef * salto, np.maximum(MAX_DISCHARGE_K - t_aire, 0.0)), t_aire + ef * salto)


def siguiente(t, g, ts, k, d):
    """Temperatura de la zona dentro de 5 min."""
    return (t + d + k * g * ts) / (1.0 + k * g)
