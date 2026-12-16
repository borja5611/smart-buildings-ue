# Política v1 en una página

**Qué es.** Un controlador por reglas para la climatización. Cada 5 minutos lee el estado del edificio y decide qué
equipos encender y con qué fuerza. Sirve para cualquier edificio, porque lee de su ficha qué equipo atiende a cada zona.
Es la primera versión: la sustituye [v2](POLITICA_V2_RESUMEN.md), con una puntuación casi 7 veces menor.

**Código:** `smart_buildings/baselines/transfer_policy.py`. El original se conserva en `transfer_policy_original.py`.

## Las cinco reglas

1. **Elegir la banda.** Desde una hora antes del horario de confort y hasta que acaba, la zona debe estar entre
   20,85 y 23,85 °C. El resto del tiempo se la deja enfriar, pero no calentarse.
2. **Medir el error.** Cuántos grados está cada zona fuera de su banda; cero si está dentro.
3. **Actuar en la zona.** La compuerta de aire se abre en proporción al error, del todo a 2 °C. Si hace frío, se
   abre también el recalentamiento.
4. **Ajustar la climatizadora.** Su esfuerzo sale de la media de los errores de sus zonas. Si todas están bien, se apaga.
5. **Ajustar el agua caliente.** Se calienta según la zona que más frío tiene.

**Parámetros:** tres, todos de 2 °C: el error con el que la compuerta, la climatizadora y el agua llegan al máximo.

## Resultados: 30 escenarios, 30 días (menor es mejor)

Confirmados con el evaluador oficial del kit.

| | v1 | `pid_water` | `fixed_setpoint` | `pid` | `bang_bang` |
|---|---|---|---|---|---|
| Media | **0,0531** | 0,0579 | 0,0671 | 0,0707 | 0,2415 |
| Peor escenario | **0,1736** | 0,3018 | 0,2126 | 0,1876 | 0,3278 |
| Escenarios en que gana v1 | — | 18 de 30 | 15 de 30 | 20 de 30 | 30 de 30 |

- **Tiene la mejor media y el mejor peor caso, pero no se puede afirmar que supere a `pid_water`:** casi toda su ventaja
  viene de un solo escenario (Fairbanks_1).
- **En 36 escenarios con edificios y climas nuevos sí lo supera:** 0,0384 frente a 0,0506. En el edificio de test pierde.
- **Gana** en Phoenix, Singapur y Fairbanks. **Pierde** en Atlanta y Denver, donde gasta más del doble que `pid_water`.

## Limitaciones

- **Oscila.** Enfría de más, recalienta de más y vuelve a empezar: en Phoenix hay zonas que saltan entre 16 y 31 °C en
  pocos minutos. Cuanto más oscila, peor puntúa. Es lo primero que corrige v2.
- No prevé el efecto de su acción, ni aprovecha el aire exterior frío.
- Gasta con el edificio vacío (un 29 % de su consumo) y usa los mismos parámetros en todos los climas.

## Cómo ejecutarla

```
python -m smart_buildings.evaluate --policies transfer --buildings building_train_8 --weathers phoenix_4 --steps 2016
```

Con `--steps 8640` (30 días) el resultado ya es comparable con la tabla. Más detalle en [POLITICA_V1](POLITICA_V1.md) y
en el notebook [06](../notebooks/06_politica_v1.ipynb).
