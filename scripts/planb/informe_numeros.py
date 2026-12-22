"""Reúne en un solo fichero todas las cifras que cita el informe.

Lee solo ficheros del repositorio (results/metrics, models/p4_modelos.json, las muestras de desarrollo,
docs/v3/RESULTADOS.md y entrega/informe/02_dataset.md) y escribe results/metrics/informe_numeros.json:
cada clave lleva el valor ya formateado en español y, en "_fuente", de dónde sale.

El informe no contiene cifras escritas a mano: cada una es un marcador {{n:clave}} que el generador
sustituye por el valor de este fichero.

Uso: python scripts/planb/informe_numeros.py
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
from sbue import features as F  # noqa: E402
from sbue.modelos import DESCRIPCION, ORDENES, POSTERIORES, REJILLA_HGB  # noqa: E402
METRICS = RAIZ / "results" / "metrics"
ESP = "\u00a0"   # espacio que no se parte, entre la cifra y su unidad

NOMBRES = {"nada cambia": "nada cambia", "siempre sí": "siempre sí", "persistencia": "persistencia", "lineal": "modelo lineal",
           "arbol": "árbol de decisión", "bosque": "bosque aleatorio", "hgb": "gradient boosting", "hgb_ajustado": "gradient boosting ajustado",
           "mlp": "red neuronal"}
CLAVE_MODELO = {"nada cambia": "nada", "siempre sí": "siempre", "persistencia": "pers", "hgb_ajustado": "hgba", "solo kit": "kit"}
CIUDADES = {"singapore": "Singapur"}     # las demás se escriben igual en español
SEGMENTOS = {"edificio de test del kit": "kit", "todo": "nuevo", "edificio y clima nuevos": "nuevo_ec",
             "edificio nuevo, clima conocido": "nuevo_e", "edificio conocido, clima nuevo": "nuevo_c"}

valores: dict[str, str] = {}
fuentes: dict[str, str] = {}


# --- formato ------------------------------------------------------------------------------------------------------------
def dec(x: float, n: int = 3) -> str:
    texto = f"{abs(float(x)):.{n}f}".replace(".", ",")
    return ("−" if float(x) < 0 and float(texto.replace(",", ".")) != 0 else "") + texto


def con_signo(x: float, n: int = 1) -> str:
    return ("+" if float(x) > 0 else "") + dec(x, n)


def ent(x: float) -> str:
    return f"{int(round(float(x))):,}".replace(",", ".")


def pct(x: float, n: int = 1, signo: bool = False) -> str:
    return (con_signo(x, n) if signo else dec(x, n)) + ESP + "%"


def millones(x: float, n: int = 1) -> str:
    return dec(float(x) / 1e6, n).removesuffix(",0") + " millones"


def slug(texto) -> str:
    plano = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", plano).strip("_")


def pon(clave: str, valor: str, fuente: str) -> None:
    if clave in valores:
        raise SystemExit(f"clave repetida: {clave}")
    valores[clave], fuentes[clave] = str(valor), fuente


def csv(nombre: str) -> pd.DataFrame:
    return pd.read_csv(METRICS / nombre)


def fila(tabla: pd.DataFrame, **filtros) -> pd.Series:
    seleccion = tabla
    for columna, valor in filtros.items():
        seleccion = seleccion[seleccion[columna] == valor]
    if len(seleccion) != 1:
        raise SystemExit(f"se esperaba una fila con {filtros} y hay {len(seleccion)}")
    return seleccion.iloc[0]


def describe(variable: str) -> str:
    """Nombre legible de una variable, en minúscula para ir dentro de una frase."""
    texto = DESCRIPCION.get(variable, variable)
    return texto[0].lower() + texto[1:]


def ciudad(nombre) -> str:
    return CIUDADES.get(str(nombre), str(nombre).capitalize())


def modelo_clave(nombre: str) -> str:
    return CLAVE_MODELO.get(nombre, nombre)


# --- datos y contexto ---------------------------------------------------------------------------------------------------
def datos() -> None:
    texto = (RAIZ / "entrega" / "informe" / "02_dataset.md").read_text(encoding="utf-8")
    origen = "entrega/informe/02_dataset.md"
    pon("ctx_pasos_episodio", re.search(r"\((\d+) pasos de cinco minutos\)", texto)[1], f"{origen}, apartado 2.2")
    kit, nuevos = int(re.search(r"\*\*(\d+) episodios\*\*", texto)[1]), int(re.search(r": (\d+) episodios y", texto)[1])
    pon("ds_episodios_kit", ent(kit), f"{origen}, apartado 2.2")
    pon("ds_episodios_nuevos", ent(nuevos), f"{origen}, apartado 2.5")
    pon("ds_episodios_total", ent(kit + nuevos), f"{origen}, suma de los apartados 2.2 y 2.5")
    filas_kit = int(re.search(r"`zona_paso` \| una zona en un paso \| ([\d.]+)", texto)[1].replace(".", ""))
    pon("ds_filas_kit", millones(filas_kit), f"{origen}, tabla del apartado 2.3 (zona_paso)")
    pon("ds_filas_nuevos", re.search(r"y (\d+ millones) de filas", texto)[1], f"{origen}, apartado 2.5")

    p = csv("puntuaciones.csv")
    kit_p, nuevo_p = p[p["conjunto"] == "kit"], p[p["conjunto"] == "nuevo"]
    pon("ds_escenarios_kit", ent(len(kit_p[["edificio", "clima"]].drop_duplicates())), "puntuaciones.csv, pares edificio-clima del conjunto kit")
    pon("ds_escenarios_nuevos", ent(len(nuevo_p[["edificio", "clima"]].drop_duplicates())), "puntuaciones.csv, pares edificio-clima del conjunto nuevo")
    pon("ds_edificios_kit", ent(kit_p["edificio"].nunique()), "puntuaciones.csv, edificios del conjunto kit")
    solo_nuevos = set(nuevo_p["edificio"]) - set(kit_p["edificio"])
    pon("ds_edificios_nuevos", ent(len(solo_nuevos)), "puntuaciones.csv, edificios que solo están en el conjunto nuevo")
    pon("ds_edificios_total", ent(kit_p["edificio"].nunique() + len(solo_nuevos)), "puntuaciones.csv, edificios distintos")

    for clave, ruta in (("part_trainval_filas", "data/sample/p4_trainval.parquet"), ("part_nuevos_filas", "data/sample/p4_edificios_nuevos.parquet"),
                        ("part_trainval_1m_filas", "data/ampliado/p4_trainval_1M.parquet"),
                        ("part_nuevos_500k_filas", "data/ampliado/p4_edificios_nuevos_500k.parquet")):
        pon(clave, ent(pq.ParquetFile(RAIZ / ruta).metadata.num_rows), f"{ruta}, número de filas")
    muestra = pd.read_parquet(RAIZ / "data/sample/p4_trainval.parquet", columns=["policy", "building", "out_of_band_next_1h"])
    pon("ds_politicas", ent(muestra["policy"].nunique()), "data/sample/p4_trainval.parquet, políticas distintas")
    pon("ds_positivos_pct", pct(100 * muestra["out_of_band_next_1h"].mean(), 0), "data/sample/p4_trainval.parquet, media de out_of_band_next_1h")
    descripcion = json.loads((RAIZ / "models" / "p4_modelos.json").read_text(encoding="utf-8"))
    primero = next(iter(descripcion.values()))
    pon("ds_variables", ent(len(primero["variables"])), "models/p4_modelos.json, lista de variables")

    # Preprocesamiento: tipos de variable, duplicados y nulos de la muestra de desarrollo.
    continuas = [v for v in F.CONTINUAS if v not in POSTERIORES]
    pon("pre_continuas", ent(len(continuas)), "src/sbue/features.py, lista CONTINUAS sin las POSTERIORES de modelos.py")
    pon("pre_binarias", ent(len(F.BINARIAS)), "src/sbue/features.py, lista BINARIAS")
    pon("pre_fisicas", ent(len(F.FISICAS)), "src/sbue/features.py, lista FISICAS")
    pon("pre_posteriores", ent(len(POSTERIORES)), "src/sbue/modelos.py, lista POSTERIORES")
    pon("pre_ordenes", ent(len(ORDENES)), "src/sbue/modelos.py, lista ORDENES")
    pon("pre_variables_antes", ent(len(F.CONTINUAS) + len(F.BINARIAS) + len(F.FISICAS)), "src/sbue/features.py, todas las listas")
    if len(continuas) + len(F.BINARIAS) + len(F.FISICAS) != len(primero["variables"]):
        raise SystemExit("las listas de variables no suman las del modelo")
    claves = pd.read_parquet(RAIZ / "data/sample/p4_trainval.parquet", columns=["episode_id", "vav_id", "step"])
    pon("pre_duplicados", ent(claves.duplicated().sum()), "data/sample/p4_trainval.parquet, filas con el mismo episodio, zona y paso")
    pon("pre_nulos_cls_pct", pct(100 * muestra["out_of_band_next_1h"].isna().mean(), 2),
        "data/sample/p4_trainval.parquet, filas sin out_of_band_next_1h")
    combinaciones = 1
    for opciones in REJILLA_HGB.values():
        combinaciones *= len(opciones)
    pon("hpo_espacio", ent(combinaciones), "src/sbue/modelos.py, combinaciones posibles de REJILLA_HGB")
    pon("hpo_parametros", ent(len(REJILLA_HGB)), "src/sbue/modelos.py, hiperparámetros de REJILLA_HGB")

    dt = pd.read_parquet(RAIZ / "data/sample/p4_trainval.parquet", columns=["dT_next"])["dT_next"].dropna()
    pon("eda_dt_min", dec(dt.min(), 1), "data/sample/p4_trainval.parquet, mínimo de dT_next")
    pon("eda_dt_max", dec(dt.max(), 1), "data/sample/p4_trainval.parquet, máximo de dT_next")
    pon("eda_dt_fuera15", ent((dt.abs() > 15).sum()), "data/sample/p4_trainval.parquet, filas con |dT_next| > 15 (fuera de la figura)")
    pon("eda_dt_dentro01_pct", pct(100 * (dt.abs() < 0.1).mean(), 0), "data/sample/p4_trainval.parquet, filas con |dT_next| < 0,1")

    h = csv("hipotesis_retardo.csv").groupby("grupo")[["h2_misma_fila", "h2_con_retardo"]].mean()
    for grupo, sufijo in (("entrenamiento", ""), ("test", "_test")):
        pon(f"eda_h2_misma_fila{sufijo}", dec(h.loc[grupo, "h2_misma_fila"], 2), f"hipotesis_retardo.csv, media de h2_misma_fila, grupo {grupo}")
        pon(f"eda_h2_con_retardo{sufijo}", dec(h.loc[grupo, "h2_con_retardo"], 2), f"hipotesis_retardo.csv, media de h2_con_retardo, grupo {grupo}")


# --- notebook 08: modelos -----------------------------------------------------------------------------------------------
def modelos() -> None:
    final = json.loads((METRICS / "08_modelo_final.json").read_text(encoding="utf-8"))
    if final["rapido"]:
        raise SystemExit("08_modelo_final.json viene de una prueba rápida: ejecuta el notebook 08 completo")

    reg = csv("08_cv_regresion.csv")
    for _, f in reg.iterrows():
        m, origen = modelo_clave(f["modelo"]), f"08_cv_regresion.csv, fila {f['modelo']}"
        pon(f"cv_reg_{m}_mae", dec(f["mae"]), f"{origen}, mae")
        pon(f"cv_reg_{m}_mae_desv", dec(f["mae_desv"]), f"{origen}, mae_desv")
        pon(f"cv_reg_{m}_mae_pm", f"{dec(f['mae'])} ± {dec(f['mae_desv'])}", f"{origen}, mae y mae_desv")
        pon(f"cv_reg_{m}_r2", dec(f["r2"]), f"{origen}, r2")
        pon(f"cv_reg_{m}_rmse", dec(f["rmse"]), f"{origen}, rmse")
        if pd.notna(f["mae_train"]):
            pon(f"cv_reg_{m}_mae_train", dec(f["mae_train"]), f"{origen}, mae_train")
            pon(f"cv_reg_{m}_cociente", dec(f["mae"] / f["mae_train"], 1), f"{origen}, mae / mae_train")
    cls = csv("08_cv_clasificacion.csv")
    for _, f in cls.iterrows():
        m, origen = modelo_clave(f["modelo"]), f"08_cv_clasificacion.csv, fila {f['modelo']}"
        for columna, clave in (("f1", "f1"), ("roc_auc", "auc"), ("accuracy", "acc"), ("recall", "recall"), ("precision", "precision")):
            pon(f"cv_cls_{m}_{clave}", dec(f[columna]), f"{origen}, {columna}")
        pon(f"cv_cls_{m}_f1_pm", f"{dec(f['f1'])} ± {dec(f['f1_desv'])}", f"{origen}, f1 y f1_desv")
        pon(f"cv_cls_{m}_auc_pm", f"{dec(f['roc_auc'])} ± {dec(f['roc_auc_desv'])}", f"{origen}, roc_auc y roc_auc_desv")
        if pd.notna(f["roc_auc_train"]):
            pon(f"cv_cls_{m}_auc_train", dec(f["roc_auc_train"]), f"{origen}, roc_auc_train")
            pon(f"cv_cls_{m}_f1_train", dec(f["f1_train"]), f"{origen}, f1_train")

    reg, cls = reg.set_index("modelo"), cls.set_index("modelo")
    pon("cv_cls_pers_acc_pct", pct(100 * cls.loc["persistencia", "accuracy"], 0), "08_cv_clasificacion.csv, fila persistencia, accuracy")
    detalle = csv("08_cv_por_edificio.csv")
    detalle = detalle[(detalle["tarea"] == "regresion") & (detalle["modelo"] != "nada cambia")]
    tres = detalle.assign(puesto=detalle.groupby("edificio")["mae"].rank()).query("puesto <= 3").groupby("edificio")["modelo"].apply(frozenset)
    pon("cv_reg_tres_mejores_iguales", ent((tres == tres.iloc[0]).sum()), "08_cv_por_edificio.csv, edificios con los mismos tres mejores modelos")
    pon("cv_reg_edificios", ent(len(tres)), "08_cv_por_edificio.csv, edificios")
    origen = "08_modelo_final.json"
    for tarea, clave in (("regresion", "reg"), ("clasificacion", "cls")):
        elegido = final[tarea]["elegido"]
        pon(f"final_{clave}_nombre", NOMBRES[elegido], f"{origen}, {tarea}.elegido")
        pon(f"final_{clave}_nombre_mayus", NOMBRES[elegido].capitalize(), f"{origen}, {tarea}.elegido")
        for parametro, valor in final[tarea]["parametros_hgb"].items():
            pon(f"hpo_{clave}_{parametro}", dec(valor, 2).rstrip("0").rstrip(",") if isinstance(valor, float) else ent(valor),
                f"{origen}, {tarea}.parametros_hgb.{parametro}")
    e_reg, e_cls = final["regresion"]["elegido"], final["clasificacion"]["elegido"]
    pon("cv_reg_final_mae", dec(reg.loc[e_reg, "mae"]), f"08_cv_regresion.csv, fila {e_reg}, mae")
    pon("cv_reg_final_mae_pm", f"{dec(reg.loc[e_reg, 'mae'])} ± {dec(reg.loc[e_reg, 'mae_desv'])}", f"08_cv_regresion.csv, fila {e_reg}")
    del_elegido = detalle.loc[detalle["modelo"] == e_reg, "mae"]
    pon("cv_reg_final_edificio_min", dec(del_elegido.min()), f"08_cv_por_edificio.csv, {e_reg}, mae mínimo entre edificios")
    pon("cv_reg_final_edificio_max", dec(del_elegido.max()), f"08_cv_por_edificio.csv, {e_reg}, mae máximo entre edificios")
    pon("cv_reg_final_veces", dec(reg.loc["nada cambia", "mae"] / reg.loc[e_reg, "mae"], 0), f"08_cv_regresion.csv, nada cambia / {e_reg}")
    pon("cv_cls_final_f1", dec(cls.loc[e_cls, "f1"]), f"08_cv_clasificacion.csv, fila {e_cls}, f1")
    pon("cv_cls_final_auc", dec(cls.loc[e_cls, "roc_auc"]), f"08_cv_clasificacion.csv, fila {e_cls}, roc_auc")
    mejor_reg = reg.drop(index="nada cambia")["mae"].idxmin()
    pon("cv_reg_mejor_nombre", NOMBRES[mejor_reg], "08_cv_regresion.csv, modelo de menor mae")
    pon("cv_reg_mejor_mae", dec(reg.loc[mejor_reg, "mae"]), "08_cv_regresion.csv, menor mae")
    pon("cv_reg_final_vs_mejor", dec(abs(reg.loc[e_reg, "mae"] - reg.loc[mejor_reg, "mae"]), 4), f"08_cv_regresion.csv, {e_reg} − {mejor_reg}")
    pon("hpo_reg_mejora_pct", pct(100 * (1 - reg.loc["hgb_ajustado", "mae"] / reg.loc["hgb", "mae"]), 0), "08_cv_regresion.csv, hgb_ajustado frente a hgb")
    pon("cv_reg_bosque_vs_hgba_pct", pct(100 * (reg.loc["hgb_ajustado", "mae"] / reg.loc["bosque", "mae"] - 1), 1, signo=True),
        "08_cv_regresion.csv, hgb_ajustado frente a bosque")
    pon("cv_reg_tiempo_bosque_s", dec(reg.loc["bosque", "ajuste_s"], 0), "08_cv_regresion.csv, fila bosque, ajuste_s")
    pon("cv_reg_tiempo_hgba_s", dec(reg.loc["hgb_ajustado", "ajuste_s"], 0), "08_cv_regresion.csv, fila hgb_ajustado, ajuste_s")

    hpo = csv("08_hpo_regresion.csv")
    pon("hpo_reg_mejor_validacion", dec(hpo["validacion"].iloc[0], 4), "08_hpo_regresion.csv, puesto 1, validacion")
    anidada = csv("08_cv_anidada.csv")
    exterior = anidada["mae_exterior"].mean()
    referencia = anidada["mae_referencia"].mean()
    pon("anid_mae_exterior", dec(exterior, 4), "08_cv_anidada.csv, media de mae_exterior")
    pon("anid_mae_referencia", dec(referencia, 4), "08_cv_anidada.csv, media de mae_referencia")
    pon("anid_diferencia_pct", pct(100 * (exterior / referencia - 1), 1, signo=True),
        "08_cv_anidada.csv, media de mae_exterior frente a media de mae_referencia")
    pon("anid_lectura", "La diferencia es pequeña: elegir los hiperparámetros mirando la validación no ha inflado el resultado."
        if exterior / referencia < 1.05 else "La búsqueda era optimista: la cifra que se puede citar es la exterior.",
        "08_cv_anidada.csv, según si mae_exterior supera en un 5 % a mae_referencia")
    pon("anid_combinaciones", ent(anidada["parametros"].nunique()), "08_cv_anidada.csv, combinaciones distintas en parametros")
    pon("anid_n_iter", "8", "scripts/planb/celdas_08.py, n_iter de cv_anidada_hgb")
    anid_cls = csv("08_cv_anidada_clasificacion.csv")
    pon("anid_cls_auc_exterior", dec(anid_cls["roc_auc_exterior"].mean(), 4), "08_cv_anidada_clasificacion.csv, media de roc_auc_exterior")
    pon("anid_cls_auc_referencia", dec(anid_cls["roc_auc_referencia"].mean(), 4), "08_cv_anidada_clasificacion.csv, media de roc_auc_referencia")
    pon("anid_pliegues", ent(len(anidada)), "08_cv_anidada.csv, número de filas")
    lineal = csv("08_hpo_lineal_regresion.csv")
    pon("hpo_lineal_reg_mejor", dec(lineal["validacion"].min(), 4), "08_hpo_lineal_regresion.csv, validacion mínima")
    pon("hpo_lineal_reg_peor", dec(lineal["validacion"].max(), 4), "08_hpo_lineal_regresion.csv, validacion máxima")
    pon("hpo_reg_intentos", ent(len(hpo)), "08_hpo_regresion.csv, número de filas")
    pon("hpo_cls_intentos", ent(len(csv("08_hpo_clasificacion.csv"))), "08_hpo_clasificacion.csv, número de filas")
    pon("cv_reg_margen", dec(reg.loc[mejor_reg, "mae_desv"], 4), "08_cv_regresion.csv, mae_desv del modelo de menor mae")
    total = pq.ParquetFile(RAIZ / "data/sample/p4_trainval.parquet").metadata.num_rows
    pon("anid_datos", "la mitad de los episodios de cada edificio" if anidada["n"].sum() < 0.75 * total else "todos los datos de desarrollo",
        "08_cv_anidada.csv, suma de n frente a las filas de p4_trainval")

    curva = csv("08_curva_validacion.csv").sort_values("max_leaf_nodes")
    pon("cval_hojas_min", ent(curva["max_leaf_nodes"].iloc[0]), "08_curva_validacion.csv, primer valor")
    pon("cval_hojas_max", ent(curva["max_leaf_nodes"].iloc[-1]), "08_curva_validacion.csv, último valor")
    pon("cval_mae_min_hojas", dec(curva["mae"].iloc[0]), "08_curva_validacion.csv, mae con menos hojas")
    pon("cval_mae_max_hojas", dec(curva["mae"].iloc[-1]), "08_curva_validacion.csv, mae con más hojas")
    pon("cval_train_min_hojas", dec(curva["mae_train"].iloc[0]), "08_curva_validacion.csv, mae_train con menos hojas")
    pon("cval_train_max_hojas", dec(curva["mae_train"].iloc[-1]), "08_curva_validacion.csv, mae_train con más hojas")
    pon("cval_hojas_penultimo", ent(curva["max_leaf_nodes"].iloc[-2]), "08_curva_validacion.csv, penúltimo valor")
    pon("cval_cambio_ultimo_pct", pct(100 * (1 - curva["mae"].iloc[-1] / curva["mae"].iloc[-2]), 1), "08_curva_validacion.csv, mae: último frente a penúltimo")
    pon("cval_train_cambio_ultimo_pct", pct(100 * (1 - curva["mae_train"].iloc[-1] / curva["mae_train"].iloc[-2]), 0),
        "08_curva_validacion.csv, mae_train: último frente a penúltimo")

    ret = csv("08_retardo.csv").set_index("modelo")
    for nombre, clave in (("lineal", "lineal"), ("hgb_ajustado", "hgba")):
        origen = f"08_retardo.csv, fila {nombre}"
        pon(f"ret_{clave}_con", dec(ret.loc[nombre, "mae_con"]), f"{origen}, mae_con")
        pon(f"ret_{clave}_sin", dec(ret.loc[nombre, "mae_sin"]), f"{origen}, mae_sin")
        pon(f"ret_{clave}_veces", dec(ret.loc[nombre, "veces_peor_sin"], 1), f"{origen}, veces_peor_sin")
        pon(f"ret_{clave}_sin_aire", dec(ret.loc[nombre, "mae_sin_aire"]), f"{origen}, mae_sin_aire")
        pon(f"ret_{clave}_veces_sin_aire", dec(ret.loc[nombre, "veces_peor_sin_aire"], 1), f"{origen}, veces_peor_sin_aire")

    # Qué se sabe en el momento de predecir (D68)
    disp = csv("08_variables_disponibles.csv").set_index(["juego", "tarea"])
    for juego, clave in (("con las dos medidas durante el paso", "post"), ("modelo final", "final"), ("sin las órdenes del paso", "sinord")):
        origen = f"08_variables_disponibles.csv, {juego}"
        pon(f"disp_{clave}_vars", ent(disp.loc[(juego, "regresion"), "variables"]), f"{origen}, variables")
        pon(f"disp_{clave}_mae", dec(disp.loc[(juego, "regresion"), "mae"], 4), f"{origen}, regresion, mae")
        pon(f"disp_{clave}_auc", dec(disp.loc[(juego, "clasificacion"), "roc_auc"], 4), f"{origen}, clasificacion, roc_auc")
        pon(f"disp_{clave}_f1", dec(disp.loc[(juego, "clasificacion"), "f1"], 3), f"{origen}, clasificacion, f1")
    for clave in ("post", "sinord"):
        juego = {"post": "con las dos medidas durante el paso", "sinord": "sin las órdenes del paso"}[clave]
        cambio = 100 * (disp.loc[(juego, "regresion"), "mae"] / disp.loc[("modelo final", "regresion"), "mae"] - 1)
        pon(f"disp_{clave}_vs_final_pct", pct(cambio, 1, signo=True), f"08_variables_disponibles.csv, mae de {juego} frente al modelo final")

    # La alarma en validación, separando zonas que ahora están dentro y fuera de la banda
    al = csv("08_alarma_dentro.csv").set_index(["zonas", "umbral"])
    for zonas, z in (("todas", "todas"), ("dentro de la banda ahora", "dentro"), ("fuera de la banda ahora", "fuera")):
        for umbral_, u in (("elegido", ""), ("0,50", "_u50")):
            f = al.loc[(zonas, umbral_)]
            origen = f"08_alarma_dentro.csv, {zonas}, umbral {umbral_}"
            for columna in ("precision", "recall", "f1"):
                pon(f"cv_alarma_{z}_{columna}{u}", dec(f[columna]), f"{origen}, {columna}")
            for columna in ("filas", "sin_aviso", "falsas_alarmas"):
                pon(f"cv_alarma_{z}_{columna}{u}", ent(f[columna]), f"{origen}, {columna}")
    pon("cv_alarma_dentro_filas_pct", pct(100 * al.loc[("dentro de la banda ahora", "elegido"), "filas"] / al.loc[("todas", "elegido"), "filas"], 0),
        "08_alarma_dentro.csv, filas dentro / todas")

    nue = csv("08_edificios_nuevos.csv").set_index(["tarea", "modelo"])
    origen = "08_edificios_nuevos.csv"
    pon("nue_reg_nada_mae", dec(nue.loc[("regresion", "nada cambia"), "mae"]), f"{origen}, regresion / nada cambia, mae")
    pon("nue_reg_hgba_mae", dec(nue.loc[("regresion", "hgb_ajustado"), "mae"]), f"{origen}, regresion / hgb_ajustado, mae")
    pon("nue_reg_veces", dec(nue.loc[("regresion", "nada cambia"), "mae"] / nue.loc[("regresion", "hgb_ajustado"), "mae"], 0),
        f"{origen}, nada cambia / hgb_ajustado")
    pon("nue_cls_hgba_f1", dec(nue.loc[("clasificacion", "hgb_ajustado"), "f1"]), f"{origen}, clasificacion / hgb_ajustado, f1")
    pon("nue_cls_hgba_auc", dec(nue.loc[("clasificacion", "hgb_ajustado"), "roc_auc"]), f"{origen}, clasificacion / hgb_ajustado, roc_auc")
    pon("nue_cls_pers_f1", dec(nue.loc[("clasificacion", "persistencia"), "f1"]), f"{origen}, clasificacion / persistencia, f1")

    apr = csv("08_curva_aprendizaje.csv").sort_values("filas")
    en = lambda n: apr.loc[(apr["filas"] - n).abs().idxmin(), "mae"]
    pon("apr_mae_30k", dec(en(30_000)), "08_curva_aprendizaje.csv, mae con unas 30.000 filas")
    pon("apr_mae_300k", dec(en(300_000), 4), "08_curva_aprendizaje.csv, mae con unas 300.000 filas")
    pon("apr_mae_1m", dec(en(1_000_000), 4), "08_curva_aprendizaje.csv, mae con un millón de filas")
    pon("apr_cambio_1m_pct", pct(-100 * final["mejora_con_un_millon"], 1, signo=True), "08_modelo_final.json, mejora_con_un_millon")
    pon("final_datos", "las muestras ampliadas" if final["datos_finales"] == "data/ampliado" else "las muestras normales", "08_modelo_final.json, datos_finales")
    for nombre, info in final["modelos"].items():
        pon(f"mod_{nombre}_filas", ent(info["filas"]), f"08_modelo_final.json, modelos.{nombre}.filas")
        pon(f"mod_{nombre}_mb", dec(info["mb"], 1), f"08_modelo_final.json, modelos.{nombre}.mb")

    imp = csv("08_importancia.csv")
    for i in range(5):
        texto = imp["descripcion"].iloc[i]
        pon(f"imp_{i + 1}_variable", texto[0].lower() + texto[1:], f"08_importancia.csv, fila {i + 1}, descripcion")
        pon(f"imp_{i + 1}_valor", dec(imp["importancia"].iloc[i], 2), f"08_importancia.csv, fila {i + 1}, importancia")
    pon("imp_top3_pct", pct(100 * imp["importancia"].head(3).sum() / imp["importancia"].clip(lower=0).sum(), 0), "08_importancia.csv, tres primeras sobre el total")

    umb = csv("08_umbral.csv")
    elegido, medio = fila(umb, elegido=True), fila(umb, umbral=0.5)
    pon("umb_valor", dec(elegido["umbral"], 2), "08_umbral.csv, fila elegida, umbral")
    for nombre, f in (("elegido", elegido), ("050", medio)):
        for columna in ("precision", "recall", "f1", "f2"):
            pon(f"umb_{nombre}_{columna}", dec(f[columna]), f"08_umbral.csv, umbral {f['umbral']:.2f}, {columna}")


# --- notebook 09: no supervisado y evaluación ---------------------------------------------------------------------------
def no_supervisado() -> None:
    r = json.loads((METRICS / "09_clusters_resumen.json").read_text(encoding="utf-8"))
    origen = "09_clusters_resumen.json"
    pon("clu_zonas", ent(r["zonas"]), f"{origen}, zonas")
    pon("clu_k", ent(r["k"]), f"{origen}, k")
    pon("clu_silueta", dec(r["silueta"], 2), f"{origen}, silueta")
    pon("clu_silueta_k3", dec(r["silueta_k3"], 2), f"{origen}, silueta_k3")
    pon("clu_ari", dec(r["ari_ward"], 2), f"{origen}, ari_ward")
    pon("clu_ari_k3", dec(r["ari_ward_k3"], 2), f"{origen}, ari_ward_k3")
    barrido = csv("09_clusters_k.csv")
    pon("clu_silueta_min", dec(barrido["silueta"].min(), 2), "09_clusters_k.csv, silueta mínima")
    perfil = csv("09_clusters_perfil.csv").sort_values("passive_coupling_media").reset_index(drop=True)
    for i, f in perfil.iterrows():     # ordenados de menos a más expuestos al exterior
        etiqueta = "protegidas" if i == 0 else "expuestas" if i == len(perfil) - 1 else f"grupo{i}"
        origen = f"09_clusters_perfil.csv, grupo {int(f['grupo'])}"
        pon(f"clu_{etiqueta}_zonas", ent(f["zonas"]), f"{origen}, zonas")
        pon(f"clu_{etiqueta}_deriva", con_signo(f["passive_drift_c_per_h_media"], 2), f"{origen}, passive_drift_c_per_h_media")
        pon(f"clu_{etiqueta}_acoplamiento", dec(f["passive_coupling_media"], 3), f"{origen}, passive_coupling_media")
        pon(f"clu_{etiqueta}_variacion", dec(f["drift_std_media"], 2), f"{origen}, drift_std_media")

    ano = csv("09_anomalias.csv")
    raras = ano[ano["anomala"]]
    pon("ano_n", ent(len(raras)), "09_anomalias.csv, zonas con anomala = True")
    reparto = raras["building"].value_counts()
    pon("ano_edificio_principal", reparto.index[0], "09_anomalias.csv, edificio con más zonas anómalas")
    pon("ano_edificio_principal_n", ent(reparto.iloc[0]), "09_anomalias.csv, zonas anómalas de ese edificio")
    pon("ano_acoplamiento_veces", dec(raras["passive_coupling"].median() / ano.loc[~ano["anomala"], "passive_coupling"].median(), 1),
        "09_anomalias.csv, mediana de passive_coupling: anómalas / normales")
    err = csv("09_anomalias_error.csv").set_index("zonas")
    for nombre, clave in (("normales", "normales"), ("anómalas", "anomalas")):
        origen = f"09_anomalias_error.csv, fila {nombre}"
        pon(f"ano_mae_{clave}", dec(err.loc[nombre, "mae"]), f"{origen}, mae")
        pon(f"ano_mae_{clave}_ic", f"de {dec(err.loc[nombre, 'ic95_bajo'])} a {dec(err.loc[nombre, 'ic95_alto'])}", f"{origen}, ic95_bajo e ic95_alto")
    pon("ano_mae_veces", dec(err.loc["anómalas", "mae"] / err.loc["normales", "mae"], 1), "09_anomalias_error.csv, anómalas / normales")

    var = csv("09_cluster_como_variable.csv").set_index("modelo")
    origen = "09_cluster_como_variable.csv"
    pon("var_base_mae", dec(var.loc["base", "mae"], 4), f"{origen}, fila base, mae")
    pon("var_grupo_mae", dec(var.loc["base + grupo", "mae"], 4), f"{origen}, fila base + grupo, mae")
    pon("var_firma_mae", dec(var.loc["base + firma", "mae"], 4), f"{origen}, fila base + firma, mae")
    pon("var_grupo_cambio_pct", pct(var.loc["base + grupo", "cambio_pct"], 1, signo=True), f"{origen}, fila base + grupo, cambio_pct")
    pon("var_firma_cambio_pct", pct(var.loc["base + firma", "cambio_pct"], 1, signo=True), f"{origen}, fila base + firma, cambio_pct")
    pon("var_desv_pct", pct(100 * var.loc["base", "mae_desv"] / var.loc["base", "mae"], 0), f"{origen}, fila base, mae_desv / mae")

    der = csv("09_deriva.csv").sort_values("ks", ascending=False)
    pon("der_1_variable", describe(der["variable"].iloc[0]), "09_deriva.csv, variable de mayor ks")
    pon("der_1_ks", dec(der["ks"].iloc[0], 2), "09_deriva.csv, mayor ks")
    pon("der_2_variable", describe(der["variable"].iloc[1]), "09_deriva.csv, segunda variable por ks")
    pon("der_2_ks", dec(der["ks"].iloc[1], 2), "09_deriva.csv, segundo ks")
    pon("der_n_sobre_01", ent((der["ks"] > 0.1).sum()), "09_deriva.csv, variables con ks > 0,1")
    pon("der_n", ent(len(der)), "09_deriva.csv, número de variables")


def evaluacion() -> None:
    sello = json.loads((METRICS / "09_sello.json").read_text(encoding="utf-8"))
    pon("sello_fecha", str(sello["fecha"])[:10], "09_sello.json, fecha")
    anterior = json.loads((METRICS / "anterior" / "09_sello.json").read_text(encoding="utf-8"))
    pon("sello_fecha_anterior", str(anterior["fecha"])[:10], "anterior/09_sello.json, fecha")

    al = csv("09_test_alarma_dentro.csv")
    for ev, e in (("independiente (edificios y clima nuevos)", "ind"), ("secundaria (edificio de test del kit)", "kit")):
        for zonas, z in (("todas", "todas"), ("dentro de la banda ahora", "dentro"), ("fuera de la banda ahora", "fuera")):
            for es_elegido, u in ((True, ""), (False, "_u50")):
                g = al[(al["evaluacion"] == ev) & (al["zonas"] == zonas)]
                f = g[(g["umbral"] - 0.5).abs() > 1e-9].iloc[0] if es_elegido else g[(g["umbral"] - 0.5).abs() < 1e-9].iloc[0]
                origen = f"09_test_alarma_dentro.csv, {ev}, {zonas}, umbral {f['umbral']:.2f}"
                for columna in ("precision", "recall", "f1"):
                    pon(f"test_alarma_{e}_{z}_{columna}{u}", dec(f[columna]), f"{origen}, {columna}")
                for columna in ("filas", "positivos", "sin_aviso", "falsas_alarmas"):
                    pon(f"test_alarma_{e}_{z}_{columna}{u}", ent(f[columna]), f"{origen}, {columna}")
        d5, du = (al[(al["evaluacion"] == ev) & (al["zonas"] == "dentro de la banda ahora")].set_index("umbral").sort_index().iloc[i] for i in (1, 0))
        pon(f"test_alarma_{e}_evita", ent(d5["sin_aviso"] - du["sin_aviso"]), f"09_test_alarma_dentro.csv, {ev}, dentro: sin_aviso a 0,50 menos al umbral")
        pon(f"test_alarma_{e}_extra", ent(du["falsas_alarmas"] - d5["falsas_alarmas"]), f"09_test_alarma_dentro.csv, {ev}, dentro: falsas alarmas de más")

    ad = csv("09_antes_despues.csv")
    pon("ad_mae_cambio_min", pct(ad["cambio_mae_pct"].min(), 1, signo=True), "09_antes_despues.csv, mínimo de cambio_mae_pct")
    pon("ad_mae_cambio_max", pct(ad["cambio_mae_pct"].max(), 1, signo=True), "09_antes_despues.csv, máximo de cambio_mae_pct")
    pon("ad_f1_cambio_min", con_signo((ad["f1_ahora"] - ad["f1_antes"]).min(), 3), "09_antes_despues.csv, mínimo de f1_ahora - f1_antes")
    pon("ad_f1_cambio_max", con_signo((ad["f1_ahora"] - ad["f1_antes"]).max(), 3), "09_antes_despues.csv, máximo de f1_ahora - f1_antes")
    for segmento, s in SEGMENTOS.items():
        f = ad[ad["segmento"] == segmento]
        if len(f) == 1:
            pon(f"ad_{s}_mae_antes", dec(f["mae_antes"].iloc[0]), f"09_antes_despues.csv, {segmento}, mae_antes")
            pon(f"ad_{s}_f1_antes", dec(f["f1_antes"].iloc[0]), f"09_antes_despues.csv, {segmento}, f1_antes")
    umbral_antes = json.loads((METRICS / "anterior" / "08_modelo_final.json").read_text(encoding="utf-8"))["clasificacion"]["umbral"]
    pon("ad_umbral_antes", dec(umbral_antes, 2), "anterior/08_modelo_final.json, clasificacion.umbral")
    umbral = fila(csv("08_umbral.csv"), elegido=True)["umbral"]

    reg = csv("09_test_regresion.csv")
    for _, f in reg.iterrows():
        s, m = SEGMENTOS[f["segmento"]], modelo_clave(f["modelo"])
        origen = f"09_test_regresion.csv, {f['conjunto']} / {f['segmento']} / {f['modelo']}"
        pon(f"test_{s}_reg_{m}_mae", dec(f["mae"]), f"{origen}, mae")
        pon(f"test_{s}_reg_{m}_rmse", dec(f["rmse"]), f"{origen}, rmse")
        pon(f"test_{s}_reg_{m}_r2", dec(f["r2"]), f"{origen}, r2")
        if f["modelo"] == "final":
            pon(f"test_{s}_filas", ent(f["n"]), f"{origen}, n")
    indice = reg.set_index(["segmento", "modelo"])
    for segmento, s in SEGMENTOS.items():
        nada, final, kit = (indice.loc[(segmento, m), "mae"] for m in ("nada cambia", "final", "solo kit"))
        origen = f"09_test_regresion.csv, segmento {segmento}"
        pon(f"test_{s}_reg_veces", dec(nada / final, 0), f"{origen}, nada cambia / final")
        pon(f"test_{s}_reg_veces_1", dec(nada / final, 1), f"{origen}, nada cambia / final")
        pon(f"test_{s}_reg_kit_veces", dec(nada / kit, 0), f"{origen}, nada cambia / solo kit")
        pon(f"test_{s}_reg_final_vs_kit_pct", pct(100 * (final / kit - 1), 0, signo=True), f"{origen}, final frente a solo kit")
    pon("part_test_kit_filas", valores["test_kit_filas"], fuentes["test_kit_filas"])
    pon("part_test_nuevo_filas", valores["test_nuevo_filas"], fuentes["test_nuevo_filas"])

    cls = csv("09_test_clasificacion.csv")
    for _, f in cls.iterrows():
        s, m = SEGMENTOS[f["segmento"]], modelo_clave(f["modelo"])
        if f["modelo"] in ("final", "solo kit"):
            sufijo = "" if abs(f["umbral"] - umbral) < 1e-9 else "_u50" if abs(f["umbral"] - 0.5) < 1e-9 else None
            if sufijo is None:
                continue
        else:
            sufijo = ""
        if f"test_{s}_cls_{m}_f1{sufijo}" in valores:
            continue
        if f"test_{s}_cls_filas" not in valores:
            pon(f"test_{s}_cls_filas", ent(f["n"]), f"09_test_clasificacion.csv, {f['segmento']}, n (filas con etiqueta válida)")
        origen = f"09_test_clasificacion.csv, {f['conjunto']} / {f['segmento']} / {f['modelo']} / umbral {f['umbral']:.2f}"
        for columna, clave in (("f1", "f1"), ("recall", "recall"), ("precision", "precision"), ("roc_auc", "auc"), ("accuracy", "acc"), ("ap", "ap")):
            pon(f"test_{s}_cls_{m}_{clave}{sufijo}", dec(f[columna]), f"{origen}, {columna}")
        for columna in ("fn", "fp", "vp", "vn"):
            pon(f"test_{s}_cls_{m}_{columna}{sufijo}", ent(f[columna]), f"{origen}, {columna}")
        if m == "final":
            positivos = f["vp"] + f["fn"]
            pon(f"test_{s}_cls_final_fn_pct{sufijo}", pct(100 * f["fn"] / positivos, 1), f"{origen}, fn / (vp + fn)")
            if not sufijo:
                pon(f"test_{s}_cls_positivos", ent(positivos), f"{origen}, vp + fn")

    cortes = csv("09_errores_cortes.csv")
    for _, f in cortes.iterrows():
        clave = f"err_{slug(f['corte'])}_{slug(f['valor'])}"
        origen = f"09_errores_cortes.csv, {f['corte']} = {f['valor']}"
        pon(f"{clave}_mae", dec(f["mae"]), f"{origen}, mae")
        pon(f"{clave}_nada", dec(f["mae_nada_cambia"]), f"{origen}, mae_nada_cambia")
        pon(f"{clave}_veces", dec(f["mae_nada_cambia"] / f["mae"], 0) if f["mae"] > 0 else "—", f"{origen}, mae_nada_cambia / mae")
        pon(f"{clave}_parte_pct", pct(100 * f["parte_del_error"], 0), f"{origen}, parte_del_error")
        pon(f"{clave}_filas_pct", pct(100 * f["n"] / cortes.loc[cortes["corte"] == f["corte"], "n"].sum(), 1), f"{origen}, n sobre el total del corte")
    for corte in ("politica", "ciudad"):
        orden = cortes[cortes["corte"] == corte].sort_values("mae")
        for etiqueta, f in (("peor", orden.iloc[-1]), ("mejor", orden.iloc[0])):
            pon(f"err_{corte}_{etiqueta}_nombre", ciudad(f["valor"]) if corte == "ciudad" else str(f["valor"]),
                f"09_errores_cortes.csv, {corte} de {'mayor' if etiqueta == 'peor' else 'menor'} mae")
            pon(f"err_{corte}_{etiqueta}_mae", dec(f["mae"]), f"09_errores_cortes.csv, {corte} = {f['valor']}, mae")
            pon(f"err_{corte}_{etiqueta}_cambio", dec(f["mae_nada_cambia"], 2), f"09_errores_cortes.csv, {corte} = {f['valor']}, mae_nada_cambia")
        segundo = orden.iloc[-2]
        pon(f"err_{corte}_segundo_nombre", ciudad(segundo["valor"]) if corte == "ciudad" else str(segundo["valor"]),
            f"09_errores_cortes.csv, segundo {corte} de mayor mae")
        pon(f"err_{corte}_segundo_mae", dec(segundo["mae"]), f"09_errores_cortes.csv, {corte} = {segundo['valor']}, mae")
        veces = (orden.set_index("valor")["mae_nada_cambia"] / orden.set_index("valor")["mae"]).sort_values()
        for etiqueta, i in (("menos", 0), ("mas", -1)):
            pon(f"err_{corte}_veces_{etiqueta}_nombre", ciudad(veces.index[i]) if corte == "ciudad" else str(veces.index[i]),
                f"09_errores_cortes.csv, {corte} con {'menor' if i == 0 else 'mayor'} mae_nada_cambia / mae")
            pon(f"err_{corte}_veces_{etiqueta}", dec(veces.iloc[i], 0), f"09_errores_cortes.csv, {corte} = {veces.index[i]}, mae_nada_cambia / mae")

    fallos = csv("09_errores_clasificacion.csv")
    ahora = fallos[fallos["corte"] == "ahora"].set_index("valor")
    total = ahora["no_avisadas"].sum()
    origen = "09_errores_clasificacion.csv, corte ahora"
    pon("fn_total", ent(total), f"{origen}, suma de no_avisadas")
    pon("fn_total_u50", ent(ahora["no_avisadas_umbral_050"].sum()), f"{origen}, suma de no_avisadas_umbral_050")
    pon("fn_positivos", ent(ahora["saldran_de_la_banda"].sum()), f"{origen}, suma de saldran_de_la_banda")
    pon("fn_total_pct", pct(100 * total / ahora["saldran_de_la_banda"].sum(), 1), f"{origen}, no_avisadas / saldran_de_la_banda")
    pon("fn_dentro_parte_pct", pct(100 * ahora.loc["ahora dentro de la banda", "no_avisadas"] / max(total, 1), 0), f"{origen}, parte de las que ahora están dentro")
    pon("fn_dentro_tasa_pct", pct(100 * ahora.loc["ahora dentro de la banda", "tasa_no_avisadas"], 1), f"{origen}, ahora dentro de la banda, tasa_no_avisadas")
    pon("fn_fuera_tasa_pct", pct(100 * ahora.loc["ahora fuera de la banda", "tasa_no_avisadas"], 1), f"{origen}, ahora fuera de la banda, tasa_no_avisadas")

    peores = csv("09_peores_zonas.csv")
    pon("peor_zona_mae", dec(peores["mae"].iloc[0], 2), "09_peores_zonas.csv, fila 1, mae")
    pon("peor_zona_edificios", ", ".join(sorted(peores["building"].unique())), "09_peores_zonas.csv, edificios de las cinco peores zonas")
    con_firma = peores["firma_anomala"].notna().sum()
    pon("peor_zona_con_firma", ent(con_firma), "09_peores_zonas.csv, zonas con firma térmica")
    pon("peor_zona_anomalas", ent(peores["firma_anomala"].eq(True).sum()), "09_peores_zonas.csv, zonas con firma_anomala = True")


# --- control ------------------------------------------------------------------------------------------------------------
def control() -> None:
    c = csv("control_resumen.csv")
    conjuntos = {("kit", "todos"): "kit", ("kit", "test"): "kittest", ("nuevo", "todos"): "nuevo", ("nuevo", "edificios nuevos"): "nuevoed"}
    rival = {"pid_water": "pidwater", "v1": "v1"}
    for _, f in c.iterrows():
        s = conjuntos[(f["conjunto"], f["grupo"])]
        par = f"ctrl_{s}_{f['politica']}_vs_{rival[f['frente_a']]}"
        origen = f"control_resumen.csv, {f['conjunto']} / {f['grupo']} / {f['politica']} frente a {f['frente_a']}"
        for politica, columna in ((f["politica"], "media"), (rival[f["frente_a"]], "media_rival")):
            if f"ctrl_{s}_{politica}_media" not in valores:
                pon(f"ctrl_{s}_{politica}_media", dec(f[columna], 4), f"{origen}, {columna}")
        if f"ctrl_{s}_n" not in valores:
            pon(f"ctrl_{s}_n", ent(f["episodios"]), f"{origen}, episodios")
        pon(f"{par}_dif", dec(f["diferencia"], 4), f"{origen}, diferencia")
        cruza = f["ic95_bajo"] < 0 < f["ic95_alto"]
        pon(f"{par}_ic", f"de {dec(f['ic95_bajo'], 4)} a {con_signo(f['ic95_alto'], 4) if cruza else dec(f['ic95_alto'], 4)}",
            f"{origen}, ic95_bajo e ic95_alto")
        pon(f"{par}_gana", ent(f["gana_en"]), f"{origen}, gana_en")
        pon(f"{par}_reduccion_pct", pct(f["reduccion_pct"], 0), f"{origen}, reduccion_pct")

    p = csv("puntuaciones.csv")
    kit = p[p["conjunto"] == "kit"]
    medias = kit.groupby("politica")[["puntuacion", "confort", "energia", "carbono"]].mean()
    origen = "puntuaciones.csv, conjunto kit, media por política"
    for politica, clave in (("v2", "v2"), ("v1", "v1"), ("pid_water", "pidwater")):
        pon(f"ctrl_kit_{clave}_energia", dec(medias.loc[politica, "energia"], 4), f"{origen}, {politica}, energia")
        pon(f"ctrl_kit_{clave}_confort", dec(medias.loc[politica, "confort"], 4), f"{origen}, {politica}, confort")
    pon("ctrl_kit_v2_energia_pct_pidwater", pct(100 * medias.loc["v2", "energia"] / medias.loc["pid_water", "energia"], 0), f"{origen}, energia de v2 / pid_water")
    pon("ctrl_kit_v2_peor", dec(kit.loc[kit["politica"] == "v2", "puntuacion"].max(), 4), "puntuaciones.csv, conjunto kit, peor escenario de v2")
    escenarios = kit.loc[kit["politica"] == "v2_sin_retardo", ["edificio", "clima"]]
    mismos = kit.merge(escenarios, on=["edificio", "clima"]).groupby("politica")["puntuacion"].mean()
    origen = "puntuaciones.csv, escenarios del kit en que se probó v2_sin_retardo"
    pon("ctrl_abl_n", ent(len(escenarios)), f"{origen}, número")
    pon("ctrl_abl_v2", dec(mismos["v2"], 4), f"{origen}, media de v2")
    pon("ctrl_abl_sin_retardo", dec(mismos["v2_sin_retardo"], 4), f"{origen}, media de v2_sin_retardo")

    # Modelo térmico de la política v2: alternativas comparadas con validación por edificio, con la ecuación despejada (D70).
    termico = csv("modelo_termico_prospectivo.csv")
    origen = "modelo_termico_prospectivo.csv, media por escenario"
    for modelo, clave in (("lineal", "lineal"), ("bosque", "bosque"), ("media", "media"), ("propios", "propios")):
        t_ = termico[termico["modelo"] == modelo]
        pon(f"mt_{clave}_mae", dec(t_["mae_K"].mean(), 3), f"{origen}, modelo {modelo}, mae_K (prospectivo)")
        pon(f"mt_{clave}_rmse", dec(t_["rmse_K"].mean(), 3), f"{origen}, modelo {modelo}, rmse_K (prospectivo)")
        pon(f"mt_{clave}_implicito", dec(t_["mae_implicito_K"].mean(), 3), f"{origen}, modelo {modelo}, mae_implicito_K")
    lineal = termico[termico["modelo"] == "lineal"]
    pon("mt_nada_mae", dec(lineal["mae_sin_cambio_K"].mean(), 3), f"{origen}, lineal, mae_sin_cambio_K")
    test = termico[termico["modelo"] == "test_modelo_v2"]
    pon("mt_test_mae", dec(test["mae_K"].mean(), 3), f"{origen}, test_modelo_v2, mae_K")
    pon("mt_test_nada", dec(test["mae_sin_cambio_K"].mean(), 3), f"{origen}, test_modelo_v2, mae_sin_cambio_K")

    # Energía en unidades físicas y coste del fallo de la ocupación (D69, D72)
    en = csv("energia_politicas.csv").groupby("politica").sum(numeric_only=True)
    v, r = en.loc["v2"], en.loc["pid_water"]
    origen = "energia_politicas.csv, suma de los 30 escenarios del kit"
    pon("en_usd_v2", ent(v["usd_total"]), f"{origen}, v2, usd_total")
    pon("en_usd_pidwater", ent(r["usd_total"]), f"{origen}, pid_water, usd_total")
    pon("en_usd_ahorro_pct", pct(100 * (1 - v["usd_total"] / r["usd_total"]), 0), f"{origen}, 1 - v2 / pid_water, usd_total")
    pon("en_mwh_v2", ent(v["kwh_total"] / 1e3), f"{origen}, v2, kwh_total / 1000")
    pon("en_mwh_pidwater", ent(r["kwh_total"] / 1e3), f"{origen}, pid_water, kwh_total / 1000")
    pon("en_kwh_ahorro_pct", pct(100 * (1 - v["kwh_total"] / r["kwh_total"]), 0), f"{origen}, 1 - v2 / pid_water, kwh_total")
    pon("en_t_carbono_v2", ent(v["kg_carbono"] / 1e3), f"{origen}, v2, kg_carbono / 1000")
    pon("en_t_carbono_pidwater", ent(r["kg_carbono"] / 1e3), f"{origen}, pid_water, kg_carbono / 1000")
    pon("en_carbono_ahorro_pct", pct(100 * (1 - v["kg_carbono"] / r["kg_carbono"]), 0), f"{origen}, 1 - v2 / pid_water, kg_carbono")
    pon("en_norm_ahorro_pct", pct(100 * (1 - medias.loc["v2", "energia"] / medias.loc["pid_water", "energia"]), 0),
        "puntuaciones.csv, conjunto kit, 1 - energia de v2 / pid_water")
    pon("ocu_vacios_pct", pct(100 * v["pasos_confort_vacios"] / v["pasos_confort"], 1), f"{origen}, v2, pasos_confort_vacios / pasos_confort")
    pon("ocu_coste_pct", pct(100 * v["usd_confort_vacio"] / v["usd_total"], 1), f"{origen}, v2, usd_confort_vacio / usd_total")
    oficial = csv("validacion_v2.csv")
    iguales = (oficial["registrador"] - oficial["evaluador_oficial"]).abs() < 1e-12
    pon("ctrl_oficial_iguales", ent(iguales.sum()), "validacion_v2.csv, escenarios con la misma puntuación en el registrador y en el evaluador oficial")
    pon("ctrl_oficial_n", ent(len(oficial)), "validacion_v2.csv, número de escenarios")

    texto = (RAIZ / "docs" / "v3" / "RESULTADOS.md").read_text(encoding="utf-8")
    origen = "docs/v3/RESULTADOS.md, primera tabla"
    for clave, patron in (("nuevos", r"\| (\d+) nuevos[^|]*\| ([\d,]+) \| ([\d,]+) \| \*\*([^*]+)\*\*"),
                          ("kit", r"\| (\d+) del kit[^|]*\| ([\d,]+) \| ([\d,]+) \| \*\*([^*]+)\*\*")):
        m = re.search(patron, texto)
        pon(f"v3_{clave}_n", m[1], f"{origen}, fila {clave}")
        pon(f"v3_{clave}_v2", m[2], f"{origen}, fila {clave}, v2")
        pon(f"v3_{clave}_v3", m[3], f"{origen}, fila {clave}, v3")
        pon(f"v3_{clave}_mejora", m[4].replace(" %", ESP + "%"), f"{origen}, fila {clave}, mejora")


def main() -> None:
    datos()
    modelos()
    no_supervisado()
    evaluacion()
    control()
    salida = dict(sorted(valores.items())) | {"_fuente": dict(sorted(fuentes.items()))}
    destino = METRICS / "informe_numeros.json"
    destino.write_text(json.dumps(salida, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(valores)} cifras en {destino.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
