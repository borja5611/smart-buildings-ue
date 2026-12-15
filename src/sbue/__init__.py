"""sbue: código del equipo para la Actividad 2 (Smart Buildings)."""

import sys

# La consola de Windows suele usar cp1252 y fallaría al imprimir «→» o «✅».
for _flujo in (sys.stdout, sys.stderr):
    if hasattr(_flujo, "reconfigure"):
        _flujo.reconfigure(encoding="utf-8", errors="replace")
