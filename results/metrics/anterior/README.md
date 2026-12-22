# Resultados de la primera versión de los modelos

Copia de `results/metrics/08_*`, `09_*` y `models/p4_modelos.json` tal como estaban el 22/12/2026, antes de la decisión D68.

Aquellos modelos usaban 34 variables. Dos de ellas, la temperatura de impulsión de la climatizadora (`ahu_supply_temp_c`) y su
diferencia con la zona (`supply_minus_zone_c`), se miden mientras se ejecuta el paso, así que no se conocen en el momento de predecir.
D68 las retira, vuelve a hacer la selección con las mismas reglas y vuelve a abrir el test una segunda vez. Estos ficheros sirven para
comparar las dos versiones; `09_sello.json` es el sello de la primera apertura del test.

No los lee ningún notebook salvo la comparación final del 09. El fichero de predicciones fuera de pliegue (`08_oof.parquet`, 7 MB) no
se guarda.
