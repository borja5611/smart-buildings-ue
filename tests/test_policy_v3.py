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


# ------------------------------------------------------------- modelo de arranque
KS = [3, 6, 9]


def _datos(n=120, seed=0):
    """Mañanas sintéticas: arrancar más tarde gana cuando el déficit es pequeño."""
    from sbue.policy_v3 import STATE

    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, len(STATE)))
    g = np.array(KS) * 0.1 * (1.0 - X[:, [0]]) + rng.normal(0, 0.01, (n, 3))
    return X, g, np.repeat(np.arange(n // 6), 6)


@pytest.mark.parametrize("kind", ["table", "bagging", "forest"])
def test_modelo_guardado_decide_igual(kind, tmp_path):
    from sbue.policy_v3 import STATE
    from sbue.start_model import StartModel

    X, g, gr = _datos()
    m = StartModel.fit(X, g, gr, KS, kind, 0.2)
    m.save(tmp_path / "m.npz")
    otro = StartModel.load(tmp_path / "m.npz")
    ks = []
    for x in X[:40]:
        s = dict(zip(STATE, x))
        assert m.decide(s) == otro.decide(s) == m.decide(s)
        ks.append(m.decide(s)[0])
    assert any(ks)


def test_arboles_iguales_a_sklearn():
    from sklearn.ensemble import IsolationForest, RandomForestRegressor

    from sbue.start_model import SEED, StartModel

    X, g, gr = _datos()
    m = StartModel.fit(X, g, gr, KS, "forest", 0.5)
    rf = RandomForestRegressor(200, min_samples_leaf=5, random_state=SEED).fit(X, g[:, 1])
    iso = IsolationForest(contamination=0.05, random_state=SEED).fit(X)
    prueba = np.vstack([X[:30], X[:5] * 6])
    for x in prueba:
        assert m.forests[1].predict(x).mean() == pytest.approx(rf.predict(x[None])[0])
        assert m.is_anomaly(x) == (iso.predict(x[None])[0] == -1)


def test_reserva_y_prudencia():
    """Una mañana rara o sin ganancia segura usa la regla de v2."""
    from sbue.policy_v3 import STATE
    from sbue.start_model import StartModel

    X, g, gr = _datos()
    m = StartModel.fit(X, g, gr, KS, "bagging", 0.1)
    assert m.decide(dict.fromkeys(STATE, 50.0)) == (0, "anomala")
    peor = StartModel.fit(X, -np.abs(g), gr, KS, "bagging", 0.1)
    assert peor.decide(dict.fromkeys(STATE, 0.0)) == (0, "sin_ganancia")
