"""Estilo común de las figuras y carga de tablas para los notebooks (solo lee)."""

import os

import pandas as pd

from sbue.paths import DATA_PROCESSED, DATA_SAMPLE, FIGURES, REPO_ROOT

# Un color fijo por política, en todas las figuras. Las otras tres (pid, bang_bang y
# explorer_v1) solo salen en las tablas: con tantos colores no se distinguirían.
COLOR = {"v2": "#6a3fc4", "v1": "#257de0", "pid_water": "#f47230", "fixed_setpoint": "#00b894",
         "all_off": "#f2a600", "explorer": "#ee7fac"}
AZUL, NARANJA, GRIS, TINTA = "#257de0", "#f47230", "#b8b8b8", "#191919"
MORADO = COLOR["v2"]
BANDA = "#e4e4e4"  # relleno de la banda de confort


def estilo() -> None:
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "figure.figsize": (9, 4), "figure.dpi": 100, "savefig.dpi": 150, "font.size": 10,
        "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 11,
        "axes.titlelocation": "left", "axes.edgecolor": "#9c9c9c", "axes.grid": True,
        "axes.axisbelow": True, "grid.color": "#ececec", "lines.linewidth": 2,
        "text.color": TINTA, "axes.labelcolor": "#666666", "xtick.color": "#666666",
        "ytick.color": "#666666", "legend.frameon": False})


def guardar(fig, nombre: str) -> None:
    """Guarda en results/figures/ y muestra."""
    import matplotlib.pyplot as plt

    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / f"{nombre}.png", bbox_inches="tight", facecolor="white")
    plt.show()


def mapa_secuencial():
    from matplotlib.colors import LinearSegmentedColormap
    return LinearSegmentedColormap.from_list("azul", ["#cce3fd", "#6aabf1", "#257de0", "#0e3d7e"])


def mapa_divergente():
    from matplotlib.colors import LinearSegmentedColormap
    return LinearSegmentedColormap.from_list("azul_rojo", ["#257de0", "#efefef", "#ec4647"])


def carpeta_datos():
    """data/processed si está el dataset completo; si no (o con SBUE_DATOS=sample), data/sample."""
    if os.environ.get("SBUE_DATOS") == "sample":
        return DATA_SAMPLE
    return DATA_PROCESSED if (DATA_PROCESSED / "zona_paso.parquet").exists() else DATA_SAMPLE


def cargar(tabla: str, columnas=None) -> pd.DataFrame:
    """Tabla entera. Para `zona_paso` usa `cargar_zonas`: completa no cabe en memoria."""
    return pd.read_parquet(carpeta_datos() / f"{tabla}.parquet", columns=columnas)


def cargar_zonas(columnas=None, max_filas: int = 4_000_000, filtro: str | None = None) -> pd.DataFrame:
    """`zona_paso`, o una muestra proporcional por episodio si tiene más filas."""
    from sbue.dataset import sample_rows

    return sample_rows(carpeta_datos() / "zona_paso.parquet", max_filas, columnas,
                       filtro=filtro).to_pandas()


def cargar_episodio(episode_id: str) -> pd.DataFrame:
    """Todas las filas de un episodio de `zona_paso`."""
    return pd.read_parquet(carpeta_datos() / "zona_paso.parquet",
                           filters=[("episode_id", "==", episode_id)])


def aviso_datos() -> None:
    """Dice en una celda visible con qué datos se ha ejecutado el notebook."""
    from IPython.display import Markdown, display

    if carpeta_datos() == DATA_PROCESSED:
        texto = "**Datos: dataset completo** (`data/processed`, 240 episodios de 30 días)."
    else:
        texto = ("**Datos: mini-dataset** (`data/sample`, 15 episodios de un día, 2 edificios). "
                 "Ese día es domingo: **no hay horario de confort ni ocupación**. Las conclusiones son **provisionales** hasta usar el dataset completo.")
    display(Markdown("> " + texto))


def texto_fichero(ruta: str) -> str:
    return (REPO_ROOT / ruta).read_text(encoding="utf-8", errors="replace")
