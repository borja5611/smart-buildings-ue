"""Registro de ejecuciones: versiones, logs y CSV de resultados.

Varios procesos escriben a la vez en los mismos CSV, así que cada escritura se
protege con un fichero de bloqueo.
"""

import csv
import datetime as dt
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

import psutil

from sbue.paths import LOGS, REPO_ROOT

KIT_COMMIT = "1fb75606d12e016463fbc63de704967c5b2bf9d5"
KIT_URL = "https://github.com/smart-buildings-2026/starter-kit.git"


def _git(*args: str) -> str:
    try:
        r = subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""
    except OSError:
        return ""


def repo_commit() -> str:
    """Commit corto del repositorio."""
    return _git("rev-parse", "--short", "HEAD") or "desconocido"


def kit_commit() -> str:
    """Commit del kit oficial del que parte el repositorio."""
    return (os.environ.get("SBUE_KIT_COMMIT") or _git("merge-base", "HEAD", "upstream/main")
            or KIT_COMMIT)


def archivo_kit(commit: str, *rutas: str) -> bytes:
    """Ficheros del kit oficial en `commit`, en un tar.

    Dentro del repositorio usa su historia (y la descarga si falta). Desde una copia sin `.git`,
    como el ZIP de la entrega, descarga el kit en un repositorio temporal que se borra al acabar.
    """
    if (REPO_ROOT / ".git").exists():
        if not _git("cat-file", "-t", commit):
            subprocess.run(["git", "fetch", "--quiet", "--no-tags", KIT_URL], cwd=REPO_ROOT, check=True)
        return subprocess.run(["git", "archive", commit, *rutas], cwd=REPO_ROOT, check=True,
                              stdout=subprocess.PIPE).stdout
    with tempfile.TemporaryDirectory(prefix="kit_git_") as tmp:
        def git(*args, **kw):
            return subprocess.run(["git", "-C", tmp, *args], check=True, **kw)
        try:
            git("init", "--quiet", "--bare")
            git("fetch", "--quiet", "--no-tags", KIT_URL, "+refs/heads/*:refs/remotes/kit/*")
            return git("archive", commit, *rutas, stdout=subprocess.PIPE).stdout
        except (OSError, subprocess.CalledProcessError) as e:
            raise RuntimeError(f"No se pudo descargar el kit en el commit {commit} desde {KIT_URL}: "
                               "hacen falta git y conexión a Internet") from e


def ahora() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def contexto() -> dict[str, str]:
    """Columnas comunes a todos los CSV de resultados."""
    return {"fecha": ahora(), "commit": repo_commit(), "maquina": platform.node()}


def ram_pico_mb() -> float:
    """Pico de memoria residente del proceso actual, en MB."""
    info = psutil.Process().memory_info()
    if hasattr(info, "peak_wset"):  # Windows
        return info.peak_wset / 1024**2
    import resource
    pico = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return pico / 1024**2 if sys.platform == "darwin" else pico / 1024


@contextmanager
def bloqueo(ruta: Path, espera_s: float = 60.0, caduca_s: float = 30.0):
    """Exclusión entre procesos con un fichero `.lock` creado de forma atómica."""
    lock = ruta.with_name(ruta.name + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    limite = time.monotonic() + espera_s
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except (FileExistsError, PermissionError):  # Windows da PermissionError al competir
            try:
                if time.time() - lock.stat().st_mtime > caduca_s:
                    lock.unlink()  # lo dejó un proceso que murió
                    continue
            except OSError:
                pass
            if time.monotonic() > limite:
                raise TimeoutError(f"No se pudo bloquear {ruta}") from None
            time.sleep(0.05)
    try:
        yield
    finally:
        for _ in range(100):
            try:
                lock.unlink(missing_ok=True)
                break
            except PermissionError:
                time.sleep(0.02)


def read_csv(ruta: Path) -> list[dict]:
    if not ruta.exists():
        return []
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(ruta: Path, filas: list[dict], columnas: list[str] | None = None) -> None:
    """Escribe el CSV entero de forma atómica (temporal + reemplazo)."""
    columnas = columnas or list(dict.fromkeys(c for f in filas for c in f))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(f"{ruta.name}.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columnas, lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    for intento in range(100):
        try:
            os.replace(tmp, ruta)
            return
        except PermissionError:  # Windows: alguien lo está leyendo
            if intento == 99:
                raise
            time.sleep(0.05)


def append_row(ruta: Path, fila: dict) -> None:
    """Añade una fila a un CSV compartido entre procesos."""
    with bloqueo(ruta):
        write_csv(ruta, read_csv(ruta) + [fila])


class _Tee:
    """Duplica la salida estándar en un fichero."""

    def __init__(self, *destinos):
        self.destinos = destinos

    def write(self, texto):
        for d in self.destinos:
            d.write(texto)
            d.flush()
        return len(texto)

    def flush(self):
        for d in self.destinos:
            d.flush()


def iniciar_log(nombre: str, log_dir: str | Path | None = None) -> Path:
    """Copia todo lo que imprima el script en `<log_dir>/<nombre>.log`.

    Sin `log_dir` se usa SBUE_LOG_DIR (lo fija run_block.py) o results/logs/manual/jobs.
    """
    carpeta = Path(log_dir or os.environ.get("SBUE_LOG_DIR") or LOGS / "manual" / "jobs")
    if not carpeta.is_absolute():
        carpeta = REPO_ROOT / carpeta
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{nombre}.log"
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    f = open(ruta, "w", encoding="utf-8")
    sys.stdout, sys.stderr = _Tee(sys.stdout, f), _Tee(sys.stderr, f)
    print(f"[{ahora()}] {nombre} · commit {repo_commit()} · {platform.node()}")
    return ruta


TOL_OK, TOL_PLATAFORMA = 1e-4, 5e-3


def evaluar(obtenido: float, esperado: float, relativo: bool = False) -> tuple[float, str]:
    """Regla de tolerancias 0.9. Devuelve (diferencia, 'OK'|'OK plataforma'|'FALLO')."""
    dif = abs(obtenido - esperado)
    if relativo:
        dif /= abs(esperado)
    if dif <= TOL_OK:
        return dif, "OK"
    return dif, "OK plataforma" if dif <= TOL_PLATAFORMA else "FALLO"


def ejecutar(cmd: list[str]) -> str:
    """Lanza un subproceso desde la raíz del repo, muestra su salida y la devuelve.

    Si termina con error, lanza RuntimeError.
    """
    print("$", " ".join(cmd))
    entorno = {**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1", "MPLBACKEND": "Agg"}
    p = subprocess.Popen(cmd, cwd=REPO_ROOT, env=entorno, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    lineas = []
    for linea in p.stdout:
        print(linea, end="")
        lineas.append(linea)
    if p.wait():
        raise RuntimeError(f"El comando terminó con código {p.returncode}")
    return "".join(lineas)


RUN_COLS = ["fecha", "version_codigo", "version_kit", "edificio", "clima", "politica",
            "duracion_pasos", "duracion_dias", "puntuacion_escenario", "total_reward",
            "confort_regret", "coste", "emisiones", "segundos_por_paso",
            "comparable_con_baselines", "results_dir", "observaciones"]
RUN_KEY = ("results_dir", "edificio", "clima", "politica", "duracion_pasos")


def fila_de_summary(ruta: Path, results_dir: str, observaciones: str = "") -> dict:
    """Fila de runs.csv a partir de <edificio>/<clima>/<política>/summary.json."""
    s = json.loads(ruta.read_text(encoding="utf-8"))
    edificio, clima, politica = ruta.parts[-4:-1]
    pasos = int(s["total_steps"])
    fecha = dt.datetime.fromtimestamp(ruta.stat().st_mtime).isoformat(timespec="seconds")
    return {
        "fecha": fecha, "version_codigo": repo_commit(), "version_kit": kit_commit()[:7],
        "edificio": edificio, "clima": clima, "politica": politica, "duracion_pasos": pasos,
        "duracion_dias": round(pasos / 288, 2),
        "puntuacion_escenario": abs(s["total_reward"]) / pasos, "total_reward": s["total_reward"],
        "confort_regret": s.get("total_normalized_productivity_regret", ""),
        "coste": s.get("total_normalized_energy_cost", ""),
        "emisiones": s.get("total_normalized_carbon_emission", ""),
        "segundos_por_paso": s.get("seconds_per_step", ""),
        # Con otra longitud el retorno no es comparable con baseline_returns.json.
        "comparable_con_baselines": pasos == 8640, "results_dir": results_dir,
        "observaciones": observaciones,
    }


def registrar_runs(ruta_csv: Path, nuevas: list[dict]) -> tuple[int, int]:
    """Añade o actualiza filas por clave única. Devuelve (añadidas, actualizadas)."""
    def clave(f):
        return tuple(str(f[k]) for k in RUN_KEY)

    with bloqueo(ruta_csv):
        filas = {clave(f): f for f in read_csv(ruta_csv)}
        previas = len(filas)
        filas |= {clave(f): f for f in nuevas}
        write_csv(ruta_csv, list(filas.values()), RUN_COLS)
    return len(filas) - previas, len(nuevas) - (len(filas) - previas)


def tabla_velocidad(filas: list[dict]) -> list[dict]:
    """Velocidad media por edificio desde short_compare.csv (solo la última máquina)."""
    if not filas:
        raise ValueError("short_compare.csv está vacío o no existe")
    maquina = filas[-1]["maquina"]
    por: dict[str, list[dict]] = {}
    for f in filas:
        if f["maquina"] == maquina:
            por.setdefault(f["escenario"].split("/")[0], []).append(f)
    salida = []
    for edificio, fs in sorted(por.items()):
        s_paso = sum(float(f["s_paso"]) for f in fs) / len(fs)
        zonas = int(fs[0]["n_zonas"])
        salida.append({"edificio": edificio, "n_zonas": zonas, "s_paso": s_paso,
                       "s_paso_por_zona": s_paso / zonas,
                       "ram_pico_mb": round(max(float(f["ram_pico_mb"]) for f in fs)),
                       "maquina": maquina})
    return salida
