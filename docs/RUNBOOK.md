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

## La noche del 15/12/2026: M5, M3, M4 y M6

Con 8 terminales, estimado en unas 12 horas. Cada terminal hace los cuatro bloques seguidos, los más importantes primero.

| Bloque | Qué hace | Episodios |
|---|---|---|
| M5 | Política v2 en los 30 escenarios del kit y los 36 nuevos | 66 |
| M3 | v1 con el programa oficial | 30 |
| M4 | v1, `pid_water` y exploradores en edificios y climas nuevos, y v1 con el kit de octubre | 173 |
| M6 | Cuatro variantes de v2, para saber qué aporta cada pieza | 100 |

**Windows (PowerShell)**

```powershell
# 1. Prueba corta de v2 (unos 4 min). Seguir solo si acaba en «PRUEBA V2 OK»
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\try_v2.py

# 2. Lanzar la noche: abre 8 ventanas
1..8 | ForEach-Object { Start-Process powershell -ArgumentList '-NoExit','-Command',"cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\night.py --worker $_ --of 8" }

# 3. Al terminar todas
cd D:\smart-buildings-ue; .\.venv\Scripts\python.exe scripts\night.py --cerrar
```

**macOS/Linux (bash)**

```bash
.venv/bin/python scripts/try_v2.py
for k in $(seq 8); do .venv/bin/python scripts/night.py --worker $k --of 8 > noche_$k.log 2>&1 & done
.venv/bin/python scripts/night.py --cerrar
```

Si se corta, se repite el paso 2 con el mismo número de terminales: lo hecho se salta. En un equipo nuevo, antes hay que generar los escenarios
con `scripts/prepare_extension.py`.

