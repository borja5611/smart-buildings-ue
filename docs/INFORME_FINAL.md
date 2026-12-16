# Guía para terminar la Actividad 2 con la mejor nota

*Machine Learning*, Universidad Europea · 16/12/2026 · **Entrega en Canvas: martes 22/12/2026**

**En una frase:** los datos, el análisis y el control de los edificios están terminados y comprobados; faltan los modelos de predicción, la evaluación final, las
conclusiones y el PDF.

| Si eres… | Lee | Tu fecha |
|---|---|---|
| Persona 3: políticas y calidad | Apartados 4, 5 y 8 | Domingo 20 y lunes 21 |
| Persona 4: modelos y optimización | Apartados 4, 6 y 8 | **Domingo 20** |
| Persona 5: evaluación, conclusiones y PDF | Apartados 4, 7, 8 y 9 | **Lunes 21** |

**Mañana, jueves 17, los tres:** aceptar la invitación de GitHub, instalar el proyecto (apartado 4) y avisar si algo falla.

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
| Muestras listas para entrenar | [data/sample](../data/sample/) y [data/ampliado](../data/ampliado/) |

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

## 3. Qué recibís

**Con clonar el repositorio tenéis todo lo necesario para terminar.** Los zip son una alternativa.

| Qué | Dónde está | Para qué |
|---|---|---|
| Código, notebooks, resultados y borradores | Repositorio | Todo |
| Muestras para entrenar y evaluar (53 MB) | Repositorio, `data/sample/` | Personas 4 y 5 |
| Muestras grandes: 1,5 millones de filas (76 MB) | Repositorio, `data/ampliado/` | Persona 4, para el modelo final |
| `1_proyecto.zip` | WhatsApp | Lo mismo que el repositorio, para quien no pueda usar GitHub |
| `2_dataset_completo_parte1.zip` y `parte2.zip` (2,9 GB) | WhatsApp o Borja | Opcional: 154 millones de filas. Ningún apartado las necesita |

Los datos en bruto del simulador (14 GB) se quedan en el PC de Borja.

---

## 4. Cargar el proyecto en tu ordenador

**Necesitas Python 3.12 exactamente** (con 3.13 no funciona), git y unos 3 GB de disco. No hace falta GPU. Se tarda unos 10 minutos.

### Paso 1. Entrar en el repositorio

1. Crea una cuenta en [github.com](https://github.com) si no tienes y pásale a Borja tu **nombre de usuario**.
2. Acepta la invitación que te llega por correo. Mientras no la aceptes, el enlace da error 404: el repositorio es privado.
3. La primera vez que uses git en ese ordenador, di quién eres. Usa el correo de tu cuenta de GitHub para que tus cambios salgan a tu nombre:

```
git config --global user.name "Tu Nombre"
git config --global user.email "tu-correo-de-github"
```

### Paso 2. Descargar

```
git clone https://github.com/borja5611/smart-buildings-ue.git
cd smart-buildings-ue
```

Si git pide iniciar sesión, se abre el navegador: entra con tu cuenta. Evita rutas muy largas o sincronizadas con OneDrive.

**Sin GitHub:** descomprime `1_proyecto.zip` y abre una terminal dentro de la carpeta `smart-buildings-ue`.

### Paso 3. Instalar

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

### Paso 4. Comprobar

```powershell
.venv\Scripts\python -m pytest -m "not sim" -q
```

En macOS y Linux, `.venv/bin/python`. **Debe terminar sin ningún `failed`.** Es normal que salgan 8 `skipped`: necesitan los datos en bruto. Si algo falla, mira la tabla de errores de [INSTALL](INSTALL.md).

### Paso 5. Abrir los notebooks

- **Con Jupyter:** `.venv\Scripts\python -m jupyterlab`
- **Con VS Code:** abre la carpeta del proyecto y elige el kernel **Python (sbue)**.

Los notebooks 00 a 07 ya están guardados con sus resultados. **Léelos, pero no los vuelvas a ejecutar:** sin el dataset completo, algunos usan una muestra de un solo día y
sobrescriben las figuras buenas. Si te pasa, recupéralas con `git restore results notebooks`, que deshace los cambios sin guardar de esas dos carpetas.

### Paso 6. Trabajar sin pisarse

Todo está en `main`. Cada persona sale de ahí con **su rama**:

| Persona | Rama | Ficheros que edita |
|---|---|---|
| 3 | `p3-politicas` | `entrega/informe/05_resultados_control.md` |
| 4 | `p4-modelos` | `notebooks/08_modelos.ipynb`, `models/`, `entrega/informe/04_modelos.md` |
| 5 | `p5-evaluacion` | `notebooks/09_evaluacion.ipynb`, `entrega/informe/05_evaluacion.md`, `06_conclusiones.md` y el PDF |

```
git switch main
git pull
git switch -c p4-modelos
```

Cada vez que termines algo, guárdalo y súbelo. Pon ficheros concretos, no `git add .`:

```
git add notebooks/08_modelos.ipynb
git commit -m "Compara tres modelos de regresión"
git push -u origin p4-modelos
```

Cuando esté listo, en la web de GitHub: *Pull requests → New pull request*, de tu rama hacia `main`. Otra persona lo lee y lo une. **Cada notebook lo edita una sola persona.**

**Subid cada uno vuestro trabajo desde vuestra cuenta.** El enunciado pide que todos contribuyan y que se vea el reparto; el historial de git lo demuestra.

---

## 5. Persona 3 · Políticas y calidad del trabajo

La parte técnica de P3 está terminada. Estas tareas son una propuesta para que la persona 3 tenga un papel propio en la entrega.

| Día | Tarea | Terminada cuando… |
|---|---|---|
| Jueves y viernes | **1. Dominar las políticas.** Leer [v1](POLITICA_V1_RESUMEN.md), [v2](POLITICA_V2_RESUMEN.md), el [informe de v3](v3/INFORME_V3.md) y los notebooks 06 y 07 | Puedes explicar las tres en dos minutos, sin leer |
| Sábado | **2. Escribir los resultados de control para el PDF**, media página | El texto dice qué gana, cuánto, con qué intervalo y qué límites tiene |
| Domingo | **3. Revisar el notebook 08** con la lista del apartado 8 | Cada punto está comprobado y los fallos, corregidos |
| Lunes | **4. Probar la entrega desde cero:** clonar en otra carpeta o equipo y seguir el apartado 4 | Funciona sin ayuda |
| Lunes | **5. Preparar la defensa** con las preguntas del apartado 11 | Todo el equipo las sabe responder |

### Tarea 2: qué debe contar

1. **Una tabla** con v2, v1 y `pid_water` en los 30 escenarios del kit, en el edificio de test y en los 36 nuevos. Las cifras, con su intervalo del 95 %, están en
   [comparacion_pareada.csv](../results/metrics/comparacion_pareada.csv).
2. **Dos figuras:** [07_resumen](../results/figures/07_resumen.png) y [07_v1_v2_zona](../results/figures/07_v1_v2_zona.png).
3. **Por qué gana v2:** cuenta con el retardo del sensor. Por eso no oscila y gasta cerca de un tercio.
4. **Lo que no salió:** v1 no supera a `pid_water` de forma concluyente (el intervalo va de −0,019 a +0,008 y contiene el cero), y v3 se descartó porque no mejoraba en edificios nuevos.
5. **Límites:** con frío extremo no llega a tiempo, y todo es simulado.

**Frase útil:** «v2 reduce la puntuación media de 0,0579 a 0,0077 frente a la mejor referencia; la diferencia es de −0,050, con un intervalo del 95 % de −0,069 a −0,036».

---

## 6. Persona 4 · Modelos y optimización (rúbrica d y e) · domingo 20/12

**Entregas:** `notebooks/08_modelos.ipynb`, los modelos finales en `models/` y el borrador `entrega/informe/04_modelos.md` (2 o 3 páginas).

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

df = pd.read_parquet(ROOT / "data/sample/p4_trainval.parquet")
X, y_reg, y_cls, grupos, info = construir_features(df)
cv = GroupKFold(n_splits=5)                               # deja fuera un edificio cada vez

con_dato = y_cls.notna()                                  # para clasificar, quita los nulos
Xc, yc, gc = X[con_dato], y_cls[con_dato].astype(int), grupos[con_dato]

def medir(nombre, modelo, X, y, grupos, metricas):
    """Media, desviación y valor de entrenamiento de cada métrica en los cinco edificios."""
    r = cross_validate(modelo, X, y, groups=grupos, cv=cv, scoring=metricas, return_train_score=True)
    fila = {"modelo": nombre}
    for m in metricas:
        signo = -1 if m.startswith("neg_") else 1
        fila[m] = signo * r[f"test_{m}"].mean()
        fila[m + "_desv"] = r[f"test_{m}"].std()
        fila[m + "_train"] = signo * r[f"train_{m}"].mean()
    return fila

REG = ("neg_mean_absolute_error", "neg_root_mean_squared_error", "r2")
CLS = ("accuracy", "f1", "roc_auc")
medir("ridge", make_pipeline(make_preprocessor(X.columns), Ridge()), X, y_reg, grupos, REG)
```

Debe dar un MAE de 0,122 y un R² de 0,985.

### Qué resultados son normales

Validación cruzada dejando fuera un edificio, con `p4_trainval.parquet`. **Sirve para saber si vais bien; calculad vuestras propias cifras.**

| Regresión, `dT_next` | MAE en validación | MAE en entrenamiento | R² |
|---|---|---|---|
| Suponer que nada cambia | 0,73 °C | — | — |
| *Ridge* | 0,122 ± 0,022 | 0,113 | 0,985 |
| `HistGradientBoosting`, sin ajustar | 0,058 ± 0,014 | 0,050 | 0,995 |
| Bosque aleatorio (100 árboles, hojas de 5 filas) | 0,042 ± 0,012 | **0,021** | 0,997 |
| `HistGradientBoosting`, ajustado con 20 pruebas | 0,044 | — | — |

| Clasificación, `out_of_band_next_1h` | Acierto | F1 | Área ROC |
|---|---|---|---|
| Decir siempre «sí» | 0,55 | 0,71 | 0,50 |
| Suponer que seguirá como está ahora | 0,86 | 0,86 | — |
| Regresión logística | 0,795 | 0,804 | 0,863 |
| `HistGradientBoosting`, sin ajustar | 0,975 | 0,978 | 0,997 |
| Bosque aleatorio (100 árboles, hojas de 5 filas) | 0,976 | 0,978 | 0,997 |

**Tres cosas que comentar en el informe:** la regresión logística acierta menos que suponer que nada cambia, porque la relación no es lineal; el bosque tiene el doble de error en validación que en
entrenamiento, señal de sobreajuste, aunque sigue siendo el mejor; y en clasificación los dos modelos de árboles empatan.

### Paso a paso

**1. Referencia sencilla.** Antes de ningún modelo, mide qué pasa si supones que nada cambia (regresión) y que la zona seguirá como está ahora (clasificación). Todo modelo se compara con eso.

**2. Al menos tres modelos por objetivo,** con las mismas particiones y métricas. Propuesta: lineal (*ridge* o logística), bosque aleatorio e `HistGradientBoosting`. En el texto,
una frase por modelo: por qué puede encajar y qué desventaja tiene.

**3. Ajuste de hiperparámetros.** Fija la rejilla **antes** de mirar resultados y explica cada parámetro:

```python
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import RandomizedSearchCV

rejilla = {"learning_rate": [0.03, 0.05, 0.1, 0.2],       # cuánto corrige cada árbol
           "max_leaf_nodes": [15, 31, 63, 127],           # complejidad de cada árbol
           "min_samples_leaf": [20, 50, 100, 200],        # más alto, menos sobreajuste
           "l2_regularization": [0, 0.1, 1, 10],
           "max_iter": [200, 400]}
busqueda = RandomizedSearchCV(HistGradientBoostingRegressor(random_state=42), rejilla, n_iter=20, cv=cv,
                              scoring="neg_mean_absolute_error", return_train_score=True, random_state=42, n_jobs=2)
busqueda.fit(X, y_reg, groups=grupos)                     # sin groups=, falla
```

Tarda unos 3 minutos en el PC de Borja y bastante más en un portátil. Si se alarga, baja `n_iter` a 10. En nuestra prueba el MAE baja de 0,058 a 0,044, y el mejor `max_leaf_nodes` es 127, **el
mayor de la rejilla**: eso indica que conviene ampliarla hacia arriba y volver a mirar el sobreajuste.

**4. Sobreajuste.** Pon el error de entrenamiento junto al de validación. Si el primero es mucho menor, dilo y prueba con árboles más sencillos. Añade una curva: error frente a
`max_leaf_nodes`.

**5. Media ± desviación** de los cinco edificios, y qué edificio sale peor.

**6. Dos experimentos que suben nota,** porque responden a preguntas propias:
- **¿Importa el retardo del sensor?** El mismo modelo con y sin `aire_prev_c`, `aire_prev2_c`, `caudal_prev_w_k` y `superficie_m2`. En nuestra prueba, sin ellas la *ridge* pasa de 0,12 a 0,48 °C y el *gradient boosting*, de 0,058 a 0,21.
- **¿Vale para edificios nuevos?** Entrena con los 5 del kit y prueba en los 6 de `p4_edificios_nuevos.parquet`. En nuestra prueba, MAE de 0,027 °C frente a 0,27 de suponer que nada cambia.

**7. Qué variables pesan más,** con `permutation_importance` sobre un edificio que el modelo no haya visto. Comprueba que tienen sentido físico. En nuestra prueba mandan `aire_prev_c`, `aire_prev2_c` y `dT_prev`: el aire que se envió en los pasos anteriores y la inercia de la zona.

**8. Elegir y guardar.** Un modelo final por objetivo, con su motivo. Si dos empatan, el más sencillo. Puedes entrenarlo con `data/ampliado/`, pero no mezcles esas muestras con las pequeñas: comparten filas.

```python
import joblib
(ROOT / "models").mkdir(exist_ok=True)
joblib.dump(busqueda.best_estimator_, ROOT / "models/p4_regresion.joblib")
```

Cada fichero debe ocupar menos de 50 MB. Los bosques aleatorios pueden pasarse: usa `compress=3` o menos árboles.

### Figuras que conviene incluir

- Barras con el error de cada modelo y su desviación, junto a la referencia.
- Entrenamiento frente a validación.
- Las 10 variables más importantes.

### Terminado cuando…

- [ ] El notebook se ejecuta de principio a fin sin errores, con el kernel recién reiniciado.
- [ ] Las tablas están en `results/metrics/` y las figuras, en `results/figures/`, con nombres que empiezan por `08_modelos`.
- [ ] Hay una ficha por experimento, con la [plantilla](../experimentos/EXP-000_plantilla.md).
- [ ] La persona 5 puede cargar los dos modelos.
- [ ] No has abierto ningún fichero `p5_…`.

---

## 7. Persona 5 · Evaluación, conclusiones y PDF (rúbrica f y g) · lunes 21/12

**Entregas:** `notebooks/09_evaluacion.ipynb`, los apartados f y g y el PDF completo.

**No esperes a la persona 4.** Puedes hacer ya los grupos de zonas, las anomalías y los apartados 1 a 3 del PDF.

### Paso a paso

**1. Agrupar las zonas (no supervisado).** Combinar modelos supervisados y no supervisados es «opcional pero valorado» en el enunciado.

```python
import sys; from pathlib import Path
ROOT = Path.cwd() if (Path.cwd() / "src").exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

zonas = pd.read_parquet(ROOT / "data/sample/firma_termica.parquet")
columnas = ["passive_drift_c_per_h", "passive_coupling", "drift_std"]
entreno = zonas[zonas["split"] == "trainval"]             # 287 zonas: sin el edificio de test
escala = StandardScaler().fit(entreno[columnas])
Z = escala.transform(entreno[columnas])
for k in range(2, 9):
    km = KMeans(k, n_init=10, random_state=42).fit(Z)
    print(k, round(km.inertia_, 1), round(silhouette_score(Z, km.labels_), 3))
```

La silueta sale de 0,38 a 0,45, con el máximo en 2 grupos: **los grupos existen, pero no están muy separados.** Decid esto tal cual, elegid un número y explicad qué es cada grupo con la
media de sus tres variables: cuánto deriva la zona sin climatizar, cuánto la afecta el exterior y cuánto varía.

**2. Anomalías.** `IsolationForest(contamination=0.03, random_state=42)` sobre los mismos datos marca 9 zonas. La mayoría son de `building_train_2`. Comentad dos o tres.

**3. ¿Ayuda el grupo a predecir?** Añadid el grupo como variable y repetid la validación de la persona 4. En nuestra prueba, con 3 grupos, **no mejora** (MAE de 0,058 °C con y sin él). Es un resultado válido: la
superficie ya da esa información.

**Cuidado:** la firma térmica se obtuvo simulando los edificios apagados. En un edificio nuevo no se tendría; decidlo en el informe.

**4. Evaluación final, una sola vez.** Con los modelos ya cerrados, en `p5_test.parquet` y en `p5_edificios_nuevos.parquet`. El código se escribe y se prueba **antes** con
`p4_edificios_nuevos.parquet`; después solo se cambia el nombre del fichero.

```python
import joblib
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sbue.features import construir_features

modelo = joblib.load(ROOT / "models/p4_regresion.joblib")
X, y, y_cls, edificio, info = construir_features(pd.read_parquet(ROOT / "data/sample/p4_edificios_nuevos.parquet"))
pred = modelo.predict(X)
print(mean_absolute_error(y, pred), root_mean_squared_error(y, pred), r2_score(y, pred))
print("Suponer que nada cambia:", y.abs().mean())
```

| Objetivo | Métricas | Figuras |
|---|---|---|
| Regresión | MAE, RMSE y R² | Predicho frente a real; error por ciudad |
| Clasificación | Precisión, *recall*, F1 y área ROC | Matriz de confusión y curva ROC |

Siempre junto a la referencia sencilla. En los edificios nuevos los cambios son más suaves: un error más bajo no significa que el modelo sea mejor.

**5. Dónde falla, que es lo que más se valora.** Error por política, por ciudad, con la climatizadora en marcha o parada y en los cambios bruscos (más de 5 °C). Para cada fallo, una posible causa.
En clasificación, qué error es peor: no avisar de una zona que se va a salir, o avisar de más.

**6. Conclusiones.** Tres bloques, los que pide el enunciado: qué ha funcionado y qué no, límites y siguientes pasos. Con cifras.

**7. El PDF,** siguiendo el apartado 9.

### Terminado cuando…

- [ ] El notebook 09 se ejecuta de principio a fin sin errores.
- [ ] El test se ha usado una vez y nadie ha cambiado un modelo después.
- [ ] Cada métrica tiene al lado la de la referencia.
- [ ] Hay un análisis de errores con al menos dos cortes distintos.
- [ ] El PDF tiene de 8 a 12 páginas, sin código y con el enlace al repositorio.

---

## 8. Cómo llegar al 10

Nadie puede garantizar una nota. Esto es lo que pide el enunciado, cómo vamos y qué separa un trabajo correcto de uno excelente.

| Apartado | Estado | Correcto | Excelente |
|---|---|---|---|
| a) Problema | Hecho | Dice qué se predice | Una página que entiende alguien ajeno, con suposiciones y riesgos |
| b) Análisis | Hecho | Gráficas y estadísticas | 3 o 4 figuras, cada una con su conclusión, y las hipótesis que se cumplieron y las que no |
| c) Preprocesamiento | Hecho | Escalado y limpieza | Cada decisión justificada en una línea |
| **d) Modelos** | **Falta** | Un modelo entrenado | Tres o más por objetivo, en igualdad de condiciones, con referencia sencilla y motivo de cada uno |
| **e) Optimización** | **Falta** | Una búsqueda de hiperparámetros | Rejilla explicada, validación por edificio, sobreajuste medido y desviación entre edificios |
| **f) Evaluación** | **Falta la de los modelos** | Métricas en test | Test usado una vez, varias métricas y análisis de dónde y por qué falla |
| **g) Conclusiones** | **Falta** | Un resumen | Responde al problema con cifras, reconoce límites y propone mejoras concretas |
| **PDF** | **Falta** | Completo | Claro, sin código, bien editado y con cifras que coinciden con los notebooks |

### Lo que el enunciado marca como «valorado»

| Extra | Cómo lo cubrimos |
|---|---|
| Comparar varios modelos | Notebook 08 |
| Combinar supervisado y no supervisado | Notebook 09: el grupo de cada zona como variable del modelo |
| Participar en el reto | Se decidió no hacerlo ([motivo](REGISTRO_FECHAS.md)). Explicad en la introducción el esfuerzo equivalente: dataset propio, 14 edificios y tres políticas |

### Errores que bajan la nota

| Error | Cómo evitarlo |
|---|---|
| Partir los datos al azar | `GroupKFold` por edificio, siempre |
| Mirar el test y volver a ajustar | Los ficheros `p5_…` se abren una vez, al final |
| Escalar antes de partir | El escalado, dentro del `Pipeline` |
| Dar solo el R² o solo el acierto | Varias métricas y la referencia al lado |
| Figuras sin comentar | Una frase por figura: qué se ve y qué significa |
| Esconder lo que no funcionó | Contarlo. v1 no es concluyente y v3 se descartó: dan credibilidad |
| Cifras distintas en el PDF y en el notebook | Copiarlas al final, con todo cerrado |

### Lista para revisar antes de entregar

**Que no haya trampas sin querer**
- [ ] Ningún modelo se ha elegido ni ajustado mirando los ficheros `p5_…`.
- [ ] Toda la validación usa `GroupKFold` por edificio.
- [ ] El escalado está dentro del `Pipeline`.
- [ ] Ninguna variable es el nombre del edificio, la ciudad, la política o un dato del futuro. `construir_features` ya las quita.

**Que se pueda repetir**
- [ ] Semilla 42 en todo.
- [ ] Los notebooks 08 y 09 se ejecutan enteros, en orden, con el kernel recién reiniciado.
- [ ] Si se usa una librería nueva, está en `requirements.txt`.

**Que esté completo**
- [ ] Nombres y apellidos en el [README](../README.md) y en [07_reparto_tareas](../entrega/informe/07_reparto_tareas.md).
- [ ] El reparto de tareas y la forma de trabajo describen lo que se hizo **de verdad**.
- [ ] El README enlaza los notebooks 08 y 09 y sus resultados.
- [ ] Las ramas de las personas 3, 4 y 5 están unidas a `main`.
- [ ] **Esta guía se quita del repositorio** (`docs/INFORME_FINAL.md` y sus enlaces): es para el equipo, no para quien corrige.
- [ ] El repositorio es **público**, comprobado desde una ventana de incógnito.
- [ ] El enlace al repositorio está dentro del PDF.

---

## 9. El PDF, página a página

De 8 a 12 páginas, sin código. Los siete apartados del enunciado, en este orden. Los borradores son más largos de lo que cabe: **hay que recortarlos**. El detalle ya está en los notebooks, y el PDF los cita.

| Apartado | Páginas | Quién | Qué debe quedar claro | Figuras o tablas | Punto de partida |
|---|---|---|---|---|---|
| 1. Introducción | 1 | 5 | Qué problema es, por qué importa y qué se predice | Tabla de referencias | [01](../entrega/informe/01_introduccion.md) |
| 2. Dataset | 1 | 5 | De dónde sale, cuánto hay y cómo se parte | Tabla de particiones | [02](../entrega/informe/02_dataset.md) |
| 3. Metodología | 2 | 5 | Qué enseñó el análisis, cómo se preparan los datos y cómo funciona v2 | [04_dT_next](../results/figures/04_dT_next.png), [04_correlaciones](../results/figures/04_correlaciones.png) | [03](../entrega/informe/03_metodologia_p1_p2_p3.md) |
| 4. Modelos | 2–3 | 4 | Por qué cada modelo, cómo se ajustó y cuál se elige | Comparación, sobreajuste y variables | Notebook 08 |
| 5. Resultados | 2–3 | 5 y 3 | Cuánto aciertan en edificios nuevos y dónde fallan; qué consigue v2 | Matriz de confusión, ROC, predicho frente a real, [07_resumen](../results/figures/07_resumen.png) | Notebooks 09 y 07 |
| 6. Conclusiones | 1 | 5, con todos | Qué funcionó, qué no, límites y siguientes pasos | — | — |
| 7. Reparto | ½ | Todos | Qué hizo cada persona | Tabla | [07](../entrega/informe/07_reparto_tareas.md) |

**Portada:** título, asignatura, nombres y apellidos, fecha y enlace al repositorio.

**El hilo que debe recorrer el PDF:** climatizar cuesta mucho → hace falta saber qué le pasará a cada zona → generamos los datos → el análisis descubre que el sensor va retrasado → con eso,
los modelos aciertan → y un modelo así, dentro de v2, baja la puntuación de 0,0579 a 0,0077.

**Antes de exportarlo:** cada figura se lee en blanco y negro, tiene unidades y está numerada y citada en el texto. Una persona que no lo haya escrito lo lee entero en voz alta.

---

## 10. Calendario

| Día | Persona 3 | Persona 4 | Persona 5 | Borja |
|---|---|---|---|---|
| **Jueves 17** | Instalar. Leer v1 y v2 | Instalar. Ejecutar el ejemplo | Instalar. Elegir plantilla del PDF | Invitaciones y dudas |
| Viernes 18 | Leer v3 y los notebooks 06 y 07 | Referencias y tres modelos por objetivo | Grupos y anomalías | Dudas de datos |
| Sábado 19 | Resultados de control | Ajuste y sobreajuste | Apartados 1 a 3 del PDF. Código de evaluación probado | Revisar 1 a 3 |
| **Domingo 20** | Revisar el notebook 08 | Experimentos, modelos guardados y borrador | ¿Ayuda el grupo? | Unir `p4-modelos` |
| **Lunes 21** | Prueba desde cero y defensa | Corregir. Leer el PDF | Evaluación final, conclusiones y PDF | Leer el PDF |
| **Martes 22** | Repositorio público, comprobación final y Canvas, **por la mañana** | | | |

**Si vais tarde, recortad por este orden:** entrenar con las muestras grandes, las anomalías, el experimento de edificios nuevos. **No recortéis nunca** la validación por edificio, la referencia
sencilla, el análisis de errores ni la lectura final del PDF.

---

## 11. Preguntas que os pueden hacer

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

## 12. Dónde está cada cosa

| Carpeta | Contenido |
|---|---|
| `notebooks/` | El análisis, por orden. Aquí van el 08 y el 09 |
| `data/sample/` y `data/ampliado/` | Muestras para entrenar y evaluar. Qué es cada una: [ENTREGA_COMPANEROS](ENTREGA_COMPANEROS.md) |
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
