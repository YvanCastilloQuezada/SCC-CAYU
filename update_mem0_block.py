#!/usr/bin/env python3
"""
Actualiza el bloque mem0 en generated_capabilities.py con la configuración
verificada: headers literal con Authorization + Accept.
NO toca las otras 8 entradas.
Uso:
    cd /home/arki/SCC-CAYU
    python3 update_mem0_block.py
"""
from pathlib import Path
import os
import re, sys

REPO = Path.cwd()
TARGET = REPO / "cayu-app/integrations/generated_capabilities.py"
KEY = os.environ.get("MEM0_API_KEY", "").strip()
if not KEY:
    raise RuntimeError("MEM0_API_KEY no está configurada")
if not TARGET.exists():
    raise FileNotFoundError(TARGET)

txt = TARGET.read_text(encoding="utf-8", errors="replace")

new_block = f'''    "mem0": McpServerSpec(
        name="Mem0",
        connection_id="mem0",
        url="https://mcp.mem0.ai/mcp/",
        headers={{
            "Authorization": "Token {KEY}",
            "Accept": "application/json, text/event-stream",
        }},
    ),'''

pattern = re.compile(r'    "mem0": McpServerSpec\(.*?\),', re.DOTALL)
if not pattern.search(txt):
    print("ERROR: no se encontró bloque mem0")
    sys.exit(1)

new_txt = pattern.sub(new_block, txt, count=1)
TARGET.write_text(new_txt, encoding="utf-8")
print("Bloque mem0 actualizado con configuración verificada.")
print("NOTA: la API key quedó literal en el archivo. Revócala y usa SecretRef cuando pases a producción.")
