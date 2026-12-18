# Generador del informe

El informe se escribe en Markdown (`entrega/informe/final/*.md`) y las cifras no se teclean: cada una es un marcador `{{n:clave}}` que se
sustituye por el valor de `results/metrics/informe_numeros.json`. Así el PDF siempre coincide con los resultados.

Para regenerarlo en Windows, con Word instalado:

```powershell
py -3.12 -m venv .venv-informe   # solo la primera vez; sirve cualquier Python 3.12
.\.venv-informe\Scripts\python.exe -m pip install -r entrega\informe\generador\requirements-informe.txt   # solo la primera vez
.\.venv\Scripts\python.exe scripts\planb\informe_numeros.py
.\.venv\Scripts\python.exe scripts\planb\figuras_informe.py
.\.venv-informe\Scripts\python.exe entrega\informe\generador\construir_informe.py --pdf
.\.venv-informe\Scripts\python.exe entrega\informe\generador\revisar_pdf.py entrega\VAL_PGIA02_UA2_AA01_Grupal_22221841.pdf
```

- Los nombres, los expedientes y el reparto se leen de `entrega/equipo.json`. Mientras quede algún `[COMPLETAR]`, el PDF se llama `…_BORRADOR.pdf`.
- Si existe `entrega/plantilla/referencia.docx`, se usa como base (portada, cabecera, pie y estilos). Si no, el documento se construye desde cero
  con las mismas medidas y los logos de `entrega/plantilla/`.
- Las figuras `results/figures/informe_*.png` son las de los notebooks, dibujadas otra vez con las mismas cifras al tamaño de la página para que
  sus letras se lean. Las dos del test (`09_eval_*.png`) salen directamente del notebook 09.
- El generador se detiene con un error si queda un marcador sin resolver o falta una figura.
- Sin Word, `exportar_pdf.ps1` prueba con LibreOffice; en ese caso hay que revisar el índice a mano.
