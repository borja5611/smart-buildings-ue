"""Definición de los bloques manuales (M1 a M7 y los de v3) y su reparto entre terminales.

Cada bloque es una lista de `Job`. `assign` reparte los trabajos con LPT (primero
el más caro, siempre al trabajador menos cargado), de forma determinista: todas
las terminales calculan el mismo reparto sin hablar entre sí.

Para añadir un bloque nuevo (por ejemplo, los experimentos de P4) basta con
escribir una función que devuelva su lista de `Job` y registrarla en `BLOCKS`.
"""

import csv
import datetime as dt
import json
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path

from sbue.paths import (DATA_PROCESSED, DATA_RAW, DATA_RAW_EXT, DATA_RAW_MINI, DATA_RAW_OCT,
                        DATA_RAW_V2, DATA_RAW_V3, DATA_SAMPLE, LOGS, METRICS, REPO_ROOT, RESULTS_V3)

# Un hilo por proceso: el paralelismo lo ponen las terminales.
THREAD_ENV = {
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMBA_NUM_THREADS": "1",
}

# Nº de zonas por edificio (solo para estimar costes; el código que controla o
# registra lee siempre los tamaños de los metadatos).
ZONES = {
    "building_train_1": 39,
    "building_train_2": 85,
    "building_train_4": 54,
    "building_train_5": 79,
    "building_train_7": 36,
    "building_train_8": 30,
}
WEATHERS = {
    "building_train_1": ("atlanta_2", "denver_7", "fairbanks_1", "phoenix_5", "singapore_8"),
    "building_train_2": ("atlanta_3", "denver_8", "fairbanks_2", "phoenix_6", "singapore_1"),
    "building_train_4": ("atlanta_5", "denver_2", "fairbanks_4", "phoenix_8", "singapore_3"),
    "building_train_5": ("atlanta_6", "denver_3", "fairbanks_5", "phoenix_1", "singapore_4"),
    "building_train_7": ("atlanta_8", "denver_5", "fairbanks_7", "phoenix_3", "singapore_6"),
    "building_train_8": ("atlanta_1", "denver_6", "fairbanks_8", "phoenix_4", "singapore_7"),
}
SCENARIOS = tuple((b, w) for b, ws in WEATHERS.items() for w in ws)

# Bloque M4. Edificios nuevos del generador del kit (semillas 500-539, los ocho más
# ligeros de simular) con las tiras de clima que no usa el kit. Las dos listas de test
# se fijan antes de ver ningún resultado. Minneapolis no aparece en ningún entrenamiento.
NEW_TRAIN = {
    "building_0509": ("atlanta_4", "denver_1", "fairbanks_6", "phoenix_7"),
    "building_0511": ("atlanta_7", "denver_4", "fairbanks_3", "singapore_2"),
    "building_0512": ("atlanta_4", "denver_1", "phoenix_2", "singapore_5"),
    "building_0520": ("atlanta_7", "fairbanks_6", "phoenix_7", "singapore_2"),
    "building_0522": ("denver_4", "fairbanks_3", "phoenix_2", "singapore_5"),
    "building_0538": ("atlanta_4", "denver_4", "fairbanks_6", "phoenix_2"),
}
NEW_TEST = {
    "building_0513": ("denver_1", "singapore_2", "minneapolis_1", "minneapolis_5"),
    "building_0521": ("fairbanks_3", "phoenix_7", "minneapolis_3", "minneapolis_7"),
}
# Edificio conocido y clima nuevo: separa los dos efectos.
NEW_CLIMATE = {
    "building_train_1": ("minneapolis_3", "minneapolis_7"),
    "building_train_8": ("minneapolis_1", "minneapolis_5"),
}
NEW_SCENARIOS = tuple((b, w) for d in (NEW_TRAIN, NEW_TEST, NEW_CLIMATE)
                      for b, ws in d.items() for w in ws)
# Coste equivalente en zonas, según las celdas del plano (miles de celdas × 0,3).
NEW_COST = {"building_0509": 128, "building_0511": 115, "building_0512": 102,
            "building_0513": 89, "building_0520": 121, "building_0521": 128,
            "building_0522": 143, "building_0538": 119}

CORE_POLICIES = ("pid_water", "fixed_setpoint", "all_off", "explorer", "v1")
# Dataset ampliado: dos baselines más y una segunda fuente de exploración.
DATASET_POLICIES = CORE_POLICIES + ("pid", "bang_bang", "explorer_v1")
# Política v2. Las variantes se comparan solo en los edificios de entrenamiento.
V2_VARIANTS = ("v2_sin_retardo", "v2_sin_plano", "v2_prudente", "v2_ajustada")
# Bloque M7, para P4: nombres de `policy_v2.VARIANTES` que se quieren probar en el simulador.
EXPERIMENTOS = ("v2_arranque",)
TEST_BUILDING = "building_train_7"
# v3: con el modelo final, con el que no ha visto el edificio, y cada pieza por separado.
V3_VARIANTS = ("v3", "v3_fold", "v3_floor", "v3_start")
# Conjuntos de v3 (docs/v3/conjuntos.json). TEST no se usa hasta cerrar la decisión.
D_KIT = tuple(e for e in SCENARIOS if e[0] != TEST_BUILDING)
D_NEW = tuple((b, w) for b, ws in NEW_TRAIN.items() for w in ws)
NIGHT_FLOORS = (279, 281, 283)  # mínimos nocturnos que se prueban además de los 285 K de v2
# Los cuatro desplazamientos que más elige el oráculo del gemelo (docs/v3/TECHO_GEMELO.md).
START_SHIFTS = (-6, 9, 12, 18)
TEST = tuple(e for e in SCENARIOS + NEW_SCENARIOS if e not in D_KIT + D_NEW)
MINI_SCENARIOS = (
    ("building_train_8", "atlanta_1"),
    ("building_train_8", "phoenix_4"),
    ("building_train_1", "fairbanks_1"),
)
SHORT_SCENARIOS = (
    ("building_train_8", "phoenix_4"),
    ("building_train_1", "fairbanks_1"),
    ("building_train_4", "denver_2"),
    ("building_train_2", "singapore_1"),
)
FULL_STEPS = 8640  # 30 días: el episodio completo
DATASET_STEPS = FULL_STEPS
SHORT_STEPS = 2016  # 7 días
MINI_STEPS = 288
FULL_RESULTS = REPO_ROOT / "smart_buildings" / "results" / "full_v1"
FULL_RESULTS_V2 = FULL_RESULTS.with_name("full_v2")


@dataclass(frozen=True)
class Job:
    """Un trabajo. `marker_kind` dice cómo se interpreta `done_marker`."""

    id: str
    block: str
    cmd: list[str]
    cost: float  # pasos × zonas
    done_marker: Path
    depends_on: list[str] = field(default_factory=list)
    marker_kind: str = "file"  # file | ok | meta | summary | csv | csv_rows
    marker_args: dict = field(default_factory=dict)
    building: str | None = None
    steps: int = 0


def _script(nombre: str, *args: str) -> list[str]:
    return [sys.executable, f"scripts/{nombre}", *args]


def _episodio(jid: str, block: str, b: str, w: str, pol: str, steps: int, out: Path) -> Job:
    return Job(
        id=jid, block=block,
        cmd=_script("generate_dataset.py", "--scenario", f"{b}/{w}", "--policy", pol,
                    "--steps", str(steps), "--out", out.relative_to(REPO_ROOT).as_posix()),
        cost=steps * (ZONES.get(b) or NEW_COST[b]), done_marker=out / b / w / pol / "meta.json",
        marker_kind="meta", building=b, steps=steps,
    )


def _determinismo(jid: str, block: str, steps: int) -> Job:
    b, w, p = "building_train_8", "atlanta_1", "pid_water"
    return Job(
        id=jid, block=block,
        cmd=_script("check_determinism.py", "--building", b, "--weather", w,
                    "--policy", p, "--steps", str(steps)),
        cost=2 * steps * ZONES[b], done_marker=METRICS / "determinismo.csv",
        marker_kind="csv",
        marker_args={"escenario": f"{b}/{w}", "politica": p, "pasos": str(steps),
                     "resultado": "OK"},
        building=b, steps=2 * steps,
    )


def _m1() -> list[Job]:
    b1 = "building_train_1"
    js = [
        Job("M1-01", "M1", _script("smoke_test.py"), 2 * MINI_STEPS * ZONES[b1],
            METRICS / "smoke.csv", marker_kind="csv",
            marker_args={"politica": "pid", "resultado": "OK", "hoy": True},
            building=b1, steps=2 * MINI_STEPS),
        # Los costes de 02, 03 y 28-30 son nominales: casi todo es carga o lectura.
        Job("M1-02", "M1", [sys.executable, "-m", "pytest", "-m", "sim", "-q"], 15000,
            LOGS / "M1" / "pytest_sim.ok", marker_kind="ok"),
        Job("M1-03", "M1", _script("export_variables.py"), 10000,
            METRICS / "edificios.csv", marker_kind="csv_rows", marker_args={"filas": 6}),
        _determinismo("M1-04", "M1", 576),
    ]
    n = 5
    for b, w in MINI_SCENARIOS:
        for p in CORE_POLICIES:
            js.append(_episodio(f"M1-{n:02d}", "M1", b, w, p, MINI_STEPS, DATA_RAW_MINI))
            n += 1
    for b, w in SHORT_SCENARIOS:
        for p in ("transfer", "pid_water"):
            js.append(Job(
                f"M1-{n:02d}", "M1",
                _script("short_compare.py", "--scenario", f"{b}/{w}", "--policy", p,
                        "--steps", str(SHORT_STEPS)),
                SHORT_STEPS * ZONES[b], METRICS / "short_compare.csv", marker_kind="csv",
                marker_args={"escenario": f"{b}/{w}", "politica": p,
                             "pasos": str(SHORT_STEPS)},
                building=b, steps=SHORT_STEPS))
            n += 1
    js += [
        Job("M1-28", "M1",
            [sys.executable, "-m", "nbconvert", "--to", "notebook", "--execute", "--inplace",
             "--ExecutePreprocessor.kernel_name=sbue", "--ExecutePreprocessor.timeout=1800",
             "entrega/notebook_entrega.ipynb"],
            MINI_STEPS * ZONES["building_train_8"], LOGS / "M1" / "entrega.ok",
            marker_kind="ok", building="building_train_8", steps=MINI_STEPS),
        Job("M1-29", "M1", _script("collect_results.py", "--speed"), 100,
            METRICS / "velocidad.csv", depends_on=[f"M1-{i}" for i in range(20, 28)]),
        Job("M1-30", "M1", _script("build_tables.py", "--raw", "data/raw_mini",
                                   "--out", "data/sample"), 1000,
            DATA_SAMPLE / "zona_paso.parquet",
            depends_on=[f"M1-{i:02d}" for i in range(5, 20)]),
    ]
    return js


def _m2() -> list[Job]:
    js, n = [], 1
    for b, w in SCENARIOS:
        for p in DATASET_POLICIES:
            js.append(_episodio(f"M2-{n:03d}", "M2", b, w, p, DATASET_STEPS, DATA_RAW))
            n += 1
    js.append(_determinismo(f"M2-{n}", "M2", FULL_STEPS))
    # ¿Explica el redondeo las diferencias de v1 entre máquinas? pid_water es el control.
    for (b, w), p in [(e, "transfer") for e in SHORT_SCENARIOS] + [
            (("building_train_1", "fairbanks_1"), "pid_water")]:
        n += 1
        js.append(Job(
            f"M2-{n}", "M2",
            _script("check_sensitivity.py", "--scenario", f"{b}/{w}", "--policy", p,
                    "--steps", str(SHORT_STEPS)),
            SHORT_STEPS * ZONES[b], METRICS / "sensibilidad.csv", marker_kind="csv",
            marker_args={"escenario": f"{b}/{w}", "politica": p, "pasos": str(SHORT_STEPS)},
            building=b, steps=SHORT_STEPS))
    # Las tablas, cuando estén todos los episodios. Coste nominal: unos 15 minutos.
    js.append(Job(f"M2-{n + 1}", "M2", _script("build_tables.py", "--raw", "data/raw",
                                               "--out", "data/processed"), 800_000,
                  DATA_PROCESSED / "zona_paso.parquet",
                  depends_on=[j.id for j in js if j.marker_kind == "meta"]))
    return js


def _m3() -> list[Job]:
    return [
        Job(f"M3-{n:02d}", "M3",
            _script("run_full_eval.py", "--scenario", f"{b}/{w}", "--policy", "transfer",
                    "--results-dir", FULL_RESULTS.relative_to(REPO_ROOT).as_posix()),
            FULL_STEPS * ZONES[b], FULL_RESULTS / b / w / "transfer" / "summary.json",
            marker_kind="summary", building=b, steps=FULL_STEPS)
        for n, (b, w) in enumerate(SCENARIOS, 1)
    ]


def october_episodes() -> list[tuple[str, str, str]]:
    """v1 en los 30 escenarios y el resto de políticas en el edificio de test."""
    return [(b, w, p) for b, w in SCENARIOS for p in DATASET_POLICIES
            if p == "v1" or b == "building_train_7"]


def new_episodes() -> list[tuple[str, str, str]]:
    """v1, pid_water y un explorador (se alternan) en cada escenario nuevo."""
    return [(b, w, p) for i, (b, w) in enumerate(NEW_SCENARIOS)
            for p in ("v1", "pid_water", ("explorer", "explorer_v1")[i % 2])]


def _m4() -> list[Job]:
    js = [_episodio("", "M4", b, w, p, FULL_STEPS, DATA_RAW_EXT) for b, w, p in new_episodes()]
    for b, w, p in october_episodes():
        j = _episodio("", "M4", b, w, p, FULL_STEPS, DATA_RAW_OCT)
        js.append(replace(j, cmd=[sys.executable, "scripts/run_october.py", *j.cmd[1:]]))
    return [replace(j, id=f"M4-{n:03d}") for n, j in enumerate(js, 1)]


def _m5() -> list[Job]:
    """v2 en los 30 escenarios del kit y en los 36 nuevos."""
    return [_episodio(f"M5-{n:02d}", "M5", b, w, "v2", FULL_STEPS, DATA_RAW_V2)
            for n, (b, w) in enumerate(SCENARIOS + NEW_SCENARIOS, 1)]


def _m6() -> list[Job]:
    """Qué aporta cada pieza de v2: cuatro variantes sin el edificio de test."""
    pares = [(b, w, p) for p in V2_VARIANTS for b, w in SCENARIOS if b != TEST_BUILDING]
    return [_episodio(f"M6-{n:03d}", "M6", b, w, p, FULL_STEPS, DATA_RAW_V2)
            for n, (b, w, p) in enumerate(pares, 1)]


def _m7() -> list[Job]:
    """Experimentos de P4, también sin el edificio de test."""
    pares = [(b, w, p) for p in EXPERIMENTOS for b, w in SCENARIOS if b != TEST_BUILDING]
    return [_episodio(f"M7-{n:03d}", "M7", b, w, p, FULL_STEPS, DATA_RAW_V2)
            for n, (b, w, p) in enumerate(pares, 1)]


# ------------------------------------------------------------------ bloques de v3
def _s0() -> list[Job]:
    """¿Son exactas las instantáneas del simulador?"""
    return [Job("S0-01", "S0", _script("sim_snapshot_check.py"), 732 * (30 + 85),
                RESULTS_V3 / "s0.json", steps=732)]


def _g1() -> list[Job]:
    """Gemelo: techo del arranque y mínimos nocturnos, en D_kit (cubre también G2)."""
    js = []
    for levers, floor, coste in (("start", 285, 4.0), *(("none", f, 1.0) for f in NIGHT_FLOORS)):
        for b, w in D_KIT:
            js.append(Job("", "G1", _script("oracle_twin.py", "--scenario", f"{b}/{w}", "--levers",
                                            levers, "--floor", str(floor)),
                          coste * (ZONES[b] + 60),
                          RESULTS_V3 / "gemelo" / f"{b}__{w}__{levers}_{floor}.json", building=b))
    return [replace(j, id=f"G1-{n:03d}") for n, j in enumerate(js, 1)]


def _s1() -> list[Job]:
    """Montecarlo en el simulador: 6 mañanas por escenario y 5 horas de arranque."""
    js = []
    for b, w in D_KIT:
        pasos = 4560 + 6 * (1 + len(START_SHIFTS)) * 192  # hasta la última mañana + ramas
        js.append(Job("", "S1", _script("sim_mc_collect.py", "--scenario", f"{b}/{w}", "--ks",
                                        *map(str, START_SHIFTS)),
                      pasos * ZONES[b], RESULTS_V3 / "s1" / f"{b}__{w}.parquet", building=b,
                      steps=pasos))
    return [replace(j, id=f"S1-{n:02d}") for n, j in enumerate(js, 1)]


def _m9() -> list[Job]:
    """v3 en el simulador, sin fuga, y cada pieza por separado en los edificios nuevos."""
    pares = [(b, w, "v3") for b, w in D_NEW] + [(b, w, "v3_fold") for b, w in D_KIT]
    pares += [(b, w, p) for p in ("v3_floor", "v3_start") for b, w in D_NEW]
    return [_episodio(f"M9-{n:02d}", "M9", b, w, p, FULL_STEPS, DATA_RAW_V3)
            for n, (b, w, p) in enumerate(pares, 1)]


def _m10() -> list[Job]:
    """v3 en TEST. Solo se lanza si v3 se adopta con los resultados de M9."""
    return [_episodio(f"M10-{n:02d}", "M10", b, w, "v3", FULL_STEPS, DATA_RAW_V3)
            for n, (b, w) in enumerate(TEST, 1)]


def _m8() -> list[Job]:
    """Validaciones de v2: simulador anterior, evaluador oficial y pruebas con simulador."""
    js = []
    for b, w in SCENARIOS:
        j = _episodio("", "M8", b, w, "v2", FULL_STEPS, DATA_RAW_OCT)
        js.append(replace(j, cmd=[sys.executable, "scripts/run_october.py", *j.cmd[1:]]))
    js += [Job("", "M8", _script("run_eval_v2.py", "--scenario", f"{b}/{w}"),
               FULL_STEPS * ZONES[b], FULL_RESULTS_V2 / b / w / "v2" / "summary.json",
               marker_kind="summary", building=b, steps=FULL_STEPS) for b, w in SCENARIOS]
    js.append(Job("", "M8", [sys.executable, "-m", "pytest", "-m", "sim", "-q"], 15000,
                  LOGS / "M8" / "pytest_sim.ok", marker_kind="ok"))
    return [replace(j, id=f"M8-{n:02d}") for n, j in enumerate(js, 1)]


BLOCKS = {"M1": _m1, "M2": _m2, "M3": _m3, "M4": _m4, "M5": _m5, "M6": _m6, "M7": _m7,
          "S0": _s0, "G1": _g1, "S1": _s1, "M8": _m8, "M9": _m9, "M10": _m10}


def jobs(block: str) -> list[Job]:
    """Trabajos de un bloque, en orden de id."""
    if block not in BLOCKS:
        raise ValueError(f"Bloque desconocido: {block}. Opciones: {', '.join(BLOCKS)}")
    return BLOCKS[block]()


def assign_jobs(lista: list[Job], n: int) -> list[list[Job]]:
    """Reparto LPT determinista. Los trabajos con dependencias van al final."""
    if n < 1:
        raise ValueError("Hace falta al menos un trabajador")
    reparto: list[list[Job]] = [[] for _ in range(n)]
    carga = [0.0] * n
    for job in sorted(lista, key=lambda j: (-j.cost, j.id)):
        k = min(range(n), key=lambda i: (carga[i], i))
        reparto[k].append(job)
        carga[k] += job.cost
    # sorted es estable: dentro de cada grupo se conserva el orden LPT.
    return [sorted(l, key=lambda j: bool(j.depends_on)) for l in reparto]


def assign(block: str, n: int) -> list[list[Job]]:
    """Lista de trabajos de cada trabajador 1..N (posición k-1)."""
    return assign_jobs(jobs(block), n)


def _json(ruta: Path) -> dict:
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def read_rows(ruta: Path) -> list[dict]:
    """Filas de un CSV de resultados; lista vacía si aún no existe."""
    try:
        with open(ruta, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def is_done(job: Job) -> bool:
    """True si el `done_marker` existe y su contenido corresponde al trabajo."""
    m = job.done_marker
    if not m.exists():
        return False
    if job.marker_kind in ("file", "ok"):
        return True
    if job.marker_kind == "meta":
        return _json(m).get("steps") == job.steps
    if job.marker_kind == "summary":
        return _json(m).get("total_steps") == job.steps
    if job.marker_kind == "csv_rows":
        return len(read_rows(m)) == job.marker_args["filas"]
    if job.marker_kind == "csv":
        pedido = {k: v for k, v in job.marker_args.items() if k != "hoy"}
        hoy = dt.date.today().isoformat() if job.marker_args.get("hoy") else ""
        return any(all(f.get(k) == v for k, v in pedido.items())
                   and f.get("fecha", "").startswith(hoy) for f in read_rows(m))
    raise ValueError(f"marker_kind desconocido: {job.marker_kind}")


def comandos_lanzamiento(block: str, n: int) -> str:
    """Comandos de las N terminales y de la de seguimiento, en Markdown.

    Se llama al Python del venv por su ruta: es equivalente a activarlo y no
    depende de la política de ejecución de scripts de PowerShell.
    """
    ps = f"cd {REPO_ROOT}; .\\.venv\\Scripts\\python.exe scripts\\"
    sh = f"cd {REPO_ROOT.as_posix()} && .venv/bin/python scripts/"
    partes = []
    for titulo, lang, pre in (("Windows (PowerShell)", "powershell", ps),
                              ("macOS/Linux (bash)", "bash", sh)):
        lineas = [f"# Terminal {k}\n{pre}run_block.py {block} --worker {k} --of {n}"
                  for k in range(1, n + 1)]
        lineas.append(f"# Terminal de seguimiento\n{pre}block_status.py {block} --watch")
        lineas.append(f"# Al terminar todas, una sola vez\n{pre}block_status.py {block} --finalize")
        partes.append(f"**{titulo}**\n\n```{lang}\n" + "\n".join(lineas) + "\n```")
    return "\n\n".join(partes)
