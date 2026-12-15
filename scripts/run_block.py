#!/usr/bin/env python3
"""Ejecuta la parte k de N de un bloque manual (una terminal por k).

    python scripts/run_block.py M1 --worker 1 --of 7

Se puede cortar con Ctrl+C y relanzar con el mismo comando: lo hecho se salta.
Para repetir un trabajo concreto ya hecho:

    python scripts/run_block.py M1 --force-job M1-20
"""

import argparse
import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sbue import jobs as J
from sbue.paths import LOGS
from sbue.registry import ahora, append_row

SONDEO_DEPENDENCIAS_S = 30


@contextmanager
def sin_suspension():
    """Impide que el equipo se suspenda mientras corre el bloque."""
    sistema, proceso = platform.system(), None
    if sistema == "Windows":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    elif sistema == "Darwin":
        proceso = subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])
    elif shutil.which("systemd-inhibit"):
        proceso = subprocess.Popen(
            ["systemd-inhibit", "--what=sleep:idle", "--why=Simulaciones sbue",
             "tail", f"--pid={os.getpid()}", "-f", "/dev/null"])
    else:
        print("Aviso: no se pudo impedir la suspensión; desactívala a mano.")
    try:
        yield
    finally:
        if sistema == "Windows":
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
        elif proceso:
            proceso.terminate()


def arbol(pid: int) -> list[psutil.Process]:
    """El proceso y sus descendientes (en Windows, el python del venv lanza otro)."""
    try:
        p = psutil.Process(pid)
        return [p, *p.children(recursive=True)]
    except psutil.NoSuchProcess:
        return []


def memoria_mb(pid: int) -> float:
    total = 0
    for p in arbol(pid):
        try:
            total += p.memory_info().rss
        except psutil.Error:
            pass
    return total / 1024**2


def ejecutar_trabajo(job: J.Job, forzado: bool, carpeta: Path) -> tuple[int, float]:
    """Lanza el subproceso y espera. Devuelve (código de salida, RAM pico en MB)."""
    cmd = list(job.cmd)
    if forzado and "scripts/generate_dataset.py" in cmd:
        cmd.append("--no-skip-existing")
    entorno = {**os.environ, **J.THREAD_ENV, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1",
               "MPLBACKEND": "Agg", "SBUE_LOG_DIR": str(carpeta)}
    pico = 0.0
    with open(carpeta / f"{job.id}.log", "w", encoding="utf-8") as log:
        log.write("$ " + " ".join(cmd) + "\n")
        log.flush()
        p = subprocess.Popen(cmd, cwd=ROOT, env=entorno, stdout=log, stderr=subprocess.STDOUT)
        try:
            while p.poll() is None:
                pico = max(pico, memoria_mb(p.pid))
                time.sleep(0.5)
        except BaseException:
            for hijo in reversed(arbol(p.pid)):
                try:
                    hijo.kill()
                except psutil.Error:
                    pass
            raise
    return p.returncode, pico


def esperar_dependencias(job: J.Job, por_id: dict[str, J.Job], progreso: Path,
                         inicio: str) -> str | None:
    """Espera a los trabajos de los que depende. Devuelve un motivo si alguno falló."""
    while True:
        faltan = [d for d in job.depends_on if not J.is_done(por_id[d])]
        if not faltan:
            return None
        ultimo = {f["job_id"]: f for f in J.read_rows(progreso)}
        rotos = [d for d in faltan if d in ultimo and ultimo[d]["codigo"] != "0"
                 and ultimo[d]["fin"] >= inicio]
        if rotos:
            return f"fallaron sus dependencias: {', '.join(rotos)}"
        print(f"[{ahora()}] {job.id} espera a {', '.join(faltan)}")
        time.sleep(SONDEO_DEPENDENCIAS_S)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("block", choices=list(J.BLOCKS))
    ap.add_argument("--worker", type=int, default=1)
    ap.add_argument("--of", type=int, default=1)
    ap.add_argument("--force-job", action="append", default=[], metavar="ID")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not 1 <= args.worker <= args.of:
        ap.error("--worker debe estar entre 1 y --of")

    todos = {j.id: j for j in J.jobs(args.block)}
    if desconocidos := set(args.force_job) - set(todos):
        ap.error(f"Trabajos desconocidos: {', '.join(sorted(desconocidos))}")
    if args.force_job and args.of == 1:
        # Sin reparto, --force-job significa «solo estos trabajos».
        lista = [j for j in J.assign(args.block, 1)[0] if j.id in args.force_job]
    else:
        lista = J.assign(args.block, args.of)[args.worker - 1]
        if fuera := set(args.force_job) - {j.id for j in lista}:
            print(f"Aviso: {', '.join(sorted(fuera))} pertenece a otra terminal y no se repetirá aquí.")

    total = sum(j.cost for j in lista) or 1
    print(f"{args.block} · terminal {args.worker} de {args.of} · {len(lista)} trabajos")
    if args.dry_run:
        for j in lista:
            estado = "hecho" if J.is_done(j) else "pendiente"
            espera = f" (espera a {len(j.depends_on)} trabajos)" if j.depends_on else ""
            print(f"  {j.id:7} {estado:9} {100 * j.cost / total:5.1f} %  "
                  f"{' '.join(j.cmd[1:])}{espera}")
        return 0

    base = LOGS / args.block
    carpeta, progreso = base / "jobs", base / "progreso.csv"
    carpeta.mkdir(parents=True, exist_ok=True)
    estado = carpeta / f"worker_{args.worker}.estado.log"
    inicio, fallidos = ahora(), []
    try:
        with sin_suspension():
            for n, job in enumerate(lista, 1):
                forzado = job.id in args.force_job
                if J.is_done(job) and not forzado:
                    print(f"[{n}/{len(lista)}] {job.id} ya estaba hecho")
                    continue
                if motivo := esperar_dependencias(job, todos, progreso, inicio):
                    print(f"[{n}/{len(lista)}] {job.id} NO se ejecuta: {motivo}")
                    append_row(progreso, {
                        "job_id": job.id, "worker": args.worker, "of": args.of,
                        "inicio": ahora(), "fin": ahora(), "segundos": 0, "codigo": "dependencia",
                        "ram_pico_mb": 0})
                    fallidos.append(job.id)
                    continue
                if job.marker_kind == "ok":
                    job.done_marker.unlink(missing_ok=True)
                t0, desde = time.perf_counter(), ahora()
                estado.write_text(json.dumps({"job_id": job.id, "pid": os.getpid(), "inicio": desde,
                                              "of": args.of}), encoding="utf-8")
                print(f"[{n}/{len(lista)}] {dt.datetime.now():%H:%M:%S} {job.id} en marcha…")
                codigo, pico = ejecutar_trabajo(job, forzado, carpeta)
                if codigo == 0 and job.marker_kind == "ok":
                    job.done_marker.write_text(ahora() + "\n", encoding="utf-8")
                if codigo == 0 and not J.is_done(job):
                    codigo = "sin_marcador"
                segundos = time.perf_counter() - t0
                append_row(progreso, {
                    "job_id": job.id, "worker": args.worker, "of": args.of, "inicio": desde,
                    "fin": ahora(), "segundos": round(segundos, 1), "codigo": codigo,
                    "ram_pico_mb": round(pico)})
                if codigo == 0:
                    print(f"    OK en {segundos / 60:.1f} min · RAM pico {pico:.0f} MB")
                else:
                    fallidos.append(job.id)
                    print(f"    FALLO (código {codigo}). Log: {carpeta / (job.id + '.log')}")
    except KeyboardInterrupt:
        print("\nInterrumpido. Relanza el mismo comando para continuar donde estaba.")
        return 130
    finally:
        estado.unlink(missing_ok=True)

    print(f"\nTerminal {args.worker} de {args.of}: {len(lista) - len(fallidos)} bien, "
          f"{len(fallidos)} con fallo{': ' + ', '.join(fallidos) if fallidos else ''}.")
    print(f"Cuando terminen todas las terminales: python scripts/block_status.py "
          f"{args.block} --finalize")
    return 1 if fallidos else 0


if __name__ == "__main__":
    raise SystemExit(main())
