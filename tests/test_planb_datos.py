"""Los datos de test no se usan antes de tiempo. Rápido: lee solo tres columnas."""

import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE, AMPLIADO = ROOT / "data" / "sample", ROOT / "data" / "ampliado"
P4 = {"p4_trainval": SAMPLE / "p4_trainval.parquet",
      "p4_edificios_nuevos": SAMPLE / "p4_edificios_nuevos.parquet",
      "p4_trainval_1M": AMPLIADO / "p4_trainval_1M.parquet",
      "p4_edificios_nuevos_500k": AMPLIADO / "p4_edificios_nuevos_500k.parquet"}
KIT = {f"building_train_{i}" for i in (1, 2, 4, 5, 8)}
NUEVOS = {f"building_{i}" for i in ("0509", "0511", "0512", "0520", "0522", "0538")}
MARCA = "# >>> SECCIÓN SELLADA"


def valores(ruta: Path, columna: str) -> set:
    return {str(v) for v in pq.read_table(ruta, columns=[columna])[columna].unique().to_pylist()}


@pytest.fixture(scope="module")
def edificios():
    return {nombre: valores(ruta, "building") for nombre, ruta in P4.items()}


def test_el_edificio_de_test_no_esta_en_desarrollo(edificios):
    for nombre, e in edificios.items():
        assert "building_train_7" not in e, nombre


def test_los_edificios_nuevos_de_test_no_estan_en_desarrollo(edificios):
    for nombre, e in edificios.items():
        assert not e & {"building_0513", "building_0521"}, nombre


def test_minneapolis_no_esta_en_desarrollo():
    for nombre, ruta in P4.items():
        assert "minneapolis" not in valores(ruta, "station"), nombre
        assert not any(w.startswith("minneapolis") for w in valores(ruta, "weather")), nombre


def test_las_muestras_grandes_tienen_los_mismos_edificios(edificios):
    assert edificios["p4_trainval"] == edificios["p4_trainval_1M"] == KIT
    assert edificios["p4_edificios_nuevos"] == edificios["p4_edificios_nuevos_500k"] == NUEVOS


def test_firma_termica():
    t = pq.read_table(SAMPLE / "firma_termica.parquet", columns=["building", "split"]).to_pandas()
    assert (t["split"] == "trainval").sum() == 287 and (t["split"] == "test").sum() == 36
    assert set(t.loc[t["split"] == "test", "building"]) == {"building_train_7"}
    assert set(t.loc[t["split"] == "trainval", "building"]) == KIT


def celdas(notebook: Path):
    return ["".join(c["source"]) if isinstance(c["source"], list) else c["source"]
            for c in json.loads(notebook.read_text(encoding="utf-8"))["cells"]]


def test_el_notebook_08_no_abre_el_test():
    nb = ROOT / "notebooks" / "08_modelos.ipynb"
    if not nb.exists():
        pytest.skip("El notebook 08 todavía no existe")
    assert "p5_" not in nb.read_text(encoding="utf-8")


def test_el_notebook_09_solo_abre_el_test_en_la_seccion_sellada():
    nb = ROOT / "notebooks" / "09_evaluacion.ipynb"
    if not nb.exists():
        pytest.skip("El notebook 09 todavía no existe")
    fuera = [c[:60] for c in celdas(nb) if "p5_" in c and not c.lstrip().startswith(MARCA)]
    assert not fuera, fuera


def test_los_modulos_no_nombran_los_ficheros_de_test():
    for modulo in ("modelos.py", "evaluacion.py"):
        ruta = ROOT / "src" / "sbue" / modulo
        if ruta.exists():
            assert "p5_" not in ruta.read_text(encoding="utf-8"), modulo
