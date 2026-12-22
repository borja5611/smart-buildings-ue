# Tablero de tareas

Estado a 18/12/2026. `FECHA_CANVAS = 22/12/2026`.

| Hito | Fecha |
|---|---|
| Entrega interna de P1–P3 a los compañeros | jueves 17/12/2026 |
| P4: modelos y optimización | domingo 20/12/2026 |
| P5: evaluación, conclusiones e informe PDF | lunes 21/12/2026 |
| Notebooks 08 y 09, informe PDF y documentación | viernes 18/12/2026 (hecho) |
| Nombres del equipo en `entrega/equipo.json` y PDF definitivo | antes del 22/12/2026 |
| Todo unido a `main` | viernes 18/12/2026 (hecho) |
| Repositorio público | antes del 22/12/2026 |
| **Entrega en Canvas** | **martes 22/12/2026** |

**P1 a P5 están terminadas y todo está en `main`.** Faltan los nombres del equipo en `entrega/equipo.json`, hacer público el repositorio y entregar en Canvas.

## P1 · Coordinación e integración

| ID | Tarea | Rol | Responsable | Fecha prevista | Estado | Enlace |
|---|---|---|---|---|---|---|
| P1.1 | Revisar Kaggle, reglas y plazos | P1 | Borja | 17/12/2026 | hecho | [REGISTRO_FECHAS](REGISTRO_FECHAS.md) |
| P1.2 | Lista de tareas con responsable, fecha, estado y enlace | P1 | Borja | 17/12/2026 | hecho | este fichero |
| P1.3 | Organizar las carpetas del repositorio | P1 | Borja | 17/12/2026 | hecho | raíz del repositorio |
| P1.4 | Cómo se ejecuta la política; entradas y salidas | P1 | Borja | 17/12/2026 | hecho | [CONTRATO_INTERFAZ](CONTRATO_INTERFAZ.md) |
| P1.5 | Recopilar resultados, decisiones y bloqueos | P1 | Borja | 17/12/2026 | hecho | [DECISIONES](DECISIONES.md), `results/metrics/runs.csv` |
| P1.6 | Notebook de entrega que funciona sin Internet | P1 | Borja | 17/12/2026 | hecho | [notebook_entrega](../entrega/notebook_entrega.ipynb) |
| P1.7 | Entrega temprana en Kaggle | P1 | Borja | — | no aplica (decisión registrada) | [REGISTRO_FECHAS](REGISTRO_FECHAS.md) |

## P2 · Instalación, simulador y datos

| ID | Tarea | Rol | Responsable | Fecha prevista | Estado | Enlace |
|---|---|---|---|---|---|---|
| P2.1 | Clonar el kit y resumir su README | P2 | Borja | 17/12/2026 | hecho | [INSTALL](INSTALL.md) |
| P2.2 | Entorno virtual con Python 3.12 | P2 | Borja | 17/12/2026 | hecho | [INSTALL](INSTALL.md), `requirements.txt` |
| P2.3 | Ejecutar `run_environment` | P2 | Borja | 17/12/2026 | hecho | [REGISTRO_SIMULACION](REGISTRO_SIMULACION.md) |
| P2.4 | Ejecutar `evaluate`: prueba corta y evaluación completa | P2 | Borja | 17/12/2026 | hecho | [RESUMEN_M3](../results/logs/M3/RESUMEN_M3.md) |
| P2.5 | Observaciones, acciones y relación entre zonas y equipos | P2 | Borja | 17/12/2026 | hecho | [VARIABLES](VARIABLES.md) |
| P2.6 | Reproducibilidad y determinismo | P2 | Borja | 17/12/2026 | entorno: hecho; determinismo: hecho, también con 30 días | `results/env/`, [RUNBOOK](RUNBOOK.md) |
| P2.7 | Ayudar a P1 con el notebook de entrega | P2 | Borja | 17/12/2026 | hecho | [notebook_entrega](../entrega/notebook_entrega.ipynb) |
| P2.8 | Extensión: dataset para ML clásico | P2 | Borja | 17/12/2026 | hecho, con 8 edificios nuevos | [CONTRATO_DATOS](CONTRATO_DATOS.md) |
| P2.9 | Extensión: apartados a, b y c de la rúbrica | P2 | Borja | 17/12/2026 | hecho | [notebooks](../notebooks/) |

## P3 · Control básico

| ID | Tarea | Rol | Responsable | Fecha prevista | Estado | Enlace |
|---|---|---|---|---|---|---|
| P3.1 | Localizar observaciones y acciones en `transfer_policy.py` | P3 | Borja | 17/12/2026 | hecho | [POLITICA_V1](POLITICA_V1.md) |
| P3.2 | Tabla variable → significado → decisión | P3 | Borja | 17/12/2026 | hecho | [POLITICA_V1](POLITICA_V1.md) |
| P3.3 | Qué equipos sirven a cada zona, sin índices fijos | P3 | Borja | 17/12/2026 | hecho | `results/metrics/zona_equipo_*.csv` |
| P3.4 | Lógica en lenguaje natural | P3 | Borja | 17/12/2026 | hecho | [POLITICA_V1](POLITICA_V1.md) |
| P3.5 | Implementar v1 y conservar el original | P3 | Borja | 17/12/2026 | hecho | [transfer_policy.py](../smart_buildings/baselines/transfer_policy.py) |
| P3.6 | Probar en varios climas y tamaños | P3 | Borja | 17/12/2026 | hecho | `results/metrics/short_compare.csv` |
| P3.7 | Código y nota de una página | P3 | Borja | 17/12/2026 | hecho | [POLITICA_V1_RESUMEN](POLITICA_V1_RESUMEN.md) |
| P3.8 | Extensión: política v2 con un modelo entrenado | P3 | Borja | 17/12/2026 | hecho | [POLITICA_V2_RESUMEN](POLITICA_V2_RESUMEN.md), [notebook 07](../notebooks/07_politica_v2.ipynb) |
| P3.9 | Extensión: política v3, medida y descartada | P3 | Borja | 17/12/2026 | hecho | [INFORME_V3](v3/INFORME_V3.md) |
| P3.10 | Comprobar v2 con el evaluador oficial y con el simulador anterior | P3 | Borja | 17/12/2026 | hecho | [VALIDACIONES_V2](v3/VALIDACIONES_V2.md) |
| P3.11 | Texto de control para el PDF, revisión del notebook 08, prueba desde cero y defensa | P3 | Persona 3 | 21/12/2026 | texto de control: hecho; revisión, prueba desde cero y defensa: pendiente | [resultados de control](../entrega/informe/05_resultados_control.md) |

## P4 · Modelos y optimización

| ID | Tarea | Rol | Responsable | Fecha prevista | Estado | Enlace |
|---|---|---|---|---|---|---|
| P4.1 | Modelos de regresión para `dT_next` (rúbrica d) | P4 | Persona 4 | 20/12/2026 | hecho | [notebook 08](../notebooks/08_modelos.ipynb), [EXP-004](../experimentos/EXP-004_modelos_p4.md) |
| P4.2 | Modelos de clasificación para `out_of_band_next_1h` (rúbrica d) | P4 | Persona 4 | 20/12/2026 | hecho | [notebook 08](../notebooks/08_modelos.ipynb), `results/metrics/08_cv_clasificacion.csv` |
| P4.3 | Optimización de hiperparámetros con `GroupKFold` por edificio (rúbrica e) | P4 | Persona 4 | 20/12/2026 | hecho: rejilla, búsqueda aleatoria, validación anidada y sobreajuste | [notebook 08](../notebooks/08_modelos.ipynb), [borrador](../entrega/informe/04_modelos.md) |
| P4.4 | Opcional: mejorar v2 con un cambio por experimento y una ficha para cada uno | P4 | Persona 4 | 20/12/2026 | no se ha hecho (era opcional) | [runbook](RUNBOOK.md), [plantilla](../experimentos/EXP-000_plantilla.md) |

## P5 · Evaluación e informe

| ID | Tarea | Rol | Responsable | Fecha prevista | Estado | Enlace |
|---|---|---|---|---|---|---|
| P5.1 | Agrupar zonas por firma térmica y detectar anomalías | P5 | Persona 5 | 21/12/2026 | hecho | [notebook 09](../notebooks/09_evaluacion.ipynb), `results/metrics/09_clusters_*`, `09_anomalias.csv` |
| P5.2 | Registro y comparación de ejecuciones en los 30 escenarios | P5 | Persona 5 | 21/12/2026 | comparación de políticas: hecha por P3; citada en el informe (sección 5.4) | `results/metrics/comparacion_pareada.csv` |
| P5.3 | Evaluación final de los modelos en `building_train_7` y en los edificios nuevos de test (rúbrica f) | P5 | Persona 5 | 21/12/2026 | hecho | [notebook 09](../notebooks/09_evaluacion.ipynb), [EXP-005](../experimentos/EXP-005_evaluacion_p5.md) |
| P5.4 | Conclusiones (rúbrica g) | P5 | Persona 5 | 21/12/2026 | hecho | [borrador](../entrega/informe/06_conclusiones.md), sección 6 del PDF |
| P5.5 | Informe PDF de 8 a 12 páginas, sin código | P5 | Persona 5 | 21/12/2026 | hecho: 15 páginas, 11 de contenido; faltan los nombres del equipo | [PDF y Word](../entrega/), [generador](../entrega/informe/generador/README.md) |
| P5.6 | Entrega en Canvas | P5 | Persona 5 | 22/12/2026 | pendiente | |

> Las filas de P4 y P5 son una propuesta a partir de la rúbrica, porque la guía del equipo no está en el
> repositorio; también los números P4.x y P5.x. **Persona 4 y Persona 5: revisadlas con la guía y corregid lo que falte.**

## Revisión del 22/12/2026

Una revisión externa del trabajo señaló varios puntos. Decisiones D68 a D73 en [DECISIONES](DECISIONES.md).

| ID | Tarea | Estado | Enlace |
|---|---|---|---|
| R.1 | Retirar las dos variables medidas durante el paso, repetir el notebook 08 y abrir el test por segunda vez, de forma declarada | hecho | [notebook 08](../notebooks/08_modelos.ipynb), [09](../notebooks/09_evaluacion.ipynb), `results/metrics/anterior/` |
| R.2 | `building_train_7` como comprobación secundaria; la evaluación independiente es la de los edificios nuevos y Minneapolis | hecho | notebook 09, README, informe |
| R.3 | Error prospectivo del modelo térmico de v2 | hecho | [`scripts/evaluar_termico.py`](../scripts/evaluar_termico.py), notebook 07 |
| R.4 | Alarma medida solo en las zonas que aún están dentro de la banda | hecho | notebooks 08 y 09 |
| R.5 | Fallo de la ocupación en v2 y v3: documentado y medido, no corregido | hecho | [`scripts/energia_politicas.py`](../scripts/energia_politicas.py), notebook 07 |
| R.6 | Energía en dólares, kWh y carbono | hecho | `results/metrics/energia_politicas.csv` |
| R.7 | Validación anidada también en clasificación; alcance dicho con precisión | hecho | notebook 08 |
| R.8 | Regenerar desde el ZIP sin `.git` | hecho | `src/sbue/registry.py` |
| R.9 | Precisiones del informe (episodios, extremos, nulos, filas válidas, Minneapolis, firma, ZIP) | hecho | informe |

## Reglas de trabajo sin coordinador

1. Cada notebook tiene una sola persona responsable; las demás no lo editan.
2. Todo entra por *pull request* y lo revisa otra persona.
3. Un cambio en [`CONTRATO_DATOS.md`](CONTRATO_DATOS.md) se avisa al equipo **antes** de hacerlo.
4. Reunión de 15 minutos dos veces por semana.

## Lista de comprobación de la entrega interna (P1–P3)

- [x] Pruebas automáticas sin simulador: en verde
- [x] Notebooks 00 a 07 ejecutados y guardados con sus resultados
- [x] Evaluación oficial de v1 en los 30 escenarios (M3)
- [x] v1 y v2 comparadas con las cuatro referencias, en el mismo simulador
- [x] Dataset completo y muestras para P4 y P5
- [x] Ningún fichero del repositorio supera 50 MB
- [x] Guía para P4 y P5, README y borradores del informe
- [x] Todo subido a la rama `main`

Antes de Canvas, entre todos:

- [ ] Nombres, expedientes y aportaciones del equipo en `entrega/equipo.json`; después, regenerar el PDF, el README y el reparto ([cómo](../entrega/informe/generador/README.md))
- [x] Notebooks 08 y 09, informe y documentación unidos a `main`
- [ ] Hacer público el repositorio
- [ ] Informe PDF con el enlace al repositorio
