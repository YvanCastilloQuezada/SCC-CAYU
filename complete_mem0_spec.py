#!/usr/bin/env python3
"""
Completa SOLO la entrada Mem0 en generated_capabilities.py con el endpoint
documentado en la matriz: https://mcp.mem0.ai/mcp
NO toca las otras 8 entradas. NO instala nada. NO modifica CAYU.
Uso:
    cd /home/arki/SCC-CAYU
    python3 complete_mem0_spec.py
"""
from pathlib import Path
import re, sys

TARGET = Path.cwd() / "cayu-app/integrations/generated_capabilities.py"
if not TARGET.exists():
    print(f"ERROR: no existe {TARGET}")
    sys.exit(1)

txt = TARGET.read_text(encoding="utf-8", errors="replace")

new_block = '''    "mem0": McpServerSpec(
        name="Mem0",
        connection_id="mem0",
        transport="http",
        url="https://mcp.mem0.ai/mcp",
    ),'''

# Reemplazar el bloque mem0 existente (desde '"mem0": McpServerSpec(' hasta '),')
pattern = re.compile(r'    "mem0": McpServerSpec\(.*?\),', re.DOTALL)
if not pattern.search(txt):
    print("ERROR: no se encontró bloque mem0")
    sys.exit(1)

new_txt = pattern.sub(new_block, txt, count=1)
TARGET.write_text(new_txt, encoding="utf-8")
print("Mem0 actualizado con url=https://mcp.mem0.ai/mcp transport=http")
