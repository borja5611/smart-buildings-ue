"""Pruebas rápidas de los módulos de modelos y evaluación, con datos sintéticos."""

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression, Ridge

from sbue import evaluacion as E
from sbue import modelos as M

EDIFICIOS = ("a", "b", "c")


@pytest.fixture
def datos():
    rng = np.random.default_rng(42)
    n = 300
    X = pd.DataFrame(rng.normal(size=(n, 3)), columns=["x1", "x2", "x3"])
    grupos = np.repeat(EDIFICIOS, n // 3)
    y = 2 * X["x1"] - X["x2"] + rng.normal(scale=0.1, size=n)
    return X, y, (y > 0).astype(int), grupos


class Espia(Ridge):
    """Apunta con qué filas se ajusta, para comprobar que no ve el edificio de validación."""
    vistos = []

    def fit(self, X, y, **kw):
        Espia.vistos.append(set(X.index))
        return super().fit(X, y, **kw)


def test_medir_respeta_los_grupos(datos):
    X, y, _, grupos = datos
    Espia.vistos = []
    resumen, por_edificio, oof = M.medir("espia", Espia(), X, y, grupos, "regresion")
    assert len(por_edificio) == 3 and {f["edificio"] for f in por_edificio} == set(EDIFICIOS)
    for fila, vistos in zip(por_edificio, Espia.vistos):
        assert not vistos & set(np.flatnonzero(grupos == fila["edificio"]))
    assert resumen["mae"] < 0.2 and resumen["mae_train"] <= resumen["mae"] + 0.05


def test_las_predicciones_fuera_de_pliegue_cubren_todas_las_filas(datos):
    X, y, y_cls, grupos = datos
    _, _, oof = M.medir("lineal", Ridge(), X, y, grupos, "regresion")
    assert oof.notna().all() and oof.index.equals(X.index)
    resumen, _, prob = M.medir("logistica", LogisticRegression(), X, y_cls, grupos, "clasificacion")
    assert prob.between(0, 1).all() and resumen["roc_auc"] > 0.9


def test_la_referencia_se_mide_igual(datos):
    X, y, _, grupos = datos
    resumen, por_edificio = M.medir_referencia("nada cambia", M.referencia_regresion(y), y, grupos, "regresion")
    assert len(por_edificio) == 3 and resumen["mae"] == pytest.approx(np.abs(y).groupby(grupos).mean().mean())


def test_elegir_prefiere_el_sencillo_si_empata():
    t = pd.DataFrame({"modelo": ["nada cambia", "lineal", "hgb", "hgb_ajustado", "bosque"],
                      "mae": [0.70, 0.120, 0.058, 0.044, 0.042], "mae_desv": [0.1, 0.02, 0.014, 0.012, 0.012]})
    nombre, motivo = M.elegir(t, "mae")
    assert nombre == "hgb_ajustado" and "sencillo" in motivo        # empata con el bosque
    t.loc[t["modelo"] == "bosque", "mae"] = 0.020
    assert M.elegir(t, "mae")[0] == "bosque"                         # ahora gana con claridad
    t.loc[t["modelo"] == "lineal", "mae"] = 0.021
    assert M.elegir(t, "mae")[0] == "lineal"                         # y el lineal, si llega a su altura


def test_elegir_con_metrica_que_crece():
    t = pd.DataFrame({"modelo": ["lineal", "hgb", "bosque"], "roc_auc": [0.86, 0.996, 0.997],
                      "roc_auc_desv": [0.02, 0.001, 0.001]})
    assert M.elegir(t, "roc_auc", menor_es_mejor=False, tolerancia=0.0)[0] == "bosque"
    t["roc_auc_desv"] = 0.002
    assert M.elegir(t, "roc_auc", menor_es_mejor=False, tolerancia=0.0)[0] == "hgb"


def test_guardar_modelo_y_sello(datos, tmp_path):
    X, y, _, _ = datos
    ruta = M.guardar_modelo(Ridge().fit(X, y), "prueba", {"objetivo": "dT_next"}, carpeta=tmp_path)
    assert ruta.exists() and (tmp_path / "p4_modelos.json").exists()
    sello = tmp_path / "sello.json"
    primero = E.sellar([ruta], sello)
    assert E.sellar([ruta], sello) == primero                        # sin cambios, pasa
    M.guardar_modelo(Ridge(alpha=5).fit(X, y), "prueba", {}, carpeta=tmp_path)
    with pytest.raises(RuntimeError, match="han cambiado"):
        E.sellar([ruta], sello)


def firma_sintetica():
    rng = np.random.default_rng(42)
    filas = []
    for i, b in enumerate(EDIFICIOS):
        for z in range(12):
            centro = (z % 2) * 3 + i * 0.1
            filas.append({"building": b, "vav_id": f"VAV_{z}", **dict(zip(E.FIRMA, centro + rng.normal(scale=0.1, size=3)))})
    return pd.DataFrame(filas)


def test_el_grupo_no_usa_las_zonas_de_validacion():
    firma = firma_sintetica()
    train, val = firma[firma["building"] != "c"], firma[firma["building"] == "c"]
    g_tr, g_va = E.grupo_en_pliegue(train, val, firma, k=2)
    assert g_tr.index.equals(train.index) and g_va.index.equals(val.index)
    assert (g_tr.sum(axis=1) == 1).all() and (g_va.sum(axis=1) == 1).all()
    # Mover las zonas de validación no debe cambiar el grupo de las de entrenamiento.
    otra = firma.copy()
    otra.loc[otra["building"] == "c", E.FIRMA] += 50
    g_tr2, _ = E.grupo_en_pliegue(train, val, otra, k=2)
    pd.testing.assert_frame_equal(g_tr, g_tr2)


def test_grupos_anomalias_y_deriva():
    firma = firma_sintetica()
    Z = firma[E.FIRMA].to_numpy()
    barrido = E.kmeans_barrido(Z, ks=range(2, 5))
    assert barrido.loc[barrido["silueta"].idxmax(), "k"] == 2
    rara, puntuacion, _ = E.anomalias(Z, contamination=0.1)
    assert 2 <= rara.sum() <= 5 and len(puntuacion) == len(Z)
    d = E.deriva(firma[E.FIRMA], firma[E.FIRMA] + 1, E.FIRMA)
    assert (d["dif_estandarizada"] > 0.5).all() and d["ks"].between(0, 1).all()


def test_errores_por_corte_y_segmentos():
    meta = pd.DataFrame({"building": ["building_0513", "building_0513", "building_train_1", "building_train_7"],
                         "station": ["minneapolis", "denver", "minneapolis", "atlanta"],
                         "policy": ["v1", "v1", "pid", "pid"]})
    assert list(E.segmento(meta)) == ["edificio y clima nuevos", "edificio nuevo, clima conocido",
                                      "edificio conocido, clima nuevo", "edificio de test del kit"]
    t = E.errores_por_corte(meta, [0.0, 1.0, 3.0, 6.0], [0.0, 0.5, 3.0, 5.0])
    assert set(t["corte"]) == {"politica", "ciudad", "cambio_real_c", "segmento"}
    assert t.groupby("corte")["n"].sum().eq(4).all()
    assert t.groupby("corte")["parte_del_error"].sum().round(6).eq(1).all()
    assert t.loc[t["valor"] == "más de 5", "mae"].item() == 1.0


def test_umbral_f2_prefiere_no_perder_positivos():
    y = np.array([0, 0, 0, 1, 1, 1, 1, 0])
    prob = np.array([0.1, 0.2, 0.45, 0.4, 0.6, 0.7, 0.9, 0.55])
    t = M.umbral_f2(y, prob)
    assert t.loc[t["f2"].idxmax(), "umbral"] <= 0.4


def test_todas_las_variables_tienen_descripcion():
    from sbue.features import BINARIAS, CONTINUAS, ESTATICAS, FISICAS
    faltan = [c for c in FISICAS + CONTINUAS + ESTATICAS + BINARIAS if c not in M.DESCRIPCION]
    assert not faltan, faltan
    assert len(set(M.DESCRIPCION.values())) == len(M.DESCRIPCION), "hay dos variables con la misma descripción"


def test_los_modelos_solo_usan_lo_que_se_sabe_al_predecir():
    """D68: las dos medidas tomadas durante el paso no son variables de los modelos."""
    df = M.cargar("p4_trainval", rapido=True)
    X = M.preparar(df)[0]
    assert not set(M.POSTERIORES) & set(X.columns)
    assert set(M.POSTERIORES) <= set(M.preparar(df, con_posteriores=True)[0].columns)
    assert set(M.ORDENES) <= set(X.columns)


def test_los_modelos_guardados_no_usan_variables_posteriores():
    import json
    descripcion = json.loads((M.MODELS / "p4_modelos.json").read_text(encoding="utf-8"))
    for nombre, info in descripcion.items():
        assert not set(M.POSTERIORES) & set(info["variables"]), nombre
