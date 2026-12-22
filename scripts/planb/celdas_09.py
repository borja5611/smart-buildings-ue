"""Celdas del notebook 09: grupos de zonas, anomalías y evaluación final (P5)."""

from celdas_08 import CABECERA

MARCA = "# >>> SECCIÓN SELLADA"


def sellada(titulo: str, codigo: str):
    """Celda que solo se ejecuta en modo completo y que puede tocar los datos de test."""
    cuerpo = "\n".join(("    " + linea) if linea.strip() else linea for linea in codigo.strip("\n").splitlines())
    return ("code", f'{MARCA} · {titulo}\nif RAPIDO:\n    print("Omitido en modo rápido")\nelse:\n{cuerpo}')


CELDAS = [
("md", r'''
# 09 · Evaluación: grupos de zonas, anomalías y prueba final

**Objetivo.** Agrupar las zonas por su comportamiento térmico, buscar las anómalas, comprobar si eso ayuda a predecir y medir los modelos finales, una sola
vez, con datos que no han intervenido en nada.

- **Rol de la guía:** P5 (evaluación e informe)
- **Apartado de la rúbrica:** d (uso combinado de modelos supervisados y no supervisados), f (evaluación) y g (conclusiones)
- **Lee:** `firma_termica.parquet` y las muestras de `data/sample/`; `results/metrics/08_*` y `models/p4_*.joblib`, que escribe el notebook 08
- **Escribe:** `results/metrics/09_*` y `results/figures/09_*.png`

Las secciones 1 a 5 solo usan datos de desarrollo. **La sección 6 es la única que lee los datos de test**, cuando los modelos, el umbral y las
decisiones ya están cerrados. Este notebook no simula y tarda unos minutos.

**Dos aperturas del test, declaradas.** El test se abrió una primera vez el 18/12/2026. Después, una revisión vio que dos variables de los modelos
se miden mientras se ejecuta el paso y no se conocen en el momento de predecir. Se retiraron (decisión D68, escrita antes de volver a entrenar), el
notebook 08 se repitió con las mismas reglas y el test se abre por segunda vez, con un sello nuevo. La sección 9 compara las dos versiones; los
resultados de la primera están en `results/metrics/anterior/`.
'''),
("code", CABECERA + r'''
import textwrap

import joblib
from sklearn.cluster import KMeans
from sklearn.metrics import roc_curve
from sklearn.preprocessing import StandardScaler

from sbue import evaluacion as E

FINAL = json.loads((METRICS / "08_modelo_final.json").read_text(encoding="utf-8"))
UMBRAL = FINAL["clasificacion"]["umbral"]
assert not FINAL["rapido"], "Ejecuta antes el notebook 08 completo"


def escala_log(eje, cual="x"):
    """Escala logarítmica con marcas que se leen (0.01, 0.03, 0.1…) en lugar de potencias de diez."""
    (eje.set_xscale if cual == "x" else eje.set_yscale)("log")
    bajo, alto = eje.get_xlim() if cual == "x" else eje.get_ylim()
    pasos = (1, 3) if alto / bajo < 300 else (1,)      # con muchas décadas, solo las potencias de diez
    marcas = [m * 10.0 ** e for e in range(-4, 3) for m in pasos if bajo <= m * 10.0 ** e <= alto]
    (eje.set_xticks if cual == "x" else eje.set_yticks)(marcas, [f"{v:g}" for v in marcas])
    eje.minorticks_off()
'''),
("md", r'''
## 1. Grupos de zonas (aprendizaje no supervisado)

Cada zona tiene una **firma térmica**: tres números medidos con el edificio apagado, que dicen cómo se comporta por sí sola.

| Variable | Qué mide |
|---|---|
| `passive_drift_c_per_h` | Cuánto cambia su temperatura por hora sin climatizar |
| `passive_coupling` | Cuánto la arrastra la temperatura exterior |
| `drift_std` | Cuánto varía ese cambio de un momento a otro |

Se agrupan las 287 zonas de los cinco edificios de desarrollo con **K-means**. Las 36 del edificio de test no se usan aquí. Las variables se escalan antes,
porque K-means mide distancias y las tres tienen unidades distintas.
'''),
("code", r'''
firma = pd.read_parquet(DATA_SAMPLE / "firma_termica.parquet")
zonas = firma[firma["split"] == "trainval"].reset_index(drop=True)
escala = StandardScaler().fit(zonas[E.FIRMA])
Z = escala.transform(zonas[E.FIRMA])

barrido = E.kmeans_barrido(Z)
escribir(barrido, "09_clusters_k.csv")
K = int(barrido.loc[barrido["silueta"].idxmax(), "k"])      # regla fijada de antemano: el de mayor silueta
print(f"{len(zonas)} zonas · número de grupos elegido: {K}")
barrido.set_index("k").T
'''),
("code", r'''
kmeans = KMeans(K, n_init=10, random_state=SEED).fit(Z)
zonas["grupo"] = kmeans.labels_
_, ari = E.ward(Z, K, kmeans.labels_)
k3 = KMeans(3, n_init=10, random_state=SEED).fit(Z)          # sensibilidad: con tres grupos
_, ari3 = E.ward(Z, 3, k3.labels_)

perfil = E.perfil_grupos(zonas, zonas["grupo"])
escribir(perfil, "09_clusters_perfil.csv")
escribir({"zonas": int(len(zonas)), "k": K, "silueta": float(barrido.set_index("k").loc[K, "silueta"]), "ari_ward": float(ari),
          "silueta_k3": float(barrido.set_index("k").loc[3, "silueta"]), "ari_ward_k3": float(ari3)}, "09_clusters_resumen.json")
display(perfil.set_index("grupo"), pd.crosstab(zonas["building"], zonas["grupo"]))
'''),
("code", r'''
silueta = barrido.set_index("k")["silueta"]
media = zonas[E.FIRMA].mean()
lineas = []
for _, g in perfil.iterrows():
    expuesta = g["passive_coupling_media"] > media["passive_coupling"]
    lineas.append(
        f"- **Grupo {int(g['grupo'])}** ({int(g['zonas'])} zonas): sin climatizar cambia {g['passive_drift_c_per_h_media']:+.3f} °C por hora, "
        f"el exterior la arrastra con un coeficiente de {g['passive_coupling_media']:.4f} y su cambio varía {g['drift_std_media']:.3f} °C. "
        + ("Son las zonas **más expuestas**: pierden temperatura más deprisa y dependen más del exterior."
           if expuesta else "Son las zonas **más protegidas**: más estables y menos dependientes del exterior."))
display(Markdown(
    f"**Número de grupos.** La silueta más alta es {silueta.max():.2f}, con {K} grupos; con 3 es {silueta.loc[3]:.2f}. "
    + ("Es un valor moderado: **hay grupos, pero no están muy separados.** Las zonas forman más bien un continuo, de más protegidas a más expuestas."
       if silueta.max() < 0.5 else "Es un valor alto: los grupos están bien separados.")
    + f"\n\n**¿Son estables?** El agrupamiento jerárquico de Ward, que funciona de otra manera, coincide con K-means con un índice de Rand ajustado de "
      f"{ari:.2f} con {K} grupos y de {ari3:.2f} con 3 (1 es coincidencia total; 0, la del azar). "
    + ("Coinciden en lo esencial: los grupos son estables." if ari >= 0.6 else
       "Coinciden solo en parte: dónde se pone la frontera depende del método. Es lo esperable cuando no hay grupos separados, sino un continuo.")
    + "\n\n**Qué es cada grupo**\n\n" + "\n".join(lineas)))
'''),
("md", r'''
## 2. Zonas anómalas

Un *isolation forest* marca las zonas cuya firma es rara: las que quedan aisladas con pocas particiones al azar. Se le pide el 3 % más raro.

**Qué significa «anómala» aquí.** El 3 % es una proporción fijada de antemano, no un umbral de avería: el detector siempre marca ese 3 %, haya o no
algo raro. Las zonas marcadas son **singularidades estadísticas** de la firma (muy pequeñas, muy expuestas o muy aisladas), no fallos comprobados.
Saber si alguna está averiada exigiría inspeccionarla.
'''),
("code", r'''
rara, puntuacion, detector = E.anomalias(Z)
zonas["anomala"], zonas["puntuacion"] = rara, puntuacion

# Unión con lo supervisado: ¿predice peor el modelo en las zonas raras? Se usa el error fuera de pliegue del notebook 08.
oof = pd.read_parquet(METRICS / "08_oof.parquet")
por_zona = (oof.assign(error=(oof["y_reg"] - oof["pred_reg"]).abs(), building=oof["building"].astype(str), vav_id=oof["vav_id"].astype(str))
            .groupby(["building", "vav_id"])["error"].mean().rename("mae_fuera_de_pliegue").reset_index())
zonas = zonas.merge(por_zona, on=["building", "vav_id"], how="left", validate="one_to_one")
superficie = (pd.read_parquet(DATA_SAMPLE / "p4_trainval.parquet", columns=["building", "vav_id", "superficie_m2"])
              .astype({"building": str, "vav_id": str}).groupby(["building", "vav_id"])["superficie_m2"].first().reset_index())
zonas = zonas.merge(superficie, on=["building", "vav_id"], how="left", validate="one_to_one")
escribir(zonas[["building", "vav_id", *E.FIRMA, "superficie_m2", "grupo", "anomala", "puntuacion", "mae_fuera_de_pliegue"]], "09_anomalias.csv")

filas = []
for etiqueta, mascara in (("normales", ~zonas["anomala"]), ("anómalas", zonas["anomala"])):
    valor, bajo, alto = E.bootstrap_media(zonas.loc[mascara, "mae_fuera_de_pliegue"].dropna())
    filas.append({"zonas": etiqueta, "n": int(mascara.sum()), "mae": valor, "ic95_bajo": bajo, "ic95_alto": alto})
anomalas_error = pd.DataFrame(filas)
escribir(anomalas_error, "09_anomalias_error.csv")
display(zonas[zonas["anomala"]].sort_values("puntuacion", ascending=False)[["building", "vav_id", *E.FIRMA, "grupo", "mae_fuera_de_pliegue"]],
        anomalas_error.set_index("zonas"))
'''),
("code", r'''
raras = zonas[zonas["anomala"]].sort_values("puntuacion", ascending=False)
reparto = raras["building"].value_counts()
mediana = zonas[E.FIRMA].median()
ejemplos = [f"`{z['building']}`/`{z['vav_id']}` (acoplamiento {z['passive_coupling'] / mediana['passive_coupling']:.1f} veces el habitual, "
            f"variación de {z['drift_std']:.3f} °C frente a {mediana['drift_std']:.3f})" for _, z in raras.head(3).iterrows()]
n, a = anomalas_error.set_index("zonas").loc["normales"], anomalas_error.set_index("zonas").loc["anómalas"]
separados = a["ic95_bajo"] > n["ic95_alto"] or a["ic95_alto"] < n["ic95_bajo"]
normales = zonas[~zonas["anomala"]]
acoplamiento = raras["passive_coupling"].median() / normales["passive_coupling"].median()
sup_raras, sup_normales = raras["superficie_m2"].median(), normales["superficie_m2"].median()
display(Markdown(
    f"Marca **{len(raras)} zonas**: " + ", ".join(f"{c} de `{b}`" for b, c in reparto.items()) + ". Las tres más raras: " + "; ".join(ejemplos) + ". "
    f"En conjunto, el exterior las arrastra {acoplamiento:.1f} veces más que a una zona normal (medianas). Su superficie mediana es de {sup_raras:.0f} m², "
    f"frente a {sup_normales:.0f} m² de las normales"
    + (": son zonas pequeñas, que el exterior enfría o calienta antes.\n\n" if sup_raras < 0.7 * sup_normales else
       ": son zonas grandes.\n\n" if sup_raras > 1.4 * sup_normales else ": el tamaño no las distingue.\n\n") +
    f"**¿Predice peor el modelo en ellas?** Su error fuera de pliegue es de {a['mae']:.3f} °C (intervalo del 95 %: {a['ic95_bajo']:.3f} a {a['ic95_alto']:.3f}), "
    f"frente a {n['mae']:.3f} °C en las normales ({n['ic95_bajo']:.3f} a {n['ic95_alto']:.3f}). "
    + ("Los intervalos no se solapan: **la diferencia es clara.** Detectar estas zonas sirve para saber dónde fiarse menos del modelo."
       if separados else "Los intervalos se solapan: con tan pocas zonas anómalas **no se puede afirmar que haya diferencia.**")))
'''),
("code", r'''
fig, (a, b, c) = plt.subplots(1, 3, figsize=(16 * CM, 7 * CM), constrained_layout=True)
a.plot(barrido["k"], barrido["silueta"], marker="o", color=viz.AZUL, label="Silueta")
a.plot(barrido["k"], barrido["inercia"] / barrido["inercia"].iloc[0], marker="s", linestyle="--", color=viz.NARANJA, label="Inercia (k = 2 → 1)")
a.axvline(K, color=viz.TINTA, linestyle=":", linewidth=1)
a.set(xlabel="Número de grupos (k)", title="Cuántos grupos", ylim=(0, 1.05), xticks=list(barrido["k"]))
a.legend(fontsize=7, loc="upper right")
marcas, colores = "os^Dv<>P", [viz.AZUL, viz.NARANJA, viz.MORADO, "#00b894", viz.GRIS, "#f2a600", "#ee7fac", viz.TINTA]
for eje, (x, y, tx, ty) in ((b, ("passive_coupling", "passive_drift_c_per_h", "Arrastre del exterior", "Cambio sin climatizar (°C/h)")),
                            (c, ("passive_coupling", "drift_std", "Arrastre del exterior", "Variación del cambio (°C)"))):
    for g in sorted(zonas["grupo"].unique()):
        z = zonas[zonas["grupo"] == g]
        eje.scatter(z[x], z[y], s=9, marker=marcas[g], color=colores[g], alpha=0.7, linewidths=0, label=f"Grupo {g}")
    z = zonas[zonas["anomala"]]
    eje.scatter(z[x], z[y], s=42, marker="x", color=viz.TINTA, linewidths=1.1, label="Anómala")
    eje.set(xlabel=tx, ylabel=ty)
    eje.tick_params(axis="x", labelsize=7)
b.set_title("Firma térmica de cada zona")
marcas_leyenda, textos_leyenda = c.get_legend_handles_labels()
fig.legend(marcas_leyenda, textos_leyenda, loc="outside lower center", ncols=len(textos_leyenda), frameon=False, fontsize=7.5, markerscale=1.6)
guardar(fig, "09_clusters")

fig, a = plt.subplots(figsize=(9 * CM, 6.3 * CM), constrained_layout=True)
datos = [zonas.loc[~zonas["anomala"], "mae_fuera_de_pliegue"].dropna(), zonas.loc[zonas["anomala"], "mae_fuera_de_pliegue"].dropna()]
a.boxplot(datos, widths=0.5, showfliers=False, medianprops={"color": viz.TINTA})
for i, d in enumerate(datos, 1):
    a.scatter(np.random.default_rng(SEED).normal(i, 0.06, len(d)), d, s=7, marker="ox"[i - 1], color=[viz.AZUL, viz.NARANJA][i - 1],
              alpha=0.6, linewidths=0.8)
a.set(xticks=[1, 2], xticklabels=[f"Normales ({len(datos[0])})", f"Anómalas ({len(datos[1])})"], ylabel="MAE fuera de pliegue (°C)",
      title="Error del modelo en cada zona")
escala_log(a, "y")
guardar(fig, "09_anomalias")
'''),
("md", r'''
## 3. ¿Ayuda el grupo a predecir?

Aquí se combinan los dos tipos de aprendizaje: el grupo de cada zona, que sale del no supervisado, se añade como variable al modelo supervisado. Se comparan
tres variantes con el gradient boosting ajustado del notebook 08, siempre validando por edificio:

1. **Base:** las 34 variables de siempre.
2. **Base + grupo.** Los grupos se recalculan **dentro de cada pliegue**, solo con las zonas de los edificios de entrenamiento. Si se calcularan con todas, el
   edificio de validación habría influido en una variable del modelo.
3. **Base + firma:** los tres números de la firma, sin agrupar.
'''),
("code", r'''
df = M.cargar("p4_trainval", rapido=RAPIDO)
X, y_reg, y_cls, grupos, meta, cls_ok = M.preparar(df)
AJUSTADO = M.hgb("regresion", **M.PARADA_HGB, **FINAL["regresion"]["parametros_hgb"])

_, det_base, _ = M.medir("base", AJUSTADO, X, y_reg, grupos, "regresion")
det_grupo = E.medir_con_grupo("base + grupo", AJUSTADO, X, y_reg, grupos, meta, firma, K)
Xf, yf, _, gf, _, _ = M.preparar(df, df_estatica=firma)
_, det_firma, _ = M.medir("base + firma", AJUSTADO, Xf, yf, gf, "regresion")
reloj("grupo como variable")

variantes = pd.concat([pd.DataFrame(det_base), det_grupo, pd.DataFrame(det_firma)])
como_variable = variantes.groupby("modelo", sort=False)["mae"].agg(mae="mean", mae_desv=lambda s: s.std(ddof=0)).reset_index()
como_variable["cambio_pct"] = 100 * (como_variable["mae"] / como_variable["mae"].iloc[0] - 1)
escribir(como_variable, "09_cluster_como_variable.csv")
display(como_variable.set_index("modelo"), variantes.pivot(index="edificio", columns="modelo", values="mae"))
'''),
("code", r'''
v = como_variable.set_index("modelo")
mejora = -min(v.loc["base + grupo", "cambio_pct"], v.loc["base + firma", "cambio_pct"])
display(Markdown(
    f"Con el grupo, el error cambia un {v.loc['base + grupo', 'cambio_pct']:+.1f} %; con la firma sin agrupar, un {v.loc['base + firma', 'cambio_pct']:+.1f} %. "
    f"La desviación entre edificios es del {100 * v.loc['base', 'mae_desv'] / v.loc['base', 'mae']:.0f} %, así que "
    + ("**ninguna de las dos aporta una mejora apreciable.** Lo más probable es que la información útil de la firma ya esté en las variables del modelo: la "
       "superficie de la zona y el aire recibido en los pasos anteriores." if mejora < 5 else
       "**hay una mejora de más del 5 %.** Queda apuntada como siguiente paso.")
    + "\n\n**El modelo final no usa ni el grupo ni la firma,** mejoren o no. La firma se obtiene simulando el edificio apagado durante un mes, y en un edificio "
      "real nuevo no se tendría. Los grupos y las anomalías sí sirven para describir los edificios y para saber dónde fiarse menos del modelo."))
'''),
("md", r'''
## 4. Ensayo de la evaluación, con datos de desarrollo

Antes de abrir el test, todo el código de evaluación se prueba con los seis edificios nuevos de desarrollo y con los modelos **secundarios**, que no los han
visto. Así, en la sección 6 solo cambian los ficheros. Las cifras de este ensayo no son el resultado final.
'''),
("code", r'''
MODELOS = {n: joblib.load(M.MODELS / f"{n}.joblib") for n in ("p4_regresion", "p4_clasificacion", "p4_regresion_kit", "p4_clasificacion_kit")}
df_nuevos = M.cargar("p4_edificios_nuevos", rapido=RAPIDO)
ensayo = E.evaluar(df_nuevos, {"solo kit": (MODELOS["p4_regresion_kit"], MODELOS["p4_clasificacion_kit"])}, UMBRAL, "desarrollo: edificios nuevos")
cortes_ensayo = E.errores_por_corte(ensayo["pred"], ensayo["pred"]["y_reg"], ensayo["pred"]["pred_solo kit"])
escribir(ensayo["regresion"], "09_desarrollo_regresion.csv")
escribir(ensayo["clasificacion"], "09_desarrollo_clasificacion.csv")
escribir(cortes_ensayo, "09_desarrollo_cortes.csv")
display(ensayo["regresion"].set_index("modelo")[["n", "mae", "rmse", "r2"]],
        ensayo["clasificacion"].set_index(["modelo", "umbral"])[["accuracy", "precision", "recall", "f1", "roc_auc", "ap", "fn", "fp"]])
'''),
("code", r'''
def mostrar(fig, nombre):
    """Guarda la figura si tiene nombre; si no, solo la enseña (ensayo)."""
    guardar(fig, nombre) if nombre else plt.show()


def figura_regresion(pred, cortes, modelo, nombre=None):
    """Predicho frente a real, y error por tipo de caso y por tamaño del cambio."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(15.5 * CM, 6 * CM), constrained_layout=True, width_ratios=[1, 1.15])
    limite = float(np.quantile(pred["y_reg"].abs(), 0.999))
    hb = a.hexbin(pred["y_reg"], pred[f"pred_{modelo}"], gridsize=55, bins="log", cmap=viz.mapa_secuencial(),
                  extent=(-limite, limite, -limite, limite), mincnt=1, linewidths=0)
    a.plot([-limite, limite], [-limite, limite], color=viz.TINTA, linestyle="--", linewidth=1)
    a.set(xlabel="Cambio real en 5 min (°C)", ylabel="Cambio predicho (°C)", title="Predicho frente a real")
    fig.colorbar(hb, ax=a, shrink=0.8, label="Filas (escala log.)")
    t = cortes[cortes["corte"].isin(["segmento", "cambio_real_c"])].iloc[::-1]
    pos = np.arange(len(t))
    b.barh(pos + 0.2, t["mae_nada_cambia"], 0.4, color=viz.GRIS, edgecolor=viz.TINTA, hatch="xx", linewidth=0.6, label="Nada cambia")
    b.barh(pos - 0.2, t["mae"], 0.4, color=viz.AZUL, edgecolor=viz.TINTA, hatch="///", linewidth=0.6, label="Modelo")
    b.set(yticks=pos, xlabel="MAE (°C), escala logarítmica", title="Por caso y por cambio (°C)")
    escala_log(b)
    b.set_yticklabels(t["valor"], fontsize=7.5)
    b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.26), ncols=2, frameon=False, fontsize=7.5)
    mostrar(fig, nombre)


def figura_clasificacion(pred, modelo, umbral, nombre=None):
    """Matriz de confusión al umbral elegido y curvas ROC por tipo de caso."""
    c = pred[pred["y_cls"].notna()]
    y, prob = c["y_cls"].astype(int), c[f"prob_{modelo}"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(14.5 * CM, 6 * CM), constrained_layout=True, width_ratios=[1, 1.3])
    matriz = pd.crosstab(y, (prob >= umbral).astype(int), normalize="index").reindex(index=[0, 1], columns=[0, 1], fill_value=0).to_numpy()
    a.imshow(matriz, cmap=viz.mapa_secuencial(), vmin=0, vmax=1)
    for i in range(2):
        for j in range(2):
            a.text(j, i, f"{100 * matriz[i, j]:.1f} %", ha="center", va="center", fontsize=10, color="white" if matriz[i, j] > 0.5 else viz.TINTA)
    a.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["No avisa", "Avisa"], yticklabels=["Sigue dentro", "Sale de la banda"],
          xlabel=f"Predicción (umbral {umbral:.2f})", ylabel="Lo que pasó", title="Matriz de confusión")
    a.grid(False)
    estilos = ["-", "--", "-.", ":"]
    breve = {"edificio de test del kit": "test del kit", "edificio nuevo, clima conocido": "edificio nuevo",
             "edificio conocido, clima nuevo": "clima nuevo"}
    for k, (s, g) in enumerate(c.groupby("segmento", sort=False)):
        if g["y_cls"].nunique() == 2:
            fpr, tpr, _ = roc_curve(g["y_cls"].astype(int), g[f"prob_{modelo}"])
            b.plot(fpr, tpr, linestyle=estilos[k % 4], linewidth=1.5,
                   label=f"{breve.get(s, s)} ({M.metricas('clasificacion', g['y_cls'], g[f'prob_{modelo}'])['roc_auc']:.3f})")
    b.plot([0, 1], [0, 1], color=viz.GRIS, linewidth=1)
    b.set(xlabel="Falsos positivos", ylabel="Verdaderos positivos", title="Curvas ROC y su área", xlim=(0, 0.4), ylim=(0.6, 1.005))
    b.legend(fontsize=7.5, loc="lower right", handlelength=1.8)
    mostrar(fig, nombre)


def figura_errores(cortes, nombre=None):
    """Error por política y por ciudad, de mayor a menor."""
    fig, ejes = plt.subplots(1, 2, figsize=(16 * CM, 7 * CM), constrained_layout=True)
    for eje, corte, titulo in zip(ejes, ("politica", "ciudad"), ("Por política que generó los datos", "Por ciudad")):
        t = cortes[cortes["corte"] == corte].sort_values("mae")
        pos = np.arange(len(t))
        eje.barh(pos + 0.2, t["mae_nada_cambia"], 0.4, color=viz.GRIS, edgecolor=viz.TINTA, hatch="xx", linewidth=0.6, label="Nada cambia")
        eje.barh(pos - 0.2, t["mae"], 0.4, color=viz.AZUL, edgecolor=viz.TINTA, hatch="///", linewidth=0.6, label="Modelo")
        eje.set(yticks=pos, yticklabels=[v.title() if corte == "ciudad" else v for v in t["valor"]], xlabel="MAE (°C), escala logarítmica", title=titulo)
        escala_log(eje)
    marcas_leyenda, textos_leyenda = ejes[0].get_legend_handles_labels()
    fig.legend(marcas_leyenda, textos_leyenda, loc="outside lower center", ncols=2, frameon=False, fontsize=7.5)
    mostrar(fig, nombre)


figura_regresion(ensayo["pred"], cortes_ensayo, "solo kit")
figura_clasificacion(ensayo["pred"], "solo kit", UMBRAL)
figura_errores(cortes_ensayo)
'''),
("md", r'''
El código funciona de principio a fin. Las tres figuras son las mismas que se guardarán en la sección 6, con los datos de test.

## 5. ¿En qué cambian los edificios nuevos? (deriva)

Un modelo pierde acierto cuando los datos que recibe dejan de parecerse a los de su entrenamiento. Se compara la distribución de las diez variables más
importantes (notebook 08) entre los cinco edificios del kit y los seis nuevos de desarrollo.
'''),
("code", r'''
top10 = list(pd.read_csv(METRICS / "08_importancia.csv")["variable"].head(10))
Xn = M.preparar(df_nuevos)[0]
der = E.deriva(X, Xn, top10).sort_values("ks", ascending=False).reset_index(drop=True)
der.insert(1, "descripcion", der["variable"].map(M.DESCRIPCION))
escribir(der, "09_deriva.csv")

fig, a = plt.subplots(figsize=(14 * CM, 6.5 * CM), constrained_layout=True)
t = der.iloc[::-1]
a.barh(t["descripcion"], t["ks"], color=viz.AZUL, edgecolor=viz.TINTA, hatch="///", linewidth=0.6)
for i, v in enumerate(t["dif_estandarizada"]):
    a.text(t["ks"].iloc[i] + 0.005, i, f"{v:+.2f} σ", va="center", fontsize=7.5)
a.set(xlabel="Estadístico KS (0 = misma distribución)", title="Cambio de cada variable en los edificios nuevos", xlim=(0, max(0.5, t["ks"].max() * 1.25)))
guardar(fig, "09_deriva")
der
'''),
("code", r'''
mas, menos = der.iloc[0], der.iloc[-1]
seg = cortes_ensayo[cortes_ensayo["corte"] == "cambio_real_c"].set_index("valor")
ks = der.set_index("variable")["ks"]
principales = ", ".join(f"{M.DESCRIPCION[v].lower()} ({ks[v]:.2f})" for v in top10[:3])
display(Markdown(
    f"La variable que más cambia es «{mas['descripcion'].lower()}» (KS de {mas['ks']:.2f}; su media se mueve {mas['dif_estandarizada']:+.2f} desviaciones "
    f"típicas) y la que menos, «{menos['descripcion'].lower()}» ({menos['ks']:.2f}). {int((der['ks'] > 0.1).sum())} de las 10 superan un KS de 0,1.\n\n"
    f"**Relación con los errores.** En el ensayo de la sección 4, el error no se reparte por igual: en las filas donde el cambio real es de «{seg.index[-1]}» °C "
    f"el modelo falla {seg['mae'].iloc[-1]:.2f} °C, y en las de «{seg.index[0]}» °C, {seg['mae'].iloc[0]:.3f} °C. El error sigue sobre todo al tamaño "
    f"del cambio. Las tres variables que más pesan en el modelo tienen este KS: {principales}. Aun con la deriva, el modelo mejora con claridad a la "
    f"referencia en los edificios nuevos, porque sus variables describen la física de la zona y no la identidad del edificio. Conviene vigilarla si el "
    f"modelo se usara en edificios muy distintos de estos."))
'''),
("code", r'''
display(Markdown(f"""
## Decisiones cerradas antes de abrir el test

Están registradas en `docs/DECISIONES.md`. A partir de aquí no se cambia ningún modelo, parámetro, umbral ni variable.

| Qué | Decisión |
|---|---|
| Modelo de regresión | {NOMBRES[FINAL['regresion']['elegido']]}, entrenado con los 5 edificios del kit y los 6 nuevos de desarrollo |
| Modelo de clasificación | {NOMBRES[FINAL['clasificacion']['elegido']]}, con los mismos datos |
| Umbral de aviso | {UMBRAL:.2f}, el que maximiza F2 fuera de pliegue. Se informa también a 0,50 |
| Modelos secundarios | Los mismos, entrenados solo con los 5 del kit. No deciden nada: miden cuánto aporta ver más edificios |
| Grupo y firma de la zona | No se usan como variables |
| Cómo se informa | Por separado: edificio de test del kit; edificio y clima nuevos; edificio nuevo con clima conocido; edificio conocido con clima nuevo |
| Para qué se usa el test | Solo para medir, en la evaluación final. Con él no se elige ni se ajusta nada |
| Qué test es independiente | Los dos edificios nuevos y Minneapolis: no intervinieron en nada. El edificio del kit reservado (`building_train_7`) se usó para comprobar tres hipótesis del análisis exploratorio (D34), así que es una **comprobación secundaria** (D71) |
| Segunda apertura | Tras retirar las dos variables medidas durante el paso (D68). Las reglas de selección y de umbral son las mismas y los modelos nuevos se aceptan salgan como salgan |
"""))
'''),
("md", r'''
## 6. Evaluación final

Esta parte es la única que lee los datos de test, y solo los usa para medir. Antes de leerlos se comprueba el **sello**: la huella de los cuatro modelos guardados. Si alguien cambiara un
modelo después de haber visto el test, el notebook se detendría con un error.

Los datos de test son de dos tipos:

- **Evaluación independiente: dos edificios nuevos y el clima de Minneapolis**, que no aparece en ningún dato de desarrollo. Nada de esto intervino en el
  análisis ni en el modelado. Se informa por separado de cada combinación, para saber qué cuesta más: un edificio nuevo, un clima nuevo o las dos cosas.
- **Comprobación secundaria: el edificio del kit reservado desde el principio** (`building_train_7`), con climas conocidos. Nunca se usó para elegir
  modelos, variables ni parámetros, pero sí para confirmar las hipótesis H1, H2 y H4 en el notebook 04 (D34), así que no es del todo independiente.

Las conclusiones sobre Minneapolis valen para ese clima y estos edificios: un solo clima nuevo no basta para hablar de climas nuevos en general.
'''),
sellada("Evaluación final: el único punto donde se leen los datos de test", r'''
sello = E.sellar([M.MODELS / f"{n}.joblib" for n in MODELOS], METRICS / "09_sello.json")
print(f"Sello del {sello['fecha']}: los cuatro modelos son los mismos que entonces.")
ANTERIOR = METRICS / "anterior"
if (ANTERIOR / "09_sello.json").exists():
    print(f"Primera apertura del test, con los modelos anteriores a D68: {json.loads((ANTERIOR / '09_sello.json').read_text(encoding='utf-8'))['fecha']}.")

PAREJAS = {"final": (MODELOS["p4_regresion"], MODELOS["p4_clasificacion"]),
           "solo kit": (MODELOS["p4_regresion_kit"], MODELOS["p4_clasificacion_kit"])}
ev_kit = E.evaluar(pd.read_parquet(DATA_SAMPLE / "p5_test.parquet"), PAREJAS, UMBRAL, "edificio de test del kit")
ev_nuevo = E.evaluar(pd.read_parquet(DATA_SAMPLE / "p5_edificios_nuevos.parquet"), PAREJAS, UMBRAL, "edificios y clima nuevos",
                     segmentos=E.segmento)
t_reg = pd.concat([ev_kit["regresion"], ev_nuevo["regresion"]], ignore_index=True)
t_cls = pd.concat([ev_kit["clasificacion"], ev_nuevo["clasificacion"]], ignore_index=True)
pred = pd.concat([ev_kit["pred"], ev_nuevo["pred"]], ignore_index=True)
escribir(t_reg, "09_test_regresion.csv")
escribir(t_cls, "09_test_clasificacion.csv")
reloj("evaluación final")
display(t_reg.pivot(index=["conjunto", "segmento"], columns="modelo", values="mae")[["nada cambia", "solo kit", "final"]].assign(
    filas=t_reg.groupby(["conjunto", "segmento"])["n"].first()))
display(t_reg[t_reg["modelo"] == "final"].set_index(["conjunto", "segmento"])[["n", "mae", "rmse", "r2"]])
'''),
sellada("Lectura de la regresión", r'''
r = t_reg.set_index(["segmento", "modelo"])
lineas = [f"- **{s.capitalize()}:** {r.loc[(s, 'final'), 'mae']:.3f} °C, {r.loc[(s, 'nada cambia'), 'mae'] / r.loc[(s, 'final'), 'mae']:.0f} veces menos que "
          f"suponer que nada cambia ({r.loc[(s, 'nada cambia'), 'mae']:.3f} °C). R² de {r.loc[(s, 'final'), 'r2']:.3f}."
          for s in ("edificio y clima nuevos", "edificio nuevo, clima conocido", "edificio conocido, clima nuevo", "edificio de test del kit")]
lineas[-1] = lineas[-1].replace("**Edificio de test del kit:**", "**Edificio de test del kit** (comprobación secundaria):")
kit_final, kit_solo = r.loc[("edificio de test del kit", "final"), "mae"], r.loc[("edificio de test del kit", "solo kit"), "mae"]
nue_final, nue_solo = r.loc[("todo", "final"), "mae"], r.loc[("todo", "solo kit"), "mae"]
display(Markdown(
    "**Regresión: error del modelo final en cada tipo de caso** (primero, los tres de la evaluación independiente)\n\n" + "\n".join(lineas)
    + f"\n\n**No se pueden comparar los errores entre casos:** en unos la temperatura cambia más que en otros. Lo comparable es cuántas veces mejora a la referencia."
      f"\n\n**¿Aporta ver más edificios?** El modelo entrenado solo con los 5 del kit falla {kit_solo:.3f} °C en el edificio de test y {nue_solo:.3f} °C en los "
      f"edificios y clima nuevos. El final, que vio además los 6 de desarrollo, {kit_final:.3f} y {nue_final:.3f} °C: "
      + " y ".join(("queda igual " + donde) if abs(1 - final / solo) < 0.01 else
                   f"{'mejora' if final < solo else 'empeora'} un {100 * abs(1 - final / solo):.0f} % {donde}"
                   for final, solo, donde in ((kit_final, kit_solo, "en el primero"), (nue_final, nue_solo, "en los segundos")))
      + (". Ver más edificios ayuda donde el edificio es distinto de los del kit."
         if nue_final < 0.95 * nue_solo and kit_final > 0.95 * kit_solo else ".")))
'''),
sellada("Clasificación", r'''
columnas = ["n", "accuracy", "precision", "recall", "f1", "roc_auc", "ap", "fn", "fp"]
display(t_cls[t_cls["segmento"].isin(["edificio de test del kit", "todo"])].set_index(["conjunto", "modelo", "umbral"])[columnas])
c = t_cls.set_index(["segmento", "modelo", "umbral"]).sort_index()
lineas = []
for s in ("edificio y clima nuevos", "edificio nuevo, clima conocido", "edificio conocido, clima nuevo", "edificio de test del kit"):
    f, p = c.loc[(s, "final", UMBRAL)], c.loc[(s, "persistencia", 0.5)]
    lineas.append(f"- **{s.capitalize()}:** F1 de {f['f1']:.3f} y *recall* de {f['recall']:.3f} (persistencia: {p['f1']:.3f} y {p['recall']:.3f}). "
                  f"Área ROC de {f['roc_auc']:.3f}.")
k5, ku = c.loc[("edificio de test del kit", "final", 0.5)], c.loc[("edificio de test del kit", "final", UMBRAL)]
display(Markdown(
    f"**Clasificación: modelo final con el umbral {UMBRAL:.2f}**\n\n" + "\n".join(lineas)
    + f"\n\n**Efecto del umbral** en el edificio de test: con 0,50 se escapan {int(k5['fn'])} zonas que acaban saliendo de la banda y hay {int(k5['fp'])} avisos de "
      f"más; con {UMBRAL:.2f}, {int(ku['fn'])} y {int(ku['fp'])}. Se cambian fallos graves por avisos de sobra, que es lo que se buscaba."
    + "\n\nCada fila de la tabla dice cuántas filas tienen etiqueta válida (`n`): las de la última hora del episodio no la tienen."))
'''),
("md", r'''
**La alarma, donde de verdad anticipa.** Una zona que ya está fuera de la banda casi siempre sigue fuera la hora siguiente: ahí acierta hasta la
persistencia y las métricas globales se inflan. Lo que importa para una alarma temprana son las zonas que **ahora están dentro** y van a salir. Se
mide aparte, en el test, con los dos umbrales.
'''),
sellada("Alarma en las zonas que ahora están dentro de la banda", r'''
filas = []
c_ok = pred[pred["y_cls"].notna()]
for evaluacion, m_eval in (("independiente (edificios y clima nuevos)", c_ok["conjunto"] != "edificio de test del kit"),
                           ("secundaria (edificio de test del kit)", c_ok["conjunto"] == "edificio de test del kit")):
    for zonas_, m_z in (("todas", np.ones(len(c_ok), bool)), ("dentro de la banda ahora", c_ok["dist_to_band_c"] == 0),
                        ("fuera de la banda ahora", c_ok["dist_to_band_c"] != 0)):
        g = c_ok[m_eval & m_z]
        for u in (0.5, UMBRAL):
            m = E.metricas_clasificacion(g["y_cls"].astype(int), g["prob_final"], u)
            filas.append({"evaluacion": evaluacion, "zonas": zonas_, "umbral": u, "filas": len(g), "positivos": int(g["y_cls"].sum()),
                          "sin_aviso": m["fn"], "falsas_alarmas": m["fp"], "precision": m["precision"], "recall": m["recall"],
                          "f1": m["f1"], "roc_auc": m["roc_auc"]})
alarma_test = pd.DataFrame(filas)
escribir(alarma_test, "09_test_alarma_dentro.csv")
display(alarma_test.set_index(["evaluacion", "zonas", "umbral"]).round(3))
a_ = alarma_test.set_index(["evaluacion", "zonas", "umbral"])
miles = lambda v: f"{int(v):,}".replace(",", ".")
lineas = []
for ev in alarma_test["evaluacion"].unique():
    d5, du, todas = a_.loc[(ev, "dentro de la banda ahora", 0.5)], a_.loc[(ev, "dentro de la banda ahora", UMBRAL)], a_.loc[(ev, "todas", UMBRAL)]
    lineas.append(f"- **Evaluación {ev}:** {miles(du['filas'])} filas dentro de la banda. Con el umbral {UMBRAL:.2f}, precisión {du['precision']:.3f}, "
                  f"recall {du['recall']:.3f} y F1 {du['f1']:.3f} (con todas las filas, F1 {todas['f1']:.3f}). Pasar de 0,50 a {UMBRAL:.2f} evita "
                  f"{miles(d5['sin_aviso'] - du['sin_aviso'])} omisiones a cambio de {miles(du['falsas_alarmas'] - d5['falsas_alarmas'])} falsas alarmas más.")
display(Markdown("**La alarma en las zonas que todavía están dentro de la banda**\n\n" + "\n".join(lineas)
                 + "\n\nEl F1 baja respecto al de todas las filas, como se esperaba: esta es la cifra honesta de lo que la alarma anticipa."))
'''),
("md", r'''
## 7. Dónde falla y por qué

Una media esconde mucho. Aquí se parte el error del modelo final de regresión por política, ciudad, estado de la climatizadora, horario, tamaño del cambio y
tipo de caso, siempre junto a la referencia.
'''),
sellada("Análisis de errores de la regresión", r'''
cortes = E.errores_por_corte(pred, pred["y_reg"], pred["pred_final"])
escribir(cortes, "09_errores_cortes.csv")
display(cortes.assign(veces_mejor=cortes["mae_nada_cambia"] / cortes["mae"]).set_index(["corte", "valor"]).round(4))
figura_regresion(pred, cortes, "final", "09_eval_regresion")
figura_errores(cortes, "09_errores")
'''),
sellada("Lectura de los errores", r'''
x = cortes.set_index(["corte", "valor"])
pol = x.loc["politica"].sort_values("mae")
ciu = x.loc["ciudad"].sort_values("mae")
cam = x.loc["cambio_real_c"]
cli = x.loc["climatizadora"]
hor = x.loc["horario"]
minneapolis = ciu.filter(like="minneapolis", axis=0)
veces_ciudad = (ciu["mae_nada_cambia"] / ciu["mae"]).sort_values()
caso = t_reg.set_index(["segmento", "modelo"])["mae"]
veces_caso = {s: caso[(s, "nada cambia")] / caso[(s, "final")] for s in ("edificio nuevo, clima conocido", "edificio y clima nuevos")}
v_conocido, v_nuevo = veces_caso["edificio nuevo, clima conocido"], veces_caso["edificio y clima nuevos"]
texto_politica = ("el error sigue al tamaño de los cambios que provoca cada política"
                  + (": con el edificio apagado casi no hay nada que predecir." if pol.index[0] == "all_off" else "."))
texto_clima = ("con la climatizadora parada la zona solo deriva despacio; en marcha recibe aire a otra temperatura y la respuesta depende de la compuerta, "
               "del caudal y del recalentamiento." if cli.loc["en marcha", "mae"] > cli.loc["parada", "mae"] else
               "aquí el error no es mayor con la climatizadora en marcha, así que la dificultad no está en el aire que recibe la zona.")
texto_minneapolis = ("casi lo mismo. Un clima que el modelo no ha visto no añade una dificultad apreciable cuando el edificio ya es nuevo."
                     if v_nuevo >= 0.85 * v_conocido else "bastante menos. El clima nuevo sí le cuesta al modelo.")
display(Markdown(textwrap.dedent(f"""
**Cuatro cortes, con su causa más probable**

1. **Tamaño del cambio.** En las filas donde la temperatura cambia menos de 0,1 °C, el modelo falla {cam.loc['menos de 0,1', 'mae']:.3f} °C; donde cambia más de
   5 °C, {cam.loc['más de 5', 'mae']:.2f} °C. Estas últimas son el {100 * cam.loc['más de 5', 'n'] / cam['n'].sum():.1f} % de las filas y acumulan el
   {100 * cam.loc['más de 5', 'parte_del_error']:.0f} % del error. *Causa probable:* los saltos los provocan los equipos al arrancar o al cambiar de golpe, hay
   pocos y son los más difíciles; aun así, ahí el modelo mejora {cam.loc['más de 5', 'mae_nada_cambia'] / cam.loc['más de 5', 'mae']:.0f} veces a la referencia.
2. **Política que generó los datos.** La más difícil es `{pol.index[-1]}` ({pol['mae'].iloc[-1]:.3f} °C) y la más fácil, `{pol.index[0]}` ({pol['mae'].iloc[0]:.4f} °C).
   Con la primera la temperatura cambia {pol['mae_nada_cambia'].iloc[-1]:.2f} °C de media por paso; con la segunda, {pol['mae_nada_cambia'].iloc[0]:.2f} °C.
   *Causa probable:* {texto_politica}
3. **Climatizadora en marcha o parada.** En marcha, {cli.loc['en marcha', 'mae']:.3f} °C; parada, {cli.loc['parada', 'mae']:.3f} °C. *Causa probable:*
   {texto_clima}
4. **Ciudad.** De {ciu['mae'].iloc[0]:.3f} °C en {ciu.index[0].title()} a {ciu['mae'].iloc[-1]:.3f} °C en {ciu.index[-1].title()}. Contado en veces sobre la
   referencia, donde menos mejora es en {veces_ciudad.index[0].title()} ({veces_ciudad.iloc[0]:.0f} veces) y donde más, en {veces_ciudad.index[-1].title()}
   ({veces_ciudad.iloc[-1]:.0f} veces). *Causa probable:* cada ciudad se simuló con edificios y políticas distintos, así que este corte mezcla el clima con
   el edificio y no permite culpar solo al clima. La pregunta de si cuesta un clima nuevo se responde mejor con el tipo de caso: con edificios nuevos,
   el modelo mejora a la referencia {v_conocido:.1f} veces con clima conocido y {v_nuevo:.1f} con el clima nuevo (Minneapolis,
   {minneapolis['mae'].iloc[0]:.3f} °C): {texto_minneapolis}

En horario de confort el error es de {hor.loc['confort', 'mae']:.3f} °C y fuera de él, de {hor.loc['resto', 'mae']:.3f} °C.
""")))
'''),
sellada("Errores de la clasificación y peores zonas", r'''
c = pred[pred["y_cls"].notna()].assign(
    y=lambda d: d["y_cls"].astype(int), aviso=lambda d: (d["prob_final"] >= UMBRAL).astype(int),
    aviso_05=lambda d: (d["prob_final"] >= 0.5).astype(int),
    ahora=lambda d: np.where(d["dist_to_band_c"] == 0, "ahora dentro de la banda", "ahora fuera de la banda"),
    horario=lambda d: np.where(d["comfort_now"] == 1, "confort", "resto"),
    climatizadora=lambda d: np.where(d["ahu_on_cmd"] == 1, "en marcha", "parada"))
filas = []
for corte in ("ahora", "horario", "climatizadora", "policy", "segmento"):
    for valor, g in c[c["y"] == 1].groupby(corte, observed=True):
        filas.append({"corte": {"policy": "politica"}.get(corte, corte), "valor": str(valor), "saldran_de_la_banda": len(g),
                      "no_avisadas": int((g["aviso"] == 0).sum()), "tasa_no_avisadas": float((g["aviso"] == 0).mean()),
                      "no_avisadas_umbral_050": int((g["aviso_05"] == 0).sum())})
fallos_cls = pd.DataFrame(filas)
escribir(fallos_cls, "09_errores_clasificacion.csv")
figura_clasificacion(pred, "final", UMBRAL, "09_eval_clasificacion")
display(fallos_cls.set_index(["corte", "valor"]))

# Las cinco zonas donde más falla la regresión, y si su firma es rara según el detector de la sección 2.
zonas_test = (pred.assign(error=(pred["y_reg"] - pred["pred_final"]).abs(), building=pred["building"].astype(str), vav_id=pred["vav_id"].astype(str))
              .groupby(["building", "vav_id"]).agg(mae=("error", "mean"), filas=("error", "size"), cambio_medio=("y_reg", lambda s: s.abs().mean())).reset_index())
firma_test = firma[firma["split"] == "test"].assign(
    firma_anomala=lambda d: detector.predict(escala.transform(d[E.FIRMA])) == -1)[["building", "vav_id", "firma_anomala"]]
firma_todas = pd.concat([zonas[["building", "vav_id"]].assign(firma_anomala=zonas["anomala"].to_numpy()), firma_test], ignore_index=True).astype(
    {"building": str, "vav_id": str})
peores = zonas_test[zonas_test["filas"] >= 100].nlargest(5, "mae").merge(firma_todas, on=["building", "vav_id"], how="left", validate="many_to_one")
escribir(peores, "09_peores_zonas.csv")
display(peores)

f = fallos_cls.set_index(["corte", "valor"])
dentro, fuera = f.loc[("ahora", "ahora dentro de la banda")], f.loc[("ahora", "ahora fuera de la banda")]
total = int(fallos_cls[fallos_cls["corte"] == "ahora"]["no_avisadas"].sum())
con_firma = peores["firma_anomala"].notna().sum()
cambio_peores, cambio_mediana = peores["cambio_medio"].mean(), zonas_test.loc[zonas_test["filas"] >= 100, "cambio_medio"].median()
display(Markdown(
    f"**Zonas que salen de la banda sin aviso:** {total} de {int((c['y'] == 1).sum())} ({100 * total / (c['y'] == 1).sum():.1f} %). "
    f"El {100 * dentro['no_avisadas'] / max(total, 1):.0f} % son zonas que **ahora están dentro de la banda** y se salen durante la hora siguiente: es el caso difícil, "
    f"porque hay que anticipar un cambio y no solo constatar un estado. De esas se escapa el {100 * dentro['tasa_no_avisadas']:.1f} %; de las que ya están fuera, "
    f"el {100 * fuera['tasa_no_avisadas']:.1f} %. La persistencia, por definición, no avisa de ninguna de las primeras.\n\n"
    f"**Peores zonas.** Las cinco con más error son de: {', '.join(f'`{b}`' for b in peores['building'].unique())}. "
    + (f"Solo {con_firma} de las {len(peores)} tienen firma térmica (la firma no se midió en todos los edificios), así que el detector solo se puede "
       f"consultar en esas: {int(peores['firma_anomala'].eq(True).sum())} son singularidades según el detector de la sección 2."
       if con_firma else "Ninguna tiene firma térmica, así que no se puede consultar el detector de anomalías.")
    + f" En ellas la temperatura cambia {cambio_peores:.2f} °C de media por paso, frente a {cambio_mediana:.2f} en la zona mediana"
    + (": el error acompaña al tamaño del cambio, igual que en el análisis anterior." if cambio_peores > 1.5 * cambio_mediana else
       ": no destacan por el tamaño del cambio, así que su dificultad tiene otra causa.")))
'''),
("md", r'''
## 8. Resumen para las conclusiones
'''),
sellada("Tabla de qué ha funcionado y qué no", r'''
r = t_reg.set_index(["segmento", "modelo"])
cc = t_cls.set_index(["segmento", "modelo", "umbral"]).sort_index()
ret = pd.read_csv(METRICS / "08_retardo.csv").set_index("modelo")
v = como_variable.set_index("modelo")
kit, nuevo = "edificio de test del kit", "edificio y clima nuevos"
veces = lambda s: r.loc[(s, "nada cambia"), "mae"] / r.loc[(s, "final"), "mae"]
gana = lambda s: r.loc[(s, "final"), "mae"] < 0.95 * r.loc[(s, "solo kit"), "mae"]     # ver más edificios baja el error más de un 5 %
bruscos = cortes.set_index(["corte", "valor"]).loc[("cambio_real_c", "más de 5")]
parte_filas = bruscos["n"] / cortes.loc[cortes["corte"] == "cambio_real_c", "n"].sum()
filas = [
    ("Predecir el cambio de temperatura con edificio y clima nuevos (test independiente)", veces(nuevo) > 2,
     f"MAE {r.loc[(nuevo, 'final'), 'mae']:.3f} °C; nada cambia, {r.loc[(nuevo, 'nada cambia'), 'mae']:.3f} ({veces(nuevo):.0f} veces menos)"),
    ("Predecirlo en el edificio del kit reservado (comprobación secundaria)", veces(kit) > 2,
     f"MAE {r.loc[(kit, 'final'), 'mae']:.3f} °C; nada cambia, {r.loc[(kit, 'nada cambia'), 'mae']:.3f} ({veces(kit):.0f} veces menos)"),
    ("Avisar de que una zona saldrá de su banda (test independiente)",
     cc.loc[("todo", "final", UMBRAL), "f1"] > cc.loc[("todo", "persistencia", 0.5), "f1"],
     f"F1 {cc.loc[('todo', 'final', UMBRAL), 'f1']:.3f} y recall {cc.loc[('todo', 'final', UMBRAL), 'recall']:.3f}; persistencia, F1 {cc.loc[('todo', 'persistencia', 0.5), 'f1']:.3f}"),
    ("Avisar cuando la zona aún está dentro de la banda (test independiente)",
     alarma_test.set_index(["evaluacion", "zonas", "umbral"]).loc[("independiente (edificios y clima nuevos)", "dentro de la banda ahora", UMBRAL), "f1"] > 0.8,
     "F1 {:.3f}; la persistencia no avisa de ninguna".format(
         alarma_test.set_index(["evaluacion", "zonas", "umbral"]).loc[("independiente (edificios y clima nuevos)", "dentro de la banda ahora", UMBRAL), "f1"])),
    ("Usar el aire enviado en los pasos anteriores (retardo del sensor)", ret.loc["hgb_ajustado", "veces_peor_sin"] > 1.5,
     f"Sin esas variables el error se multiplica por {ret.loc['hgb_ajustado', 'veces_peor_sin']:.1f}"),
    ("Entrenar con más edificios", True if gana(kit) and gana("todo") else "a medias" if gana(kit) or gana("todo") else False,
     f"Edificio de test: {r.loc[(kit, 'solo kit'), 'mae']:.3f} → {r.loc[(kit, 'final'), 'mae']:.3f} °C. "
     f"Edificios y clima nuevos: {r.loc[('todo', 'solo kit'), 'mae']:.3f} → {r.loc[('todo', 'final'), 'mae']:.3f} °C"),
    ("Entrenar con más filas de los mismos edificios", FINAL["mejora_con_un_millon"] >= 0.05,
     f"De 300.000 a un millón, el error cambia un {-100 * FINAL['mejora_con_un_millon']:+.1f} %"),
    ("Añadir el grupo de la zona como variable", v.loc["base + grupo", "cambio_pct"] < -5,
     f"El error cambia un {v.loc['base + grupo', 'cambio_pct']:+.1f} %"),
    ("Agrupar las zonas por su firma térmica", silueta.max() >= 0.5,
     f"Silueta máxima de {silueta.max():.2f}: grupos poco separados"),
    ("Predecir los cambios bruscos (más de 5 °C)",
     True if bruscos["parte_del_error"] < 2 * parte_filas else "a medias" if bruscos["mae_nada_cambia"] > 2 * bruscos["mae"] else False,
     f"MAE de {bruscos['mae']:.2f} °C, {bruscos['mae_nada_cambia'] / bruscos['mae']:.0f} veces menos que la referencia; "
     f"pero son el {100 * parte_filas:.0f} % de las filas y el {100 * bruscos['parte_del_error']:.0f} % del error"),
]
resumen = pd.DataFrame(filas, columns=["que", "funciona", "cifra"])
resumen["funciona"] = resumen["funciona"].map(lambda e: e if isinstance(e, str) else "sí" if e else "no")
escribir(resumen, "09_resumen.csv")
display(resumen.assign(funciona=resumen["funciona"].str.capitalize()).rename(
    columns={"que": "Qué se intentó", "funciona": "¿Funciona?", "cifra": "Con qué cifra"}).style.hide(axis="index"))
reloj("notebook 09 terminado")
'''),
("md", r'''
## 9. Antes y después de retirar las dos variables medidas durante el paso

La primera versión de los modelos usaba la temperatura de impulsión de la climatizadora y su diferencia con la zona, que se miden mientras se
ejecuta el paso (D68). Aquí se comparan las cifras de test de las dos versiones. La segunda es la que vale.
'''),
sellada("Comparación con la primera apertura del test", r'''
if not (ANTERIOR / "09_test_regresion.csv").exists():
    print("No hay resultados anteriores que comparar")
else:
    antes_r, antes_c = pd.read_csv(ANTERIOR / "09_test_regresion.csv"), pd.read_csv(ANTERIOR / "09_test_clasificacion.csv")
    clave_r = ["conjunto", "segmento", "modelo"]
    comp_r = (antes_r[antes_r["modelo"] == "final"][clave_r + ["mae"]].rename(columns={"mae": "mae_antes"})
              .merge(t_reg[t_reg["modelo"] == "final"][clave_r + ["mae"]].rename(columns={"mae": "mae_ahora"}), on=clave_r, validate="one_to_one"))
    u_antes = json.loads((ANTERIOR / "08_modelo_final.json").read_text(encoding="utf-8"))["clasificacion"]["umbral"]
    clave_c = ["conjunto", "segmento", "modelo"]
    comp_c = (antes_c[(antes_c["modelo"] == "final") & np.isclose(antes_c["umbral"], u_antes)][clave_c + ["f1", "roc_auc"]]
              .rename(columns={"f1": "f1_antes", "roc_auc": "auc_antes"})
              .merge(t_cls[(t_cls["modelo"] == "final") & np.isclose(t_cls["umbral"], UMBRAL)][clave_c + ["f1", "roc_auc"]]
                     .rename(columns={"f1": "f1_ahora", "roc_auc": "auc_ahora"}), on=clave_c, validate="one_to_one"))
    comp = comp_r.merge(comp_c, on=clave_c, how="left").drop(columns="modelo")
    comp["cambio_mae_pct"] = 100 * (comp["mae_ahora"] / comp["mae_antes"] - 1)
    escribir(comp, "09_antes_despues.csv")
    display(comp.set_index(["conjunto", "segmento"]).round(4))
    peor = comp.loc[comp["cambio_mae_pct"].idxmax()]
    display(Markdown(
        f"Umbral de aviso: {u_antes:.2f} antes y {UMBRAL:.2f} ahora. El error de regresión cambia entre un {comp['cambio_mae_pct'].min():+.1f} % y un "
        f"{comp['cambio_mae_pct'].max():+.1f} % según el caso (el mayor cambio, en «{peor['segmento']}»), y el F1 de la alarma entre "
        f"{(comp['f1_ahora'] - comp['f1_antes']).min():+.3f} y {(comp['f1_ahora'] - comp['f1_antes']).max():+.3f}. "
        + ("**Las dos variables apenas aportaban: las conclusiones no cambian.**" if comp["cambio_mae_pct"].abs().max() < 10 else
           "**Las dos variables sí aportaban:** las cifras de la segunda versión son las que valen, porque solo usan lo que se sabe al predecir.")))
'''),
("md", r'''
Las conclusiones del trabajo, con sus límites y los siguientes pasos, están en el informe (sección 6) y en `entrega/informe/06_conclusiones.md`.
'''),
]
