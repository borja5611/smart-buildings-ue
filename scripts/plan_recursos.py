#!/usr/bin/env python3
"""Lee el hardware y escribe docs/PLAN_RECURSOS.md (no simula nada).

Se ejecuta antes de M1 con la velocidad de referencia y otra vez después, ya con
la velocidad y la memoria medidas en results/metrics/velocidad.csv.
"""

import csv
import datetime as dt
import math
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sbue.paths import METRICS, REPO_ROOT

SPASO_REF, ZONAS_REF = 0.077, 39  # máquina de referencia de 2 núcleos
GB = 1024**3
RAM_PROCESO_GB = 1.5  # presupuesto prudente hasta medirlo en M1


def ejecutar(*cmd: str) -> str:
    """Salida de un comando, o cadena vacía si no existe o falla."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def modelo_cpu() -> str:
    sistema = platform.system()
    if sistema == "Windows":
        nombre = ejecutar("powershell", "-NoProfile", "-Command",
                          "(Get-CimInstance Win32_Processor).Name")
    elif sistema == "Darwin":
        nombre = ejecutar("sysctl", "-n", "machdep.cpu.brand_string")
    else:
        nombre = next((l.split(":", 1)[1].strip() for l in
                       Path("/proc/cpuinfo").read_text().splitlines()
                       if l.startswith("model name")), "")
    return nombre or platform.processor() or "desconocido"


def leer_velocidad() -> dict[str, dict]:
    ruta = METRICS / "velocidad.csv"
    if not ruta.exists():
        return {}
    with open(ruta, encoding="utf-8", newline="") as f:
        return {fila["edificio"]: fila for fila in csv.DictReader(f)}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from sbue import jobs as J

    fisicos = psutil.cpu_count(logical=False) or 1
    logicos = os.cpu_count() or fisicos
    ram = psutil.virtual_memory()
    disco = shutil.disk_usage(REPO_ROOT)
    gpu = ejecutar("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader")

    velocidad = leer_velocidad()
    if velocidad:
        pico = max(float(v["ram_pico_mb"]) for v in velocidad.values()) / 1024
        # M1 solo llega a 7 días; un episodio de 30 acumula más historial.
        ram_proc = max(1.2, round(pico * 1.25, 2))
        tasa_media = (sum(float(v["s_paso_por_zona"]) for v in velocidad.values())
                      / len(velocidad))
        origen = "velocidad medida en este PC (`results/metrics/velocidad.csv`)"
        nota_ram = (f"pico medido en M1: {pico:.2f} GB; presupuesto por proceso con "
                    f"margen para episodios de 30 días: {ram_proc:.2f} GB")
    else:
        ram_proc, tasa_media = RAM_PROCESO_GB, SPASO_REF / ZONAS_REF
        origen = (f"referencia de {SPASO_REF} s/paso con {ZONAS_REF} zonas, escalada por "
                  "nº de zonas; se recalcula con la velocidad real tras M1")
        nota_ram = ("pico de referencia: 0,93 GB en el edificio más grande; se presupuestan "
                    f"{ram_proc} GB hasta medirlo en M1")

    def segundos(job) -> float:
        if job.building in velocidad:
            return job.cost * float(velocidad[job.building]["s_paso_por_zona"])
        return job.cost * tasa_media

    n_ram = math.floor(ram.available / GB * 0.7 / ram_proc)
    n_por_bloque, filas = {}, []
    for bloque in J.BLOCKS:
        trabajos = J.jobs(bloque)
        n = max(1, min(fisicos, n_ram, len(trabajos)))
        n_por_bloque[bloque] = n
        total = sum(map(segundos, trabajos))
        cargas = [sum(map(segundos, lista)) for lista in J.assign(bloque, n)]
        largo = max(trabajos, key=segundos)
        pasos = sum(j.steps for j in trabajos)
        filas.append(f"| {bloque} | {len(trabajos)} | {pasos:,} | {total / 3600:.2f} h | {n} | "
                     f"{max(cargas) / 3600:.2f} h | {largo.id} "
                     f"({largo.building or 'varios'}, {segundos(largo) / 60:.0f} min) |")

    L = [
        "# Plan de recursos del PC",
        "",
        f"Generado por `scripts/plan_recursos.py` el {dt.datetime.now():%d/%m/%Y %H:%M}. "
        "Vuelve a ejecutarlo si cambias de máquina.",
        "",
        "## 1. Ficha del PC",
        "",
        "| Recurso | Valor |",
        "|---|---|",
        f"| Sistema operativo | {platform.system()} {platform.release()} ({platform.version()}) |",
        f"| CPU | {modelo_cpu()} |",
        f"| Núcleos físicos / hilos lógicos | {fisicos} / {logicos} |",
        f"| RAM total / disponible al medir | {ram.total / GB:.1f} GB / {ram.available / GB:.1f} GB |",
        f"| Disco libre en la unidad del repo | {disco.free / GB:.0f} GB de {disco.total / GB:.0f} GB |",
        f"| GPU | {gpu.replace(chr(10), '; ') or 'no detectada con nvidia-smi'} |",
        "",
        "## 2. Qué importa para este proyecto",
        "",
        "- El simulador usa CPU y un solo hilo por proceso. **La GPU no se usa** (no hay torch).",
        "- El paralelismo útil es **un proceso de simulación por núcleo físico**.",
        f"- Memoria por proceso: {nota_ram}.",
        "",
        "## 3. Número de terminales recomendado",
        "",
        "`N = min(núcleos físicos, floor(RAM disponible × 0,7 / RAM por proceso), nº de trabajos)`. "
        "Se usan todos los núcleos físicos; el sistema se apoya en los hilos lógicos que sobran.",
        "",
        f"Aquí: min({fisicos}, {n_ram}, nº de trabajos) → "
        + ", ".join(f"**{b}: N = {n}**" for b, n in n_por_bloque.items()) + ".",
        "",
        "La RAM disponible es la del momento de medir: si cierras el navegador y otros programas "
        "pesados antes de lanzar, vuelve a ejecutar este script y saldrá un N mayor. "
        f"Para N = {fisicos} hacen falta {fisicos * ram_proc / 0.7:.0f} GB disponibles.",
        "",
        "**M2 y M3 a la vez:** solo si N_M2 + N_M3 ≤ núcleos físicos "
        f"({fisicos}). Con los N recomendados "
        + ("**sí** caben." if n_por_bloque["M2"] + n_por_bloque["M3"] <= fisicos
           else "**no** caben: lanza M3 cuando termine M2."),
        "",
        "## 4. Variables de entorno por proceso",
        "",
        "Las fija `run_block.py`, no hay que hacer nada: "
        + ", ".join(f"`{k}={v}`" for k, v in J.THREAD_ENV.items())
        + ". Evitan que cada proceso abra varios hilos y compitan entre sí.",
        "",
        "## 5. Duración estimada",
        "",
        f"Origen: {origen}.",
        "",
        "| Bloque | Trabajos | Pasos simulados | 1 proceso | N | Con N terminales | Trabajo más largo |",
        "|---|---|---|---|---|---|---|",
        *filas,
        "",
        "Con varios procesos a la vez cada uno va algo más lento (comparten caché y memoria), "
        "y la estimación no incluye la carga de cada escenario ni las gráficas. "
        "La cifra viva es la ETA de `block_status.py --watch`.",
        "",
        "## 6. Comandos para abrir las terminales",
        "",
        "Abre una terminal por línea numerada, más una de seguimiento.",
        "",
    ]
    for bloque, n in n_por_bloque.items():
        L += [f"### {bloque} ({n} terminales)", "", J.comandos_lanzamiento(bloque, n), ""]
    L += [
        "## 7. Energía",
        "",
        "- `run_block.py` impide la suspensión mientras corre; la pantalla sí puede apagarse.",
        "- No cierres las terminales. Si se corta, repite el mismo comando: lo hecho se salta.",
        "- Mantén el PC enchufado.",
        "- En Windows, deja el plan de energía en «Alto rendimiento» o «Equilibrado».",
    ]
    destino = REPO_ROOT / "docs" / "PLAN_RECURSOS.md"
    destino.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"Escrito {destino}")
    print("\n".join(filas))


if __name__ == "__main__":
    main()
