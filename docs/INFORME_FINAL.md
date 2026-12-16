# Informe final de P1, P2 y P3, y guía para terminar

Actividad 2 de *Machine Learning*, Universidad Europea · 16/12/2026 · **Entrega en Canvas: martes 22/12/2026**

**En una frase:** los datos, el análisis y el control de los edificios están terminados y comprobados; faltan los modelos de predicción, la evaluación final, las
conclusiones y el PDF.

| Si eres… | Empieza por |
|---|---|
| Persona 3 | Apartados 4 y 5 |
| Persona 4 | Apartados 4 y 6 |
| Persona 5 | Apartados 4 y 7 |
| Todos | Apartados 8 (cómo llegar al 10) y 9 (calendario) |

---

## 1. El proyecto en un minuto

Climatizar un edificio de oficinas cuesta mucha energía. Cada 5 minutos hay que decidir qué equipos encender para que nadie pase frío ni calor, gastando lo menos posible.

1. **Simulamos** 14 edificios en 6 ciudades con el kit del reto *Smart Buildings*.
2. **Creamos un dataset** de 154 millones de filas. Cada fila es una zona en un momento: cómo está, qué se hace con ella y qué le pasa después.
3. **Entrenamos un modelo** que predice la temperatura de cada zona y lo usamos para decidir. Esa política se llama **v2**.

La puntuación suma malestar (60 %), coste de la energía (20 %) y emisiones (20 %). **Menor es mejor.**

| Política | 30 escenarios del kit | 36 con edificios o climas nuevos |
|---|---|---|
| **v2, con modelo entrenado** | **0,0077** | **0,0109** |
| v1, nuestras reglas | 0,0531 | 0,0384 |
| `pid_water`, la mejor referencia del kit | 0,0579 | 0,0506 |

v2 gana a las dos en los 66 escenarios.

---

## 2. Qué está hecho

### P1 · Coordinación

| Hecho | Dónde está |
|---|---|
| Tablero de tareas y calendario | [TABLERO](TABLERO.md) |
| Registro de decisiones, con su motivo | [DECISIONES](DECISIONES.md) |
| Notebook de entrega que funciona sin Internet | [notebook_entrega](../entrega/notebook_entrega.ipynb) |
| Borradores de los apartados 1, 2, 3 y 7 del PDF | [entrega/informe](../entrega/informe/) |

### P2 · Simulador y datos (rúbrica a, b y c)

| Hecho | Dónde está |
|---|---|
| Comprensión del problema y métrica | Notebooks [00](../notebooks/00_problema_y_metrica.ipynb), [01](../notebooks/01_entorno_y_simulador.ipynb) y [02](../notebooks/02_variables_y_metadatos.ipynb) |
| Dataset: 348 episodios de 30 días, sin duplicados ni nulos inesperados | Notebook [03](../notebooks/03_dataset.ipynb) y [contrato de datos](CONTRATO_DATOS.md) |
| Análisis exploratorio, con cinco hipótesis contrastadas | Notebook [04](../notebooks/04_eda.ipynb) |
| Preprocesamiento y particiones por edificio | Notebook [05](../notebooks/05_preprocesamiento.ipynb) |
| Muestras listas para entrenar | [data/sample](../data/sample/) |

**El hallazgo más útil:** el sensor de cada zona va un paso por detrás. Lo que cambia ahora se debe a la orden de hace 5 minutos. Con esa información, el error de una
regresión *ridge* baja de 0,48 a 0,12 °C.

### P3 · Control

| Política | Qué es | Resultado |
|---|---|---|
| **v1** | Reglas, sin modelo | No supera a `pid_water` de forma concluyente: gana en 18 de 30. Oscila |
| **v2** | Modelo térmico entrenado y búsqueda de la acción más barata | **Es la política de la entrega.** Casi sin malestar y con cerca de un tercio del gasto |
| **v3** | v2 con la hora de arranque aprendida y más frío de noche | **Descartada.** Mejora un 2,4 % en el kit, pero nada en edificios nuevos (−0,1 %) |

- Explicaciones de una página: [v1](POLITICA_V1_RESUMEN.md) y [v2](POLITICA_V2_RESUMEN.md). v3: [informe](v3/INFORME_V3.md).
- Figuras y detalle: notebooks [06](../notebooks/06_politica_v1.ipynb) y [07](../notebooks/07_politica_v2.ipynb). Fichas: [experimentos](../experimentos/).

### Últimas comprobaciones de v2

| Pregunta | Respuesta |
|---|---|
| ¿El evaluador oficial da la misma nota que nuestro programa? | Sí, idéntica en los 30 escenarios |
| ¿Gana también con la versión anterior del simulador? | Sí, en los 30: 0,0078 frente a 0,0489 de v1 |
| ¿Se obtiene lo mismo al repetir un episodio? | Sí, idéntico |

En total se han simulado 766 episodios de 30 días: unos 63 años de funcionamiento.

---

## 3. Qué os envía Borja

| Fichero | Tamaño | Para quién | ¿Hace falta? |
|---|---|---|---|
| **Acceso al repositorio de GitHub** | — | Todos | **Sí.** Ya incluye las muestras para entrenar y evaluar |
| `1_proyecto.zip` | 78 MB | Quien no pueda usar GitHub | Solo como alternativa |
| `2_dataset_ampliado.zip` | 76 MB | Persona 4 | Recomendable: 1,5 millones de filas de entrenamiento |
| `3_dataset_completo.zip` | 2,9 GB | Quien quiera las tablas enteras | No. 154 millones de filas |

Con el repositorio basta para terminar el trabajo. Los datos en bruto del simulador (14 GB) se quedan en el PC de Borja: no los necesita ningún apartado pendiente.

---

## 4. Cargar el proyecto en tu ordenador

**Necesitas Python 3.12 exactamente** (con 3.13 no funciona), git y unos 3 GB de disco. No hace falta GPU.

### Paso 1. Descargar

**Con GitHub (recomendado).** El repositorio es privado: acepta antes la invitación que te llegará por correo.

```
git clone -b p1-p2-p3 https://github.com/borja5611/smart-buildings-ue.git
cd smart-buildings-ue
```

**Con el zip.** Descomprime `1_proyecto.zip` y abre una terminal dentro de la carpeta `smart-buildings-ue`. Evita rutas muy largas o sincronizadas con OneDrive.

### Paso 2. Instalar

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m ipykernel install --user --name sbue --display-name "Python (sbue)"
```

macOS y Linux:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m ipykernel install --user --name sbue --display-name "Python (sbue)"
```

### Paso 3. Comprobar

```powershell
.venv\Scripts\python -m pytest -m "not sim" -q
```

En macOS y Linux, `.venv/bin/python`. **Debe terminar sin ningún `failed`.** Es normal que salgan 8 `skipped`: necesitan los datos en bruto. Si algo falla, mira la tabla de errores de [INSTALL](INSTALL.md).

### Paso 4. Abrir los notebooks

- **Con Jupyter:** `.venv\Scripts\python -m jupyterlab`
- **Con VS Code:** abre la carpeta del proyecto y elige el kernel **Python (sbue)**.

Los notebooks 00 a 07 ya están guardados con sus resultados. **Léelos, pero no los vuelvas a ejecutar:** sin el dataset completo, algunos usan una muestra de un solo día y
sobrescriben las figuras buenas.

### Paso 5. Los datos grandes (opcional)

Descomprime los zip 2 y 3 **en la raíz del proyecto**. Cada fichero cae en su sitio:

| Zip | Dónde queda |
|---|---|
| `2_dataset_ampliado.zip` | `data/ampliado/` |
| `3_dataset_completo.zip` | `data/processed/` |

**No los subáis a GitHub.** Git ya los ignora.

### Paso 6. Trabajar sin pisarse

```
git switch -c p4-modelos          # cada persona, su rama: p3-politicas, p4-modelos, p5-evaluacion
git add notebooks/08_modelos.ipynb
git commit -m "Compara modelos de regresión"
git push -u origin p4-modelos
```

Cuando esté listo, abre un *pull request* hacia `p1-p2-p3`. **Cada notebook lo edita una sola persona.**

---

## 5. Persona 3 · Políticas y calidad del trabajo

La parte técnica de P3 está terminada. Estas tareas son una propuesta para que la persona 3 tenga un papel propio en la entrega.

| Tarea | Terminada cuando… |
|---|---|
| **1. Dominar las políticas.** Leer las páginas de v1 y v2 y el informe de v3 | Puedes explicar las tres en dos minutos, sin leer |
| **2. Escribir los resultados de control para el PDF** (parte de f). Una tabla, dos figuras y media página | El texto dice qué gana, cuánto, con qué intervalo y qué límites tiene |
| **3. Revisar el notebook de la persona 4** con la lista del apartado 8 | Cada punto está comprobado y los fallos, corregidos |
| **4. Probar la entrega desde cero:** clonar en otro ordenador y seguir el apartado 4 | Funciona sin ayuda |
| **5. Preparar la defensa** con las preguntas del apartado 10 | Todo el equipo las sabe responder |

**Material para la tarea 2:** tablas en [comparacion_pareada.csv](../results/metrics/comparacion_pareada.csv), figuras [07_resumen](../results/figures/07_resumen.png) y
[07_v1_v2_zona](../results/figures/07_v1_v2_zona.png), y los párrafos de v3 en [INFORME_V3](v3/INFORME_V3.md).

---

## 6. Persona 4 · Modelos y optimización (rúbrica d y e) · domingo 20/12

**Entregas:** `notebooks/08_modelos.ipynb`, el modelo final guardado y los apartados d y e del PDF.

Hay dos cosas que predecir:

| Objetivo | Tipo | Pregunta |
|---|---|---|
| `dT_next` | Regresión | ¿Cuántos grados cambia la zona en 5 minutos? |
| `out_of_band_next_1h` | Clasificación | ¿Saldrá de su banda en la próxima hora? |

### Punto de partida, ya probado

Crea el notebook dentro de `notebooks/` y empieza así:

```python
import sys; from pathlib import Path
ROOT = Path.cwd() if (Path.cwd() / "src").exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sbue.features import construir_features, make_preprocessor

df = pd.read_parquet(ROOT / "data/sample/p4_trainval.parquet")   # o data/ampliado/p4_trainval_1M.parquet
X, y_reg, y_cls, grupos, info = construir_features(df)

modelo = make_pipeline(make_preprocessor(X.columns), Ridge())
r = cross_validate(modelo, X, y_reg, groups=grupos, cv=GroupKFold(n_splits=5),
                   scoring=("neg_mean_absolute_error", "r2"), return_train_score=True)
print(-r["test_neg_mean_absolute_error"].mean(), r["test_r2"].mean())   # 0,122 y 0,985

con_dato = y_cls.notna()                                  # para clasificar, quita los nulos
Xc, yc, gc = X[con_dato], y_cls[con_dato].astype(int), grupos[con_dato]
```

### Qué resultados son normales

Validación cruzada dejando fuera un edificio, con `p4_trainval.parquet`:

| Regresión, `dT_next` | Error medio (MAE) | R² |
|---|---|---|
| Suponer que nada cambia | 0,73 °C | — |
| *Ridge* | 0,12 °C | 0,985 |
| `HistGradientBoostingRegressor`, sin ajustar | 0,058 °C | 0,995 |

| Clasificación, `out_of_band_next_1h` | Acierto | F1 |
|---|---|---|
| Decir siempre «sí» | 0,55 | 0,71 |
| Suponer que seguirá como está ahora | 0,86 | 0,86 |
| Regresión logística | 0,80 | 0,80 |
| `HistGradientBoostingClassifier`, sin ajustar | 0,975 | 0,978 |

**Ojo:** la regresión logística es peor que suponer que nada cambia. Es un buen resultado que comentar: la relación no es lineal.

### Tareas

- [ ] Comparar al menos tres modelos de clase para cada objetivo, siempre junto a la referencia sencilla. Por ejemplo: lineal o logística, bosque aleatorio y *gradient boosting*.
- [ ] Ajustar hiperparámetros con `RandomizedSearchCV` o `GridSearchCV` y `GroupKFold`. Fijar la rejilla **antes** y explicarla.
- [ ] Enseñar el error de entrenamiento junto al de validación, y decir si hay sobreajuste.
- [ ] Dar media ± desviación de los cinco edificios, no solo la media.
- [ ] Un experimento con y sin las columnas `aire_prev_c`, `aire_prev2_c`, `caudal_prev_w_k` y `superficie_m2`.
- [ ] Medir si con más edificios se generaliza mejor: entrenar con los 5 del kit y probar en los 6 de `p4_edificios_nuevos.parquet`.
- [ ] Enseñar qué variables pesan más (*permutation importance*) y comprobar que tienen sentido.
- [ ] Elegir un modelo final por objetivo y justificarlo. Si dos empatan, el más sencillo.
- [ ] Guardar los modelos con `joblib` en `models/` y las tablas en `results/metrics/`.
- [ ] Una ficha por experimento, con la [plantilla](../experimentos/EXP-000_plantilla.md).

**Terminado cuando** el notebook se ejecuta de principio a fin sin errores y la persona 5 puede cargar los modelos.

---

## 7. Persona 5 · Evaluación, conclusiones y PDF (rúbrica f y g) · lunes 21/12

**Entregas:** `notebooks/09_evaluacion.ipynb`, los apartados f y g y el PDF completo.

Puedes empezar ya con los grupos de zonas y el montaje del PDF. El resto necesita los modelos de la persona 4.

### Tareas

- [ ] **No supervisado.** Agrupar las 323 zonas de `firma_termica.parquet` con *k-means*. Elegir el número de grupos con silueta y codo, y explicar qué es cada grupo.
- [ ] **Anomalías.** Buscar zonas raras con *isolation forest* y comentar dos o tres.
- [ ] **Combinar.** Añadir el grupo como variable y medir con la persona 4 si el modelo mejora. Si no mejora, también se cuenta.
- [ ] **Evaluación final, una sola vez,** en `p5_test.parquet` y en `p5_edificios_nuevos.parquet`:
  - regresión: MAE, RMSE y R²;
  - clasificación: matriz de confusión, precisión, *recall*, F1 y curva ROC;
  - siempre junto a la referencia sencilla.
- [ ] **Dónde falla.** Error por política, por ciudad y en los cambios bruscos. Una figura de predicho frente a real.
- [ ] **Conclusiones.** Qué funciona, qué no, límites y mejoras futuras.
- [ ] **PDF de 8 a 12 páginas, sin código,** con el enlace al repositorio.

**Cuidado al agrupar:** la firma térmica se obtuvo simulando los edificios apagados. En un edificio nuevo no se tendría. Ajusta los grupos solo con las filas `split == "trainval"`
y dilo en el informe.

### Guion del PDF

| Apartado | Páginas | Quién | Punto de partida |
|---|---|---|---|
| 1. Introducción y problema (a) | 1 | Persona 5 | [01_introduccion](../entrega/informe/01_introduccion.md) |
| 2. Dataset (b) | 1 | Persona 5 | [02_dataset](../entrega/informe/02_dataset.md) |
| 3. Análisis y preprocesamiento (b y c) | 2 | Persona 5 | [03_metodologia](../entrega/informe/03_metodologia_p1_p2_p3.md) |
| 4. Modelos y optimización (d y e) | 2–3 | Persona 4 | Notebook 08 |
| 5. Evaluación (f): modelos y políticas | 2 | Personas 5 y 3 | Notebooks 09 y 07 |
| 6. Conclusiones (g) | 1 | Persona 5, con todos | — |
| 7. Reparto de tareas y uso de IA | ½ | Todos | [07_reparto_tareas](../entrega/informe/07_reparto_tareas.md) |

Los borradores son más largos de lo que cabe: **hay que recortarlos**. El detalle ya está en los notebooks.

---

## 8. Cómo llegar al 10

Nadie puede garantizar una nota. Esto es lo que pide cada apartado de la rúbrica y lo que separa un trabajo correcto de uno excelente.

| Apartado | Estado | Para la nota más alta |
|---|---|---|
| a) Problema | Hecho | Que el PDF lo explique en una página que entienda alguien ajeno |
| b) Análisis | Hecho | Elegir 3 o 4 figuras, cada una con su conclusión |
| c) Preprocesamiento | Hecho | Justificar cada decisión en una línea |
| **d) Modelos** | **Falta** | Tres o más modelos, comparados con las mismas condiciones y con una referencia sencilla |
| **e) Optimización** | **Falta** | Búsqueda con rejilla justificada, validación por edificio y análisis del sobreajuste |
| **f) Evaluación** | **Falta la de los modelos** | Test usado una vez, varias métricas y análisis de los errores |
| **g) Conclusiones** | **Falta** | Responder al problema con cifras, reconocer límites y proponer mejoras concretas |
| **PDF** | **Falta** | Claro, sin código, de 8 a 12 páginas |

### Lista para revisar antes de entregar

**Que no haya trampas sin querer**
- [ ] Ningún modelo se ha elegido ni ajustado mirando los ficheros `p5_…`.
- [ ] Toda la validación usa `GroupKFold` por edificio. Nunca una partición al azar.
- [ ] El escalado está dentro del `Pipeline`.
- [ ] Ninguna variable es el nombre del edificio, la ciudad, la política o un dato del futuro. `construir_features` ya las quita.

**Que se pueda repetir**
- [ ] Semilla 42 en todo.
- [ ] Los notebooks 08 y 09 se ejecutan enteros, en orden, con el kernel recién reiniciado.
- [ ] Si se usa una librería nueva, está en `requirements.txt`.

**Que se entienda**
- [ ] Cada tabla y cada figura del PDF tiene una frase que dice qué se ve.
- [ ] Las cifras del PDF coinciden con las de los notebooks.
- [ ] Se cuentan también los resultados negativos: v1 no mejora de forma clara y v3 se descartó. Dan credibilidad.

**Que esté completo**
- [ ] Nombres y apellidos en el [README](../README.md) y en [07_reparto_tareas](../entrega/informe/07_reparto_tareas.md).
- [ ] Resueltas las dos notas «Revisar antes de entregar» de ese mismo fichero: la forma de trabajo **real** y el uso de IA, según la normativa de la asignatura.
- [ ] Ramas unidas a `main` y **repositorio público**, comprobado desde una ventana de incógnito.
- [ ] Enlace al repositorio dentro del PDF.

---

## 9. Calendario

| Día | Qué | Quién |
|---|---|---|
| **Jueves 17** | Dar acceso al repositorio y enviar los zip | Borja |
| Jueves 17 | Instalar y comprobar (apartado 4) | 3, 4 y 5 |
| Viernes 18 | Primera comparación de modelos. Grupos de zonas. Lectura de las políticas | 4 · 5 · 3 |
| Sábado 19 | Ajuste de hiperparámetros. Montaje del PDF con los borradores. Texto de control | 4 · 5 · 3 |
| **Domingo 20** | Modelos cerrados y guardados. Revisión del notebook 08 | 4 · 3 |
| **Lunes 21** | Evaluación final, conclusiones y PDF. Prueba desde cero y lectura en común | 5 · 3 · todos |
| **Martes 22** | Repositorio público y entrega en Canvas, con horas de margen | Todos |

---

## 10. Preguntas que os pueden hacer

| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué se valida por edificio? | Porque queremos acertar en edificios nuevos. Al azar, el modelo vería filas casi iguales en los dos lados y el resultado sería falsamente bueno |
| ¿Por qué no se imputan nulos? | Solo falta el objetivo de clasificación en la última hora de cada episodio. Esas filas se quitan |
| ¿Qué hace v2? | Predice la temperatura de cada zona, prueba 225 combinaciones por climatizadora y aplica la más barata que mantiene el confort |
| ¿Por qué un modelo lineal en v2, si el bosque acierta más? | La diferencia es de 0,004 °C. El lineal se entiende y cabe en 21 números |
| ¿Por qué se descartó v3? | Mejoraba en los edificios conocidos y no en los nuevos. El criterio se había fijado antes de medir |
| ¿Es aprendizaje por refuerzo? | El problema original lo es. Lo tratamos con modelos supervisados, y en v3 estimamos el valor de cada acción con Montecarlo |
| ¿Funcionaría en un edificio real? | No directamente. Todo es simulado y habría que ajustar el modelo y hacer un piloto |
| ¿Cuál es el mayor límite? | El modelo aprende del mismo simulador con el que se mide. Además, con frío extremo algunas zonas siguen frías al abrir |

---

## 11. Dónde está cada cosa

| Carpeta | Contenido |
|---|---|
| `notebooks/` | El análisis, por orden. Aquí van el 08 y el 09 |
| `data/sample/` | Muestras para entrenar y evaluar. Qué es cada una: [ENTREGA_COMPANEROS](ENTREGA_COMPANEROS.md) |
| `src/sbue/` | Nuestro código: variables, modelo térmico y políticas |
| `models/` | Modelos entrenados |
| `results/` | Métricas, figuras y registro de cada bloque de simulaciones |
| `experimentos/` | Una ficha por experimento |
| `entrega/` | Notebook de entrega y borradores del PDF |
| `docs/` | Guías, decisiones y políticas |
| `scripts/` | Simulaciones y tablas. No hacen falta para P4 ni P5 |
| `smart_buildings/` | Kit oficial. **No se modifica** |

**Palabras que aparecen mucho:** *zona*, parte del edificio con su propio sensor; *climatizadora* (AHU), máquina que enfría y mueve el aire de varias zonas; *banda*, temperaturas
cómodas, de 21 a 24 °C en horario de trabajo; *escenario*, un edificio en una ciudad; *episodio*, un escenario simulado 30 días con una política.

¿Dudas con los datos o la instalación? Borja. Manda el error completo, tu sistema operativo y el comando que has usado.
