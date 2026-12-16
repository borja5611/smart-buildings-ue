<!-- Borrador P1. Sección 1 del informe PDF. -->
# 1. Introducción

## 1.1. Contexto y motivación

La climatización es uno de los mayores consumos de energía de un edificio de oficinas. Gobernarla bien es
difícil porque hay que atender a la vez a tres objetivos que chocan: mantener cómodas a las personas, gastar poco
y emitir poco CO₂. Además, un edificio tarda horas en calentarse o enfriarse, así que una decisión tomada de
madrugada puede notarse a media mañana.

Este trabajo parte de la idea de la *Smart Buildings Competition* (NeurIPS 2026) y de su kit público, que simula
edificios con distintos climas. El equipo no participa en la competición: usa el simulador para plantear y
resolver un problema de aprendizaje automático con datos propios.

## 1.2. El problema

El aire de cada edificio lo preparan varias climatizadoras. Cada una sirve a un grupo de zonas, y cada zona tiene
una caja con dos elementos regulables: una compuerta, que decide cuánto aire entra, y una válvula, que decide
cuánto se recalienta. Cada cinco minutos, un controlador observa el edificio (temperaturas, consignas, horario,
ocupación) y decide qué equipos encender y con qué intensidad. A ese controlador lo llamamos *política*.

El objetivo es encontrar **una sola política que funcione en edificios y climas distintos, también en los que no
ha visto**. Se dispone de 30 escenarios: seis edificios, de entre 30 y 85 zonas, cada uno con cinco climas
(Atlanta, Denver, Fairbanks, Phoenix y Singapur).

## 1.3. Cómo se mide

En cada paso se suman tres penalizaciones: falta de confort (peso 0,6), coste de la energía (0,2) y emisiones
(0,2). La de confort solo cuenta cuando hay personas; crece de forma lineal hasta 5 °C fuera de la banda de
temperatura y de forma cuadrática a partir de ahí, de modo que una sola zona muy desatendida pesa mucho. La
puntuación de un escenario es el valor absoluto de la penalización media por paso, en un episodio de 30 días
(8640 pasos). La puntuación final es la media de los 30 escenarios. **Menor es mejor.**

El kit incluye cuatro controladores de referencia. Se han ejecutado con el mismo simulador que el resto del trabajo:

| Controlador | Puntuación media | Peor escenario |
|---|---|---|
| `pid_water` | **0,0579** | 0,3018 (building_train_1, Fairbanks) |
| `fixed_setpoint` | 0,0671 | 0,2126 (building_train_2, Phoenix) |
| `pid` | 0,0707 | 0,1876 (building_train_5, Singapur) |
| `bang_bang` | 0,2415 | 0,3278 (building_train_8, Phoenix) |

El mejor en la media, `pid_water`, no lo es en todos los climas: en Singapur y en Fairbanks lo supera
`fixed_setpoint`. Los valores que publican los autores del kit son algo más bajos (0,0541 para `pid_water`), porque proceden de una
versión anterior del simulador.

*Figuras propuestas: `results/figures/00_baselines.png` y `00_baselines_estacion.png`.*

## 1.4. Reformulación como aprendizaje automático

El problema original es de control secuencial, propio del aprendizaje por refuerzo. Aquí se reformula como
aprendizaje automático clásico sobre datos generados con el simulador:

- **Regresión (tarea principal).** Predecir cuánto cambiará la temperatura de una zona en los próximos cinco
  minutos, a partir de su estado y de la acción aplicada. El resultado es un modelo térmico del edificio.
- **Clasificación (tarea secundaria).** Predecir si una zona saldrá de su banda de confort durante la hora
  siguiente.
- **Aprendizaje no supervisado.** Agrupar zonas por su respuesta térmica y detectar comportamientos anómalos.

En paralelo se han construido dos controladores: la *política v1*, por reglas, que sirve de referencia propia, y la *política v2*, que
usa un modelo térmico entrenado para elegir cada acción (sección 3).

## 1.5. Suposiciones y riesgos

Se asume que el simulador es determinista y que
solo se conoce la ocupación total del edificio, no la de cada zona. Los riesgos principales son tres:

- **Datos de un solo controlador.** No permitirían separar el efecto de la acción del efecto del estado. Se
  usan ocho políticas, dos de ellas con perturbaciones aleatorias.
- **Fuga de información entre edificios.** Daría resultados demasiado optimistas. Las particiones se hacen por
  edificio completo, y uno queda reservado para la evaluación final.
- **Comparaciones entre episodios de distinta duración.** No son válidas. Todas las tablas indican el número de
  pasos.

*Detalle: `notebooks/00_problema_y_metrica.ipynb`.*
