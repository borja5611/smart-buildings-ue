# Plan de recursos del PC

Generado por `scripts/plan_recursos.py` el 15/12/2026 09:26. Vuelve a ejecutarlo si cambias de máquina.

## 1. Ficha del PC

| Recurso | Valor |
|---|---|
| Sistema operativo | Windows 11 (10.0.22631) |
| CPU | AMD Ryzen 7 7800X3D 8-Core Processor |
| Núcleos físicos / hilos lógicos | 8 / 16 |
| RAM total / disponible al medir | 31.2 GB / 14.9 GB |
| Disco libre en la unidad del repo | 1521 GB de 1863 GB |
| GPU | NVIDIA GeForce RTX 4060 Ti, 16380 MiB |

## 2. Qué importa para este proyecto

- El simulador usa CPU y un solo hilo por proceso. **La GPU no se usa** (no hay torch).
- El paralelismo útil es **un proceso de simulación por núcleo físico**.
- Memoria por proceso: pico medido en M1: 0.73 GB; presupuesto por proceso con margen para episodios de 30 días: 1.20 GB.

## 3. Número de terminales recomendado

`N = min(núcleos físicos, floor(RAM disponible × 0,7 / RAM por proceso), nº de trabajos)`. Se usan todos los núcleos físicos; el sistema se apoya en los hilos lógicos que sobran.

Aquí: min(8, 8, nº de trabajos) → **M1: N = 8**, **M2: N = 8**, **M3: N = 8**.

La RAM disponible es la del momento de medir: si cierras el navegador y otros programas pesados antes de lanzar, vuelve a ejecutar este script y saldrá un N mayor. Para N = 8 hacen falta 14 GB disponibles.

**M2 y M3 a la vez:** solo si N_M2 + N_M3 ≤ núcleos físicos (8). Con los N recomendados **no** caben: lanza M3 cuando termine M2.

## 4. Variables de entorno por proceso

Las fija `run_block.py`, no hay que hacer nada: `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `NUMBA_NUM_THREADS=1`. Evitan que cada proceso abra varios hilos y compitan entre sí.

## 5. Duración estimada

Origen: velocidad medida en este PC (`results/metrics/velocidad.csv`).

| Bloque | Trabajos | Pasos simulados | 1 proceso | N | Con N terminales | Trabajo más largo |
|---|---|---|---|---|---|---|
| M1 | 30 | 22,464 | 0.34 h | 8 | 0.05 h | M1-26 (building_train_2, 3 min) |
| M2 | 246 | 2,100,960 | 36.28 h | 8 | 4.56 h | M2-041 (building_train_2, 14 min) |
| M3 | 30 | 259,200 | 4.50 h | 8 | 0.58 h | M3-06 (building_train_2, 14 min) |

Con varios procesos a la vez cada uno va algo más lento (comparten caché y memoria), y la estimación no incluye la carga de cada escenario ni las gráficas. La cifra viva es la ETA de `block_status.py --watch`.

## 6. Comandos para abrir las terminales

Abre una terminal por línea numerada, más una de seguimiento.

### M1 (8 terminales)

**Windows (PowerShell)**

```powershell
# Terminal 1
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 1 --of 8
# Terminal 2
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 2 --of 8
# Terminal 3
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 3 --of 8
# Terminal 4
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 4 --of 8
# Terminal 5
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 5 --of 8
# Terminal 6
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 6 --of 8
# Terminal 7
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 7 --of 8
# Terminal 8
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 8 --of 8
# Terminal de seguimiento
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\block_status.py M1 --watch
# Al terminar todas, una sola vez
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\block_status.py M1 --finalize
```

**macOS/Linux (bash)**

```bash
# Terminal 1
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 1 --of 8
# Terminal 2
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 2 --of 8
# Terminal 3
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 3 --of 8
# Terminal 4
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 4 --of 8
# Terminal 5
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 5 --of 8
# Terminal 6
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 6 --of 8
# Terminal 7
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 7 --of 8
# Terminal 8
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 8 --of 8
# Terminal de seguimiento
cd D:/smart-buildings-ue && .venv/bin/python scripts/block_status.py M1 --watch
# Al terminar todas, una sola vez
cd D:/smart-buildings-ue && .venv/bin/python scripts/block_status.py M1 --finalize
```

### M2 (8 terminales)

**Windows (PowerShell)**

```powershell
# Terminal 1
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M2 --worker 1 --of 8
# Terminal 2
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M2 --worker 2 --of 8
# Terminal 3
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M2 --worker 3 --of 8
# Terminal 4
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M2 --worker 4 --of 8
# Terminal 5
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M2 --worker 5 --of 8
# Terminal 6
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M2 --worker 6 --of 8
# Terminal 7
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M2 --worker 7 --of 8
# Terminal 8
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M2 --worker 8 --of 8
# Terminal de seguimiento
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\block_status.py M2 --watch
# Al terminar todas, una sola vez
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\block_status.py M2 --finalize
```

**macOS/Linux (bash)**

```bash
# Terminal 1
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M2 --worker 1 --of 8
# Terminal 2
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M2 --worker 2 --of 8
# Terminal 3
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M2 --worker 3 --of 8
# Terminal 4
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M2 --worker 4 --of 8
# Terminal 5
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M2 --worker 5 --of 8
# Terminal 6
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M2 --worker 6 --of 8
# Terminal 7
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M2 --worker 7 --of 8
# Terminal 8
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M2 --worker 8 --of 8
# Terminal de seguimiento
cd D:/smart-buildings-ue && .venv/bin/python scripts/block_status.py M2 --watch
# Al terminar todas, una sola vez
cd D:/smart-buildings-ue && .venv/bin/python scripts/block_status.py M2 --finalize
```

### M3 (8 terminales)

**Windows (PowerShell)**

```powershell
# Terminal 1
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M3 --worker 1 --of 8
# Terminal 2
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M3 --worker 2 --of 8
# Terminal 3
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M3 --worker 3 --of 8
# Terminal 4
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M3 --worker 4 --of 8
# Terminal 5
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M3 --worker 5 --of 8
# Terminal 6
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M3 --worker 6 --of 8
# Terminal 7
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M3 --worker 7 --of 8
# Terminal 8
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M3 --worker 8 --of 8
# Terminal de seguimiento
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\block_status.py M3 --watch
# Al terminar todas, una sola vez
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\block_status.py M3 --finalize
```

**macOS/Linux (bash)**

```bash
# Terminal 1
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M3 --worker 1 --of 8
# Terminal 2
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M3 --worker 2 --of 8
# Terminal 3
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M3 --worker 3 --of 8
# Terminal 4
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M3 --worker 4 --of 8
# Terminal 5
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M3 --worker 5 --of 8
# Terminal 6
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M3 --worker 6 --of 8
# Terminal 7
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M3 --worker 7 --of 8
# Terminal 8
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M3 --worker 8 --of 8
# Terminal de seguimiento
cd D:/smart-buildings-ue && .venv/bin/python scripts/block_status.py M3 --watch
# Al terminar todas, una sola vez
cd D:/smart-buildings-ue && .venv/bin/python scripts/block_status.py M3 --finalize
```

## 7. Energía

- `run_block.py` impide la suspensión mientras corre; la pantalla sí puede apagarse.
- No cierres las terminales. Si se corta, repite el mismo comando: lo hecho se salta.
- Mantén el PC enchufado.
- En Windows, deja el plan de energía en «Alto rendimiento» o «Equilibrado».
