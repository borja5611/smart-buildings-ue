# ¿Habría servido el gemelo para aprender el arranque?

Las mismas 150 mañanas y las mismas horas de arranque, medidas en el simulador (bloque S1) y en el gemelo. La ganancia es siempre frente a v2.

**Respuesta:** el gemelo ordena las opciones razonablemente bien, pero se equivoca lo suficiente como para estropear mañanas que v2 resolvía mejor. Por eso la decisión se aprende con el simulador.

| Medida | Valor |
|---|---|
| Correlación de Spearman entre las dos ganancias | 0,64 |
| Mañanas en que coinciden en la mejor opción | 47 % |
| Mañanas en que la opción del gemelo es **peor que v2** en el simulador | **28 %** |
| Ganancia que promete el gemelo si se sigue siempre su mejor opción | 1,23 % |
| Ganancia que se obtiene de verdad | 1,00 % |
| Coste de v2 en estos tramos, gemelo frente a simulador | 4,6 % menor |

## Dónde falla

| Arranque | Spearman | Sesgo medio (gemelo − simulador) |
|---|---|---|
| 30 min antes (k = −6) | 0,85 | +0,4 % |
| 45 min después (k = 9) | 0,78 | −0,8 % |
| 60 min después (k = 12) | 0,32 | −0,7 % |
| 90 min después (k = 18) | 0,61 | −2,7 % |

- Penaliza de más arrancar tarde, y tanto más cuanto más tarde.
- Por ciudad, acierta más en Denver y Atlanta (0,76) y menos en Phoenix (0,40).

## El mismo modelo, entrenado con cada fuente

Bosque aleatorio con cuantil 0,2, validado sin el edificio y **medido siempre en el simulador**.

| Entrenado con | Mejora del tramo | IC 95 % | Mañanas peores que v2 |
|---|---|---|---|
| Simulador | **0,87 %** | [0,43, 1,35] | **4 %** |
| Gemelo | 0,71 % | [0,38, 1,10] | 17 % |

Los dos intervalos se solapan: en media, la ventaja de aprender del simulador **no queda demostrada** con 150 mañanas. Lo que sí baja claramente es el número de mañanas que empeoran.

Datos: `results/v3/auditoria_gemelo.json`. Se repite con `python scripts/fit_start_model.py --audit`.
