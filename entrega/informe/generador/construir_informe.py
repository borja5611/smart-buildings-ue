"""Construye el informe en Word a partir del texto en Markdown y de las cifras del repositorio.

Lee:
    entrega/equipo.json                      nombres, expedientes y reparto
    results/metrics/informe_numeros.json     todas las cifras, ya formateadas
    entrega/informe/final/*.md               el texto, con marcadores

Escribe:
    entrega/VAL_PGIA02_UA2_AA01_Grupal_22221841.docx
    y, con --pdf, el PDF (lo exporta Word; ver exportar_pdf.ps1)

Modo A: si existe entrega/plantilla/referencia.docx, se usa como base (portada, cabecera, pie, estilos e índice).
Modo B: si no existe, el documento se construye desde cero con las mismas medidas.

Uso: .venv-informe/Scripts/python entrega/informe/generador/construir_informe.py [--pdf] [--v2] [--modo A|B] [--salida ruta.docx]

Con --v2 se construye la versión compacta: el texto de entrega/informe/final_v2, letra de 10 puntos, márgenes más
estrechos, ficha e índice en la misma página y bibliografía a continuación del texto. Se guarda con el sufijo _V2.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, nsmap, qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree

RAIZ = Path(__file__).resolve().parents[3]
FINAL = RAIZ / "entrega" / "informe" / "final"
FINAL_V2 = RAIZ / "entrega" / "informe" / "final_v2"
PLANTILLA = RAIZ / "entrega" / "plantilla"
PLANB = RAIZ / "entrega" / "planb"
NOMBRE = "VAL_PGIA02_UA2_AA01_Grupal_22221841"
NS = {"w": nsmap["w"]}
HUECO = "[COMPLETAR"

# Medidas de la página. Los márgenes laterales y las distancias de cabecera y pie son los de la plantilla; el superior y el
# inferior son los previstos (3,5 y 2,5 cm), algo menores que los de la plantilla (4,0 y 3,25), para respetar el límite de páginas.
ANCHO_TEXTO_CM = 15.0
MARGENES_CM = {"left": 3.0, "right": 3.0, "top": 3.5, "bottom": 2.5, "header": 1.25, "footer": 1.25}
GRIS_CABECERA, GRIS_BORDE = "D9D9D9", "BFBFBF"
TAM_TABLA, TAM_PIE = 9.5, 9.5

# Medidas que cambian entre la versión normal y la compacta (--v2). Tamaños en puntos; None deja lo que tenga la plantilla.
PERFIL = {"nombre": "normal", "tam_normal": None, "tam_h1": None, "tam_h2": None, "tam_bibliografia": None,
          "h1_antes": 18, "h1_despues": 8, "h2_antes": 12, "h2_despues": 4, "parrafo_despues": 6, "lista_despues": 3,
          "figura_antes": 6, "pie_despues": 9, "ficha_interlineado": 2.0, "ficha_espacio": 6,
          "salto_indice": True, "salto_bibliografia": True, "sangria_lista_cm": 0.7}
COMPACTO = {"nombre": "compacto", "tam_normal": 10, "tam_h1": 14, "tam_h2": 11.5, "tam_bibliografia": 8.5,
            "h1_antes": 11, "h1_despues": 4, "h2_antes": 7, "h2_despues": 2, "parrafo_despues": 4, "lista_despues": 2,
            "figura_antes": 3, "pie_despues": 6, "ficha_interlineado": 1.15, "ficha_espacio": 3,
            "salto_indice": False, "salto_bibliografia": False, "sangria_lista_cm": 0.6}


def usar_perfil_compacto():
    """Activa las medidas de la versión compacta. Hay que llamarla antes de leer el texto."""
    global ANCHO_TEXTO_CM, TAM_TABLA, TAM_PIE
    PERFIL.update(COMPACTO)
    MARGENES_CM.update({"left": 2.5, "right": 2.5, "top": 3.0, "bottom": 2.0})
    ANCHO_TEXTO_CM = 21.0 - MARGENES_CM["left"] - MARGENES_CM["right"]
    TAM_TABLA, TAM_PIE = 8.5, 8.5


ROLES = {"P1": "P1 · Coordinación e integración", "P2": "P2 · Simulador y datos", "P3": "P3 · Control",
         "P3-calidad": "P3 · Revisión y pruebas", "P4": "P4 · Modelos y optimización", "P5": "P5 · Evaluación e informe"}


def xp(elemento, consulta):
    return etree._Element.xpath(elemento, consulta, namespaces=NS)


class ErrorInforme(SystemExit):
    def __init__(self, mensaje):
        super().__init__(f"ERROR: {mensaje}")


# ----------------------------------------------------------------------------------------------------------------------
# Texto: lectura del Markdown y marcadores
# ----------------------------------------------------------------------------------------------------------------------
RE_FIGURA = re.compile(r"^!\[Figura:\s*(?P<pie>.+?)\]\((?P<ruta>[^)|]+)\)(?:\{ancho=(?P<ancho>[\d.,]+)\})?\s*$")
RE_PAREJA = re.compile(r"^!!\[Figura:\s*(?P<pie>.+?)\]\((?P<a>[^)|]+)\|(?P<b>[^)|]+)\)\s*$")
RE_PIE_TABLA = re.compile(r"^Tabla(?:\[(?P<etiqueta>[\w-]+)\])?:\s*(?P<pie>.+)$")
RE_MARCADOR = re.compile(r"\{\{(\w+):([^}]+)\}\}")
RE_NUMERO = re.compile(r"^[−\-+±<>≈~]?\s?[\d.,  ]+(\s?(%|°C|s|min|MB|veces|σ|×))?(\s?±\s?[\d.,]+)?$")


def leer_bloques(texto: str) -> list[dict]:
    """Convierte el Markdown permitido en una lista de bloques."""
    bloques, lineas, i = [], texto.replace("\r\n", "\n").split("\n"), 0
    pie_tabla = None
    while i < len(lineas):
        linea = lineas[i].rstrip()
        if not linea.strip():
            i += 1
            continue
        if linea.startswith("<!--"):
            while "-->" not in lineas[i]:
                i += 1
            i += 1
            continue
        if linea.startswith("## "):
            bloques.append({"tipo": "h2", "texto": linea[3:].strip()})
        elif linea.startswith("# "):
            bloques.append({"tipo": "h1", "texto": linea[2:].strip()})
        elif m := RE_PAREJA.match(linea):
            bloques.append({"tipo": "pareja", "pie": m["pie"], "rutas": [m["a"].strip(), m["b"].strip()]})
        elif m := RE_FIGURA.match(linea):
            ancho = float(m["ancho"].replace(",", ".")) if m["ancho"] else ANCHO_TEXTO_CM
            bloques.append({"tipo": "figura", "pie": m["pie"], "rutas": [m["ruta"].strip()], "ancho": min(ancho, ANCHO_TEXTO_CM)})
        elif (m := RE_PIE_TABLA.match(linea)) and i + 1 < len(lineas) and lineas[i + 1].lstrip().startswith(("|", "{anchos=")):
            pie_tabla = (m["etiqueta"], m["pie"])
        elif linea.lstrip().startswith("|"):
            filas = []
            while i < len(lineas) and lineas[i].lstrip().startswith("|"):
                filas.append([c.strip() for c in lineas[i].strip().strip("|").split("|")])
                i += 1
            alineacion = [("d" if c.endswith(":") and not c.startswith(":") else "c" if c.startswith(":") and c.endswith(":") else "i")
                          for c in filas[1]]
            anchos = None
            if bloques and bloques[-1]["tipo"] == "anchos":
                anchos = bloques.pop()["valores"]
            bloques.append({"tipo": "tabla", "cabecera": filas[0], "filas": filas[2:], "alineacion": alineacion,
                            "etiqueta": pie_tabla[0] if pie_tabla else None, "pie": pie_tabla[1] if pie_tabla else None, "anchos": anchos})
            pie_tabla = None
            continue
        elif linea.startswith("{anchos="):
            bloques.append({"tipo": "anchos", "valores": [float(v) for v in linea[8:].rstrip("}").split(",")]})
        elif linea.startswith("- "):
            elementos = []
            while i < len(lineas) and (lineas[i].startswith("- ") or (lineas[i].startswith("  ") and lineas[i].strip())):
                if lineas[i].startswith("- "):
                    elementos.append(lineas[i][2:].strip())
                else:
                    elementos[-1] += " " + lineas[i].strip()
                i += 1
            bloques.append({"tipo": "lista", "elementos": elementos})
            continue
        elif linea.strip() == "{{salto_de_pagina}}":
            bloques.append({"tipo": "salto"})
        elif m := re.fullmatch(r"\{\{equipo:(\w+)\}\}", linea.strip()):
            bloques.append({"tipo": "equipo", "campo": m[1]})
        else:
            parrafo = [linea.strip()]
            while i + 1 < len(lineas) and lineas[i + 1].strip() and not re.match(r"^(#|- |\||!\[|!!\[|\{\{equipo:|\{anchos=|Tabla(\[[\w-]+\])?:)", lineas[i + 1]):
                i += 1
                parrafo.append(lineas[i].strip())
            bloques.append({"tipo": "parrafo", "texto": " ".join(parrafo)})
        i += 1
    return bloques


def numerar(bloques: list[dict]) -> tuple[dict, dict]:
    """Asigna «Figura N» y «Tabla N» por orden de aparición y numera los títulos."""
    figuras, tablas, n_fig, n_tab, n1, n2 = {}, {}, 0, 0, 0, 0
    for b in bloques:
        if b["tipo"] in ("figura", "pareja"):
            n_fig += 1
            b["numero"] = n_fig
            for ruta in b["rutas"]:
                figuras[Path(ruta).stem] = n_fig
        elif b["tipo"] == "tabla" and b["pie"]:
            n_tab += 1
            b["numero"] = n_tab
            if b["etiqueta"]:
                tablas[b["etiqueta"]] = n_tab
        elif b["tipo"] == "equipo" and b["campo"] == "tabla":   # la tabla de reparto la escribe el programa
            n_tab += 1
            b["numero"] = tablas["reparto"] = n_tab
        elif b["tipo"] == "h1":
            n1, n2 = n1 + 1, 0
            b["numero"] = f"{n1}."
        elif b["tipo"] == "h2":
            n2 += 1
            b["numero"] = f"{n1}.{n2}"
    return figuras, tablas


class Marcadores:
    """Sustituye {{n:clave}}, {{fig:nombre}} y {{tab:etiqueta}}; anota los que faltan."""

    def __init__(self, numeros: dict, figuras: dict, tablas: dict, equipo: dict):
        self.numeros, self.figuras, self.tablas, self.equipo = numeros, figuras, tablas, equipo
        self.faltan: set[str] = set()
        self.usados: set[str] = set()

    def __call__(self, texto: str) -> str:
        def cambio(m):
            tipo, clave = m[1], m[2].strip()
            if tipo == "n" and clave in self.numeros and not clave.startswith("_"):
                self.usados.add(clave)
                return str(self.numeros[clave])
            if tipo == "fig" and clave in self.figuras:
                return f"figura {self.figuras[clave]}"
            if tipo == "tab" and clave in self.tablas:
                return f"tabla {self.tablas[clave]}"
            if tipo == "equipo" and clave == "repositorio":
                return f"[{self.equipo['repositorio']}]({self.equipo['repositorio']})"
            self.faltan.add(m[0])
            return m[0]
        return RE_MARCADOR.sub(cambio, texto)


RE_EN_LINEA = re.compile(r"(\*\*\*[^*]+\*\*\*|\*\*.+?\*\*|\*[^*\s][^*]*?\*|`[^`]+`|\[[^\]]+\]\((?:[^()]|\([^()]*\))+\))")


def trozos(texto: str) -> list[tuple[str, dict]]:
    """Parte un texto en trozos con formato: negrita, cursiva, enlace."""
    salida = []
    for parte in RE_EN_LINEA.split(texto):
        if not parte:
            continue
        if parte.startswith("***") and parte.endswith("***") and len(parte) > 6:
            salida.append((parte[3:-3], {"negrita": True, "cursiva": True}))
        elif parte.startswith("**") and parte.endswith("**") and len(parte) > 4:
            for sub, fmt in trozos(parte[2:-2]):
                salida.append((sub, {**fmt, "negrita": True}))
        elif parte.startswith("*") and parte.endswith("*") and len(parte) > 2:
            salida.append((parte[1:-1], {"cursiva": True}))
        elif parte.startswith("`") and parte.endswith("`"):
            salida.append((parte[1:-1], {}))
        elif parte.startswith("[") and (m := re.fullmatch(r"\[([^\]]+)\]\(((?:[^()]|\([^()]*\))+)\)", parte)):
            salida.append((m[1], {"enlace": m[2]}))
        else:
            salida.append((parte, {}))
    return salida


def texto_plano(texto: str) -> str:
    return "".join(t for t, _ in trozos(texto))


# ----------------------------------------------------------------------------------------------------------------------
# Piezas de Word
# ----------------------------------------------------------------------------------------------------------------------
def poner_run(parrafo, texto: str, negrita=None, cursiva=None, tam=None, color=None):
    """Añade texto; los huecos [COMPLETAR…] se resaltan en amarillo."""
    creados = []
    for parte in re.split(r"(\[COMPLETAR[^\]]*\])", texto):
        if not parte:
            continue
        run = parrafo.add_run(parte)
        if negrita is not None:
            run.bold = negrita
        if cursiva is not None:
            run.italic = cursiva
        if tam:
            run.font.size = Pt(tam)
        if color:
            run.font.color.rgb = RGBColor.from_string(color)
        if parte.startswith(HUECO):
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
        creados.append(run)
    return creados


def poner_enlace(parrafo, texto: str, url: str, tam=None):
    rid = parrafo.part.relate_to(url, RT.HYPERLINK, is_external=True)
    enlace = OxmlElement("w:hyperlink")
    enlace.set(qn("r:id"), rid)
    enlace.set(qn("w:history"), "1")
    run = OxmlElement("w:r")
    propiedades = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    subrayado = OxmlElement("w:u")
    subrayado.set(qn("w:val"), "single")
    propiedades.extend([color, subrayado])
    if tam:
        for etiqueta in ("w:sz", "w:szCs"):
            t = OxmlElement(etiqueta)
            t.set(qn("w:val"), str(int(tam * 2)))
            propiedades.append(t)
    t = OxmlElement("w:t")
    t.text = texto
    t.set(qn("xml:space"), "preserve")
    run.extend([propiedades, t])
    enlace.append(run)
    parrafo._p.append(enlace)


def escribir(parrafo, texto: str, tam=None, negrita=None, cursiva=None):
    """Escribe un texto con formato en línea dentro de un párrafo."""
    for parte, fmt in trozos(texto):
        if "enlace" in fmt:
            poner_enlace(parrafo, parte, fmt["enlace"], tam)
        else:
            poner_run(parrafo, parte, negrita=True if fmt.get("negrita") else negrita, cursiva=True if fmt.get("cursiva") else cursiva, tam=tam)


def campo(parrafo, instruccion: str, provisional: str = ""):
    """Inserta un campo de Word (PAGE, TOC…)."""
    for tipo in ("begin", None, "separate", "texto", "end"):
        run = parrafo.add_run()
        if tipo == "texto":
            run.text = provisional
            continue
        if tipo is None:
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = f" {instruccion} "
            run._r.append(instr)
            continue
        marca = OxmlElement("w:fldChar")
        marca.set(qn("w:fldCharType"), tipo)
        run._r.append(marca)


def formato_parrafo(parrafo, antes=None, despues=None, interlineado=None, alinear=None, con_siguiente=None, junto=None):
    f = parrafo.paragraph_format
    if antes is not None:
        f.space_before = Pt(antes)
    if despues is not None:
        f.space_after = Pt(despues)
    if interlineado is not None:
        f.line_spacing = interlineado
    if alinear is not None:
        parrafo.alignment = alinear
    if con_siguiente is not None:
        f.keep_with_next = con_siguiente
    if junto is not None:
        f.keep_together = junto


def sombrear(celda, color: str):
    celda._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{color}"/>'))


def bordes_tabla(tabla, color: str | None, grosor_octavos: int = 4):
    propiedades = tabla._tbl.tblPr
    for viejo in xp(propiedades, "./w:tblBorders"):
        propiedades.remove(viejo)
    valor = "single" if color else "nil"
    lados = "".join(f'<w:{lado} w:val="{valor}" w:sz="{grosor_octavos}" w:space="0" w:color="{color or "auto"}"/>'
                    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"))
    propiedades.append(parse_xml(f'<w:tblBorders {nsdecls("w")}>{lados}</w:tblBorders>'))


def margenes_celda(tabla, cm: float):
    propiedades = tabla._tbl.tblPr
    for viejo in xp(propiedades, "./w:tblCellMar"):
        propiedades.remove(viejo)
    twips = int(cm * 567)
    propiedades.append(parse_xml(
        f'<w:tblCellMar {nsdecls("w")}><w:top w:w="28" w:type="dxa"/><w:left w:w="{twips}" w:type="dxa"/>'
        f'<w:bottom w:w="28" w:type="dxa"/><w:right w:w="{twips}" w:type="dxa"/></w:tblCellMar>'))


def anchos_tabla(tabla, anchos_cm: list[float]):
    tabla.autofit = False
    propiedades = tabla._tbl.tblPr
    for viejo in xp(propiedades, "./w:tblW") + xp(propiedades, "./w:tblLayout"):
        propiedades.remove(viejo)
    propiedades.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{int(sum(anchos_cm) * 567)}" w:type="dxa"/>'))
    propiedades.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    for fila in tabla.rows:
        for celda, ancho in zip(fila.cells, anchos_cm):
            celda.width = Cm(ancho)
    for columna, ancho in zip(tabla.columns, anchos_cm):
        columna.width = Cm(ancho)


def repetir_cabecera(fila):
    fila._tr.get_or_add_trPr().append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))


def no_partir_fila(fila):
    fila._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))


class Escritor:
    """Añade al documento los bloques del texto con el formato del informe."""

    def __init__(self, documento, marcadores: Marcadores, carpeta_texto: Path = FINAL):
        self.doc, self.m, self.carpeta_texto = documento, marcadores, carpeta_texto
        self.lista_id = self._crear_lista()
        self.primer_h1 = True
        self.figuras_faltan: list[str] = []

    def _crear_lista(self) -> int:
        """Define una lista de puntos propia, para no depender de las de la plantilla."""
        numeracion = self.doc.part.numbering_part.element
        usados_abs = [int(v) for v in xp(numeracion, "./w:abstractNum/@w:abstractNumId")] or [0]
        usados_num = [int(v) for v in xp(numeracion, "./w:num/@w:numId")] or [0]
        abs_id, num_id = max(usados_abs) + 1, max(usados_num) + 1
        abstracta = parse_xml(
            f'<w:abstractNum {nsdecls("w")} w:abstractNumId="{abs_id}"><w:multiLevelType w:val="hybridMultilevel"/>'
            f'<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/>'
            f'<w:pPr><w:ind w:left="397" w:hanging="284"/></w:pPr><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:hint="default"/></w:rPr>'
            f'</w:lvl></w:abstractNum>')
        primera_num = xp(numeracion, "./w:num")
        if primera_num:
            primera_num[0].addprevious(abstracta)
        else:
            numeracion.append(abstracta)
        numeracion.append(parse_xml(f'<w:num {nsdecls("w")} w:numId="{num_id}"><w:abstractNumId w:val="{abs_id}"/></w:num>'))
        return num_id

    # --- bloques -------------------------------------------------------------------------------------------------
    def titulo(self, bloque, nivel: int):
        texto = texto_plano(self.m(bloque["texto"]))
        if nivel == 1:
            parrafo = self.doc.add_paragraph(style="Heading 1")
            poner_run(parrafo, f"{bloque['numero']} {texto.upper()}")
            if self.primer_h1 or ("BIBLIOGRAF" in texto.upper() and PERFIL["salto_bibliografia"]):
                parrafo.paragraph_format.page_break_before = True
            self.primer_h1 = False
        else:
            parrafo = self.doc.add_paragraph(style="Heading 2")
            poner_run(parrafo, f"{bloque['numero']} {texto}")
        parrafo.alignment = WD_ALIGN_PARAGRAPH.LEFT
        return parrafo

    def parrafo(self, texto: str, bibliografia: bool = False):
        parrafo = self.doc.add_paragraph(style="Normal")
        escribir(parrafo, self.m(texto), tam=PERFIL["tam_bibliografia"] if bibliografia else None)
        if bibliografia:
            parrafo.paragraph_format.left_indent = Cm(1.27)
            parrafo.paragraph_format.first_line_indent = Cm(-1.27)
            formato_parrafo(parrafo, antes=0, despues=PERFIL["parrafo_despues"], alinear=WD_ALIGN_PARAGRAPH.LEFT, junto=True)
        return parrafo

    def lista(self, elementos: list[str]):
        for elemento in elementos:
            parrafo = self.doc.add_paragraph(style="List Paragraph")
            propiedades = parrafo._p.get_or_add_pPr()
            propiedades.append(parse_xml(f'<w:numPr {nsdecls("w")}><w:ilvl w:val="0"/><w:numId w:val="{self.lista_id}"/></w:numPr>'))
            formato_parrafo(parrafo, antes=0, despues=PERFIL["lista_despues"])
            parrafo.paragraph_format.left_indent = Cm(PERFIL["sangria_lista_cm"])
            parrafo.paragraph_format.first_line_indent = Cm(-0.5)
            escribir(parrafo, self.m(elemento))

    def pie(self, etiqueta: str, texto: str, con_siguiente: bool):
        parrafo = self.doc.add_paragraph(style="Normal")
        formato_parrafo(parrafo, antes=4 if con_siguiente else 3, despues=3 if con_siguiente else PERFIL["pie_despues"], interlineado=1.0,
                        alinear=WD_ALIGN_PARAGRAPH.CENTER, con_siguiente=con_siguiente, junto=True)
        poner_run(parrafo, f"{etiqueta} ", negrita=True, cursiva=True, tam=TAM_PIE)
        escribir(parrafo, self.m(texto), tam=TAM_PIE, cursiva=True)
        return parrafo

    def _ruta_figura(self, ruta: str) -> Path | None:
        for base in (RAIZ, self.carpeta_texto):
            candidata = (base / ruta).resolve()
            if candidata.exists():
                return candidata
        self.figuras_faltan.append(ruta)
        return None

    def figura(self, bloque):
        ruta = self._ruta_figura(bloque["rutas"][0])
        if ruta is None:
            return
        parrafo = self.doc.add_paragraph(style="Normal")
        formato_parrafo(parrafo, antes=PERFIL["figura_antes"], despues=0, interlineado=1.0, alinear=WD_ALIGN_PARAGRAPH.CENTER, con_siguiente=True)
        parrafo.add_run().add_picture(str(ruta), width=Cm(bloque["ancho"]))
        self.pie(f"Figura {bloque['numero']}.", bloque["pie"], con_siguiente=False)

    def pareja(self, bloque):
        rutas = [self._ruta_figura(r) for r in bloque["rutas"]]
        if None in rutas:
            return
        tabla = self.doc.add_table(rows=1, cols=2)
        tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
        bordes_tabla(tabla, None)
        margenes_celda(tabla, 0.05)
        anchos_tabla(tabla, [ANCHO_TEXTO_CM / 2] * 2)
        no_partir_fila(tabla.rows[0])
        for celda, ruta in zip(tabla.rows[0].cells, rutas):
            parrafo = celda.paragraphs[0]
            formato_parrafo(parrafo, antes=6, despues=0, interlineado=1.0, alinear=WD_ALIGN_PARAGRAPH.CENTER, con_siguiente=True)
            parrafo.add_run().add_picture(str(ruta), width=Cm(ANCHO_TEXTO_CM / 2 - 0.15))
        self.pie(f"Figura {bloque['numero']}.", bloque["pie"], con_siguiente=False)

    def tabla(self, bloque):
        cabecera = [self.m(c) for c in bloque["cabecera"]]
        filas = [[self.m(c) for c in fila] for fila in bloque["filas"]]
        if bloque["pie"]:
            self.pie(f"Tabla {bloque['numero']}.", bloque["pie"], con_siguiente=True)
        n = len(cabecera)
        tabla = self.doc.add_table(rows=1 + len(filas), cols=n)
        tabla.style = "Table Grid"
        tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
        bordes_tabla(tabla, GRIS_BORDE, 4)
        margenes_celda(tabla, 0.1)
        if bloque["anchos"] and len(bloque["anchos"]) == n:
            pesos = bloque["anchos"]
        else:   # reparto según lo largo del contenido, con un mínimo y un máximo razonables
            largos = [max([len(texto_plano(cabecera[j])) * 1.15] + [len(texto_plano(f[j])) for f in filas if j < len(f)]) for j in range(n)]
            pesos = [min(max(v, 6), 60) for v in largos]
        anchos_tabla(tabla, [ANCHO_TEXTO_CM * p / sum(pesos) for p in pesos])
        repetir_cabecera(tabla.rows[0])
        es_numero = [all(RE_NUMERO.match(texto_plano(f[j]).strip()) or texto_plano(f[j]).strip() in ("", "—", "-") for f in filas if j < len(f))
                     and any(RE_NUMERO.match(texto_plano(f[j]).strip()) for f in filas if j < len(f)) for j in range(n)]
        for i, contenido in enumerate([cabecera] + filas):
            no_partir_fila(tabla.rows[i])
            for j in range(n):
                celda = tabla.rows[i].cells[j]
                parrafo = celda.paragraphs[0]
                parrafo.style = self.doc.styles["Normal"]
                alinear = bloque["alineacion"][j] if j < len(bloque["alineacion"]) else "i"
                derecha = alinear == "d" or (alinear == "i" and es_numero[j])
                formato_parrafo(parrafo, antes=1, despues=1, interlineado=1.0, con_siguiente=i < len(filas) and len(filas) <= 14,
                                alinear=WD_ALIGN_PARAGRAPH.RIGHT if derecha else WD_ALIGN_PARAGRAPH.CENTER if alinear == "c" else WD_ALIGN_PARAGRAPH.LEFT)
                escribir(parrafo, contenido[j] if j < len(contenido) else "", tam=TAM_TABLA, negrita=True if i == 0 else None)
                if i == 0:
                    sombrear(celda, GRIS_CABECERA)
        separador = self.doc.add_paragraph(style="Normal")
        formato_parrafo(separador, antes=0, despues=2, interlineado=1.0)
        poner_run(separador, " ", tam=4)
        return tabla

    def equipo(self, campo_json: str, numero: int = 0):
        equipo = self.m.equipo
        if campo_json == "tabla":
            filas = [[f"**{p['nombre']}**", ", ".join(ROLES.get(r, r) for r in p.get("roles", [])), p.get("aportaciones", "")]
                     for p in miembros(equipo)]
            self.tabla({"cabecera": ["Persona", "Roles", "Aportaciones"], "filas": filas, "alineacion": ["i", "i", "i"],
                        "etiqueta": "reparto", "pie": "Reparto de tareas del equipo.", "numero": numero,
                        "anchos": [3.2, 3.3, 8.5]})
        elif campo_json in ("forma_de_trabajo", "declaracion_ia"):
            valor = (equipo.get(campo_json) or "").strip()
            if valor:
                self.parrafo(valor)
        elif campo_json == "datos_completos":
            enlace = (equipo.get("enlace_datos_completos") or "").strip()
            if enlace:
                self.parrafo(f"El conjunto completo, que no cabe en el repositorio, está en [{enlace}]({enlace}).")
        else:
            raise ErrorInforme(f"marcador de equipo desconocido: {campo_json}")

    def escribir_todo(self, bloques: list[dict]):
        en_bibliografia = False
        for b in bloques:
            tipo = b["tipo"]
            if tipo == "h1":
                en_bibliografia = "BIBLIOGRAF" in b["texto"].upper()
                self.titulo(b, 1)
            elif tipo == "h2":
                self.titulo(b, 2)
            elif tipo == "parrafo":
                self.parrafo(b["texto"], bibliografia=en_bibliografia)
            elif tipo == "lista":
                self.lista(b["elementos"])
            elif tipo == "figura":
                self.figura(b)
            elif tipo == "pareja":
                self.pareja(b)
            elif tipo == "tabla":
                self.tabla(b)
            elif tipo == "equipo":
                self.equipo(b["campo"], b.get("numero", 0))
            elif tipo == "salto":
                self.doc.add_page_break()


# ----------------------------------------------------------------------------------------------------------------------
# Equipo
# ----------------------------------------------------------------------------------------------------------------------
def miembros(equipo: dict) -> list[dict]:
    return [p for p in equipo.get("miembros", []) if (p.get("nombre") or "").strip()]


def linea_autores(equipo: dict) -> tuple[str, float]:
    """Autores para la cabecera: caben en una línea junto al logo o se abrevia."""
    nombres = [p["nombre"] for p in miembros(equipo) if HUECO not in p["nombre"]]
    if not nombres:
        return "", 11
    linea = " · ".join(nombres)
    if len(linea) <= 58:
        return linea, 11
    if len(linea) <= 72:
        return linea, 9
    return f"{nombres[0]} y otros", 11


def huecos(equipo: dict) -> list[str]:
    lista = []
    for clave in ("titulo", "asignatura", "fecha", "repositorio", "forma_de_trabajo"):
        if HUECO in str(equipo.get(clave, "")):
            lista.append(f"`{clave}` está sin rellenar.")
    for i, p in enumerate(equipo.get("miembros", []), 1):
        for clave in ("nombre", "expediente", "aportaciones"):
            if HUECO in str(p.get(clave, "")):
                lista.append(f"Miembro {i} ({', '.join(p.get('roles', []))}): falta `{clave}`.")
    return lista


def ficha(equipo: dict) -> list[tuple[str, str, str | None]]:
    """Líneas de la ficha: (etiqueta, valor, enlace)."""
    lineas = [("TÍTULO", equipo["titulo"], None), ("AUTORES", "", None)]
    for p in miembros(equipo):
        nombre = p["nombre"] if HUECO in p["nombre"] else p["nombre"].upper()
        lineas.append(("", f"{nombre} — EXPEDIENTE: {p.get('expediente', '')}", None))
    lineas += [("TITULACIÓN", "MÁSTER EN INTELIGENCIA ARTIFICIAL", None), ("ASIGNATURA", equipo["asignatura"], None),
               ("REPOSITORIO", equipo["repositorio"], equipo["repositorio"]), ("FECHA", equipo["fecha"], None)]
    return lineas


def escribir_ficha(documento, equipo: dict, antes_de=None, modelo=None):
    """Escribe la ficha; en modo A, cada línea se inserta antes del índice copiando el formato de la plantilla."""
    primero = True
    for etiqueta, valor, enlace in ficha(equipo):
        parrafo = documento.add_paragraph(style="Normal")
        if antes_de is not None:
            antes_de.addprevious(parrafo._p)
        espacio = PERFIL["ficha_espacio"]
        formato_parrafo(parrafo, antes=espacio, despues=espacio, interlineado=PERFIL["ficha_interlineado"], alinear=WD_ALIGN_PARAGRAPH.LEFT)
        if etiqueta == "" or etiqueta == "AUTORES":
            formato_parrafo(parrafo, antes=0 if etiqueta == "" else espacio, despues=0, interlineado=min(1.5, PERFIL["ficha_interlineado"]))
        if primero:
            parrafo.paragraph_format.page_break_before = True
            primero = False
        if etiqueta:
            poner_run(parrafo, etiqueta, negrita=True)
            poner_run(parrafo, ": " if valor else ":")
        if enlace:
            poner_enlace(parrafo, valor, enlace)
        elif valor:
            poner_run(parrafo, valor)


# ----------------------------------------------------------------------------------------------------------------------
# Modo A: sobre la plantilla
# ----------------------------------------------------------------------------------------------------------------------
def cambiar_texto(parrafo_xml, texto: str, tam: float | None = None):
    """Deja el texto en el primer run con texto (conserva su formato) y vacía los demás."""
    runs = [r for r in xp(parrafo_xml, "./w:r") if xp(r, "./w:t")]
    if not runs:
        raise ErrorInforme("la plantilla no tiene el texto esperado")
    primero = xp(runs[0], "./w:t")[0]
    primero.text = texto
    primero.set(qn("xml:space"), "preserve")
    for run in runs[1:]:
        parrafo_xml.remove(run)
    if tam:
        propiedades = xp(runs[0], "./w:rPr")
        if not propiedades:
            propiedades = [OxmlElement("w:rPr")]
            runs[0].insert(0, propiedades[0])
        for etiqueta in ("w:sz", "w:szCs"):
            for viejo in xp(propiedades[0], f"./{etiqueta}"):
                propiedades[0].remove(viejo)
            nuevo = OxmlElement(etiqueta)
            nuevo.set(qn("w:val"), str(int(tam * 2)))
            propiedades[0].append(nuevo)


def ajustar_estilos(documento, desde_cero: bool):
    """Títulos sin numeración automática ni salto de página, y que no se separen de su texto."""
    estilos = documento.styles
    for nombre in ("Heading 1", "Heading 2"):
        estilo = estilos[nombre]
        propiedades = estilo.element.get_or_add_pPr()
        for consulta in ("./w:numPr", "./w:pageBreakBefore", "./w:ind"):
            for viejo in xp(propiedades, consulta):
                propiedades.remove(viejo)
        estilo.paragraph_format.keep_with_next = True
        estilo.paragraph_format.keep_together = True
    estilos["Heading 1"].paragraph_format.space_before = Pt(PERFIL["h1_antes"])
    estilos["Heading 1"].paragraph_format.space_after = Pt(PERFIL["h1_despues"])
    estilos["Heading 2"].paragraph_format.space_before = Pt(PERFIL["h2_antes"])
    estilos["Heading 2"].paragraph_format.space_after = Pt(PERFIL["h2_despues"])
    estilos["Normal"].paragraph_format.widow_control = True
    estilos["Normal"].paragraph_format.space_before = Pt(0)     # espacio solo después de cada párrafo
    estilos["Normal"].paragraph_format.space_after = Pt(PERFIL["parrafo_despues"])
    for nombre, clave in (("Normal", "tam_normal"), ("Heading 1", "tam_h1"), ("Heading 2", "tam_h2")):
        if PERFIL[clave]:
            estilos[nombre].font.size = Pt(PERFIL[clave])
    if desde_cero:
        normal = estilos["Normal"]
        normal.font.name, normal.font.size = "Calibri", Pt(11)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        normal.paragraph_format.line_spacing = 1.08
        normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for nombre, tam in (("Heading 1", 20), ("Heading 2", 14)):
            estilo = estilos[nombre]
            estilo.font.name, estilo.font.size, estilo.font.bold = "Calibri", Pt(tam), True
            estilo.font.color.rgb = RGBColor(0, 0, 0)
            estilo.element.rPr.rFonts.set(qn("w:asciiTheme"), "minorHAnsi")
            for atributo in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                if estilo.element.rPr.rFonts.get(qn(atributo)) is not None:
                    del estilo.element.rPr.rFonts.attrib[qn(atributo)]
            estilo.element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
            estilo.element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")


def indice_limpio(sdt):
    """Deja en el índice solo el título y el campo, sin las entradas antiguas de la plantilla."""
    contenido = xp(sdt, "./w:sdtContent")[0]
    parrafos = xp(contenido, "./w:p")
    titulo = parrafos[0]
    for viejo in parrafos[1:]:
        contenido.remove(viejo)
    propiedades = xp(titulo, "./w:pPr")[0]
    if PERFIL["salto_indice"]:
        propiedades.append(parse_xml(f'<w:pageBreakBefore {nsdecls("w")}/>'))
    else:   # el índice sigue a la ficha en la misma página: menos aire antes del título
        for viejo in xp(propiedades, "./w:spacing"):
            propiedades.remove(viejo)
        propiedades.append(parse_xml(f'<w:spacing {nsdecls("w")} w:before="280" w:after="80"/>'))
    campo_xml = parse_xml(
        f'<w:p {nsdecls("w")}><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        f'<w:r><w:instrText xml:space="preserve"> TOC \\o "1-2" \\h \\z \\u </w:instrText></w:r>'
        f'<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        f'<w:r><w:t>Para ver el índice, haz clic aquí con el botón derecho y elige «Actualizar campo».</w:t></w:r>'
        f'<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')
    contenido.append(campo_xml)


def base_modo_a(equipo: dict, diagnostico: list[str]):
    documento = Document(str(PLANTILLA / "referencia.docx"))
    cuerpo = documento.element.body
    hijos = list(cuerpo)
    sdt = next((h for h in hijos if h.tag == qn("w:sdt") and xp(h, ".//w:instrText[contains(., 'TOC')]")), None)
    if sdt is None:
        raise ErrorInforme("la plantilla no tiene índice automático")
    pos_indice = hijos.index(sdt)
    antes = hijos[:pos_indice]
    textos = ["".join(xp(p, ".//w:t/text()")) for p in antes]
    pos_ficha = next(i for i, t in enumerate(textos) if t.startswith("TÍTULO"))
    pos_titulo = next(i for i, t in enumerate(textos[:pos_ficha]) if t.strip().startswith("“"))
    diagnostico += [f"- Portada: párrafos 0 a {pos_ficha - 1}; el título está en el {pos_titulo}.",
                    f"- Ficha: párrafos {pos_ficha} a {pos_indice - 1} (los vacíos del final solo empujan el índice a otra página).",
                    f"- Índice: elemento {pos_indice} del cuerpo, un control de contenido con el campo TOC.",
                    f"- Cuerpo antiguo: elementos {pos_indice + 1} a {len(hijos) - 2}; se borran del documento generado."]

    cambiar_texto(antes[pos_titulo], f"“{equipo['titulo']}”")
    antes[pos_titulo].get_or_add_pPr().append(parse_xml(f'<w:jc {nsdecls("w")} w:val="left"/>'))
    for viejo in antes[pos_ficha:] + hijos[pos_indice + 1:-1]:
        cuerpo.remove(viejo)
    escribir_ficha(documento, equipo, antes_de=sdt)
    indice_limpio(sdt)

    for seccion in documento.sections:
        seccion.top_margin, seccion.bottom_margin = Cm(MARGENES_CM["top"]), Cm(MARGENES_CM["bottom"])
        seccion.left_margin, seccion.right_margin = Cm(MARGENES_CM["left"]), Cm(MARGENES_CM["right"])
    diagnostico.append(f"- Márgenes superior e inferior: {MARGENES_CM['top']} y {MARGENES_CM['bottom']} cm (la plantilla tenía 4,0 y 3,25).")
    diagnostico.append(f"- Márgenes laterales: {MARGENES_CM['left']} cm (la plantilla tenía 3,0).")

    cabecera = documento.sections[0].header
    autores, tam = linea_autores(equipo)
    cambiar_texto(cabecera.paragraphs[1]._p, autores, tam if tam != 11 else None)
    # El logo de la cabecera está anclado a 11,5 cm del margen izquierdo: si el texto es más ancho, se lleva al borde derecho.
    extra = int(round((ANCHO_TEXTO_CM - 15.0) * 360000))
    if extra:
        for posicion in etree._Element.xpath(cabecera._element, ".//wp:positionH/wp:posOffset",
                                             namespaces={"wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"}):
            if int(posicion.text) > 3_000_000:
                posicion.text = str(int(posicion.text) + extra)

    # Las imágenes del cuerpo antiguo ya no se usan: fuera del fichero.
    xml = etree.tostring(documento.element).decode()
    for rid, relacion in list(documento.part.rels.items()):
        if relacion.reltype == RT.IMAGE and f'"{rid}"' not in xml:
            del documento.part.rels[rid]
    return documento


# ----------------------------------------------------------------------------------------------------------------------
# Modo B: desde cero, con las medidas de la plantilla
# ----------------------------------------------------------------------------------------------------------------------
def base_modo_b(equipo: dict):
    documento = Document()
    seccion = documento.sections[0]
    seccion.page_width, seccion.page_height = Cm(21.0), Cm(29.7)
    seccion.left_margin, seccion.right_margin = Cm(MARGENES_CM["left"]), Cm(MARGENES_CM["right"])
    seccion.top_margin, seccion.bottom_margin = Cm(MARGENES_CM["top"]), Cm(MARGENES_CM["bottom"])
    seccion.header_distance, seccion.footer_distance = Cm(MARGENES_CM["header"]), Cm(MARGENES_CM["footer"])
    seccion.different_first_page_header_footer = True
    documento.element.body.remove(documento.paragraphs[0]._p) if documento.paragraphs else None
    ajustar_estilos(documento, desde_cero=True)
    idioma = xp(documento.styles.element, "./w:docDefaults/w:rPrDefault/w:rPr")
    if idioma:
        for viejo in xp(idioma[0], "./w:lang"):
            idioma[0].remove(viejo)
        idioma[0].append(parse_xml(f'<w:lang {nsdecls("w")} w:val="es-ES" w:eastAsia="es-ES" w:bidi="ar-SA"/>'))

    # Portada
    logo = documento.add_paragraph()
    formato_parrafo(logo, antes=0, despues=6, alinear=WD_ALIGN_PARAGRAPH.LEFT)
    logo.add_run().add_picture(str(PLANTILLA / "logo_ue_portada.png"), width=Cm(13.3))
    for texto, tam, antes, despues, interlineado in (
            ("UNIVERSIDAD EUROPEA DE MADRID", 20, 10, 10, 1.0), ("", 11, 10, 10, 1.0),
            ("ESCUELA DE ARQUITECTURA, INGENIERÍA Y DISEÑO", 16, 0, 10, 1.0), ("MÁSTER EN INTELIGENCIA ARTIFICIAL", 16, 0, 10, 1.0),
            (equipo["asignatura"], 16, 10, 10, 1.5), ("", 11, 10, 10, 1.5), (f"“{equipo['titulo']}”", 20, 6, 6, 1.0), ("", 11, 6, 6, 1.0),
            ("CURSO 2026-2027", 14, 6, 6, 1.0)):
        parrafo = documento.add_paragraph()
        formato_parrafo(parrafo, antes=antes, despues=despues, interlineado=interlineado, alinear=WD_ALIGN_PARAGRAPH.LEFT)
        if texto:
            poner_run(parrafo, texto, negrita=True, tam=tam)

    escribir_ficha(documento, equipo)

    # Índice
    titulo = documento.add_paragraph()
    formato_parrafo(titulo, antes=24, despues=6, alinear=WD_ALIGN_PARAGRAPH.LEFT)
    titulo.paragraph_format.page_break_before = True
    for run in poner_run(titulo, "Tabla de contenido", tam=16, color="2F5496"):
        run.font.name = "Calibri Light"
    indice = documento.add_paragraph()
    formato_parrafo(indice, alinear=WD_ALIGN_PARAGRAPH.LEFT)
    campo(indice, 'TOC \\o "1-2" \\h \\z \\u', "Para ver el índice, haz clic aquí con el botón derecho y elige «Actualizar campo».")

    # Cabecera (texto a la izquierda y logo a la derecha) y pie con el número de página
    cabecera = seccion.header
    cabecera.is_linked_to_previous = False
    tabla = cabecera.add_table(rows=1, cols=2, width=Cm(ANCHO_TEXTO_CM))
    bordes_tabla(tabla, None)
    margenes_celda(tabla, 0)
    anchos_tabla(tabla, [11.2, 3.8])
    izquierda, derecha = tabla.rows[0].cells
    autores, tam = linea_autores(equipo)
    for k, (texto, t) in enumerate((("MACHINE LEARNING", 11), (autores, tam))):
        parrafo = izquierda.paragraphs[0] if k == 0 else izquierda.add_paragraph()
        formato_parrafo(parrafo, antes=0, despues=0, interlineado=1.0, alinear=WD_ALIGN_PARAGRAPH.LEFT)
        poner_run(parrafo, texto, tam=t)
    formato_parrafo(derecha.paragraphs[0], antes=0, despues=0, interlineado=1.0, alinear=WD_ALIGN_PARAGRAPH.RIGHT)
    derecha.paragraphs[0].add_run().add_picture(str(PLANTILLA / "logo_ue_cabecera.png"), width=Cm(3.57))
    for sobrante in [p for p in cabecera.paragraphs if not p.text and not xp(p._p, ".//w:drawing")][:-1]:
        sobrante._p.getparent().remove(sobrante._p)
    pie = seccion.footer
    pie.is_linked_to_previous = False
    numero = pie.paragraphs[0]
    formato_parrafo(numero, antes=0, despues=0, interlineado=1.0, alinear=WD_ALIGN_PARAGRAPH.CENTER)
    campo(numero, "PAGE", "2")
    return documento


# ----------------------------------------------------------------------------------------------------------------------
# Programa
# ----------------------------------------------------------------------------------------------------------------------
def construir(modo: str | None, salida: Path, carpeta_texto: Path = FINAL, fichero_numeros: Path | None = None,
              fichero_equipo: Path | None = None) -> dict:
    equipo = json.loads((fichero_equipo or RAIZ / "entrega" / "equipo.json").read_text(encoding="utf-8"))
    numeros = json.loads((fichero_numeros or RAIZ / "results" / "metrics" / "informe_numeros.json").read_text(encoding="utf-8"))
    ficheros = sorted(carpeta_texto.glob("*.md"))
    if not ficheros:
        raise ErrorInforme(f"no hay texto en {carpeta_texto}")
    bloques = []
    for fichero in ficheros:
        bloques += leer_bloques(fichero.read_text(encoding="utf-8"))
    figuras, tablas = numerar(bloques)
    marcadores = Marcadores(numeros, figuras, tablas, equipo)

    modo = modo or ("A" if (PLANTILLA / "referencia.docx").exists() else "B")
    diagnostico: list[str] = []
    if modo == "A":
        documento = base_modo_a(equipo, diagnostico)
        ajustar_estilos(documento, desde_cero=False)
    else:
        documento = base_modo_b(equipo)
    escritor = Escritor(documento, marcadores, carpeta_texto)
    escritor.escribir_todo(bloques)

    # El último elemento del cuerpo tiene que ser la definición de la sección.
    cuerpo = documento.element.body
    seccion = xp(cuerpo, "./w:sectPr")[0]
    cuerpo.remove(seccion)
    cuerpo.append(seccion)

    if marcadores.faltan:
        raise ErrorInforme("marcadores sin resolver: " + ", ".join(sorted(marcadores.faltan)))
    if escritor.figuras_faltan:
        raise ErrorInforme("figuras que no existen: " + ", ".join(escritor.figuras_faltan))
    resto = "".join(xp(cuerpo, ".//w:t/text()"))
    if "{{" in resto or "}}" in resto:
        raise ErrorInforme("queda algún marcador {{…}} en el texto")

    salida.parent.mkdir(parents=True, exist_ok=True)
    # Propiedades del fichero: las de la plantilla son de otro trabajo.
    propiedades = documento.core_properties
    propiedades.title = str(equipo.get("titulo", "")).capitalize()
    propiedades.subject = str(equipo.get("asignatura", "")).capitalize()
    propiedades.keywords = propiedades.comments = propiedades.category = ""
    con_nombre = [m["nombre"] for m in equipo.get("miembros", []) if m.get("nombre") and "[COMPLETAR" not in m["nombre"]]
    if con_nombre:
        propiedades.author = propiedades.last_modified_by = "; ".join(con_nombre)
    documento.save(str(salida))

    avisos = huecos(equipo)
    con_nombre = [p for p in miembros(equipo) if HUECO not in p["nombre"]]
    if len(con_nombre) < 3:
        avisos.append(f"Solo hay {len(con_nombre)} persona(s) con nombre; el enunciado pide de 3 a 4.")
    if not (equipo.get("declaracion_ia") or "").strip():
        avisos.append("`declaracion_ia` está vacío: el informe no incluye ninguna declaración sobre herramientas de apoyo. "
                      "Si la universidad la exige, escribe el texto en ese campo y regenera.")
    borrador = HUECO in json.dumps(equipo, ensure_ascii=False)
    palabras = sum(len(texto_plano(marcadores(b.get("texto", ""))).split()) for b in bloques if b["tipo"] == "parrafo") + \
        sum(len(texto_plano(marcadores(e)).split()) for b in bloques if b["tipo"] == "lista" for e in b["elementos"])
    PLANB.mkdir(parents=True, exist_ok=True)
    (PLANB / "AVISOS_INFORME.md").write_text(
        "# Avisos del informe\n\n" + (f"Modo de construcción: **{modo}**.\n\n")
        + ("El informe es un **borrador**: faltan datos en `entrega/equipo.json`.\n\n" if borrador else "No quedan huecos por rellenar.\n\n")
        + "\n".join(f"- {a}" for a in avisos) + "\n", encoding="utf-8")
    if diagnostico:
        (PLANB / "modoA_estructura.md").write_text("# Estructura encontrada en la plantilla\n\n" + "\n".join(diagnostico) + "\n", encoding="utf-8")
    return {"modo": modo, "borrador": borrador, "docx": salida, "avisos": avisos, "palabras": palabras,
            "figuras": len(set(figuras.values())), "tablas": sum(1 for b in bloques if b.get("numero") and b["tipo"] in ("tabla", "equipo")), "cifras_usadas": len(marcadores.usados)}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pdf", action="store_true", help="exporta también el PDF con Word")
    parser.add_argument("--modo", choices=["A", "B"], help="fuerza el modo de construcción")
    parser.add_argument("--v2", action="store_true", help="versión compacta: texto de final_v2, 12 páginas en total, sufijo _V2")
    parser.add_argument("--salida", type=Path, help="fichero .docx de salida")
    parser.add_argument("--texto", type=Path, help="carpeta con los .md")
    parser.add_argument("--numeros", type=Path, help="fichero de cifras (por defecto, results/metrics/informe_numeros.json)")
    parser.add_argument("--equipo", type=Path, help="fichero del equipo (por defecto, entrega/equipo.json)")
    args = parser.parse_args()
    if args.v2:
        usar_perfil_compacto()
    salida = args.salida or RAIZ / "entrega" / (f"{NOMBRE}_V2.docx" if args.v2 else f"{NOMBRE}.docx")
    texto = args.texto or (FINAL_V2 if args.v2 else FINAL)

    r = construir(args.modo, salida.resolve(), texto.resolve(), args.numeros, args.equipo)
    print(f"Modo {r['modo']} · {r['palabras']} palabras en párrafos y listas · {r['figuras']} figuras · {r['tablas']} tablas · "
          f"{r['cifras_usadas']} cifras enlazadas")
    print(f"Word: {r['docx']}")
    for aviso in r["avisos"]:
        print(f"  aviso: {aviso}")
    if args.pdf:
        pdf = r["docx"].with_name(r["docx"].stem + ("_BORRADOR" if r["borrador"] else "") + ".pdf")
        orden = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(Path(__file__).with_name("exportar_pdf.ps1")),
                 "-Docx", str(r["docx"]), "-Pdf", str(pdf)]
        codigo = subprocess.run(orden).returncode
        if codigo != 0:
            sys.exit(codigo)
        # Solo queda un PDF: al pasar de borrador a definitivo (o al revés) se quita el que ya no vale.
        otro = r["docx"].with_name(r["docx"].stem + ("" if r["borrador"] else "_BORRADOR") + ".pdf")
        if pdf.exists() and otro.exists():
            otro.unlink()
            print(f"Quitado el PDF anterior: {otro.name}")


if __name__ == "__main__":
    main()
