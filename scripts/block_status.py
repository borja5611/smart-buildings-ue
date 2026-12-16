#!/usr/bin/env python3
"""Progreso de un bloque manual y, con --finalize, su resumen de cierre."""

import argparse
import datetime as dt
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sbue import jobs as J
from sbue.paths import DATA_RAW, DATA_RAW_EXT, DATA_RAW_MINI, DATA_RAW_OCT, DATA_RAW_V2, DATA_RAW_V3, LOGS, METRICS
from sbue.registry import evaluar, read_csv, write_csv

KV = {"building_train_1": (4, 39), "building_train_2": (9, 85), "building_train_4": (6, 54),
      "building_train_5": (8, 79), "building_train_7": (4, 36), "building_train_8": (3, 30)}
PID_SMOKE = -0.17494160309433937
REF_2016 = {
    ("building_train_8/phoenix_4", "transfer"): -0.05844,
    ("building_train_1/fairbanks_1", "transfer"): -0.23948,
    ("building_train_4/denver_2", "transfer"): -0.03694,
    ("building_train_2/singapore_1", "transfer"): -0.02358,
    ("building_train_8/phoenix_4", "pid_water"): -0.14179,
    ("building_train_1/fairbanks_1", "pid_water"): -0.37867,
}
SIGUIENTE = {
    "M1": "Siguiente paso: «M1 terminado, reanuda». Procesará los resultados y anunciará M2.",
    "M2": "Siguiente paso: «M2 terminado, reanuda». Analizará los datos y anunciará M3.",
    "M3": "Siguiente paso: «M3 terminado, reanuda». Cerrará los resultados y el informe.",
    "M4": "Siguiente paso: «M3 y M4 terminados, reanuda».",
    "M5": "Siguiente paso: «La noche ha terminado, reanuda».",
    "M6": "Siguiente paso: «La noche ha terminado, reanuda».",
    **{b: f"Siguiente paso: «{b} terminado, reanuda»." for b in
       ("S0", "G1", "G2", "S1", "M8", "M9", "M10")},
    "M7": "Escribe la ficha del experimento en `experimentos/` con estos números.",
}


def en_marcha(block: str) -> dict[str, dict]:
    """Trabajos en curso, según los ficheros de estado de terminales vivas."""
    activos = {}
    for f in (LOGS / block / "jobs").glob("worker_*.estado.log"):
        try:
            e = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if psutil.pid_exists(e["pid"]):
            activos[e["job_id"]] = e
    return activos


def situacion(block: str) -> dict:
    """Estado de cada trabajo, filas de progreso y tiempo restante estimado."""
    lista, activos = J.jobs(block), en_marcha(block)
    ultimas = {f["job_id"]: f for f in J.read_rows(LOGS / block / "progreso.csv")}
    estados = {}
    for j in lista:
        fila = ultimas.get(j.id)
        if j.id in activos:
            estados[j.id] = "en curso"
        elif fila and fila["codigo"] != "0":
            estados[j.id] = "fallido"
        else:
            estados[j.id] = "hecho" if J.is_done(j) else "pendiente"

    coste = {j.id: j.cost for j in lista}
    buenas = [f for f in ultimas.values() if f["codigo"] == "0" and float(f["segundos"]) > 0
              and f["job_id"] in coste]
    eta = None
    if buenas and activos:
        tasa = sum(float(f["segundos"]) for f in buenas) / sum(coste[f["job_id"]] for f in buenas)
        n = max(int(e["of"]) for e in activos.values())
        cargas = []
        for trabajos in J.assign(block, n):
            s = sum(j.cost * tasa for j in trabajos if estados[j.id] in ("pendiente", "en curso"))
            for j in trabajos:
                if j.id in activos:
                    lleva = dt.datetime.now() - dt.datetime.fromisoformat(activos[j.id]["inicio"])
                    s -= min(lleva.total_seconds(), j.cost * tasa)
            cargas.append(s)
        eta = max(cargas)
    return {"jobs": lista, "estados": estados, "ultimas": ultimas, "activos": activos, "eta": eta}


def mostrar(block: str) -> dict:
    s = situacion(block)
    por = {e: [i for i, x in s["estados"].items() if x == e]
           for e in ("hecho", "en curso", "fallido", "pendiente")}
    total = sum(j.cost for j in s["jobs"])
    hecho = sum(j.cost for j in s["jobs"] if s["estados"][j.id] == "hecho")
    print(f"{block} · {dt.datetime.now():%H:%M:%S} · {100 * hecho / total:.0f} % del trabajo")
    print(f"  Hechos: {len(por['hecho'])}/{len(s['jobs'])}")
    for jid in por["en curso"]:
        print(f"  En curso: {jid} (desde {s['activos'][jid]['inicio'][11:]})")
    for jid in por["fallido"]:
        print(f"  FALLIDO: {jid} → results/logs/{block}/jobs/{jid}.log")
    print(f"  Pendientes: {len(por['pendiente'])}"
          + (f" ({', '.join(por['pendiente'][:12])}{'…' if len(por['pendiente']) > 12 else ''})"
             if por["pendiente"] else ""))
    if s["eta"] is not None:
        fin = dt.datetime.now() + dt.timedelta(seconds=s["eta"])
        print(f"  ETA: {s['eta'] / 60:.0f} min (≈ {fin:%H:%M})")
    return s


# --- Comprobaciones de cierre: listas de (comprobación, esperado, obtenido, veredicto) ---

def si_no(ok: bool) -> str:
    return "OK" if ok else "FALLO"


def ultima(csv: str, **filtro) -> dict | None:
    filas = [f for f in read_csv(METRICS / csv) if all(f.get(k) == v for k, v in filtro.items())]
    return filas[-1] if filas else None


def numerica(nombre: str, esperado: float, fila: dict | None, campo: str, relativo=False):
    if fila is None:
        return (nombre, esperado, "sin dato", "FALLO")
    dif, veredicto = evaluar(float(fila[campo]), esperado, relativo)
    return (nombre, f"{esperado:.6g}", f"{float(fila[campo]):.6g} (dif. {dif:.1e})", veredicto)


def alineacion(raiz: Path, n: int):
    valores = []
    for m in raiz.glob("*/*/*/meta.json"):
        valores.append(json.loads(m.read_text(encoding="utf-8"))["max_misalignment_K"])
    peor = max(valores, default=float("inf"))
    return (f"{n} episodios con alineación < 1e-4 K", f"{n}", f"{len(valores)} (peor {peor:.1e} K)",
            si_no(len(valores) == n and peor < 1e-4))


def determinismo(pasos: int):
    f = ultima("determinismo.csv", escenario="building_train_8/atlanta_1",
               politica="pid_water", pasos=str(pasos))
    ok = bool(f) and f["determinista"] == "True"
    return f, (f"Determinismo ({pasos} pasos)", "True", f["determinista"] if f else "sin dato",
               si_no(ok))


def cierre_m1() -> tuple[list, str]:
    c = [numerica("Smoke pid (total, 288 pasos)", PID_SMOKE, ultima("smoke.csv", politica="pid"),
                  "total_reward"),
         ("pytest -m sim", "en verde", *(("en verde", "OK") if (LOGS / "M1/pytest_sim.ok").exists()
                                         else ("sin marca .ok", "FALLO")))]
    edif = {f["edificio"]: (int(f["K"]), int(f["V"])) for f in read_csv(METRICS / "edificios.csv")}
    c.append(("K y V de los 6 edificios", "tabla 2.3", f"{len(edif)} edificios", si_no(edif == KV)))
    c.append(determinismo(576)[1])
    c.append(alineacion(DATA_RAW_MINI, 15))
    for (esc, pol), ref in REF_2016.items():
        f = ultima("short_compare.csv", escenario=esc, politica=pol, pasos="2016")
        c.append(numerica(f"{'v1' if pol == 'transfer' else pol} en {esc} (media, 2016 pasos)",
                          ref, f, "mean_reward"))
    ok = (LOGS / "M1/entrega.ok").exists()
    c.append(("Notebook de entrega", "ejecutado", "ejecutado" if ok else "no ejecutado", si_no(ok)))
    return c, ""


def frente_a_publicado(ref: dict) -> tuple:
    """Compara los episodios de las 4 baselines con los totales que publica el kit."""
    filas = []
    for m in sorted(DATA_RAW.glob("*/*/*/meta.json")):
        e = json.loads(m.read_text(encoding="utf-8"))
        esc = f"{e['building']}/{e['weather']}"
        if e["policy"] in ref[esc]:
            dif, v = evaluar(e["total_reward"], ref[esc][e["policy"]], relativo=True)
            filas.append({"escenario": esc, "politica": e["policy"], "pasos": e["steps"],
                          "total_reward": e["total_reward"], "publicado": ref[esc][e["policy"]],
                          "diferencia_relativa": dif, "evaluacion": v})
    write_csv(METRICS / "baselines_reproducidas.csv", filas)
    n = {v: sum(f["evaluacion"] == v for f in filas) for v in ("OK", "OK plataforma", "FALLO")}
    peor = max(filas, key=lambda f: f["diferencia_relativa"], default=None)
    texto = (f"{n['OK']} OK, {n['OK plataforma']} OK plataforma, {n['FALLO']} por encima; peor "
             f"{peor['diferencia_relativa']:.1e} ({peor['politica']} {peor['escenario']})"
             if peor else "sin datos")
    # No bloquea el cierre: si hay diferencias, se estudian en baselines_reproducidas.csv.
    return ("Baselines frente a lo publicado (relativo)", "120 episodios", texto,
            "OK" if len(filas) == 120 and not n["FALLO"] else "REVISAR")


def cierre_m2() -> tuple[list, str]:
    f, fila = determinismo(8640)
    ref = json.loads((ROOT / "baseline_returns.json").read_text(encoding="utf-8"))
    episodios = len(J.SCENARIOS) * len(J.DATASET_POLICIES)
    c = [alineacion(DATA_RAW, episodios), fila, frente_a_publicado(ref),
         numerica("pid_water building_train_8/atlanta_1 frente a baseline_returns.json (relativo)",
                  ref["building_train_8/atlanta_1"]["pid_water"], f, "total_reward", True)]
    import pyarrow.parquet as pq
    tabla = ROOT / "data/processed/zona_paso.parquet"
    filas = pq.ParquetFile(tabla).metadata.num_rows if tabla.exists() else 0
    esperadas = sum(v for _, v in KV.values()) * 5 * len(J.DATASET_POLICIES) * J.DATASET_STEPS
    c.append(("Filas de zona_paso", f"{esperadas:,}", f"{filas:,}", si_no(filas == esperadas)))
    tam = sum(x.stat().st_size for x in DATA_RAW.rglob("*") if x.is_file()) / 1024**3
    for s in read_csv(METRICS / "sensibilidad.csv"):
        c.append((f"Sensibilidad al redondeo: {s['politica']} en {s['escenario']}", "—",
                  f"cambio de la media {float(s['cambio']):.1e}", "INFO"))
    c.append(("Espacio en disco de data/raw", "—", f"{tam:.2f} GB", "INFO"))
    return c, ""


def cierre_m3() -> tuple[list, str]:
    rel = J.FULL_RESULTS.relative_to(ROOT).as_posix()
    r = subprocess.run([sys.executable, "score_leaderboard.py", rel, "--policy", "transfer",
                        "--expect", "30"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
    tabla = r.stdout + r.stderr
    (LOGS / "M3" / "score_leaderboard.txt").write_text(tabla, encoding="utf-8")
    col = subprocess.run([sys.executable, "scripts/collect_results.py", "--results-dir", rel,
                          "--label", "full_v1"], cwd=ROOT)
    ref = json.loads((ROOT / "baseline_returns.json").read_text(encoding="utf-8"))
    v1, pasos = {}, set()
    for f in J.FULL_RESULTS.glob("*/*/transfer/summary.json"):
        s = json.loads(f.read_text(encoding="utf-8"))
        v1[f"{f.parts[-4]}/{f.parts[-3]}"] = abs(s["total_reward"]) / 8640
        pasos.add(s["total_steps"])
    c = [("Escenarios con 8640 pasos", "30", f"{len(v1)} (pasos: {sorted(pasos)})",
          si_no(len(v1) == 30 and pasos == {8640})),
         ("score_leaderboard.py", "código 0", f"código {r.returncode}", si_no(r.returncode == 0)),
         ("collect_results.py", "código 0", f"código {col.returncode}", si_no(col.returncode == 0))]
    if v1:
        c.append(("Puntuación de v1 (menor es mejor)", "—", f"{sum(v1.values()) / len(v1):.5f}", "INFO"))
        peor = max(v1, key=v1.get)
        c.append(("Peor escenario de v1", "—", f"{peor} ({v1[peor]:.5f})", "INFO"))
    for pol in ("bang_bang", "fixed_setpoint", "pid", "pid_water"):
        media = sum(abs(e[pol]) / 8640 for e in ref.values()) / len(ref)
        c.append((f"Referencia {pol}, publicada (simulador de octubre)", "—", f"{media:.5f}", "INFO"))
        m2 = [abs(float(f["total_reward"])) / 8640
              for f in read_csv(METRICS / "baselines_reproducidas.csv") if f["politica"] == pol]
        c.append((f"Referencia {pol}, M2 (mismo simulador que v1)", "—",
                  f"{sum(m2) / len(m2):.5f}" if m2 else "sin dato", "INFO"))
    return c, f"\n## Salida de score_leaderboard.py\n\n```\n{tabla.strip()}\n```\n"


def cierre_m4() -> tuple[list, str]:
    """Los dos conjuntos alineados y, con el kit de octubre, los totales publicados."""
    ref = json.loads((ROOT / "baseline_returns.json").read_text(encoding="utf-8"))
    nuevos, octubre = J.new_episodes(), J.october_episodes()
    c = []
    for nombre, raiz, n in (("Edificios y climas nuevos", DATA_RAW_EXT, len(nuevos)),
                            ("Kit de octubre", DATA_RAW_OCT, len(octubre))):
        texto, *resto = alineacion(raiz, n)
        c.append((f"{nombre}: {texto}", *resto))
    bien = total = 0
    for b, w, p in octubre:
        ruta = DATA_RAW_OCT / b / w / p / "meta.json"
        if p in ref[f"{b}/{w}"]:
            total += 1
            if ruta.exists():
                e = json.loads(ruta.read_text(encoding="utf-8"))
                bien += evaluar(e["total_reward"], ref[f"{b}/{w}"][p], True)[1] != "FALLO"
    c.append(("Kit de octubre frente a baseline_returns.json", f"{total}", f"{bien}",
              si_no(bien == total)))
    for nombre, raiz, esc in (("escenarios nuevos", DATA_RAW_EXT, J.NEW_SCENARIOS),):
        rutas = {p: [raiz / b / w / p / "meta.json" for b, w in esc] for p in ("v1", "pid_water")}
        if all(r.exists() for rs in rutas.values() for r in rs):
            m = {p: [abs(json.loads(r.read_text(encoding="utf-8"))["total_reward"]) / 8640
                     for r in rs] for p, rs in rutas.items()}
            gana = sum(a < b for a, b in zip(m["v1"], m["pid_water"]))
            c.append((f"v1 frente a pid_water en {nombre} (menor es mejor)", "—",
                      f"{sum(m['v1']) / len(esc):.5f} / {sum(m['pid_water']) / len(esc):.5f}; "
                      f"v1 gana en {gana} de {len(esc)}", "INFO"))
    return c, ""


def _puntos(raiz: Path, escenarios, politica: str) -> list[float] | None:
    """Puntuación de una política en cada escenario; None si falta alguno."""
    rutas = [raiz / b / w / politica / "meta.json" for b, w in escenarios]
    if not all(r.exists() for r in rutas):
        return None
    datos = [json.loads(r.read_text(encoding="utf-8")) for r in rutas]
    return [abs(d["total_reward"]) / d["steps"] for d in datos]


def _completos(block: str) -> tuple:
    lista = J.jobs(block)
    desvios = [json.loads(j.done_marker.read_text(encoding="utf-8"))["max_misalignment_K"]
               for j in lista if j.done_marker.exists()]
    peor = max(desvios, default=float("inf"))
    return (f"{len(lista)} episodios con alineación < 1e-4 K", f"{len(lista)}",
            f"{len(desvios)} (peor {peor:.1e} K)", si_no(len(desvios) == len(lista) and peor < 1e-4))


def _diferencia(a: list[float], b: list[float]) -> str:
    """Medias, escenarios ganados por `a` e intervalo bootstrap de la diferencia."""
    import numpy as np

    d = np.array(a) - np.array(b)
    rng = np.random.default_rng(42)
    ic = np.percentile(d[rng.integers(0, len(d), (10000, len(d)))].mean(1), [2.5, 97.5])
    return (f"{np.mean(a):.4f} / {np.mean(b):.4f}; gana {int((d < 0).sum())} de {len(d)}; "
            f"diferencia IC95 [{ic[0]:+.4f}, {ic[1]:+.4f}]")


def cierre_m5() -> tuple[list, str]:
    """v2 frente a v1 y pid_water, con intervalo bootstrap de la diferencia."""
    c = [_completos("M5")]
    test = [e for e in J.SCENARIOS if e[0] == J.TEST_BUILDING]
    for nombre, raiz, esc in (("30 escenarios del kit", DATA_RAW, J.SCENARIOS),
                              ("edificio de test", DATA_RAW, test),
                              ("36 escenarios nuevos", DATA_RAW_EXT, J.NEW_SCENARIOS)):
        v2 = _puntos(DATA_RAW_V2, esc, "v2")
        for rival in ("v1", "pid_water"):
            otro = _puntos(raiz, esc, rival)
            if v2 is None or otro is None:
                c.append((f"v2 frente a {rival}, {nombre}", "—", "faltan episodios", "INFO"))
                continue
            c.append((f"v2 frente a {rival}, {nombre} (menor es mejor)", "—",
                      _diferencia(v2, otro), "INFO"))
    return c, ""


def cierre_m6() -> tuple[list, str]:
    """Media de cada variante en los edificios de entrenamiento."""
    esc = [e for e in J.SCENARIOS if e[0] != J.TEST_BUILDING]
    c = [_completos("M6")]
    for v in ("v2", *J.V2_VARIANTS):
        p = _puntos(DATA_RAW_V2, esc, v)
        c.append((f"Puntuación media de {v} (25 escenarios)", "—",
                  f"{sum(p) / len(p):.5f}" if p else "faltan episodios", "INFO"))
    return c, ""


def cierre_m7() -> tuple[list, str]:
    """Cada experimento frente a v2, en los edificios de entrenamiento."""
    esc = [e for e in J.SCENARIOS if e[0] != J.TEST_BUILDING]
    v2 = _puntos(DATA_RAW_V2, esc, "v2")
    c = [_completos("M7")]
    for nombre in J.EXPERIMENTOS:
        p = _puntos(DATA_RAW_V2, esc, nombre)
        c.append((f"{nombre} frente a v2, 25 escenarios (menor es mejor)", "—",
                  _diferencia(p, v2) if p and v2 else "faltan episodios", "INFO"))
    return c, ""


def cierre_s0() -> tuple[list, str]:
    """Instantáneas: iguales entre sí y casi iguales a continuar sin restaurar."""
    r = json.loads((ROOT / "results/v3/s0.json").read_text(encoding="utf-8"))
    c = []
    for f in r["escenarios"]:
        c += [(f"{f['escenario']}: dos restauraciones", "idénticas",
               "idénticas" if f["restauraciones_identicas"] else "distintas",
               si_no(f["restauraciones_identicas"])),
              (f"{f['escenario']}: diferencia con el original", "< 1e-4",
               f"{f['dif_relativa_original']:.1e}", si_no(f["dif_relativa_original"] < 1e-4)),
              (f"{f['escenario']}: coste", "—", f"{f['mb']:.0f} MB, {f['s_take']:.2f} s guardar, "
               f"{f['s_restore']:.2f} s restaurar, {f['ram_pico_mb']:.0f} MB de RAM", "INFO")]
    return c, ""


def cierre_g1() -> tuple[list, str]:
    """Techo del arranque y mínimos nocturnos en el gemelo."""
    r = [json.loads(j.done_marker.read_text(encoding="utf-8"))
         for j in J.jobs("G1") if j.done_marker.exists()]
    n = len(J.jobs("G1"))
    c = [("Trabajos terminados", f"{n}", f"{len(r)}", si_no(len(r) == n))]
    arr = [x for x in r if x["palanca"] == "start"]
    v2 = {x["escenario"]: x["v2"]["puntuacion"] for x in arr}
    grupos = {"Techo del arranque (gemelo)": arr}
    grupos |= {f"Mínimo nocturno {f} K (gemelo)": [x for x in r if x["palanca"] == "none"
                                                   and x["suelo_K"] == f] for f in J.NIGHT_FLOORS}
    for nombre, filas in grupos.items():
        filas = [x for x in filas if x["escenario"] in v2]
        if filas:
            a, b = (sum(v) for v in zip(*((x["resultado"]["puntuacion"], v2[x["escenario"]])
                                          for x in filas)))
            c.append((nombre, "—", f"{100 * (1 - a / b):+.1f} % frente a v2", "INFO"))
    return c, ""


def cierre_s1() -> tuple[list, str]:
    """Montecarlo de las mañanas: filas completas y ganancia media de cada k."""
    import pandas as pd

    d = pd.concat([pd.read_parquet(j.done_marker) for j in J.jobs("S1") if j.done_marker.exists()])
    n = len(J.jobs("S1")) * 6 * (1 + len(J.START_SHIFTS))
    c = [("Filas (mañana, k)", f"{n}", f"{len(d)}", si_no(len(d) == n))]
    p = d.pivot(index=["escenario", "manana"], columns="k", values="G")
    for k in J.START_SHIFTS:
        c.append((f"Arrancar siempre con k = {k}, frente a v2", "—",
                  f"{100 * (p[k] - p[0]).mean() / -p[0].mean():+.2f} %", "INFO"))
    return c, ""


def cierre_m8() -> tuple[list, str]:
    """v2 en el simulador anterior y con el evaluador oficial."""
    lista = J.jobs("M8")
    hechos = sum(J.is_done(j) for j in lista)
    c = [("Trabajos terminados", f"{len(lista)}", f"{hechos}", si_no(hechos == len(lista)))]
    antes, v1 = (_puntos(DATA_RAW_OCT, J.SCENARIOS, p) for p in ("v2", "v1"))
    if antes and v1:
        c.append(("Simulador anterior: v2 frente a v1 (menor es mejor)", "—",
                  _diferencia(antes, v1), "INFO"))
    oficial = [J.FULL_RESULTS_V2 / b / w / "v2" / "summary.json" for b, w in J.SCENARIOS]
    propio = _puntos(DATA_RAW_V2, J.SCENARIOS, "v2")
    if all(r.exists() for r in oficial) and propio:
        o = [abs(d["total_reward"]) / d["total_steps"] for d in
             (json.loads(r.read_text(encoding="utf-8")) for r in oficial)]
        peor = max(abs(x - y) for x, y in zip(o, propio))
        write_csv(METRICS / "validacion_v2.csv", [
            {"escenario": f"{b}/{w}", "registrador": propio[i], "evaluador_oficial": o[i],
             "simulador_anterior": antes[i], "v1_simulador_anterior": v1[i]}
            for i, (b, w) in enumerate(J.SCENARIOS)] if antes and v1 else [])
        c.append(("Evaluador oficial frente a nuestro registrador, v2", "< 1e-6",
                  f"media {sum(o) / len(o):.5f}; mayor diferencia {peor:.1e}", si_no(peor < 1e-6)))
    return c, ""


def _v3_frente_a_v2(grupos) -> list:
    c = []
    for nombre, politica, esc in grupos:
        a, b = _puntos(DATA_RAW_V3, esc, politica), _puntos(DATA_RAW_V2, esc, "v2")
        c.append((f"{politica} frente a v2, {nombre} (menor es mejor)", "—",
                  f"{_diferencia(a, b)}; mejora {100 * (1 - sum(a) / sum(b)):+.2f} %"
                  if a and b else "faltan episodios", "INFO"))
    return c


def cierre_m9() -> tuple[list, str]:
    """v3 completa y cada pieza por separado, frente a v2."""
    return [_completos("M9"), *_v3_frente_a_v2((
        ("24 escenarios nuevos", "v3", J.D_NEW),
        ("25 del kit, sin haber visto el edificio", "v3_fold", J.D_KIT),
        ("24 nuevos, solo mínimo nocturno", "v3_floor", J.D_NEW),
        ("24 nuevos, solo arranque", "v3_start", J.D_NEW)))], ""


def cierre_m10() -> tuple[list, str]:
    """v3 en los escenarios reservados para el test."""
    return [_completos("M10"), *_v3_frente_a_v2((("17 de test", "v3", J.TEST),))], ""


def finalizar(block: str) -> int:
    s = situacion(block)
    estados = list(s["estados"].values())
    if "en curso" in estados or "pendiente" in estados:
        mostrar(block)
        print("\nAún quedan trabajos. Si ninguna terminal está en marcha, relanza los mismos "
              "comandos: lo hecho se salta.")
        return 1

    checks, extra = {"M1": cierre_m1, "M2": cierre_m2, "M3": cierre_m3, "M4": cierre_m4,
                     "M5": cierre_m5, "M6": cierre_m6, "M7": cierre_m7,
                     "S0": cierre_s0, "G1": cierre_g1, "S1": cierre_s1,
                     "M8": cierre_m8, "M9": cierre_m9, "M10": cierre_m10}[block]()
    fallidos = [i for i, e in s["estados"].items() if e == "fallido"]
    ok = not fallidos and all(c[3] != "FALLO" for c in checks)
    filas = list(s["ultimas"].values())
    duracion = trabajo = 0.0
    n = "?"
    if filas:
        fechas = [dt.datetime.fromisoformat(f[k]) for f in filas for k in ("inicio", "fin")]
        duracion = (max(fechas) - min(fechas)).total_seconds() / 60
        trabajo = sum(float(f["segundos"]) for f in filas) / 60
        n = max(int(f["of"]) for f in filas)
    ram = max((float(f["ram_pico_mb"]) for f in filas), default=0)

    L = [f"# Resumen de {block}", "",
         f"**Resultado: {'HECHO' if ok else 'FALLIDO'}**", "",
         f"- Fecha: {dt.datetime.now():%d/%m/%Y %H:%M} · Máquina: {platform.node()}",
         f"- Terminales (N): {n}",
         f"- Duración real: {duracion:.1f} min (en un solo proceso habrían sido ≈ {trabajo:.1f} min)",
         f"- RAM pico de un trabajo: {ram:.0f} MB", "",
         "## Comprobaciones", "", "| Comprobación | Esperado | Obtenido | Resultado |",
         "|---|---|---|---|", *[f"| {a} | {b} | {c} | {d} |" for a, b, c, d in checks], "",
         "## Trabajos", "", "| Trabajo | Estado | Terminal | Minutos | RAM pico (MB) |",
         "|---|---|---|---|---|"]
    for j in s["jobs"]:
        f = s["ultimas"].get(j.id, {})
        mins = f"{float(f['segundos']) / 60:.1f}" if f else "—"
        L.append(f"| {j.id} | {s['estados'][j.id]} | {f.get('worker', '—')} | {mins} | "
                 f"{f.get('ram_pico_mb', '—')} |")
    generados = sorted({(j.done_marker if j.marker_kind not in ("meta", "summary")
                         else j.done_marker.parents[3]).relative_to(ROOT).as_posix()
                        for j in s["jobs"]})
    L += ["", "## Ficheros generados", "", *[f"- `{g}`" for g in generados], extra,
          "## Siguiente paso", ""]
    if ok:
        L.append(SIGUIENTE[block])
    else:
        L.append("Hay fallos. Revisa este resumen: «" + block
                 + " ha fallado, revisa RESUMEN_" + block + ".md».")
        if fallidos:
            L.append("Para repetir solo lo fallido: `python scripts/run_block.py " + block + " "
                     + " ".join(f"--force-job {i}" for i in fallidos) + "`")
    destino = LOGS / block / f"RESUMEN_{block}.md"
    destino.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L[:16 + len(checks)]))
    print(f"\nResumen completo: {destino}\n{L[-1]}")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("block", choices=list(J.BLOCKS))
    ap.add_argument("--watch", action="store_true", help="refresca cada 30 s")
    ap.add_argument("--finalize", action="store_true", help="comprueba y escribe el resumen")
    args = ap.parse_args()
    if args.finalize:
        return finalizar(args.block)
    while True:
        s = mostrar(args.block)
        if not args.watch or all(e == "hecho" for e in s["estados"].values()):
            return 0
        try:
            time.sleep(30)
        except KeyboardInterrupt:
            return 0
        print()


if __name__ == "__main__":
    raise SystemExit(main())
