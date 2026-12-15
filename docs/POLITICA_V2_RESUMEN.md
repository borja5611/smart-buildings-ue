# Política v2 en una página

> **Estado (15/12/2026):** probada solo en el gemelo aprendido. Los resultados del simulador llegan con el bloque M5.

v1 reacciona a la temperatura que ve. v2 **predice** lo que va a pasar con un modelo ya entrenado y elige la acción más
barata que mantiene cada zona dentro de su banda.

## Por qué v1 oscila

El sensor de zona devuelve la temperatura del principio del paso. Cuando v1 decide, la orden que acaba de dar todavía no se ve:
insiste, se pasa y corrige en sentido contrario. A los baselines con control proporcional les ocurre lo mismo.

## El modelo entrenado

Para cada zona, una ecuación da la temperatura dentro de 5 minutos a partir del aire que recibe, la inercia de muebles y
paredes y el exterior. Sus coeficientes los predice un modelo lineal a partir de la **superficie y la fachada de la zona**, que se leen del
plano. Por eso funciona en un edificio nuevo desde el primer paso.

| Error medio a 5 min | Validación (5 edificios) | Test (`building_train_7`) |
|---|---|---|
| Suponer que nada cambia | 0,496 K | 0,540 K |
| Mismo modelo medio para todas las zonas | 0,165 K | — |
| **Lineal con la superficie (el que usa v2)** | **0,048 K** | **0,048 K** |
| Bosque aleatorio | 0,044 K | — |

El bosque acierta algo más, pero la diferencia es de 4 milésimas de kelvin y el lineal cabe en una tabla de 21 números. La validación deja fuera
un edificio cada vez. Está en `models/termico_v2.json`.

## Qué hace en cada paso

1. Calcula la temperatura real de ahora, contando con la orden que aún no se ve.
2. Para cada climatizadora, prueba 225 combinaciones de presión, temperatura del aire y recirculación, y también apagarla.
3. En cada combinación abre cada compuerta o batería solo lo necesario para entrar en la banda.
4. Elige la de menor coste con los mismos pesos que la puntuación: confort 0,6, coste 0,2 y emisiones 0,2.
5. Sin gente no climatiza, salvo temperaturas extremas. Arranca una hora antes de abrir, o más si el edificio está lejos de la banda.

## Qué esperamos

El **gemelo** es una copia rápida del edificio, aprendida de los episodios ya grabados. En cinco escenarios de control reproduce bien a v1
(error máximo de 0,009) y peor a `pid_water` (se queda corto en Phoenix: 0,098 frente a 0,153).

| Media de 30 escenarios (menor es mejor) | Puntuación |
|---|---|
| `pid_water`, simulador | 0,0579 |
| v1, simulador | 0,0531 |
| **v2, gemelo** | **0,0075** |

**No es todavía un resultado.** El gemelo y v2 comparten las ecuaciones de la planta, así que el gemelo favorece a v2. La cifra
válida será la del simulador.

## Cómo usarla

```python
from sbue.policy_v2 import Parametros, PoliticaV2
politica = PoliticaV2(building_meta_data, action_spec)   # carga el modelo entrenado
accion = politica.get_action(obs)
```

| Para… | Comando |
|---|---|
| Volver a entrenar el modelo (1 min) | `python scripts/train_thermal.py` |
| Probar cambios sin simular | `python scripts/evaluate_twin.py --policies v2 --buildings building_train_8` |
| Probar en el simulador (4 min) | `python scripts/try_v2.py` |

El código está en `src/sbue/policy_v2.py`, `gemelo.py` y `termico.py`. Los valores ajustables están juntos en `Parametros`.
