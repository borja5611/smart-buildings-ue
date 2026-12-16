# Tiempo por decisión de v3

**Cumple el límite de 5 ms, con poco margen, y tarda lo mismo que v2.** El arranque aprendido se consulta una vez al día y no se nota.

Un episodio completo (8.640 decisiones) con observaciones grabadas, en los dos edificios más grandes. Cuatro pasadas alternando v2 y v3, con otro programa en marcha en el equipo.

| Edificio | Política | p99 de cada pasada (ms) | p99 sin interferencias (ms) | Máximo sin interferencias (ms) |
|---|---|---|---|---|
| building_train_2 (85 zonas) | v2 | 5,28 · 4,91 · 4,82 · 4,72 | 3,03 | 3,46 |
| | **v3** | 5,19 · 4,90 · 4,81 · 4,57 | **3,04** | 3,45 |
| building_train_5 (79 zonas) | v2 | 4,61 · 4,38 · 4,48 · 4,20 | 2,73 | 3,15 |
| | **v3** | 4,64 · 4,44 · 4,55 · 4,16 | **2,75** | 3,16 |

- «Sin interferencias» es el menor tiempo de las cuatro pasadas para cada decisión: lo que cuesta el cálculo cuando el sistema no lo interrumpe.
- Una pasada de cada política supera los 5 ms en el edificio más grande. Otra medición suelta dentro del gemelo dio 5,1–5,5 ms en estos dos edificios. La diferencia viene del equipo, no de la política.
- La decisión diaria (estado, *isolation forest* y bosque) tarda menos de 2 ms, frente a un límite de 20 ms.
