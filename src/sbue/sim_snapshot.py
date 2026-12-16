"""Instantáneas exactas del simulador: guardar un momento y volver a él.

`take` serializa el simulador, la política y la observación; `restore` los recupera y
reinicia los generadores aleatorios. Sirve para probar varias acciones desde el mismo
estado y medir el resultado real de cada una.

El kit no se puede serializar tal cual. Las adaptaciones se aplican aquí, al importar, sin
tocar sus ficheros:

1. `FiniteDifferenceSolver` guarda una factorización de scipy que no admite copia. No se
   serializa: dentro del mismo proceso se reutiliza la del original, que es la misma matriz
   y no cambia; en otro proceso el propio solver la recalcula.
2. `bidict` se reconstruye a partir de sus pares.
3. La convección usa el generador aleatorio de numba, que no viaja con el objeto: `restore`
   lo reinicia con la semilla que se le pida, junto con los de numpy y Python.
"""

import pickle
import random

import numpy as np
from smart_buildings.smart_control.simulator import stochastic_convection_simulator as conveccion
from smart_buildings.smart_control.simulator.finite_difference_solver import FiniteDifferenceSolver
from smart_buildings.smart_control.utils.bidict import bidict

_DERIVADOS = ("_factorization", "_factorized_at", "_sensed_response")
_compartido: dict[int, dict] = {}  # id del solver original -> sus valores derivados


def _getstate(self) -> dict:
    estado = self.__dict__.copy()
    clave = estado.setdefault("_sbue_origen", id(self))
    _compartido[clave] = {c: estado[c] for c in _DERIVADOS}
    estado.update(dict.fromkeys(_DERIVADOS))
    return estado


def _setstate(self, estado: dict) -> None:
    self.__dict__.update(estado)
    self.__dict__.update(_compartido.get(estado["_sbue_origen"], {}))


FiniteDifferenceSolver.__getstate__ = _getstate
FiniteDifferenceSolver.__setstate__ = _setstate
bidict.__reduce__ = lambda self: (bidict, (dict(self),))


def seed_all(seed: int) -> None:
    """Reinicia los generadores globales de numba, numpy y Python."""
    conveccion._seed_kernel_rng(seed)
    np.random.seed(seed)
    random.seed(seed)


def take(tracker, policy, obs) -> bytes:
    """Estado completo en un bloque de bytes. No altera el original."""
    return pickle.dumps((tracker, policy, obs), protocol=pickle.HIGHEST_PROTOCOL)


def restore(blob: bytes, seed: int):
    """(tracker, policy, obs) independientes del original y de otras restauraciones."""
    estado = pickle.loads(blob)
    seed_all(seed)
    return estado
