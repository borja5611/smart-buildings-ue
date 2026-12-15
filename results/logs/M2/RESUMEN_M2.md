# Resumen de M2

**Resultado: FALLIDO**

- Fecha: 15/12/2026 15:34 · Máquina: PCBORJA
- Terminales (N): 8
- Duración real: 328.0 min (en un solo proceso habrían sido ≈ 2569.8 min)
- RAM pico de un trabajo: 1285 MB

## Comprobaciones

| Comprobación | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 240 episodios con alineación < 1e-4 K | 240 | 240 (peor 1.7e-05 K) | OK |
| Determinismo (8640 pasos) | True | True | OK |
| Baselines frente a lo publicado (relativo) | 120 episodios | 0 OK, 8 OK plataforma, 112 por encima; peor 1.5e+00 (fixed_setpoint building_train_2/singapore_1) | REVISAR |
| pid_water building_train_8/atlanta_1 frente a baseline_returns.json (relativo) | -280.39 | -258.39 (dif. 7.8e-02) | FALLO |
| Filas de zona_paso | 111,628,800 | 111,628,800 | OK |
| Sensibilidad al redondeo: transfer en building_train_2/singapore_1 | — | cambio de la media 3.9e-06 | INFO |
| Sensibilidad al redondeo: transfer en building_train_8/phoenix_4 | — | cambio de la media 1.3e-05 | INFO |
| Sensibilidad al redondeo: pid_water en building_train_1/fairbanks_1 | — | cambio de la media 1.7e-04 | INFO |
| Sensibilidad al redondeo: transfer en building_train_1/fairbanks_1 | — | cambio de la media 1.3e-03 | INFO |
| Sensibilidad al redondeo: transfer en building_train_4/denver_2 | — | cambio de la media 2.7e-03 | INFO |
| Espacio en disco de data/raw | — | 4.82 GB | INFO |

## Trabajos

| Trabajo | Estado | Terminal | Minutos | RAM pico (MB) |
|---|---|---|---|---|
| M2-001 | hecho | 7 | 9.1 | 555 |
| M2-002 | hecho | 8 | 9.1 | 555 |
| M2-003 | hecho | 2 | 9.0 | 556 |
| M2-004 | hecho | 4 | 9.1 | 556 |
| M2-005 | hecho | 1 | 9.2 | 571 |
| M2-006 | hecho | 3 | 9.1 | 555 |
| M2-007 | hecho | 7 | 9.0 | 558 |
| M2-008 | hecho | 8 | 9.1 | 557 |
| M2-009 | hecho | 2 | 9.0 | 556 |
| M2-010 | hecho | 4 | 9.0 | 556 |
| M2-011 | hecho | 1 | 9.3 | 561 |
| M2-012 | hecho | 5 | 9.0 | 561 |
| M2-013 | hecho | 6 | 9.0 | 561 |
| M2-014 | hecho | 3 | 9.1 | 555 |
| M2-015 | hecho | 7 | 9.0 | 556 |
| M2-016 | hecho | 8 | 9.0 | 555 |
| M2-017 | hecho | 2 | 9.1 | 556 |
| M2-018 | hecho | 4 | 9.1 | 556 |
| M2-019 | hecho | 1 | 9.0 | 556 |
| M2-020 | hecho | 5 | 9.1 | 556 |
| M2-021 | hecho | 6 | 9.1 | 557 |
| M2-022 | hecho | 3 | 9.0 | 556 |
| M2-023 | hecho | 7 | 9.0 | 561 |
| M2-024 | hecho | 8 | 9.0 | 556 |
| M2-025 | hecho | 2 | 8.9 | 574 |
| M2-026 | hecho | 4 | 9.0 | 556 |
| M2-027 | hecho | 1 | 9.0 | 555 |
| M2-028 | hecho | 5 | 9.0 | 556 |
| M2-029 | hecho | 6 | 8.9 | 557 |
| M2-030 | hecho | 3 | 9.0 | 555 |
| M2-031 | hecho | 7 | 8.9 | 556 |
| M2-032 | hecho | 8 | 8.9 | 556 |
| M2-033 | hecho | 2 | 8.8 | 575 |
| M2-034 | hecho | 4 | 8.9 | 557 |
| M2-035 | hecho | 1 | 9.0 | 555 |
| M2-036 | hecho | 5 | 8.8 | 556 |
| M2-037 | hecho | 6 | 8.8 | 556 |
| M2-038 | hecho | 3 | 8.8 | 557 |
| M2-039 | hecho | 7 | 8.4 | 560 |
| M2-040 | hecho | 8 | 8.6 | 556 |
| M2-041 | hecho | 2 | 18.3 | 764 |
| M2-042 | hecho | 3 | 18.3 | 765 |
| M2-043 | hecho | 4 | 18.2 | 763 |
| M2-044 | hecho | 5 | 18.3 | 764 |
| M2-045 | hecho | 6 | 18.2 | 765 |
| M2-046 | hecho | 7 | 18.3 | 764 |
| M2-047 | hecho | 8 | 18.3 | 765 |
| M2-048 | hecho | 2 | 18.3 | 778 |
| M2-049 | hecho | 3 | 18.4 | 764 |
| M2-050 | hecho | 4 | 18.3 | 774 |
| M2-051 | hecho | 5 | 18.2 | 764 |
| M2-052 | hecho | 6 | 18.3 | 772 |
| M2-053 | hecho | 7 | 18.2 | 765 |
| M2-054 | hecho | 8 | 18.2 | 782 |
| M2-055 | hecho | 1 | 18.2 | 764 |
| M2-056 | hecho | 2 | 18.4 | 765 |
| M2-057 | hecho | 3 | 18.4 | 764 |
| M2-058 | hecho | 4 | 18.5 | 764 |
| M2-059 | hecho | 5 | 18.3 | 764 |
| M2-060 | hecho | 6 | 18.5 | 764 |
| M2-061 | hecho | 7 | 18.3 | 765 |
| M2-062 | hecho | 8 | 18.4 | 765 |
| M2-063 | hecho | 1 | 18.3 | 764 |
| M2-064 | hecho | 2 | 18.9 | 766 |
| M2-065 | hecho | 3 | 18.9 | 765 |
| M2-066 | hecho | 4 | 19.0 | 766 |
| M2-067 | hecho | 5 | 18.8 | 764 |
| M2-068 | hecho | 6 | 18.9 | 766 |
| M2-069 | hecho | 7 | 18.8 | 772 |
| M2-070 | hecho | 8 | 18.9 | 765 |
| M2-071 | hecho | 1 | 18.4 | 765 |
| M2-072 | hecho | 2 | 20.5 | 766 |
| M2-073 | hecho | 3 | 20.6 | 765 |
| M2-074 | hecho | 4 | 20.7 | 765 |
| M2-075 | hecho | 5 | 20.2 | 764 |
| M2-076 | hecho | 6 | 20.4 | 775 |
| M2-077 | hecho | 7 | 20.4 | 765 |
| M2-078 | hecho | 8 | 20.3 | 779 |
| M2-079 | hecho | 1 | 18.9 | 765 |
| M2-080 | hecho | 2 | 18.8 | 766 |
| M2-081 | hecho | 5 | 12.8 | 683 |
| M2-082 | hecho | 6 | 12.9 | 673 |
| M2-083 | hecho | 7 | 12.8 | 672 |
| M2-084 | hecho | 8 | 12.9 | 673 |
| M2-085 | hecho | 2 | 13.0 | 673 |
| M2-086 | hecho | 1 | 12.4 | 673 |
| M2-087 | hecho | 5 | 13.3 | 675 |
| M2-088 | hecho | 6 | 13.4 | 672 |
| M2-089 | hecho | 7 | 13.4 | 672 |
| M2-090 | hecho | 8 | 13.3 | 676 |
| M2-091 | hecho | 2 | 13.1 | 690 |
| M2-092 | hecho | 4 | 13.3 | 672 |
| M2-093 | hecho | 1 | 12.6 | 680 |
| M2-094 | hecho | 3 | 13.3 | 671 |
| M2-095 | hecho | 5 | 12.5 | 671 |
| M2-096 | hecho | 6 | 12.7 | 672 |
| M2-097 | hecho | 7 | 12.7 | 677 |
| M2-098 | hecho | 8 | 12.5 | 672 |
| M2-099 | hecho | 2 | 12.7 | 671 |
| M2-100 | hecho | 4 | 12.6 | 671 |
| M2-101 | hecho | 1 | 13.2 | 673 |
| M2-102 | hecho | 3 | 12.5 | 684 |
| M2-103 | hecho | 5 | 12.9 | 672 |
| M2-104 | hecho | 6 | 13.1 | 677 |
| M2-105 | hecho | 7 | 12.9 | 671 |
| M2-106 | hecho | 8 | 12.9 | 674 |
| M2-107 | hecho | 2 | 12.7 | 696 |
| M2-108 | hecho | 4 | 12.9 | 671 |
| M2-109 | hecho | 1 | 12.8 | 683 |
| M2-110 | hecho | 3 | 12.9 | 686 |
| M2-111 | hecho | 5 | 12.5 | 683 |
| M2-112 | hecho | 6 | 12.6 | 672 |
| M2-113 | hecho | 7 | 12.6 | 674 |
| M2-114 | hecho | 8 | 12.7 | 675 |
| M2-115 | hecho | 2 | 12.5 | 672 |
| M2-116 | hecho | 4 | 12.5 | 673 |
| M2-117 | hecho | 1 | 12.9 | 673 |
| M2-118 | hecho | 3 | 12.6 | 673 |
| M2-119 | hecho | 5 | 12.4 | 672 |
| M2-120 | hecho | 6 | 12.4 | 690 |
| M2-121 | hecho | 3 | 14.6 | 664 |
| M2-122 | hecho | 4 | 14.6 | 658 |
| M2-123 | hecho | 5 | 14.6 | 663 |
| M2-124 | hecho | 6 | 14.7 | 658 |
| M2-125 | hecho | 7 | 14.7 | 661 |
| M2-126 | hecho | 8 | 14.7 | 659 |
| M2-127 | hecho | 1 | 14.5 | 690 |
| M2-128 | hecho | 3 | 14.0 | 698 |
| M2-129 | hecho | 4 | 14.0 | 657 |
| M2-130 | hecho | 5 | 13.6 | 666 |
| M2-131 | hecho | 6 | 13.6 | 657 |
| M2-132 | hecho | 7 | 13.7 | 657 |
| M2-133 | hecho | 8 | 13.6 | 658 |
| M2-134 | hecho | 2 | 13.6 | 671 |
| M2-135 | hecho | 1 | 16.6 | 658 |
| M2-136 | hecho | 3 | 13.2 | 666 |
| M2-137 | hecho | 4 | 13.2 | 674 |
| M2-138 | hecho | 5 | 13.3 | 657 |
| M2-139 | hecho | 6 | 13.1 | 663 |
| M2-140 | hecho | 7 | 13.3 | 658 |
| M2-141 | hecho | 8 | 13.2 | 658 |
| M2-142 | hecho | 2 | 13.1 | 664 |
| M2-143 | hecho | 1 | 13.7 | 658 |
| M2-144 | hecho | 3 | 12.9 | 689 |
| M2-145 | hecho | 4 | 12.9 | 657 |
| M2-146 | hecho | 5 | 12.9 | 657 |
| M2-147 | hecho | 6 | 12.9 | 657 |
| M2-148 | hecho | 7 | 13.0 | 671 |
| M2-149 | hecho | 8 | 12.8 | 659 |
| M2-150 | hecho | 2 | 13.0 | 657 |
| M2-151 | hecho | 1 | 13.3 | 658 |
| M2-152 | hecho | 3 | 13.1 | 659 |
| M2-153 | hecho | 4 | 13.1 | 664 |
| M2-154 | hecho | 5 | 13.1 | 678 |
| M2-155 | hecho | 6 | 13.0 | 657 |
| M2-156 | hecho | 7 | 13.2 | 660 |
| M2-157 | hecho | 8 | 13.0 | 679 |
| M2-158 | hecho | 2 | 13.1 | 665 |
| M2-159 | hecho | 1 | 12.9 | 658 |
| M2-160 | hecho | 3 | 13.4 | 676 |
| M2-161 | hecho | 2 | 5.3 | 462 |
| M2-162 | hecho | 4 | 5.5 | 461 |
| M2-163 | hecho | 1 | 5.6 | 460 |
| M2-164 | hecho | 5 | 5.4 | 461 |
| M2-165 | hecho | 6 | 5.3 | 462 |
| M2-166 | hecho | 3 | 5.4 | 461 |
| M2-167 | hecho | 7 | 5.2 | 462 |
| M2-168 | hecho | 8 | 5.2 | 461 |
| M2-169 | hecho | 2 | 5.3 | 461 |
| M2-170 | hecho | 4 | 5.3 | 461 |
| M2-171 | hecho | 1 | 5.6 | 460 |
| M2-172 | hecho | 5 | 5.2 | 461 |
| M2-173 | hecho | 6 | 5.2 | 462 |
| M2-174 | hecho | 3 | 5.2 | 471 |
| M2-175 | hecho | 7 | 5.2 | 461 |
| M2-176 | hecho | 8 | 5.2 | 462 |
| M2-177 | hecho | 2 | 5.2 | 460 |
| M2-178 | hecho | 4 | 5.2 | 460 |
| M2-179 | hecho | 1 | 5.6 | 462 |
| M2-180 | hecho | 5 | 5.2 | 471 |
| M2-181 | hecho | 6 | 5.1 | 466 |
| M2-182 | hecho | 3 | 5.2 | 461 |
| M2-183 | hecho | 7 | 5.0 | 461 |
| M2-184 | hecho | 8 | 5.0 | 462 |
| M2-185 | hecho | 2 | 5.0 | 461 |
| M2-186 | hecho | 4 | 5.1 | 462 |
| M2-187 | hecho | 1 | 5.4 | 461 |
| M2-188 | hecho | 5 | 5.1 | 465 |
| M2-189 | hecho | 6 | 5.0 | 461 |
| M2-190 | hecho | 3 | 5.0 | 460 |
| M2-191 | hecho | 7 | 5.0 | 461 |
| M2-192 | hecho | 8 | 5.1 | 462 |
| M2-193 | hecho | 2 | 4.9 | 462 |
| M2-194 | hecho | 4 | 5.0 | 461 |
| M2-195 | hecho | 1 | 5.2 | 463 |
| M2-196 | hecho | 5 | 5.2 | 460 |
| M2-197 | hecho | 6 | 5.0 | 465 |
| M2-198 | hecho | 3 | 5.0 | 461 |
| M2-199 | hecho | 7 | 4.9 | 460 |
| M2-200 | hecho | 8 | 4.9 | 462 |
| M2-201 | hecho | 2 | 4.4 | 443 |
| M2-202 | hecho | 4 | 4.4 | 444 |
| M2-203 | hecho | 1 | 4.6 | 442 |
| M2-204 | hecho | 5 | 4.4 | 442 |
| M2-205 | hecho | 6 | 4.4 | 444 |
| M2-206 | hecho | 3 | 4.4 | 443 |
| M2-207 | hecho | 2 | 4.3 | 443 |
| M2-208 | hecho | 4 | 4.4 | 443 |
| M2-209 | hecho | 1 | 4.6 | 443 |
| M2-210 | hecho | 7 | 4.3 | 442 |
| M2-211 | hecho | 8 | 4.3 | 443 |
| M2-212 | hecho | 5 | 4.4 | 443 |
| M2-213 | hecho | 6 | 4.4 | 453 |
| M2-214 | hecho | 3 | 4.4 | 443 |
| M2-215 | hecho | 2 | 4.3 | 443 |
| M2-216 | hecho | 4 | 4.5 | 443 |
| M2-217 | hecho | 1 | 4.5 | 443 |
| M2-218 | hecho | 7 | 4.3 | 446 |
| M2-219 | hecho | 8 | 4.3 | 452 |
| M2-220 | hecho | 5 | 4.3 | 443 |
| M2-221 | hecho | 6 | 4.3 | 444 |
| M2-222 | hecho | 3 | 4.3 | 443 |
| M2-223 | hecho | 2 | 4.2 | 452 |
| M2-224 | hecho | 4 | 4.3 | 443 |
| M2-225 | hecho | 1 | 4.5 | 443 |
| M2-226 | hecho | 7 | 4.2 | 443 |
| M2-227 | hecho | 8 | 4.1 | 443 |
| M2-228 | hecho | 5 | 4.2 | 443 |
| M2-229 | hecho | 6 | 4.2 | 444 |
| M2-230 | hecho | 3 | 4.4 | 451 |
| M2-231 | hecho | 2 | 4.2 | 443 |
| M2-232 | hecho | 4 | 4.2 | 446 |
| M2-233 | hecho | 1 | 4.4 | 442 |
| M2-234 | hecho | 7 | 4.2 | 443 |
| M2-235 | hecho | 8 | 4.2 | 451 |
| M2-236 | hecho | 5 | 4.2 | 444 |
| M2-237 | hecho | 6 | 4.2 | 443 |
| M2-238 | hecho | 3 | 4.2 | 443 |
| M2-239 | hecho | 2 | 3.2 | 444 |
| M2-240 | hecho | 4 | 4.2 | 444 |
| M2-241 | fallido | 4 | 10.6 | 432 |
| M2-242 | hecho | 6 | 1.0 | 427 |
| M2-243 | hecho | 8 | 1.7 | 517 |
| M2-244 | hecho | 7 | 2.1 | 663 |
| M2-245 | hecho | 1 | 3.7 | 741 |
| M2-246 | hecho | 5 | 1.7 | 516 |
| M2-247 | hecho | 1 | 2.4 | 1285 |

## Ficheros generados

- `data/processed/zona_paso.parquet`
- `data/raw`
- `results/metrics/determinismo.csv`
- `results/metrics/sensibilidad.csv`

## Siguiente paso

Hay fallos. Revisa este resumen: «M2 ha fallado, revisa RESUMEN_M2.md».
Para repetir solo lo fallido: `python scripts/run_block.py M2 --force-job M2-241`
