# Runbook: cómo lanzar cada bloque

Las simulaciones se lanzan a mano, en varias terminales a la vez. Cada terminal ejecuta su parte
del bloque y todas calculan el mismo reparto, así que **todas deben usar el mismo valor de `--of`**.

## Reglas comunes

- **Seguimiento:** `block_status.py <BLOQUE> --watch` muestra el progreso y la hora estimada de fin.
- **Si se corta** (Ctrl+C, reinicio, cierre de la terminal): repite el mismo comando. Lo hecho se salta.
- **Si un trabajo falla:** el resto sigue. El log está en `results/logs/<BLOQUE>/jobs/<trabajo>.log`.
  Para repetirlo: `python scripts/run_block.py <BLOQUE> --force-job <trabajo>`.
- **Al acabar todas las terminales:** `block_status.py <BLOQUE> --finalize`, una sola vez. Comprueba
  los resultados y escribe `results/logs/<BLOQUE>/RESUMEN_<BLOQUE>.md`.
- **Nº de terminales:** lo calcula `docs/PLAN_RECURSOS.md` con la RAM libre. Si cierras programas,
  ejecuta otra vez `scripts/plan_recursos.py` y usa el N nuevo en todas las terminales.

## M1 — cómo lanzarlo

Pruebas, mini-dataset y comprobación de la política v1: 30 trabajos.

- **Terminales:** 5, más una de seguimiento.
- **Duración estimada:** 10–20 minutos. Se afina con la ETA en cuanto acaban los primeros trabajos.
- **Al terminar:** lanza el comando `--finalize` y Siguiente paso: «M1 terminado, reanuda»**.

**Windows (PowerShell)**

```powershell
# Terminal 1
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 1 --of 5
# Terminal 2
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 2 --of 5
# Terminal 3
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 3 --of 5
# Terminal 4
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 4 --of 5
# Terminal 5
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M1 --worker 5 --of 5
# Terminal de seguimiento
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\block_status.py M1 --watch
# Al terminar todas, una sola vez
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\block_status.py M1 --finalize
```

**macOS/Linux (bash)**

```bash
# Terminal 1
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 1 --of 5
# Terminal 2
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 2 --of 5
# Terminal 3
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 3 --of 5
# Terminal 4
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 4 --of 5
# Terminal 5
cd D:/smart-buildings-ue && .venv/bin/python scripts/run_block.py M1 --worker 5 --of 5
# Terminal de seguimiento
cd D:/smart-buildings-ue && .venv/bin/python scripts/block_status.py M1 --watch
# Al terminar todas, una sola vez
cd D:/smart-buildings-ue && .venv/bin/python scripts/block_status.py M1 --finalize
```

Cómo saber que ha ido bien: `RESUMEN_M1.md` empieza por **Resultado: HECHO**. «OK plataforma»
significa una diferencia pequeña por usar otra CPU u otro sistema operativo, y es aceptable.
