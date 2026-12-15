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

## M2 — cómo lanzarlo

Dataset ampliado: 30 escenarios × 8 políticas × 30 días (8640 pasos), más la prueba de determinismo completa y
cinco pruebas de sensibilidad al redondeo y la construcción de las tablas. Son 247 trabajos y 2,1 millones de pasos de simulación.

- **Terminales:** 8, más una de seguimiento. Necesita unos 14 GB de RAM libres; con menos, usa 6 en todas.
- **Duración estimada:** 5–6 horas. La cifra viva es la ETA de `--watch`.
- **Disco:** unos 10 GB entre episodios y tablas.
- Al final, una terminal espera a las demás para construir las tablas: es normal que diga «M2-247 espera a…».
- **Al terminar:** lanza `--finalize` y Siguiente paso: «M2 terminado, reanuda»**.
- El PC se puede usar mientras tanto. Si va lento, cierra una terminal con Ctrl+C y relánzala más tarde.

**Windows, todo de una vez:** este comando abre las 8 ventanas.

```powershell
1..8 | ForEach-Object { Start-Process powershell -ArgumentList '-NoExit','-Command',"cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\run_block.py M2 --worker $_ --of 8" }
```

O una a una:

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

Cómo saber que ha ido bien: `RESUMEN_M2.md` empieza por **Resultado: HECHO**. Además de la alineación y el
determinismo, compara los 120 episodios de las baselines con los totales que publica el kit.

## M3 y M4 — cómo lanzarlos (noche del 15/12/2026)

M3 evalúa v1 con el programa oficial en los 30 escenarios. M4 genera 173 episodios de 30 días: 108 en edificios y
climas nuevos y 65 con el kit de octubre. Estimación con 8 terminales: unas 6 horas en total, sin confirmar, porque los edificios
nuevos son más grandes.

| Paso | Windows (PowerShell) | macOS/Linux (bash) |
|---|---|---|
| 1. Preparar (no simula; ya hecho en el PC de Borja) | `.\.venv\Scripts\python.exe scripts\prepare_extension.py` | `.venv/bin/python scripts/prepare_extension.py` |
| 2. Ensayo (estimado: 10 min) | `.\.venv\Scripts\python.exe scripts\rehearse_night.py` | `.venv/bin/python scripts/rehearse_night.py` |
| 3. Lanzar | Pegar el comando que imprime el ensayo | En cada terminal k: `.venv/bin/python scripts/run_block.py M3 --worker k --of N; .venv/bin/python scripts/run_block.py M4 --worker k --of N` |
| 4. Seguir | `.\.venv\Scripts\python.exe scripts\block_status.py M4 --watch` | `.venv/bin/python scripts/block_status.py M4 --watch` |
| 5. Cerrar | `block_status.py M3 --finalize` y `block_status.py M4 --finalize` | Igual |

Si se corta, se repite el paso 3 con el mismo N: lo hecho se salta.
