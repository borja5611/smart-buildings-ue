"""Resume la comparación de las políticas de control para el informe.

Lee results/metrics/comparacion_pareada.csv (lo escribe el notebook 07) y escribe
results/metrics/control_resumen.csv con las tres comparaciones que se citan.

Uso: python scripts/planb/tabla_control.py
"""
from pathlib import Path

import pandas as pd

METRICS = Path(__file__).resolve().parents[2] / "results" / "metrics"
COMPARACIONES = [("v2", "pid_water"), ("v2", "v1"), ("v1", "pid_water")]
CONJUNTOS = [("kit", "todos"), ("kit", "test"), ("nuevo", "edificios nuevos"), ("nuevo", "todos")]


def main() -> None:
    pares = pd.read_csv(METRICS / "comparacion_pareada.csv")
    filas = []
    for conjunto, grupo in CONJUNTOS:
        for politica, rival in COMPARACIONES:
            f = pares[(pares["conjunto"] == conjunto) & (pares["grupo"] == grupo)
                      & (pares["politica"] == politica) & (pares["frente_a"] == rival)]
            if f.empty:
                continue
            f = f.iloc[0]
            filas.append({
                "conjunto": conjunto, "grupo": grupo, "politica": politica, "frente_a": rival, "episodios": int(f["n"]),
                "media": f["media"], "media_rival": f["media_rival"], "diferencia": f["diferencia"],
                "ic95_bajo": f["ic95_bajo"], "ic95_alto": f["ic95_alto"], "gana_en": int(f["gana_en"]),
                "reduccion_pct": 100 * (1 - f["media"] / f["media_rival"]),
                "concluyente": bool(f["ic95_alto"] < 0 or f["ic95_bajo"] > 0),
            })
    tabla = pd.DataFrame(filas)
    tabla.to_csv(METRICS / "control_resumen.csv", index=False)
    print(tabla.round(5).to_string(index=False))


if __name__ == "__main__":
    main()
