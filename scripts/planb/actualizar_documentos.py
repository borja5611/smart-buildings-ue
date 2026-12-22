"""Pone al día los bloques del README y del reparto de tareas que dependen del equipo y de las cifras.

Lee entrega/equipo.json y results/metrics/informe_numeros.json y reescribe lo que hay entre las marcas
`<!-- generado:NOMBRE -->` y `<!-- /generado:NOMBRE -->` de README.md y de entrega/informe/07_reparto_tareas.md.
Así, al cambiar el equipo o repetir un notebook, basta con ejecutarlo otra vez: nada se copia a mano.

Uso: python scripts/planb/actualizar_documentos.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
HUECO = "[COMPLETAR"
ROLES = {"P1": "P1 · Coordinación e integración", "P2": "P2 · Simulador y datos", "P3": "P3 · Control",
         "P3-calidad": "P3 · Revisión y pruebas", "P4": "P4 · Modelos y optimización", "P5": "P5 · Evaluación e informe"}


def leer(ruta: str) -> dict:
    return json.loads((RAIZ / ruta).read_text(encoding="utf-8"))


def miembros(equipo: dict) -> list[dict]:
    return [p for p in equipo.get("miembros", []) if (p.get("nombre") or "").strip()]


def celda(texto: str) -> str:
    return "*por completar*" if HUECO in texto else texto.replace("|", "\\|")


def tabla_equipo(equipo: dict) -> str:
    filas = ["| Persona | Roles | Aportaciones |", "|---|---|---|"]
    for p in miembros(equipo):
        roles = ", ".join(ROLES.get(r, r) for r in p.get("roles", []))
        filas.append(f"| {celda(p['nombre'])} | {roles} | {celda(p.get('aportaciones', ''))} |")
    return "\n".join(filas)


def forma_de_trabajo(equipo: dict) -> str:
    texto = (equipo.get("forma_de_trabajo") or "").strip()
    partes = [texto if texto and HUECO not in texto else
              "*Por completar: cómo trabajó el equipo (ramas, revisiones y reuniones). Se escribe en `entrega/equipo.json`.*"]
    declaracion = (equipo.get("declaracion_ia") or "").strip()
    if declaracion:
        partes.append(declaracion)
    return "\n\n".join(partes)


def tabla_resultados(n: dict) -> str:
    return "\n".join([
        "| Tarea | Resultado | Referencia sencilla | Dónde |",
        "|---|---|---|---|",
        f"| **Regresión:** cambio de temperatura de una zona en 5 minutos | {n['final_reg_nombre'].capitalize()}: error medio de "
        f"**{n['test_nuevo_reg_final_mae']} °C** con edificios y clima nuevos, el test independiente ({n['cv_reg_final_mae']} °C en validación) | "
        f"Suponer que nada cambia: {n['test_nuevo_reg_nada_mae']} °C | [notebook 08](notebooks/08_modelos.ipynb), [09](notebooks/09_evaluacion.ipynb) |",
        f"| **Clasificación:** ¿saldrá la zona de su banda en la hora siguiente? | {n['final_cls_nombre'].capitalize()}: F1 de "
        f"**{n['test_nuevo_cls_final_f1']}** y área ROC de {n['test_nuevo_cls_final_auc']} en el test independiente; F1 de "
        f"{n['test_alarma_ind_dentro_f1']} contando solo las zonas que aún están dentro de la banda | Persistencia: F1 de "
        f"{n['test_nuevo_cls_pers_f1']}, y no avisa de ninguna de las que están dentro | [notebook 08](notebooks/08_modelos.ipynb), [09](notebooks/09_evaluacion.ipynb) |",
        f"| **Comprobación secundaria:** edificio del kit reservado | Error de {n['test_kit_reg_final_mae']} °C y F1 de {n['test_kit_cls_final_f1']} | "
        f"{n['test_kit_reg_nada_mae']} °C y F1 de {n['test_kit_cls_pers_f1']} | [notebook 09](notebooks/09_evaluacion.ipynb) |",
        f"| **No supervisado:** grupos de zonas y anomalías | {n['clu_k']} grupos (silueta de {n['clu_silueta']}) y {n['ano_n']} zonas singulares "
        f"(el 3 % más raro, no averías); usar el grupo como variable cambia el error un {n['var_grupo_cambio_pct']} | — | "
        f"[notebook 09](notebooks/09_evaluacion.ipynb) |",
        f"| **Control:** política v2 en {n['ctrl_kit_n']} escenarios de 30 días | Puntuación media de **{n['ctrl_kit_v2_media']}** (menor es mejor); "
        f"gana en {n['ctrl_kit_v2_vs_pidwater_gana']} de {n['ctrl_kit_n']} y cuesta un {n['en_usd_ahorro_pct']} menos en dólares | "
        f"Mejor referencia del kit: {n['ctrl_kit_pidwater_media']} | [notebook 07](notebooks/07_politica_v2.ipynb) |",
    ])


def enlace_informe() -> str:
    """Enlace al PDF que haya en entrega/: el definitivo o, mientras falten datos del equipo, el borrador."""
    base = "VAL_PGIA02_UA2_AA01_Grupal_22221841"
    definitivo, borrador = RAIZ / "entrega" / f"{base}.pdf", RAIZ / "entrega" / f"{base}_BORRADOR.pdf"
    compacta = next((RAIZ / "entrega" / f"{base}_V2{sufijo}.pdf" for sufijo in ("", "_BORRADOR")
                     if (RAIZ / "entrega" / f"{base}_V2{sufijo}.pdf").exists()), None)
    extra = (f" Hay también una versión compacta, de 12 páginas en total: [`entrega/{compacta.name}`](entrega/{compacta.name})."
             if compacta else "")
    if definitivo.exists():
        return f"El informe completo está en [`entrega/{definitivo.name}`](entrega/{definitivo.name}).{extra}"
    if borrador.exists():
        return (f"El informe completo está en [`entrega/{borrador.name}`](entrega/{borrador.name}).{extra} Son borradores hasta que "
                "estén los nombres del equipo en `entrega/equipo.json`.")
    return "El informe se genera con `entrega/informe/generador/` (ver su README)."


def sustituir(ruta: str, bloques: dict[str, str]) -> None:
    fichero = RAIZ / ruta
    texto = fichero.read_text(encoding="utf-8")
    for nombre, contenido in bloques.items():
        patron = re.compile(rf"(<!-- generado:{nombre} -->\n).*?(<!-- /generado:{nombre} -->)", re.S)
        if not patron.search(texto):
            raise SystemExit(f"{ruta}: falta el bloque «{nombre}»")
        texto = patron.sub(lambda m: m.group(1) + contenido + "\n" + m.group(2), texto)
    fichero.write_text(texto, encoding="utf-8", newline="\n")
    print(f"{ruta}: {', '.join(bloques)}")


def main() -> int:
    equipo, numeros = leer("entrega/equipo.json"), leer("results/metrics/informe_numeros.json")
    sustituir("README.md", {"equipo": tabla_equipo(equipo), "resultados": tabla_resultados(numeros), "informe": enlace_informe()})
    sustituir("entrega/informe/07_reparto_tareas.md", {"equipo": tabla_equipo(equipo), "forma": forma_de_trabajo(equipo)})
    pendientes = [p["nombre"] for p in miembros(equipo) if HUECO in json.dumps(p, ensure_ascii=False)]
    if pendientes or HUECO in str(equipo.get("forma_de_trabajo", "")):
        print("Aviso: quedan huecos en entrega/equipo.json; salen como «por completar».")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
