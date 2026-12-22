# Política v2 en una página

v1 reacciona a la temperatura que ve. v2 **predice** lo que va a pasar con un modelo ya entrenado y elige la acción más
barata que mantiene cada zona dentro de su banda.

## Resultados

Simulador, 30 días por escenario, menor es mejor:

| Escenarios | v2 | v1 | `pid_water` | v2 gana en |
|---|---|---|---|---|
| 30 del kit | **0,0077** | 0,0531 | 0,0579 | 30 de 30 |
| Solo el edificio de test | **0,0064** | 0,0583 | 0,0429 | 5 de 5 |
| 36 con edificios o climas nuevos | **0,0109** | 0,0384 | 0,0506 | 36 de 36 |

- **La ventaja es clara:** ningún intervalo de confianza de la diferencia contiene el cero.
- **Casi no hay malestar:** en horario de confort, las zonas están a más de 0,5 °C de la banda el 0,2 % del tiempo. Con v1, el 34 %.
- **Gasta cerca de un tercio** que v1 y `pid_water`, en energía y en emisiones.
- **No oscila:** una zona de Phoenix que con v1 salta entre 16 y 31 °C se mantiene con v2 entre 23,3 y 24,0 °C.

## El modelo entrenado

El sensor de cada zona va un paso por detrás: cuando v1 decide, la orden que acaba de dar todavía no se ve. v2 lo tiene en cuenta.

Para cada zona, una ecuación da la temperatura dentro de 5 minutos a partir del aire que recibe, la inercia de muebles y
paredes y el exterior. Sus coeficientes los predice un modelo lineal a partir de la **superficie y la fachada de la zona**, que se leen del
plano. Por eso funciona en un edificio nuevo desde el primer paso.

| Error medio a 5 min, prospectivo | Validación (5 edificios) | Test (`building_train_7`) |
|---|---|---|
| Suponer que nada cambia | 0,496 K | 0,540 K |
| Mismo modelo medio para todas las zonas | 0,129 K | — |
| **Lineal con la superficie (el que usa v2)** | **0,037 K** | **0,038 K** |
| Bosque aleatorio | 0,034 K | — |

La validación deja fuera un edificio cada vez, y la escala de los coeficientes se calcula dentro de cada pliegue. El error es **prospectivo**: la
temperatura se predice con la ecuación despejada, como hace la política, solo con lo que se sabe antes del paso (`scripts/evaluar_termico.py`,
D70). La primera medida (`train_thermal.py`) era el residuo de la ecuación implícita, con la temperatura final ya conocida: 0,048 K para la lineal.
El error prospectivo es ese residuo dividido entre 1 + k·G, así que es algo menor. El bosque acierta algo más, pero el lineal cabe en una tabla de
21 números. Está en `models/termico_v2.json`.

## Qué hace en cada paso

1. Calcula la temperatura real de ahora, contando con la orden que aún no se ve.
2. Para cada climatizadora, prueba 225 combinaciones de presión, temperatura del aire y recirculación, y también apagarla.
3. En cada combinación abre cada compuerta o batería solo lo necesario para entrar en la banda.
4. Elige la de menor coste con los mismos pesos que la puntuación: confort 0,6, coste 0,2 y emisiones 0,2.
5. Fuera del horario de confort no climatiza, salvo temperaturas extremas. Arranca una hora antes de abrir, o más si el edificio está lejos de la banda.
   En horario de confort climatiza aunque no haya nadie: el código quería mirar la ocupación, pero la lee como si estuviera normalizada y siempre
   la cree positiva (D69). En el kit, eso es el 4,0 % de su coste (`scripts/energia_politicas.py`).

## Límites

- **Con frío extremo no llega a tiempo.** En los peores casos de Fairbanks y Denver, entre el 19 % y el 40 % de las zonas siguen frías al abrir, con la calefacción casi al
  máximo. Arrancar antes no compensa, según el gemelo: se gasta lo mismo que se gana.
- Queda poco margen: el 97 % de su puntuación ya es gasto de energía y emisiones, no malestar.
- El modelo se ha aprendido del mismo simulador con el que se mide. En un edificio real habría que ajustarlo.
- Necesita el plano del edificio. Sin él puntúa 0,0124, todavía muy por delante de v1.

Qué aporta cada pieza y todas las figuras: notebook [07](../notebooks/07_politica_v2.ipynb) y [EXP-002](../experimentos/EXP-002_politica_v2.md).

## Cómo usarla

```python
from sbue.policy_v2 import Parametros, PoliticaV2
politica = PoliticaV2(building_meta_data, action_spec)   # carga el modelo entrenado
accion = politica.get_action(obs)
```

| Para… | Comando |
|---|---|
| Volver a entrenar el modelo (3 min) | `python scripts/train_thermal.py` |
| Probar cambios sin simular | `python scripts/evaluate_twin.py --policies v2 --buildings building_train_8` |
| Probar en el simulador (unos 10 min por escenario) | `python scripts/generate_dataset.py --scenario building_train_8/atlanta_1 --policy v2 --steps 8640 --out data/raw_prueba` |

El **gemelo** de `evaluate_twin.py` es una copia rápida del edificio, aprendida de los datos. Predijo 0,0075 para v2 antes de simular; el simulador dio 0,0077.
Con `pid_water` se equivoca más, así que el resultado final debe salir siempre del simulador.

El código está en `src/sbue/policy_v2.py`, `gemelo.py` y `termico.py`. Los valores ajustables están juntos en `Parametros`.
