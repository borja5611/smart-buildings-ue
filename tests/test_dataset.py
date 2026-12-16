"""Pruebas de las tablas: con episodios sintéticos y, si existe, sobre data/sample."""

import json

import numpy as np
import pandas as pd
import pytest
from helpers import AHU_ZONAS, meta_sintetico, obs_sintetica

from sbue import dataset as D
from sbue.paths import DATA_SAMPLE

PASOS = 40


def crear_episodio(raiz, building, weather, policy):
    """Episodio con temperaturas conocidas: VAV_1 sube 0,1 K por paso desde 294,05."""
    meta = meta_sintetico()
    rng = np.random.default_rng(0)
    temps = np.column_stack([294.05 + 0.1 * np.arange(PASOS + 1), np.full(PASOS + 1, 295.0),
                             295 + rng.normal(0, 0.1, PASOS + 1)])
    obs = np.stack([obs_sintetica(meta, dict(zip(("VAV_1", "VAV_10", "VAV_2"), t)),
                                  banda=(294.0, 297.0), hora=(6 + i / 12) % 24)
                    for i, t in enumerate(temps)])
    i_occ = meta["observation_field_names"].index("num_occupants")
    obs[:10, i_occ] = 0
    cont = np.full((PASOS, 14), -1.0, dtype=np.float32)
    cont[:, 3], cont[:, 8] = 0.0, np.linspace(-1, 1, PASOS)  # impulsión de ahu_2 y compuerta VAV_1
    disc = np.tile(np.array([1, 0, 1], dtype=np.int8), (PASOS, 1))
    tr = pd.DataFrame({"timestamp": pd.date_range("2023-01-02 06:05", periods=PASOS, freq="5min"),
                       "reward": -0.1, **{c: 1.0 for c in D.COMPONENTS},
                       "outside_air": 280.0, "recirculation_temp": 295.0})
    for a in AHU_ZONAS:
        k = a.removeprefix("ahu_")
        tr[f"ahu_supply_temp_{k}"] = 285.0 + int(k)
        tr[f"ahu_run_cmd_{k}"], tr[f"ahu_flow_rate_{k}"] = 1.0, 2.0
    d = raiz / building / weather / policy
    d.mkdir(parents=True)
    np.save(d / "obs.npy", obs), np.save(d / "act_cont.npy", cont), np.save(d / "act_disc.npy", disc)
    tr.to_parquet(d / "tracker.parquet", index=False)
    meta = {k: v for k, v in meta.items() if k not in ("floor_plan", "zone_map")}
    (d / "meta.json").write_text(json.dumps(
        meta | {"building": building, "weather": weather, "policy": policy, "steps": PASOS}))
    return temps


@pytest.fixture(scope="module")
def tablas(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("ds")
    temps = crear_episodio(raiz / "raw", "building_train_8", "atlanta_1", "all_off")
    crear_episodio(raiz / "raw", "building_train_7", "denver_5", "v1")
    n = D.build_tables(raiz / "raw", raiz / "out", log=lambda *_: None)
    assert n == {"episodios": 2, "zona_paso": 2 * 3 * PASOS, "edificio_paso": 2 * PASOS,
                 "zona_estatica": 6}
    leer = lambda f: pd.read_parquet(raiz / "out" / f"{f}.parquet")  # noqa: E731
    return leer("zona_paso"), leer("edificio_paso"), leer("zona_estatica"), temps, raiz


def comprobar_tabla_a(a):
    assert list(a.columns) == list(D.COLS_A)
    for col, tipo in D.COLS_A.items():
        if tipo == "category":
            assert isinstance(a[col].dtype, pd.CategoricalDtype), col
        elif tipo == "Int8":
            assert a[col].dropna().astype(int).between(0, 4).all(), col
        else:
            assert a[col].dtype == np.dtype(tipo), col
    assert np.isfinite(a["dT_next"]).all()
    assert a["zone_temp_c"].between(5, 45).all()
    assert not a.duplicated(["episode_id", "step", "vav_id"]).any()
    np.testing.assert_array_equal(a["split"] == "test", a["building"] == D.TEST_BUILDING)
    np.testing.assert_array_equal(a["cv_group"].isna(), a["split"] == "test")
    np.testing.assert_array_equal(a["out_of_band_next_1h"].isna(), ~a["valid_cls"])
    ultimo = a.groupby("episode_id", observed=True)["step"].transform("max")
    np.testing.assert_array_equal(~a["valid_cls"], a["step"] > ultimo - D.HORIZON)


def test_tabla_a_sintetica(tablas):
    a, _, _, temps, _ = tablas
    comprobar_tabla_a(a)
    z = a[(a["episode_id"] == "building_train_8/atlanta_1/all_off") & (a["vav_id"] == "VAV_1")]
    np.testing.assert_allclose(z["zone_temp_c"], temps[:-1, 0] - 273.15, atol=1e-3)
    np.testing.assert_allclose(z["zone_temp_next_c"], temps[1:, 0] - 273.15, atol=1e-3)
    np.testing.assert_allclose(z["dT_next"], 0.1, atol=1e-3)
    # Supera 297 K a partir del paso 30 (297,05): la ventana t+1…t+12 lo alcanza desde t = 18.
    y = z["out_of_band_next_1h"].to_numpy()[:PASOS - 12].astype(int)
    np.testing.assert_array_equal(y, np.arange(PASOS - 12) >= 18)
    np.testing.assert_allclose(z["damper_cmd_frac"], np.linspace(0, 1, PASOS), atol=1e-6)
    np.testing.assert_allclose(z["damper_obs_frac"], 0.1, atol=1e-6)
    assert (z["ahu_on_cmd"] == 1).all() and (z["ahu_zone_count"] == 2).all()
    np.testing.assert_allclose(z["ahu_supply_temp_c"], 286 - 273.15, atol=1e-4)
    v2 = a[a["vav_id"] == "VAV_2"]
    assert (v2["ahu_on_cmd"] == 0).all() and (v2["ahu_zone_count"] == 1).all()
    np.testing.assert_allclose(v2["ahu_sat_cmd_c"], 295 - 273.15, atol=1e-4)


def test_tablas_b_y_c(tablas):
    _, b, c, _, _ = tablas
    assert list(b.columns) == D.COLS_B
    e = b[b["policy"] == "all_off"]
    assert (e["n_zones_out_of_band"].to_numpy()[30:] >= 1).all() and (e["n_ahu_on"] == 1).all()
    assert e["worst_dist_to_band_c"].iloc[-1] == pytest.approx(0.95, abs=1e-3)
    f = c[(c["building"] == "building_train_8") & (c["vav_id"] == "VAV_1")].iloc[0]
    assert f["passive_drift_c_per_h"] == pytest.approx(1.2, abs=1e-3)
    # building_train_7 no tiene episodio all_off: sin firma, pero con sus filas.
    assert c.loc[c["building"] == "building_train_7", "passive_coupling"].isna().all()


def test_muestra_estratificada(tablas):
    a, _, _, _, raiz = tablas
    for n in (60, 10_000):
        D.write_row_sample(raiz / "out" / "zona_paso.parquet", raiz / "m.parquet", n)
        m = pd.read_parquet(raiz / "m.parquet")
        assert len(m) == min(n, len(a)) and list(m.columns) == list(a.columns)
        assert m["building"].value_counts().loc[["building_train_7", "building_train_8"]].nunique() == 1
        unido = m.merge(a, on=["episode_id", "step", "vav_id"], suffixes=("", "_a"))
        np.testing.assert_array_equal(unido["dT_next"], unido["dT_next_a"])
    D.write_row_sample(raiz / "out" / "zona_paso.parquet", raiz / "m.parquet", 10_000,
                       filtro="trainval")
    assert set(pd.read_parquet(raiz / "m.parquet")["split"]) == {"trainval"}

    D.write_row_sample(raiz / "out" / "zona_paso.parquet", raiz / "m.parquet", 50,
                       con_retardos=True)
    m = pd.read_parquet(raiz / "m.parquet")
    z = m[m["vav_id"] == "VAV_1"]
    assert len(z) and m["zone_temp_lag3_c"].notna().all()
    np.testing.assert_allclose(z["zone_temp_c"] - z["zone_temp_lag3_c"], 0.3, atol=1e-3)


def test_muestra_proporcional_por_episodio(tablas):
    a, _, _, _, raiz = tablas
    tabla = raiz / "out" / "zona_paso.parquet"
    m = D.sample_rows(tabla, 101, columnas=["episode_id", "step"]).to_pandas()
    frac = m["episode_id"].value_counts() / a["episode_id"].value_counts() * len(a) / 101
    assert len(m) == 101 and frac.between(0.95, 1.05).all()
    assert m.equals(D.sample_rows(tabla, 101, columnas=["episode_id", "step"]).to_pandas())
    assert sum(len(e) for e in D.iter_episodios(tabla, ["step"])) == len(a)
    assert all(e["episode_id"].nunique() == 1 for e in D.iter_episodios(tabla, ["episode_id"]))


@pytest.mark.skipif(not (DATA_SAMPLE / "zona_paso.parquet").exists(),
                    reason="data/sample lo genera M1-30")
def test_sample_real():
    from sbue.jobs import ZONES

    a = pd.read_parquet(DATA_SAMPLE / "zona_paso.parquet")
    comprobar_tabla_a(a)
    en_marcha = a["ahu_on_cmd"] == 1
    # La compuerta observada en t es efecto de la acción t-1: se mira la fila siguiente.
    g = a[en_marcha].groupby(["episode_id", "vav_id"], observed=True)
    consecutivas = g["step"].diff() == 1
    assert (a.loc[en_marcha, "damper_obs_frac"][consecutivas] >= 0.099).all()
    zonas = a.groupby(["episode_id", "step"], observed=True).size().reset_index(name="n")
    edificio = zonas["episode_id"].astype(str).str.split("/").str[0]
    np.testing.assert_array_equal(zonas["n"], edificio.map(ZONES))


def test_reparto_por_edificio_y_clima():
    assert D.split_of("building_train_8", "atlanta") == D.split_of("building_0509") == "trainval"
    assert D.split_of("building_train_7", "denver") == D.split_of("building_0513") == "test"
    # Minneapolis es de test aunque el edificio sea conocido.
    assert D.split_of("building_train_8", "minneapolis") == "test"
    assert not set(D.TRAINVAL) & set(D.TEST)
