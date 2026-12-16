"""Pruebas puras del reparto de bloques y de los marcadores de trabajo hecho."""

import datetime as dt
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from sbue import jobs as J
from sbue.paths import REPO_ROOT
from sbue.registry import append_row, read_csv


@pytest.mark.parametrize("block,n_trabajos", [("M1", 30), ("M2", 247), ("M3", 30)])
def test_tamano_y_ids(block, n_trabajos):
    js = J.jobs(block)
    assert len(js) == n_trabajos == len({j.id for j in js})
    assert all(j.block == block and j.cost > 0 for j in js)


@pytest.mark.parametrize("block", ["M1", "M2", "M3"])
@pytest.mark.parametrize("n", [1, 3, 4, 7, 40])
def test_reparto_lpt(block, n):
    js, reparto = J.jobs(block), J.assign(block, n)
    assert len(reparto) == n
    assert sorted(j.id for l in reparto for j in l) == sorted(j.id for j in js)
    assert [[j.id for j in l] for l in reparto] == [[j.id for j in l] for l in J.assign(block, n)]
    cargas = [sum(j.cost for j in l) for l in reparto]
    assert max(cargas) <= sum(cargas) / n + max(j.cost for j in js)
    for l in reparto:  # los que dependen de otros, al final
        con_dep = [bool(j.depends_on) for j in l]
        assert con_dep == sorted(con_dep)


def test_ids_del_contrato():
    m1 = {j.id: j for j in J.jobs("M1")}
    assert m1["M1-05"].cmd[-5:] == ["pid_water", "--steps", "288", "--out", "data/raw_mini"]
    assert m1["M1-19"].done_marker.parts[-4:] == ("building_train_1", "fairbanks_1", "v1", "meta.json")
    assert m1["M1-20"].marker_args["politica"] == "transfer"
    assert m1["M1-27"].marker_args == {"escenario": "building_train_2/singapore_1",
                                       "politica": "pid_water", "pasos": "2016"}
    assert m1["M1-29"].depends_on == [f"M1-{i}" for i in range(20, 28)]
    assert len(m1["M1-30"].depends_on) == 15


def test_m2_ampliado():
    m2 = {j.id: j for j in J.jobs("M2")}
    episodios = [j for j in m2.values() if j.marker_kind == "meta"]
    assert len(episodios) == 240 and {j.steps for j in episodios} == {8640}
    assert len({j.done_marker for j in episodios}) == 240
    assert m2["M2-241"].marker_args["pasos"] == "8640"
    assert "scripts/check_sensitivity.py" in m2["M2-246"].cmd
    assert len(m2["M2-247"].depends_on) == 240


def test_los_ficheros_de_los_trabajos_existen():
    for block in J.BLOCKS:
        for job in J.jobs(block):
            for arg in job.cmd[1:]:
                if arg.endswith((".py", ".ipynb")):
                    assert (REPO_ROOT / arg).exists(), f"{job.id}: falta {arg}"
            assert set(job.depends_on) <= {j.id for j in J.jobs(block)}


def _job(marker: Path, kind: str, steps=10, **args) -> J.Job:
    return J.Job("X-1", "X", [], 1, marker, marker_kind=kind, marker_args=args, steps=steps)


def test_marcadores_json(tmp_path):
    m = tmp_path / "meta.json"
    assert not J.is_done(_job(m, "meta"))
    m.write_text("{roto")
    assert not J.is_done(_job(m, "meta"))
    m.write_text(json.dumps({"steps": 9, "total_steps": 10}))
    assert not J.is_done(_job(m, "meta")) and J.is_done(_job(m, "summary"))
    m.write_text(json.dumps({"steps": 10}))
    assert J.is_done(_job(m, "meta")) and J.is_done(_job(m, "file"))


def test_marcadores_csv(tmp_path):
    m = tmp_path / "r.csv"
    hoy = dt.date.today().isoformat()
    m.write_text(f"fecha,politica,pasos\n2020-01-01T10:00:00,pid,288\n{hoy}T09:00:00,v1,288\n")
    assert J.is_done(_job(m, "csv", politica="pid", pasos="288"))
    assert not J.is_done(_job(m, "csv", politica="pid", hoy=True))
    assert J.is_done(_job(m, "csv", politica="v1", hoy=True))
    assert not J.is_done(_job(m, "csv", politica="otra"))
    assert J.is_done(_job(m, "csv_rows", filas=2)) and not J.is_done(_job(m, "csv_rows", filas=6))


def test_escrituras_simultaneas_en_un_csv(tmp_path):
    ruta = tmp_path / "progreso.csv"
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda i: append_row(ruta, {"job_id": i, "codigo": 0}), range(60)))
    assert sorted(int(f["job_id"]) for f in read_csv(ruta)) == list(range(60))
    assert [f.name for f in tmp_path.iterdir()] == ["progreso.csv"]


def test_m4_separa_entrenamiento_y_test():
    from sbue import jobs as J

    m4 = J.jobs("M4")
    assert len(m4) == 3 * 36 + 30 + 7 * 5
    assert len({j.id for j in m4}) == len({j.done_marker for j in m4}) == len(m4)
    assert not set(J.NEW_TRAIN) & set(J.NEW_TEST)
    usados = {w for ws in J.WEATHERS.values() for w in ws}
    assert not usados & {w for _, w in J.NEW_SCENARIOS}
    # La ciudad reservada no puede aparecer en un edificio de entrenamiento nuevo.
    assert not any(w.startswith("minneapolis") for ws in J.NEW_TRAIN.values() for w in ws)
    assert sum("scripts/run_october.py" in j.cmd for j in m4) == 65


def test_experimentos_de_p4():
    from sbue.policy_v2 import VARIANTES

    m7 = J.jobs("M7")
    assert len(m7) == 25 * len(J.EXPERIMENTOS) and all(j.building != J.TEST_BUILDING for j in m7)
    assert set(J.EXPERIMENTOS) <= set(VARIANTES)
    assert not {j.done_marker for j in m7} & {j.done_marker for j in J.jobs("M5") + J.jobs("M6")}


def test_v2_variantes_sin_el_edificio_de_test():
    from sbue import jobs as J
    from sbue.policy_v2 import VARIANTES

    assert len(J.jobs("M5")) == 30 + 36
    assert len(J.jobs("M6")) == 4 * 25
    assert not any(j.building == J.TEST_BUILDING for j in J.jobs("M6"))
    assert {"v2", *J.V2_VARIANTS} <= set(VARIANTES)
