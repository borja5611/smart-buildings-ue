#!/usr/bin/env python3
"""Ensayo de la noche: prueba lo nuevo y mide cuántas terminales convienen. Simula.

1. Un día de simulación con cada pieza que M4 estrena. Si algo falla, se ve ahora.
2. La misma simulación en N procesos a la vez, para ver con qué N se avanza más.
Al final imprime el comando que hay que pegar en PowerShell.
"""

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sbue.jobs import THREAD_ENV
from sbue.paths import LOGS, METRICS
from sbue.registry import append_row, contexto

PRUEBAS = (
    ("edificio nuevo con v1", "building_0513/denver_1", "v1", False),
    ("clima nuevo con explorador", "building_train_8/minneapolis_1", "explorer_v1", False),
    ("edificio y clima nuevos con pid_water", "building_0521/minneapolis_3", "pid_water", False),
    ("kit de octubre con v1", "building_train_7/denver_5", "v1", True),
)
CARGA, PASOS = "building_0520/atlanta_7", 200
RAM_LIBRE_MIN_GB = 1.5
MEJORA_MIN = 1.05


def hijo() -> int:
    """Carga el escenario, avisa, espera la salida y mide segundos por paso."""
    from sbue.kitenv import load_scenario
    from smart_buildings.evaluate import POLICY_MAP, initialize_policy, validate_action

    env, tracker, meta = load_scenario(*CARGA.split("/"))
    spec = env.action_spec()
    pol = initialize_policy(POLICY_MAP["transfer"], meta, spec)
    tracker.reset()
    obs = tracker.last_obs
    for _ in range(5):  # deja fuera la compilación de numba
        obs = tracker.step(validate_action(pol.get_action(obs), spec))[0]
    print("LISTO", flush=True)
    sys.stdin.readline()
    t0 = time.perf_counter()
    for _ in range(PASOS):
        obs = tracker.step(validate_action(pol.get_action(obs), spec))[0]
    print(f"S_PASO {(time.perf_counter() - t0) / PASOS}", flush=True)
    return 0


def leer(p: subprocess.Popen, marca: str) -> str:
    for linea in p.stdout:
        if linea.startswith(marca):
            return linea[len(marca):].strip()
    raise SystemExit(f"Un proceso de la medida ha terminado antes de tiempo (código {p.wait()}).")


def probar(env: dict) -> bool:
    bien = True
    carpeta = LOGS / "ensayo"
    carpeta.mkdir(parents=True, exist_ok=True)
    for i, (nombre, esc, pol, octubre) in enumerate(PRUEBAS, 1):
        cmd = ["scripts/generate_dataset.py", "--scenario", esc, "--policy", pol, "--steps", "288",
               "--out", "data/raw_ensayo/" + ("octubre" if octubre else "actual"),
               "--no-skip-existing"]
        if octubre:
            cmd.insert(0, "scripts/run_october.py")
        r = subprocess.run([sys.executable, *cmd], cwd=ROOT, env=env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        (carpeta / f"prueba_{i}.log").write_text(r.stdout + r.stderr, encoding="utf-8")
        ok = r.returncode == 0
        if ok and octubre:
            meta = json.loads((ROOT / "data/raw_ensayo/octubre" / esc / pol / "meta.json")
                              .read_text(encoding="utf-8"))
            ok = meta["kit_commit"] == "3bb6c32"
        print(f"  {'OK   ' if ok else 'FALLO'} {nombre}", flush=True)
        if not ok:
            print((r.stdout + r.stderr)[-1500:])
            bien = False
    return bien


def medir(n: int, env: dict) -> tuple[float, float]:
    """Devuelve (pasos por segundo entre todos, RAM libre mínima en GB)."""
    procesos = [subprocess.Popen([sys.executable, __file__, "--hijo"], cwd=ROOT, env=env, text=True,
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL) for _ in range(n)]
    minimo, fin = [float("inf")], threading.Event()

    def vigilar():
        while not fin.wait(0.5):
            minimo[0] = min(minimo[0], psutil.virtual_memory().available / 1024**3)

    threading.Thread(target=vigilar, daemon=True).start()
    try:
        for p in procesos:
            leer(p, "LISTO")
        for p in procesos:
            p.stdin.write("ya\n")
            p.stdin.flush()
        ritmo = sum(1 / float(leer(p, "S_PASO")) for p in procesos)
    finally:
        fin.set()
        for p in procesos:
            if p.poll() is None and sys.exc_info()[0]:
                for q in psutil.Process(p.pid).children(recursive=True):
                    q.kill()
                p.kill()
            p.wait()
    return ritmo, minimo[0]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hijo", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--terminales", type=int, nargs="*", default=[8, 12, 16, 24])
    args = ap.parse_args()
    if args.hijo:
        return hijo()

    env = {**os.environ, **THREAD_ENV, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1",
           "MPLBACKEND": "Agg"}
    print("1/2 Probando lo nuevo (unos 2 minutos)…", flush=True)
    if not probar(env):
        print("\nHay un fallo. Revisa esta salida y no lances la noche todavía.")
        return 1

    print("\n2/2 Midiendo cuántas terminales convienen…", flush=True)
    mejor, ritmo_mejor, por_proceso = None, 0.0, 1.0
    for n in args.terminales:
        libre = psutil.virtual_memory().available / 1024**3
        if libre - n * por_proceso < RAM_LIBRE_MIN_GB and mejor:
            print(f"  N = {n}: no cabe en la RAM libre ({libre:.1f} GB)")
            break
        ritmo, ram = medir(n, env)
        por_proceso = max((libre - ram) / n, 0.3)
        print(f"  N = {n:2}: {ritmo:6.1f} pasos/s en total · RAM libre mínima {ram:.1f} GB",
              flush=True)
        append_row(METRICS / "terminales.csv", {
            **contexto(), "N": n, "escenario": CARGA, "pasos_s_total": round(ritmo, 2),
            "ram_libre_min_gb": round(ram, 2)})
        if ram < RAM_LIBRE_MIN_GB and mejor:
            break
        if ritmo > ritmo_mejor * MEJORA_MIN:
            mejor, ritmo_mejor = n, ritmo
    py = r".\.venv\Scripts\python.exe scripts\run_block.py"
    print(f"\nMejor opción: {mejor} terminales. Pega esto en PowerShell:\n")
    print(f"1..{mejor} | ForEach-Object {{ Start-Process powershell -ArgumentList '-NoExit',"
          f"'-Command',\"cd {ROOT}; {py} M3 --worker $_ --of {mejor}; "
          f"{py} M4 --worker $_ --of {mejor}\" }}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
