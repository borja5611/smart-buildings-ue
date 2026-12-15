# Tablero de tareas

Estado a 15/12/2026. `FECHA_CANVAS = 22/12/2026`.

| Hito | Fecha |
|---|---|
| Entrega interna de P1–P3 a los compañeros | jueves 17/12/2026 |
| P4: modelos y optimización | domingo 20/12/2026 |
| P5: evaluación, conclusiones e informe PDF | lunes 21/12/2026 |
| **Entrega en Canvas** | **martes 22/12/2026** |

Estados: **hecho**; **pendiente de M1, M2 o M3**, cuando falta la simulación que Borja lanza a mano con
[`run_block.py`](RUNBOOK.md); **pendiente**, sin empezar.

## P1 · Coordinación e integración

| ID | Tarea | Rol | Responsable | Fecha prevista | Estado | Enlace |
|---|---|---|---|---|---|---|
| P1.1 | Revisar Kaggle, reglas y plazos | P1 | Borja | 17/12/2026 | hecho | [REGISTRO_FECHAS](REGISTRO_FECHAS.md) |
| P1.2 | Lista de tareas con responsable, fecha, estado y enlace | P1 | Borja | 17/12/2026 | hecho | este fichero |
| P1.3 | Organizar las carpetas del repositorio | P1 | Borja | 17/12/2026 | hecho | raíz del repositorio |
| P1.4 | Cómo se ejecuta la política; entradas y salidas | P1 | Borja | 17/12/2026 | hecho | [CONTRATO_INTERFAZ](CONTRATO_INTERFAZ.md) |
| P1.5 | Recopilar resultados, decisiones y bloqueos | P1 | Borja | 17/12/2026 | decisiones: hecho; `runs.csv`: pendiente de M1 y M3 | [DECISIONES](DECISIONES.md), `results/metrics/runs.csv` |
| P1.6 | Notebook de entrega que funciona sin Internet | P1 | Borja | 17/12/2026 | creado; se ejecuta en M1 | [notebook_entrega](../entrega/notebook_entrega.ipynb) |
| P1.7 | Entrega temprana en Kaggle | P1 | Borja | — | no aplica (decisión registrada) | [REGISTRO_FECHAS](REGISTRO_FECHAS.md) |

## P2 · Instalación, simulador y datos

| ID | Tarea | Rol | Responsable | Fecha prevista | Estado | Enlace |
|---|---|---|---|---|---|---|
| P2.1 | Clonar el kit y resumir su README | P2 | Borja | 17/12/2026 | hecho | [INSTALL](INSTALL.md) |
| P2.2 | Entorno virtual con Python 3.12 | P2 | Borja | 17/12/2026 | hecho | [INSTALL](INSTALL.md), `requirements.txt` |
| P2.3 | Ejecutar `run_environment` | P2 | Borja | 17/12/2026 | pendiente de M1 | `docs/REGISTRO_SIMULACION.md` |
| P2.4 | Ejecutar `evaluate`: prueba corta y evaluación completa | P2 | Borja | 17/12/2026 | pendiente de M1 y M3 | [RUNBOOK](RUNBOOK.md) |
| P2.5 | Observaciones, acciones y relación entre zonas y equipos | P2 | Borja | 17/12/2026 | documento hecho; tablas pendientes de M1 | [VARIABLES](VARIABLES.md) |
| P2.6 | Reproducibilidad y determinismo | P2 | Borja | 17/12/2026 | entorno: hecho; determinismo: pendiente de M1 y M2 | `results/env/`, [RUNBOOK](RUNBOOK.md) |
| P2.7 | Ayudar a P1 con el notebook de entrega | P2 | Borja | 17/12/2026 | creado; se ejecuta en M1 | [notebook_entrega](../entrega/notebook_entrega.ipynb) |
| P2.8 | Extensión: dataset para ML clásico | P2 | Borja | 17/12/2026 | código y contrato: hecho; datos: pendiente de M1 (muestra) y M2 (completo) | [CONTRATO_DATOS](CONTRATO_DATOS.md) |
| P2.9 | Extensión: apartados a, b y c de la rúbrica | P2 | Borja | 17/12/2026 | notebooks creados; se ejecutan tras M1 y M2 | [notebooks](../notebooks/) |

## P3 · Control básico

| ID | Tarea | Rol | Responsable | Fecha prevista | Estado | Enlace |
|---|---|---|---|---|---|---|
| P3.1 | Localizar observaciones y acciones en `transfer_policy.py` | P3 | Borja | 17/12/2026 | hecho | [POLITICA_V1](POLITICA_V1.md) |
| P3.2 | Tabla variable → significado → decisión | P3 | Borja | 17/12/2026 | hecho | [POLITICA_V1](POLITICA_V1.md) |
| P3.3 | Qué equipos sirven a cada zona, sin índices fijos | P3 | Borja | 17/12/2026 | código: hecho; tablas: pendiente de M1 | `results/metrics/zona_equipo_*.csv` |
| P3.4 | Lógica en lenguaje natural | P3 | Borja | 17/12/2026 | hecho | [POLITICA_V1](POLITICA_V1.md) |
| P3.5 | Implementar v1 y conservar el original | P3 | Borja | 17/12/2026 | hecho | [transfer_policy.py](../smart_buildings/baselines/transfer_policy.py) |
| P3.6 | Probar en varios climas y tamaños | P3 | Borja | 17/12/2026 | pendiente de M1 | `results/metrics/short_compare.csv` |
| P3.7 | Código y nota de una página | P3 | Borja | 17/12/2026 | hecho; resultados propios pendientes de M1 y M3 | [POLITICA_V1](POLITICA_V1.md) |

## P4 · Modelos y optimización

| ID | Tarea | Rol | Responsable | Fecha prevista | Estado | Enlace |
|---|---|---|---|---|---|---|
| P4.1 | Modelos de regresión para `dT_next` (rúbrica d) | P4 | Persona 4 | 20/12/2026 | pendiente | |
| P4.2 | Modelos de clasificación para `out_of_band_next_1h` (rúbrica d) | P4 | Persona 4 | 20/12/2026 | pendiente | |
| P4.3 | Optimización de hiperparámetros con `GroupKFold` por edificio (rúbrica e) | P4 | Persona 4 | 20/12/2026 | pendiente | |
| P4.4 | Mejorar v1 con un cambio por experimento y una ficha para cada uno | P4 | Persona 4 | 20/12/2026 | pendiente | [plantilla](../experimentos/EXP-000_plantilla.md) |

## P5 · Evaluación e informe

| ID | Tarea | Rol | Responsable | Fecha prevista | Estado | Enlace |
|---|---|---|---|---|---|---|
| P5.1 | Agrupar zonas por firma térmica y detectar anomalías | P5 | Persona 5 | 21/12/2026 | pendiente | |
| P5.2 | Registro y comparación de ejecuciones en los 30 escenarios | P5 | Persona 5 | 21/12/2026 | pendiente; el registro lo deja preparado P1 | `results/metrics/runs.csv` |
| P5.3 | Evaluación final en `building_train_7` (rúbrica f) | P5 | Persona 5 | 21/12/2026 | pendiente | |
| P5.4 | Conclusiones (rúbrica g) | P5 | Persona 5 | 21/12/2026 | pendiente | |
| P5.5 | Informe PDF de 8 a 12 páginas, sin código | P5 | Persona 5 | 21/12/2026 | pendiente; borradores de P1–P3 en `entrega/informe/` | [informe](../entrega/informe/) |
| P5.6 | Entrega en Canvas | P5 | Persona 5 | 22/12/2026 | pendiente | |

> Las filas de P4 y P5 son una propuesta a partir de la rúbrica, porque la guía del equipo no está en el
> repositorio; también los números P4.x y P5.x. **Persona 4 y Persona 5: revisadlas con la guía y corregid lo que falte.**

## Reglas de trabajo sin coordinador

1. Cada notebook tiene una sola persona responsable; las demás no lo editan.
2. Todo entra por *pull request* y lo revisa otra persona.
3. Un cambio en [`CONTRATO_DATOS.md`](CONTRATO_DATOS.md) se avisa al equipo **antes** de hacerlo.
4. Reunión de 15 minutos dos veces por semana.
