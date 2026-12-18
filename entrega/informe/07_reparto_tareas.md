# 7. Reparto de tareas

El trabajo se organizó en cinco roles: coordinación, datos, control, modelos y evaluación. La tabla recoge quién asumió cada uno y qué aportó.
Sale de `entrega/equipo.json`, igual que la del informe PDF.

<!-- generado:equipo -->
| Persona | Roles | Aportaciones |
|---|---|---|
| Borja Andrés Sabio | P1 · Coordinación e integración, P2 · Simulador y datos, P3 · Control | Coordinación e integración; instalación del simulador, generación del dataset, EDA y preprocesamiento; políticas de control v1, v2 y v3. |
| *por completar* | P3 · Revisión y pruebas | *por completar* |
| *por completar* | P4 · Modelos y optimización | *por completar* |
| *por completar* | P5 · Evaluación e informe | *por completar* |
<!-- /generado:equipo -->

## Entregables de cada rol

| Rol | Entregables | Ficheros principales |
|---|---|---|
| **P1. Coordinación e integración** | Planificación, registro de decisiones y de resultados, notebook de entrega | `docs/TABLERO.md`, `docs/DECISIONES.md`, `results/metrics/runs.csv`, `entrega/notebook_entrega.ipynb` |
| **P2. Simulador y datos** | Instalación, catálogo de variables, sistema de simulación, dataset, análisis exploratorio y preprocesamiento | `docs/INSTALL.md`, `docs/VARIABLES.md`, `docs/CONTRATO_DATOS.md`, `scripts/`, `src/sbue/`, notebooks 01 a 05 |
| **P3. Control** | Políticas v1 (reglas), v2 (modelo entrenado) y v3 (descartada), su explicación y sus resultados | `smart_buildings/baselines/transfer_policy.py`, `src/sbue/policy_v2.py`, `models/termico_v2.json`, notebooks 06 y 07, `entrega/informe/05_resultados_control.md` |
| **P4. Modelos y optimización** | Cinco modelos por objetivo, ajuste de hiperparámetros, estudio del sobreajuste y modelos finales | `notebooks/08_modelos.ipynb`, `src/sbue/modelos.py`, `models/p4_*.joblib`, `results/metrics/08_*`, `experimentos/EXP-004_modelos_p4.md`, `entrega/informe/04_modelos.md` |
| **P5. Evaluación e informe** | Grupos de zonas y anomalías, evaluación final en test, análisis de errores, conclusiones e informe PDF | `notebooks/09_evaluacion.ipynb`, `src/sbue/evaluacion.py`, `results/metrics/09_*`, `experimentos/EXP-005_evaluacion_p5.md`, `entrega/informe/05_evaluacion.md`, `06_conclusiones.md`, `entrega/informe/generador/` |

## Correspondencia con la rúbrica

| Apartado | Rol | Dónde está |
|---|---|---|
| a. Comprensión del problema | P1 | Sección 1 del informe; [notebook 00](../../notebooks/00_problema_y_metrica.ipynb) |
| b. Análisis exploratorio | P2 | Sección 3.1; [notebook 04](../../notebooks/04_eda.ipynb) |
| c. Preprocesamiento | P2 | Sección 3.2; [notebook 05](../../notebooks/05_preprocesamiento.ipynb) |
| d. Modelos | P4; el modelo térmico de v2, P3 | Sección 4; [notebook 08](../../notebooks/08_modelos.ipynb) y [notebook 07](../../notebooks/07_politica_v2.ipynb) |
| e. Optimización | P4 | Sección 4.3; [notebook 08](../../notebooks/08_modelos.ipynb), secciones 5 y 6 |
| f. Evaluación | P5; la de las políticas, P3 | Sección 5; [notebook 09](../../notebooks/09_evaluacion.ipynb) y [notebook 07](../../notebooks/07_politica_v2.ipynb) |
| g. Conclusiones | P5 | Sección 6 |

## Forma de trabajo

<!-- generado:forma -->
*Por completar: cómo trabajó el equipo (ramas, revisiones y reuniones). Se escribe en `entrega/equipo.json`.*
<!-- /generado:forma -->
