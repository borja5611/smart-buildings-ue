"""Dibuja las figuras del informe al tamaño exacto que tienen en la página.

Las figuras de los notebooks están pensadas para la pantalla; reducidas en el PDF, sus letras quedarían
demasiado pequeñas. Aquí se vuelven a dibujar, con las mismas cifras, al ancho del informe y con letra de
unos 8,5 puntos. Solo se leen resultados ya guardados (`results/metrics/`) y la muestra de desarrollo:
no se entrena nada y no se toca ningún fichero de test.

Uso: python scripts/planb/figuras_informe.py
Escribe results/figures/informe_*.png
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
from sbue import viz  # noqa: E402

METRICS = RAIZ / "results" / "metrics"
FIGURAS = RAIZ / "results" / "figures"
CM = 1 / 2.54
CORTO = {"lineal": "Lineal", "arbol": "Árbol", "bosque": "Bosque", "hgb": "GB", "mlp": "Red neuronal", "hgb_ajustado": "GB ajustado"}
BARRA = {"edgecolor": viz.TINTA, "linewidth": 0.5}
ERROR = {"elinewidth": 0.9, "capsize": 1.8}


def estilo() -> None:
    viz.estilo()
    plt.rcParams.update({"savefig.dpi": 300, "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5, "legend.fontsize": 8,
                         "xtick.labelsize": 8, "ytick.labelsize": 8, "lines.linewidth": 1.6, "hatch.linewidth": 0.6})


def lienzo(ancho_cm: float, alto_cm: float, columnas: int = 1, **opciones):
    return plt.subplots(1, columnas, figsize=(ancho_cm * CM, alto_cm * CM), constrained_layout=True, **opciones)


def guardar(fig, nombre: str) -> None:
    destino = FIGURAS / f"{nombre}.png"
    fig.savefig(destino, facecolor="white")      # sin recortar: el tamaño en la página es el del lienzo
    plt.close(fig)
    print(destino.relative_to(RAIZ).as_posix())


def leyenda_abajo(eje, columnas: int) -> None:
    eje.legend(loc="upper center", bbox_to_anchor=(0.5, -0.3), ncols=columnas, frameon=False, columnspacing=1, handlelength=1.6)


def objetivo_regresion() -> None:
    """Distribución del cambio de temperatura en cinco minutos (muestra de desarrollo)."""
    dt = pd.read_parquet(RAIZ / "data" / "sample" / "p4_trainval.parquet", columns=["dT_next"])["dT_next"].dropna()
    fig, eje = lienzo(9.5, 3.7)
    eje.hist(dt, bins=np.linspace(-15, 15, 121), color=viz.AZUL, edgecolor="none")
    eje.set(yscale="log", xlabel="Cambio de temperatura en 5 min (°C)", ylabel="Filas (escala log.)", xlim=(-15, 15))
    eje.minorticks_off()
    guardar(fig, "informe_dT_next")


def comparacion() -> None:
    """Validación por edificio de los modelos de regresión y de clasificación."""
    reg = pd.read_csv(METRICS / "08_cv_regresion.csv").set_index("modelo")
    cls = pd.read_csv(METRICS / "08_cv_clasificacion.csv").set_index("modelo")
    fig, (a, b) = lienzo(15, 5.0, 2)
    m = reg.drop(index="nada cambia").sort_values("mae")
    a.barh([CORTO[i] for i in m.index], m["mae"], xerr=m["mae_desv"], color=viz.AZUL, hatch="///", error_kw=ERROR, **BARRA)
    a.axvline(reg.loc["nada cambia", "mae"], color=viz.TINTA, linestyle="--", linewidth=1.1, label="Referencia: nada cambia")
    a.set(xscale="log", xlabel="MAE en validación (°C), escala log.", title="Regresión: cambio de temperatura")
    a.set_xticks([0.05, 0.1, 0.2, 0.5], ["0,05", "0,1", "0,2", "0,5"])
    a.minorticks_off()
    a.invert_yaxis()
    leyenda_abajo(a, 1)

    mc = cls.drop(index=["siempre sí", "persistencia"]).sort_values("roc_auc", ascending=False)
    pos = np.arange(len(mc))
    b.barh(pos - 0.2, mc["f1"], 0.4, xerr=mc["f1_desv"], color=viz.AZUL, hatch="///", label="F1", error_kw=ERROR, **BARRA)
    b.barh(pos + 0.2, mc["roc_auc"], 0.4, xerr=mc["roc_auc_desv"], color=viz.NARANJA, hatch="..", label="Área ROC", error_kw=ERROR, **BARRA)
    b.axvline(cls.loc["persistencia", "f1"], color=viz.TINTA, linestyle="--", linewidth=1.1, label="F1 de la persistencia")
    b.set(yticks=pos, yticklabels=[CORTO[i] for i in mc.index], xlim=(0.7, 1.005), xlabel="Validación (más alto es mejor)",
          title="Clasificación: ¿saldrá de la banda?")
    b.set_xticks([0.7, 0.8, 0.9, 1.0], ["0,7", "0,8", "0,9", "1,0"])
    b.invert_yaxis()
    leyenda_abajo(b, 3)
    guardar(fig, "informe_comparacion")


def sobreajuste() -> None:
    """Curva de validación del gradient boosting y distancia entre entrenamiento y validación."""
    curva = pd.read_csv(METRICS / "08_curva_validacion.csv")
    reg = pd.read_csv(METRICS / "08_cv_regresion.csv").set_index("modelo").drop(index="nada cambia").sort_values("mae")
    elegido = curva.loc[curva["mae"].idxmin(), "max_leaf_nodes"]
    fig, (a, b) = lienzo(15, 5.0, 2)
    a.plot(curva["max_leaf_nodes"], curva["mae_train"], marker="s", markersize=4, color=viz.GRIS, linestyle="--", label="Entrenamiento")
    a.errorbar(curva["max_leaf_nodes"], curva["mae"], yerr=curva["mae_desv"], marker="o", markersize=4, color=viz.AZUL, capsize=2,
               label="Validación (± desviación)")
    a.axvline(elegido, color=viz.TINTA, linestyle=":", linewidth=1)
    a.set(xscale="log", xlabel="Hojas por árbol", ylabel="MAE (°C)", title="Gradient boosting: complejidad")
    a.set_xticks(list(curva["max_leaf_nodes"]), [str(v) for v in curva["max_leaf_nodes"]])
    a.yaxis.set_major_formatter(lambda v, _: f"{v:.2f}".replace(".", ","))
    a.minorticks_off()
    leyenda_abajo(a, 2)

    pos = np.arange(len(reg))
    b.barh(pos - 0.2, reg["mae_train"], 0.4, color=viz.GRIS, hatch="xx", label="Entrenamiento", **BARRA)
    b.barh(pos + 0.2, reg["mae"], 0.4, color=viz.AZUL, hatch="///", label="Validación", **BARRA)
    b.set(yticks=pos, yticklabels=[CORTO[i] for i in reg.index], xlabel="MAE (°C)", title="Entrenamiento y validación")
    b.xaxis.set_major_formatter(lambda v, _: f"{v:.2f}".replace(".", ","))
    b.invert_yaxis()
    leyenda_abajo(b, 2)
    guardar(fig, "informe_sobreajuste")


def importancia() -> None:
    """Las diez variables que más pesan en el modelo de regresión."""
    top = pd.read_csv(METRICS / "08_importancia.csv").head(10).iloc[::-1]
    fig, eje = lienzo(12.5, 4.2)
    eje.barh(top["descripcion"], top["importancia"], xerr=top["desviacion"], color=viz.AZUL, hatch="///", error_kw=ERROR, **BARRA)
    eje.set(xlabel="Aumento del MAE (°C)")
    eje.xaxis.set_major_formatter(lambda v, _: f"{v:.1f}".replace(".", ","))
    guardar(fig, "informe_importancia")


def grupos() -> None:
    """Silueta según el número de grupos y firma térmica de cada zona, con su grupo y las anómalas."""
    barrido = pd.read_csv(METRICS / "09_clusters_k.csv")
    zonas = pd.read_csv(METRICS / "09_anomalias.csv")
    elegido = int(barrido.loc[barrido["silueta"].idxmax(), "k"])
    # Los grupos se nombran por lo que son: el más arrastrado por el exterior es el de zonas expuestas.
    orden = zonas.groupby("grupo")["passive_coupling"].mean().sort_values(ascending=False).index
    nombres = {g: ("Más expuestas" if i == 0 else "Más protegidas" if i == len(orden) - 1 else f"Grupo {i + 1}") for i, g in enumerate(orden)}
    marcas, colores = "os^Dv<>P", [viz.AZUL, viz.NARANJA, viz.MORADO, "#00b894", viz.GRIS, "#f2a600", "#ee7fac", viz.TINTA]
    fig, (a, b, c) = lienzo(15, 5.2, 3)
    a.plot(barrido["k"], barrido["silueta"], marker="o", markersize=4, color=viz.AZUL, label="Silueta")
    a.plot(barrido["k"], barrido["inercia"] / barrido["inercia"].iloc[0], marker="s", markersize=4, linestyle="--", color=viz.NARANJA,
           label="Inercia relativa")
    a.axvline(elegido, color=viz.TINTA, linestyle=":", linewidth=1)
    a.set(xlabel="Número de grupos", title="Cuántos grupos", ylim=(0, 1.05), xticks=list(barrido["k"]), yticks=[0, 0.2, 0.4, 0.6, 0.8, 1])
    a.yaxis.set_major_formatter(lambda v, _: f"{v:.1f}".replace(".", ","))
    a.legend(loc="upper right", fontsize=7.5)
    for eje, y, titulo, decimales in ((b, "passive_drift_c_per_h", "Cambio sin climatizar (°C/h)", 2), (c, "drift_std", "Variación (°C)", 3)):
        for i, g in enumerate(orden):
            z = zonas[(zonas["grupo"] == g) & ~zonas["anomala"]]
            eje.scatter(1000 * z["passive_coupling"], z[y], s=7, marker=marcas[i], color=colores[i], alpha=0.7, linewidths=0, label=nombres[g])
        z = zonas[zonas["anomala"]]
        eje.scatter(1000 * z["passive_coupling"], z[y], s=30, marker="x", color=viz.TINTA, linewidths=1, label="Anómala")
        eje.set(xlabel="Arrastre exterior (× 1000)", title=titulo)
        eje.yaxis.set_major_formatter(lambda v, _, d=decimales: f"{v:.{d}f}".replace(".", ",").replace("-", "−"))
    marcas_leyenda, textos = c.get_legend_handles_labels()
    fig.legend(marcas_leyenda, textos, loc="outside lower center", ncols=len(textos), frameon=False, markerscale=1.8)
    guardar(fig, "informe_clusters")


def control() -> None:
    """Puntuación media de cada política en los escenarios del kit."""
    p = pd.read_csv(METRICS / "puntuaciones.csv")
    kit = p[p["conjunto"] == "kit"]
    escenarios = kit.groupby(["edificio", "clima"]).ngroups
    completas = kit.groupby("politica").filter(lambda g: g.groupby(["edificio", "clima"]).ngroups == escenarios)
    medias = completas.groupby("politica")["puntuacion"].mean().sort_values(ascending=False)
    medias = medias[[n for n in medias.index if not n.startswith("explorer") and n != "all_off"]]
    colores = [viz.COLOR[n] if n in ("v1", "v2") else viz.GRIS for n in medias.index]
    fig, eje = lienzo(10, 3.3)
    barras = eje.barh(list(medias.index), medias.to_numpy(), color=colores, **BARRA)
    eje.bar_label(barras, labels=[f"{v:.4f}".replace(".", ",") for v in medias], padding=2, fontsize=8)
    eje.set(xlabel="Puntuación media (menor es mejor)", xlim=(0, medias.max() * 1.18))
    eje.xaxis.set_major_formatter(lambda v, _: f"{v:.2f}".replace(".", ","))
    guardar(fig, "informe_control")


def main() -> None:
    estilo()
    for figura in (objetivo_regresion, comparacion, sobreajuste, importancia, grupos, control):
        figura()


if __name__ == "__main__":
    main()
