<!-- Borrador P1. Sección 7 del informe PDF. Faltan los nombres y apellidos. -->
# 7. Reparto de tareas

El trabajo se organizó en cinco roles. Una misma persona asumió los tres primeros, que preparan la base común, y
los entregó al resto del equipo el 17 de diciembre. Los otros dos roles se apoyan en esa base.

| Rol | Persona | Entregables | Ficheros principales |
|---|---|---|---|
| **P1. Coordinación e integración** | Borja | Planificación, registro de decisiones y resultados, notebook de entrega | `docs/TABLERO.md`, `docs/DECISIONES.md`, `results/metrics/runs.csv`, `entrega/notebook_entrega.ipynb` |
| **P2. Simulador y datos** | Borja | Instalación, catálogo de variables, sistema de simulación, dataset, análisis exploratorio y preprocesamiento | `docs/INSTALL.md`, `docs/VARIABLES.md`, `docs/CONTRATO_DATOS.md`, `scripts/`, `src/sbue/`, notebooks 01 a 05 |
| **P3. Control básico** | Borja | Políticas v1 (reglas) y v2 (modelo entrenado), su explicación y sus resultados | `smart_buildings/baselines/transfer_policy.py`, `src/sbue/policy_v2.py`, `models/termico_v2.json`, notebooks 06 y 07 |
| **P4. Modelos y optimización** | Persona 4 | Modelos de regresión y clasificación, ajuste de hiperparámetros, mejoras de la política | *por completar* |
| **P5. Evaluación e informe** | Persona 5 | Análisis no supervisado, evaluación final, conclusiones e informe | *por completar* |

## Correspondencia con la rúbrica

| Apartado | Responsable | Dónde está |
|---|---|---|
| a. Comprensión del problema | P1 | Sección 1; notebook 00 |
| b. Análisis exploratorio | P2 | Sección 3.2; notebook 04 |
| c. Preprocesamiento | P2 | Sección 3.3; notebook 05 |
| d. Modelos | P4; el modelo térmico de v2, P3 | Sección 3.5 y notebook 07; *resto por completar* |
| e. Optimización | P4 | *por completar* |
| f. Evaluación | P5 | *por completar* |
| g. Conclusiones | P5 | *por completar* |

## Forma de trabajo

Cada notebook tuvo una sola persona responsable. Los cambios se integraron mediante *pull requests* revisados por
otra persona, y los que afectaban a la definición de los datos se avisaron antes de hacerse. El equipo fijó dos
reuniones breves por semana.

> **Revisar antes de entregar:** este último párrafo describe las reglas acordadas en `docs/TABLERO.md`. Debe
> reflejar lo que se haya hecho de verdad.
