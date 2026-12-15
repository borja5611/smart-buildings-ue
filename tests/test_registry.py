"""Pruebas puras del registro de ejecuciones."""

import json

import pytest

from sbue.registry import evaluar, fila_de_summary, read_csv, registrar_runs, tabla_velocidad


def test_tolerancias():
    assert evaluar(-0.05840, -0.05844)[1] == "OK"
    assert evaluar(-0.0600, -0.05844)[1] == "OK plataforma"
    assert evaluar(-0.0700, -0.05844)[1] == "FALLO"
    assert evaluar(-1000.05, -1000.0, relativo=True)[1] == "OK"


def test_runs_sin_duplicados(tmp_path):
    d = tmp_path / "res" / "building_train_1" / "fairbanks_1" / "pid"
    d.mkdir(parents=True)
    for total in (-2.88, -5.76):
        (d / "summary.json").write_text(json.dumps({"total_steps": 288, "total_reward": total}))
        registrar_runs(tmp_path / "runs.csv", [fila_de_summary(d / "summary.json", "res")])
    filas = read_csv(tmp_path / "runs.csv")
    assert len(filas) == 1
    assert float(filas[0]["puntuacion_escenario"]) == pytest.approx(0.02)
    assert filas[0]["comparable_con_baselines"] == "False" and filas[0]["duracion_dias"] == "1.0"


def test_velocidad_usa_la_ultima_maquina():
    base = {"n_zonas": "30", "ram_pico_mb": "500"}
    v = tabla_velocidad([
        {**base, "maquina": "otra", "escenario": "building_train_8/x", "s_paso": "9"},
        {**base, "maquina": "torre", "escenario": "building_train_8/x", "s_paso": "0.03"},
        {**base, "maquina": "torre", "escenario": "building_train_8/y", "s_paso": "0.06"}])
    assert len(v) == 1 and v[0]["s_paso"] == pytest.approx(0.045)
    assert v[0]["s_paso_por_zona"] == pytest.approx(0.0015)
