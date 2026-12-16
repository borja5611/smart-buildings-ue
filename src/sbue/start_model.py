"""Modelo que decide la hora de arranque: Q(s, k) aprendida con retornos del simulador.

Predice la ganancia de cada desplazamiento k frente a la regla de v2 (k = 0) con el estado de
la mañana y actúa con prudencia: solo se aparta de v2 si el límite inferior de la ganancia es
positivo y la mañana se parece a las de entrenamiento.

Se entrena con scikit-learn, pero se guarda como vectores y se evalúa solo con numpy.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from sbue.policy_v3 import STATE

KINDS = ("table", "bagging", "forest")
SEED = 42
N_BAGS = 50
N_TREES = 200
MIN_CELL = 5  # mañanas mínimas para fiarse de una celda de la tabla


@dataclass
class Trees:
    """Conjunto de árboles en vectores: todos bajan a la vez, un nivel por vuelta."""

    feature: np.ndarray   # -1 en las hojas
    threshold: np.ndarray
    left: np.ndarray
    right: np.ndarray
    value: np.ndarray
    root: np.ndarray

    @classmethod
    def from_sklearn(cls, trees, values) -> "Trees":
        sizes = np.cumsum([0, *[t.node_count for t in trees]])
        leaf = [t.children_left < 0 for t in trees]
        return cls(
            np.concatenate([np.where(h, -1, t.feature) for t, h in zip(trees, leaf)]),
            np.concatenate([t.threshold for t in trees]),
            np.concatenate([t.children_left + n for t, n in zip(trees, sizes)]),
            np.concatenate([t.children_right + n for t, n in zip(trees, sizes)]),
            np.concatenate(values), sizes[:-1].copy())

    def predict(self, x: np.ndarray) -> np.ndarray:
        """Valor de la hoja a la que llega `x` en cada árbol."""
        x = np.asarray(x, np.float32)  # scikit-learn compara en float32
        node = self.root.copy()
        while True:
            f = self.feature[node]
            inner = f >= 0
            if not inner.any():
                return self.value[node]
            n = node[inner]
            node[inner] = np.where(x[f[inner]] <= self.threshold[n], self.left[n], self.right[n])

    def arrays(self, prefix: str) -> dict:
        return {f"{prefix}_{c}": v for c, v in self.__dict__.items()}

    @classmethod
    def from_arrays(cls, z, prefix: str) -> "Trees":
        return cls(**{c: z[f"{prefix}_{c}"] for c in cls.__dataclass_fields__})


def path_length(n) -> np.ndarray:
    """Profundidad media de un árbol de aislamiento con n muestras."""
    n = np.asarray(n, float)
    out = np.where(n == 2, 1.0, 0.0)
    big = n > 2
    out[big] = 2 * (np.log(n[big] - 1) + np.euler_gamma) - 2 * (n[big] - 1) / n[big]
    return out


class StartModel:
    """Decide k a partir del estado de la mañana."""

    def __init__(self, kind: str, q: float, ks, data: dict):
        self.kind, self.q, self.ks, self.d = kind, float(q), np.asarray(ks, int), data
        self.iso = Trees.from_arrays(data, "iso")
        self.forests = ([Trees.from_arrays(data, f"k{i}") for i in range(len(self.ks))]
                        if kind == "forest" else [])

    # ------------------------------------------------------------ entrenamiento
    @classmethod
    def fit(cls, X, gains, groups, ks, kind: str, q: float) -> "StartModel":
        """X (mañanas, estado), gains (mañanas, k), groups = escenario de cada mañana."""
        from sklearn.ensemble import IsolationForest, RandomForestRegressor

        X, gains, groups = np.asarray(X, float), np.asarray(gains, float), np.asarray(groups)
        iso = IsolationForest(contamination=0.05, random_state=SEED).fit(X)
        values = []
        for t in iso.estimators_:
            depth = np.zeros(t.tree_.node_count)
            for i in range(t.tree_.node_count):
                for c in (t.tree_.children_left[i], t.tree_.children_right[i]):
                    if c >= 0:
                        depth[c] = depth[i] + 1
            values.append(depth + path_length(t.tree_.n_node_samples))
        d = Trees.from_sklearn([t.tree_ for t in iso.estimators_], values).arrays("iso")
        d["iso_norm"] = float(path_length([iso.max_samples_])[0])
        d["iso_offset"] = float(iso.offset_)

        if kind == "table":
            dif = X[:, STATE.index("D_calor")] - X[:, STATE.index("D_frio")]
            ext = X[:, STATE.index("Text")]
            d["cut_d"] = np.quantile(dif, (0.2, 0.4, 0.6, 0.8))
            d["cut_e"] = np.quantile(ext, (0.25, 0.5, 0.75))
            i, j = np.searchsorted(d["cut_d"], dif), np.searchsorted(d["cut_e"], ext)
            lb = np.zeros((5, 4, gains.shape[1]))
            for a in range(5):
                for b in range(4):
                    m = (i == a) & (j == b)
                    if m.sum() >= MIN_CELL:
                        g = gains[m]
                        lb[a, b] = g.mean(0) - g.std(0, ddof=1) / np.sqrt(m.sum())
            d["table_lb"] = lb
        elif kind == "bagging":
            d["mu"], sd = X.mean(0), X.std(0)
            d["sd"] = np.where(sd > 0, sd, 1.0)
            Z = np.column_stack([np.ones(len(X)), (X - d["mu"]) / d["sd"]])
            rng, names = np.random.default_rng(SEED), np.unique(groups)
            rows = {g: np.flatnonzero(groups == g) for g in names}
            coef = []
            for _ in range(N_BAGS):  # se remuestrean escenarios enteros
                m = np.concatenate([rows[g] for g in rng.choice(names, len(names))])
                coef.append(np.linalg.lstsq(Z[m], gains[m], rcond=None)[0])
            d["coef"] = np.array(coef)  # (réplicas, 1 + estado, k)
        elif kind == "forest":
            for c in range(gains.shape[1]):
                rf = RandomForestRegressor(N_TREES, min_samples_leaf=5, random_state=SEED,
                                           n_jobs=1).fit(X, gains[:, c])
                trees = [t.tree_ for t in rf.estimators_]
                d |= Trees.from_sklearn(trees, [t.value.ravel() for t in trees]).arrays(f"k{c}")
        else:
            raise ValueError(kind)
        return cls(kind, q, ks, d)

    # ---------------------------------------------------------------- decisión
    def is_anomaly(self, x) -> bool:
        score = -(2.0 ** (-self.iso.predict(x).mean() / self.d["iso_norm"]))
        return bool(score - self.d["iso_offset"] < 0)

    def lower_bound(self, x) -> np.ndarray:
        """Límite inferior de la ganancia de cada k frente a v2."""
        x = np.asarray(x, float)
        if self.kind == "table":
            dif = x[STATE.index("D_calor")] - x[STATE.index("D_frio")]
            return self.d["table_lb"][np.searchsorted(self.d["cut_d"], dif),
                                      np.searchsorted(self.d["cut_e"], x[STATE.index("Text")])]
        if self.kind == "bagging":
            z = np.concatenate([[1.0], (x - self.d["mu"]) / self.d["sd"]])
            return np.quantile(z @ self.d["coef"], self.q, axis=0)
        return np.array([np.quantile(f.predict(x), self.q) for f in self.forests])

    def decide(self, state: dict) -> tuple[int, str | None]:
        """(k, motivo). El motivo dice por qué se ha usado la regla de v2, si es el caso."""
        x = np.array([state[c] for c in STATE], float)
        if self.is_anomaly(x):
            return 0, "anomala"
        lb = self.lower_bound(x)
        i = int(np.argmax(lb))
        return (int(self.ks[i]), None) if lb[i] > 0 else (0, "sin_ganancia")

    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, kind=self.kind, q=self.q, ks=self.ks, **self.d)

    @classmethod
    def load(cls, path: Path) -> "StartModel":
        with np.load(path, allow_pickle=False) as z:
            d = {k: z[k] for k in z.files}
        return cls(str(d.pop("kind")), float(d.pop("q")), d.pop("ks"), d)
