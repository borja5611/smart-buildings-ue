"""Pruebas de v3 sin simulador."""

import re
from pathlib import Path

import numpy as np
import pytest

from sbue.paths import DATA_RAW, REPO_ROOT

EQUIVALENCIA = (("building_train_8", "atlanta_1"), ("building_train_1", "denver_7"))


@pytest.mark.parametrize("escenario", EQUIVALENCIA)
def test_equivalencia_v2(escenario):
    """Sin configurar, v3 da las mismas acciones que v2 en 30 días del gemelo."""
    if not (DATA_RAW / escenario[0] / escenario[1]).exists():
        pytest.skip("hacen falta los episodios grabados (data/raw)")
    from sbue.gemelo import Gemelo
    from sbue.policy_v2 import PoliticaV2
    from sbue.policy_v3 import PolicyV3

    twin = Gemelo(*escenario)
    v3 = PolicyV3(twin.meta, None)

    class Doble(PoliticaV2):
        def get_action(self, obs):
            a, b = super().get_action(obs), v3.get_action(obs)
            assert all(np.array_equal(a[c], b[c]) for c in a)
            return a

    twin.correr(Doble(twin.meta, None))


def test_sin_nombres():
    """La política no menciona edificios ni climas."""
    for f in ("policy_v3.py", "start_model.py"):
        ruta = REPO_ROOT / "src" / "sbue" / f
        if ruta.exists():
            texto = Path(ruta).read_text(encoding="utf-8").lower()
            assert not re.search(r"building_(train_)?\d|atlanta|denver|fairbanks|phoenix|"
                                 r"singapore|minneapolis", texto)
