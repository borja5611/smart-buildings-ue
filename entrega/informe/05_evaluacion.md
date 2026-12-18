# 5. Evaluación de los modelos y análisis no supervisado

> Versión larga de los apartados 5.1 a 5.3 del informe. Todo sale del [notebook 09](../../notebooks/09_evaluacion.ipynb); las cifras están en
> `results/metrics/09_*` y se copian aquí desde `results/metrics/informe_numeros.json`. Los resultados de control están en
> [05_resultados_control.md](05_resultados_control.md).

## 5.1 Grupos de zonas

Cada zona tiene una **firma térmica**: tres medidas tomadas con el edificio apagado durante un mes.

| Medida | Qué dice |
|---|---|
| Cambio sin climatizar (°C por hora) | Cuánto cambia la temperatura de la zona por sí sola |
| Arrastre del exterior | Cuánto sigue la zona a la temperatura de fuera |
| Variación del cambio (°C) | Cuánto varía ese cambio de un momento a otro |

Con la firma estandarizada se agrupan con K-means las 287 zonas de los edificios de desarrollo. El número de grupos se elige por la
silueta, con la regla fijada de antemano (D61): la más alta es 0,45, con 2 grupos; con tres es 0,40
(`09_clusters_k.csv`).

| Grupo | Zonas | Cambio sin climatizar (°C/h) | Arrastre del exterior | Variación (°C) |
|---|---|---|---|---|
| Más expuestas | 122 | −0,19 | 0,003 | 0,04 |
| Más protegidas | 165 | −0,11 | 0,002 | 0,03 |

Dos lecturas:

- **Hay grupos, pero poco separados.** Una silueta de 0,45 es moderada. Las zonas forman más bien un continuo, de más protegidas a más
  expuestas.
- **La frontera depende del método.** El agrupamiento jerárquico de Ward, que funciona de otra manera, coincide con K-means solo en parte: índice de
  Rand ajustado de 0,33 (1 sería coincidencia total y 0, la del azar).

![Grupos de zonas: silueta según el número de grupos y firma térmica de cada zona](../../results/figures/09_clusters.png)

## 5.2 Zonas anómalas

Un *isolation forest* ajustado sobre la misma firma marca 9 zonas, 7 de ellas en `building_train_2`
(`09_anomalias.csv`). Destacan por lo mismo: el exterior las arrastra 4,3 veces más que a una zona normal. Su tamaño no las
distingue.

**¿Predice peor el modelo en ellas?** Sí. Con las predicciones hechas fuera de pliegue en el notebook 08, el error en las zonas anómalas es de
0,078 °C (intervalo del 95 %: de 0,056 a 0,109), frente a 0,039 °C en las normales
(de 0,036 a 0,041). Los intervalos no se solapan (`09_anomalias_error.csv`). Detectarlas sirve para saber dónde fiarse menos del modelo.

![Error del modelo en las zonas normales y en las anómalas](../../results/figures/09_anomalias.png)

## 5.3 ¿Ayuda el grupo a predecir?

Es la prueba que une el aprendizaje no supervisado con el supervisado. Se añade el grupo como variable del modelo de regresión. Para no filtrar
información, el agrupamiento se recalcula dentro de cada pliegue, solo con los edificios de entrenamiento (`09_cluster_como_variable.csv`).

| Variables | MAE de validación (°C) | Cambio |
|---|---|---|
| Las del modelo | 0,0413 | — |
| Más el grupo de la zona | 0,0418 | +1,2 % |
| Más la firma sin agrupar | 0,0456 | +10,3 % |

**No ayuda.** Con el grupo, el error casi no cambia; con la firma entera, empeora. La desviación entre edificios es del 25 %, así que
ninguna de las dos diferencias es una mejora. Lo más probable es que la información útil de la firma ya esté en las variables del modelo, como la
superficie de la zona y el aire recibido en los pasos anteriores. Además, la firma exige simular el edificio apagado durante un mes, y en un edificio
real nuevo no se tendría. **Los modelos finales no usan ni el grupo ni la firma** (D57).

## 5.4 Deriva en los edificios nuevos

Antes de abrir el test se compara la distribución de las diez variables que más pesan entre los edificios del kit y los nuevos de desarrollo
(`09_deriva.csv`). La que más cambia es la superficie de la zona (estadístico KS de 0,57): los edificios nuevos tienen zonas más grandes.
8 de las 10 superan un KS de 0,1. Aun así, el modelo mejora con claridad a la referencia en esos edificios, porque sus
variables describen la física de la zona y no la identidad del edificio. Es un aviso para vigilar si el modelo se usara en edificios muy distintos.

![Cambio de cada variable en los edificios nuevos](../../results/figures/09_deriva.png)

## 5.5 Evaluación final en el test

**Protocolo.** Los modelos, el umbral y las decisiones D51 a D61 se cerraron antes. El notebook guarda entonces la huella (sha256) de los cuatro
modelos en `09_sello.json` y solo después lee los ficheros de test. Si un modelo cambiara, el notebook se detendría al repetirlo. Con el test no se eligió ni se ajustó nada. Un test automático
comprueba que ningún otro código lee esos ficheros.

**Cuatro casos**, para saber qué cuesta más:

| Caso | Qué contiene |
|---|---|
| Edificio de test del kit | `building_train_7`, que nunca se usó, con los climas del kit |
| Edificio y clima nuevos | Dos edificios generados que no estaban en el desarrollo, en Minneapolis |
| Edificio nuevo, clima conocido | Esos dos edificios, con climas del kit |
| Edificio conocido, clima nuevo | Dos edificios del kit que sí se usaron en el desarrollo, en Minneapolis |

**Regresión** (`09_test_regresion.csv`):

| Caso | Filas | MAE nada cambia | MAE modelo final | Veces mejor | MAE solo kit | R² |
|---|---|---|---|---|---|---|
| Edificio de test del kit | 100.000 | 0,854 | **0,052** | 16,3 | 0,052 | 0,997 |
| Edificio y clima nuevos | 29.586 | 0,244 | **0,028** | 8,7 | 0,033 | 0,981 |
| Edificio nuevo, clima conocido | 29.586 | 0,319 | **0,034** | 9,4 | 0,040 | 0,983 |
| Edificio conocido, clima nuevo | 20.828 | 0,434 | **0,040** | 10,8 | 0,039 | 0,990 |

- **El modelo mantiene la ventaja.** En el edificio de test falla 0,052 °C, 16 veces menos que suponer
  que nada cambia. En la validación por edificio fallaba 0,041 ± 0,010 °C, y entre 0,025 y
  0,055 °C según el edificio: el test sale peor que la media, pero dentro de ese rango.
- **Los errores de distintos casos no se comparan entre sí.** En los edificios nuevos la temperatura cambia menos (la referencia falla
  0,244 °C y no 0,854), así que un error más bajo no significa que el modelo sea mejor allí. Lo
  comparable es cuántas veces mejora a la referencia: unas 16 en el edificio de test y unas 9 con
  edificio y clima nuevos. **Fuera del kit la mejora es menor, aunque sigue siendo grande.**
- **Un clima nuevo no añade una dificultad apreciable.** Con edificios nuevos, el modelo mejora a la referencia 9,4 veces
  con clima conocido y 8,7 con el clima nuevo.
- **Ver más edificios ayuda solo donde el edificio es distinto.** El modelo secundario, entrenado solo con los cinco edificios del kit, falla
  0,052 °C en el edificio de test, igual que el final. En el test ampliado falla 0,037 °C y el final,
  0,033 °C (−10 %).

**Clasificación**, con el umbral 0,17 (`09_test_clasificacion.csv`):

| Caso | F1 persistencia | F1 modelo final | Precisión | *Recall* | Área ROC | Sin aviso | Sin aviso con 0,50 |
|---|---|---|---|---|---|---|---|
| Edificio de test del kit | 0,852 | **0,976** | 0,966 | 0,986 | 0,997 | 809 | 1.421 |
| Edificio y clima nuevos | 0,875 | **0,976** | 0,963 | 0,990 | 0,998 | 148 | 277 |
| Edificio nuevo, clima conocido | 0,868 | **0,977** | 0,964 | 0,989 | 0,998 | 171 | 329 |
| Edificio conocido, clima nuevo | 0,791 | **0,966** | 0,946 | 0,987 | 0,998 | 124 | 236 |

El clasificador supera a la persistencia en los cuatro casos, con un área ROC de 0,997 o más. El umbral bajo hace lo que se
buscaba: en el edificio de test deja sin aviso 809 salidas de la banda en lugar de 1.421, a cambio
de 1.972 avisos de sobra en lugar de 902.

![Regresión en el test: predicho frente a real, y error por caso y por tamaño del cambio](../../results/figures/09_eval_regresion.png)

![Clasificación en el test: matriz de confusión y curvas ROC](../../results/figures/09_eval_clasificacion.png)

## 5.6 Dónde falla y por qué

El error de regresión del test se parte por varios criterios, siempre junto a la referencia (`09_errores_cortes.csv`).

| Corte | Qué se ve | Causa probable |
|---|---|---|
| **Tamaño del cambio** | Donde la temperatura cambia menos de 0,1 °C, el modelo falla 0,007 °C; donde cambia más de 5 °C, 0,298 °C. Estas filas son el 3,0 % y acumulan el 20 % del error | Los saltos los provocan los equipos al arrancar o al cambiar de golpe. Son pocos y los más difíciles; aun así, ahí el modelo mejora 29 veces a la referencia |
| **Política que generó los datos** | La más difícil es `bang_bang` (0,082 °C), seguida de `fixed_setpoint` (0,077 °C); la más fácil, `all_off` (0,005 °C) | El error sigue al tamaño de los cambios que provoca cada política: 2,47 °C de media por paso con la primera y 0,02 °C con el edificio apagado |
| **Climatizadora** | En marcha, 0,070 °C; parada, 0,021 °C | Parada, la zona solo deriva despacio. En marcha recibe aire a otra temperatura y la respuesta depende de la compuerta, del caudal y del recalentamiento |
| **Ciudad** | De 0,033 °C en Minneapolis a 0,057 °C en Fairbanks. En veces sobre la referencia, de 10 (Minneapolis) a 18 (Singapur) | Cada ciudad se simuló con edificios y políticas distintos: este corte mezcla el clima con el edificio y no permite culpar solo al clima |

![Error por política y por ciudad](../../results/figures/09_errores.png)

**Clasificación.** Quedan sin aviso 1.252 de las 97.338 situaciones en que una zona acaba saliendo de su banda
(1,3 %); con el umbral 0,50 habrían sido 2.263. El 99 % de esos fallos son zonas que **ahora están
dentro de la banda**: es el caso difícil, porque hay que anticipar un cambio y no solo constatar un estado. De ellas se escapa el
5,1 %. La persistencia, por definición, no avisa de ninguna (`09_errores_clasificacion.csv`).

**Peores zonas.** Las cinco zonas del test con más error están en tres edificios (`09_peores_zonas.csv`). De las 3 que
tienen firma térmica, 2 son anómalas para el detector del apartado 5.2, que se ajustó sin ver el test. En las cinco la
temperatura cambia mucho más que en la zona mediana: el error acompaña al tamaño del cambio, igual que en el primer corte.

## Ficheros

| Qué | Dónde |
|---|---|
| Notebook | `notebooks/09_evaluacion.ipynb` |
| Código común | `src/sbue/evaluacion.py` y sus pruebas, `tests/test_planb_datos.py` |
| Resultados | `results/metrics/09_*` |
| Figuras | `results/figures/09_*.png` |
| Sello de los modelos | `results/metrics/09_sello.json` |
| Ficha del experimento | `experimentos/EXP-005_evaluacion_p5.md` |
