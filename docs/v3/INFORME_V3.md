# Informe de v3

**Se intentó mejorar v2 y no se consiguió en edificios nuevos. Se entrega v2.**

v3 cambia dos cosas: aprende a qué hora arrancar cada mañana y deja enfriar más el edificio de noche. En los edificios del kit mejora un 2,4 %. En 24 escenarios con edificios que no habían
intervenido en nada, la mejora desaparece (−0,1 %).

## El recorrido

| Paso | Dónde se mide | Resultado |
|---|---|---|
| 1. ¿Cuánto se puede ganar? | Gemelo | 1,0 % con la hora de arranque perfecta; 2,7 % con un mínimo nocturno de 279 K |
| 2. ¿Y de verdad, en el arranque? | Simulador, 150 mañanas | 1,7 % del coste entre las 2:00 y las 18:00 |
| 3. ¿Cuánto recupera un modelo? | Simulador, sin el edificio evaluado | 1,2 % de media por edificio |
| 4. ¿Funciona en episodios completos? | Simulador, kit | **+2,4 %** |
| 5. ¿Y en edificios nuevos? | Simulador, 24 escenarios | **−0,1 %** |

Los porcentajes de los pasos 2 y 3 son sobre un tramo del día; los demás, sobre la puntuación completa.

Detalle de cada paso: [techo del gemelo](TECHO_GEMELO.md), [planteamiento](AGENTE.md), [ajuste](AJUSTE.md), [auditoría del gemelo](AUDITORIA_GEMELO.md), [resultados](RESULTADOS.md) y
[tiempos](TIEMPOS.md).

## Qué se aprende

1. **v2 está cerca de lo que se puede sacar moviendo solo la hora de arranque.**
2. **Validar por edificio no bastó.** Los cinco edificios del kit coincidían en 279 K, pero casi ninguno tenía el problema que aparece en los nuevos: no llegar a calentarse a tiempo.
   Con solo los datos del kit, v3 habría parecido una mejora.
3. **El gemelo sirve para descartar, no para decidir.** Seguir siempre su mejor opción habría empeorado a v2 en el 28 % de las mañanas. El modelo entrenado con el simulador, en el 4 %.

## Qué no se probó

- Mínimos nocturnos por debajo de 279 K. El límite se puso por realismo.
- Un mínimo distinto para cada edificio, según lo que tarde en recuperarse.
- Más mañanas u otros modelos para el arranque.
- v3 en el test. Se reservó para una política adoptada.

## Limitaciones

- **Pocas mañanas:** 6 por escenario, todas en la primera mitad del mes.
- **Estados de v2:** las mañanas se muestrearon siguiendo a v2 y con el mínimo de 285 K. v3 las vive con el edificio más frío.
- **Una decisión por día:** se ignora cómo influye el arranque de hoy en mañana.
- **Horizonte hasta las 18:00:** en el gemelo recoge el 99 % de la diferencia del día.
- **La causa del fallo es una interpretación.** Los dos edificios que empeoran ya pasaban frío al abrir con v2, pero no se ha medido aparte la potencia de su calefacción.

## Párrafos para la memoria

**d) Modelos (U2, U3 y U4).** «Planteamos la hora de arranque como un problema de decisión con un solo paso: el estado es la situación del edificio a las 2:00, la acción es cuánto mover el arranque
y el retorno es la recompensa hasta las 18:00. Medimos ese retorno con Montecarlo en el simulador: 150 mañanas, con cinco acciones desde un estado idéntico. Como los estados son continuos,
aproximamos Q con modelos en lugar de una tabla. Comparamos una Q-Table por tramos, una regresión lineal con *bagging* y un bosque aleatorio. Un *isolation forest* detecta las mañanas
distintas de las de entrenamiento, y en ellas se mantiene la regla anterior.»

**e) Optimización (U5).** «Fijamos las rejillas antes de medir: cuatro mínimos nocturnos y nueve configuraciones del modelo de arranque. Elegimos con validación cruzada dejando fuera un edificio
completo, para que el modelo nunca viera el edificio en el que se evaluaba. Ganó el bosque aleatorio con cuantil 0,2 (1,2 % ± 1,1), aunque las diferencias entre modelos caben dentro del ruido.
Exigir una ganancia segura ayudó: las versiones que actuaban con la predicción media no demostraban mejorar.»

**f) Evaluación (U5 y U6).** «Comparamos v3 y v2 escenario a escenario, con 30 días completos e intervalos *bootstrap*. En el kit, v3 mejora un 2,4 %. En 24 escenarios de edificios nuevos no
mejora (−0,1 %; intervalo de la diferencia, de −0,00013 a +0,00017). Como el criterio fijado de antemano era una mejora del 2 % en los edificios nuevos, no la adoptamos. El test no se utilizó.»

**g) Conclusiones.** «Una mejora validada por edificio en los datos disponibles puede no mantenerse en edificios distintos. Dos de los 24 escenarios nuevos, que ya no alcanzaban la temperatura al
abrir, empeoraron lo suficiente como para anular el ahorro de los demás. Nos quedamos con la política más sencilla, v2, y proponemos adaptar el mínimo nocturno a la capacidad de recuperación de
cada edificio.»
