# EXP-005 · Evaluación final de los modelos y análisis no supervisado

| Campo | Valor |
|---|---|
| Autor | Borja |
| Fecha | 18/12/2026 |
| Estado | terminado; test reabierto el 22/12/2026 (D68) |
| Versión del código | `756a3d4` y el commit de esta ficha |

## Hipótesis
Los modelos elegidos en [EXP-004](EXP-004_modelos_p4.md) mantienen en los datos de test, que no han intervenido en nada, la ventaja sobre las
referencias que mostraban en la validación por edificio. También con un edificio y un clima que no han visto. Y la firma térmica de las zonas
permite agruparlas y encontrar zonas raras en las que el modelo falla más.

## Cambio único
Ninguno sobre los modelos: se miden tal como quedaron. Notebook: [09](../notebooks/09_evaluacion.ipynb).

## Parámetros

| Parámetro | Valor |
|---|---|
| Modelos | `models/p4_regresion.joblib` y `p4_clasificacion.joblib` (finales); `p4_*_kit.joblib` (secundarios, solo con los cinco edificios del kit) |
| Umbral del clasificador | 0,17, fijado en el notebook 08 con las predicciones fuera de pliegue; se informa también con 0,50 |
| Decisiones previas | D51 a D61 de [`docs/DECISIONES.md`](../docs/DECISIONES.md), escritas antes de abrir el test |
| Sello | `results/metrics/09_sello.json`, del 2026-12-18 a las 10:38:23: huella sha256 de los cuatro modelos, guardada antes de leer el test |
| Agrupamiento | K-means sobre la firma térmica estandarizada de 287 zonas de desarrollo; número de grupos por la silueta; contraste con Ward |
| Anomalías | *Isolation forest* sobre la misma firma |
| Semilla | 42 |

## Escenarios y pasos
No se simula nada. Datos de test: `data/sample/p5_test.parquet` (100.000 filas de
`building_train_7`, el edificio de test del kit) y `data/sample/p5_edificios_nuevos.parquet` (80.000 filas con
edificios o clima que no estaban en el desarrollo). Solo se leen en la parte sellada del notebook, para medir.

## Referencia
Regresión: suponer que la temperatura no cambia. Clasificación: persistencia (la zona sigue como está) y «siempre sí».

## Resultado

### Test, por tipo de caso

`results/metrics/09_test_regresion.csv` y `09_test_clasificacion.csv`. El clasificador, con el umbral 0,17.

| Caso | Filas | MAE nada cambia | MAE final | Veces mejor | MAE solo kit | R² | F1 persistencia | F1 final | *Recall* | Área ROC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Edificio de test del kit | 100.000 | 0,854 | 0,052 | 16,3 | 0,052 | 0,997 | 0,852 | 0,976 | 0,986 | 0,997 |
| Edificio y clima nuevos | 29.586 | 0,244 | 0,028 | 8,7 | 0,033 | 0,981 | 0,875 | 0,976 | 0,990 | 0,998 |
| Edificio nuevo, clima conocido | 29.586 | 0,319 | 0,034 | 9,4 | 0,040 | 0,983 | 0,868 | 0,977 | 0,989 | 0,998 |
| Edificio conocido, clima nuevo | 20.828 | 0,434 | 0,040 | 10,8 | 0,039 | 0,990 | 0,791 | 0,966 | 0,987 | 0,998 |

Los errores de distintos casos no se comparan entre sí: en unos la temperatura cambia más que en otros. Lo comparable es la mejora sobre la referencia.

### Dónde falla

| Corte | Resultado | Fichero |
|---|---|---|
| Tamaño del cambio | Menos de 0,1 °C: MAE de 0,007 °C. Más de 5 °C: 0,298 °C; son el 3,0 % de las filas y el 20 % del error | `09_errores_cortes.csv` |
| Política que generó los datos | De 0,0047 °C con `all_off` a 0,082 °C con `bang_bang`; el error sigue al tamaño de los cambios que provoca cada política | `09_errores_cortes.csv` |
| Climatizadora | En marcha, 0,070 °C; parada, 0,021 °C | `09_errores_cortes.csv` |
| Ciudad | De 0,033 °C en Minneapolis a 0,057 °C en Fairbanks. Este corte mezcla clima y edificio | `09_errores_cortes.csv` |
| Clima nuevo | Con edificios nuevos, mejora a la referencia 9,4 veces con clima conocido y 8,7 con clima nuevo | `09_test_regresion.csv` |
| Avisos que faltan | 1.252 de 97.338 salidas de la banda quedan sin aviso (1,3 %); con el umbral 0,50 serían 2.263. El 99 % son zonas que ahora están dentro de la banda | `09_errores_clasificacion.csv` |
| Peores zonas | Las cinco con más error son de `building_train_8`, `building_0521`, `building_train_7`. De las 3 con firma térmica, 2 son anómalas para el detector | `09_peores_zonas.csv` |

### Grupos, anomalías y deriva

| Análisis | Resultado | Fichero |
|---|---|---|
| Número de grupos | 2, con silueta de 0,45 (con 3, 0,40): grupos poco separados | `09_clusters_k.csv` |
| Estabilidad | Índice de Rand ajustado entre K-means y Ward: 0,33 | `09_clusters_resumen.json` |
| Zonas anómalas | 9, de ellas 7 en `building_train_2` | `09_anomalias.csv` |
| Error en las anómalas | 0,078 °C (IC 95 %: 0,056 a 0,109) frente a 0,039 °C en las normales (0,036 a 0,041) | `09_anomalias_error.csv` |
| El grupo como variable | El error cambia un 1,2 %; con la firma sin agrupar, un 10,3 % (positivo es peor) | `09_cluster_como_variable.csv` |
| Deriva en los edificios nuevos | La variable que más cambia: superficie de la zona (KS de 0,57) | `09_deriva.csv` |

## Conclusión
Se confirma en lo principal, con matices.

- **Los modelos mantienen la ventaja en el test.** En el edificio de test, el de regresión falla 0,052 °C, 16 veces
  menos que la referencia. En la validación por edificio fallaba 0,041 ± 0,010 °C, y entre 0,025 y 0,055 según el edificio:
  el test sale algo peor que la media y dentro de ese rango.
- **Con edificio y clima nuevos la mejora es menor**, de unas 9 veces, pero sigue siendo grande. El clima nuevo no añade dificultad apreciable sobre el edificio nuevo.
- **Ver más edificios ayuda solo donde el edificio es distinto.** El modelo entrenado solo con el kit falla 0,052 °C en el edificio de test y
  0,037 °C en el test ampliado; el final, 0,052 y 0,033 °C.
- **Los cambios bruscos son el punto débil:** pocas filas con mucho error.
- **Los grupos existen, pero poco separados,** y usar el grupo como variable no mejora la predicción. Las anomalías sí son útiles: marcan zonas
  donde el modelo falla el doble, y dos de las cinco peores zonas del test lo son.
- El umbral bajo cumple su función: menos zonas sin aviso a cambio de más avisos de sobra.

## Revisión del 22/12/2026 (D68)
Tras la revisión de EXP-004 (retirada de las dos variables medidas durante el paso) **el test se abrió por segunda vez**. La primera
apertura fue el 18/12/2026; su sello y sus resultados están en `results/metrics/anterior/`. Entre las dos no se eligió nada mirando
el test: los modelos nuevos salen del notebook 08 con las mismas reglas. Además, la revisión fijó que **la evaluación independiente
es la de los edificios nuevos y Minneapolis**: `building_train_7` (edificio de test del kit) sirvió para confirmar hipótesis del
análisis exploratorio, así que queda como comprobación secundaria (D71). Las cifras de arriba son las de la primera apertura.

| Cifra | Primera apertura | Segunda apertura | Fichero |
|---|---|---|---|
| Cambio del MAE por caso | — | entre −0,4 % y +1,7 % | `09_antes_despues.csv` |
| Cambio del F1 por caso | — | entre −0,001 y +0,000 | `09_antes_despues.csv` |
| MAE, test independiente (nada cambia: 0,321) | 0,033 | 0,034 | `09_test_regresion.csv` |
| MAE, edificio del kit | 0,052 | 0,052 | `09_test_regresion.csv` |
| MAE del modelo solo kit, test independiente | 0,037 | 0,037 | `09_test_regresion.csv` |
| Avisos que faltan | 1.252 de 97.338 (2.263 con 0,50) | 1.311 de 97.338 (2.324 con 0,50) | `09_errores_clasificacion.csv` |

**Alarma en las zonas que ahora están dentro de la banda** (nuevo, `09_test_alarma_dentro.csv`): es el caso en que la persistencia
no avisa nunca. En el test independiente (49.511 filas), precisión 0,864, *recall* 0,954 y F1 0,907; en el edificio del kit, F1 0,913.
Bajar el umbral de 0,50 a 0,18 evita ahí 373 omisiones a cambio de 935 falsas alarmas.

**Precisiones de lectura.** Las 9 zonas del *isolation forest* son el 3 % más singular, no averías comprobadas. De las cinco zonas
del test con más error, solo 3 tienen firma térmica, y 2 de ellas son singulares. El caso «edificio nuevo, clima nuevo» usa un solo
clima nuevo (Minneapolis): no basta para generalizar a otros climas.

## Registro
No hay filas en `runs.csv`, porque no se simula. Resultados en `results/metrics/09_*` y figuras en `results/figures/09_*.png`. Para repetirlo:
`jupyter nbconvert --to notebook --execute --inplace notebooks/09_evaluacion.ipynb` (unos 2 minutos). Al repetirlo, el notebook comprueba con el
sello que los modelos son los mismos; si alguno hubiera cambiado, se detiene.
