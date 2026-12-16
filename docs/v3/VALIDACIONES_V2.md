# Comprobaciones finales de v2

**v2 queda validada por dos vías independientes.** Bloque M8, 16/12/2026: 60 episodios de 30 días y las pruebas con simulador.

| Pregunta | Resultado |
|---|---|
| ¿El evaluador oficial da la misma nota que nuestro registrador? | **Sí, idéntica** en los 30 escenarios (media, 0,00767; diferencia, 0) |
| ¿v2 sigue ganando con la versión anterior del simulador? | **Sí, en los 30 escenarios**, frente a v1 y a `pid_water` |
| ¿Pasan las pruebas que usan el simulador? | Sí, 12 de 12 |

## Con el simulador anterior

Es la versión de octubre, con la que el kit publicó sus referencias. Menor es mejor.

| Política | Simulador anterior | Simulador actual |
|---|---|---|
| **v2** | **0,0078** | **0,0077** |
| v1 | 0,0489 | 0,0531 |
| `pid_water` | 0,0541 (publicado por el kit) | 0,0579 |

- Diferencia de v2 con v1: intervalo del 95 % de −0,051 a −0,032. Con `pid_water`: de −0,060 a −0,034.
- En `building_train_7`, el edificio de test: v2, 0,0065; v1, 0,0571; `pid_water`, 0,0427.
- v2 casi no cambia entre versiones. El escenario que más varía es building_train_1/fairbanks_1, en 0,0015.

## Qué demuestra y qué no

- La puntuación de v2 no depende de nuestro programa de medida ni de la versión concreta del simulador.
- Las dos versiones comparten casi toda la física. **No sustituye a una prueba en un edificio real.**

Datos: `results/metrics/validacion_v2.csv` y `results/logs/M8/RESUMEN_M8.md`.
