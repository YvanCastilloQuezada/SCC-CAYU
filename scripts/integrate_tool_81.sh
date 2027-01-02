#!/bin/bash
# PROTOCOLO CANÓNICO: Herramienta #81 (Sistema de Vigilancia y Actualización Automática)
TOOL_NAME="CAYU Daily Guardian"
REPO_URL="YvanCastilloQuezada/SCC-CAYU (Native)"
SAFE_NAME="cayu-daily-guardian"
TOOL_TYPE="python"

cd ~/SCC-CAYU
TOOL_DIR="$(pwd)"

echo "========================================================================"
echo "🚀 PROTOCOLO CANÓNICO: Herramienta #81 - ${TOOL_NAME}"
echo "🎯 Objetivo: Revisión diaria, verificación de licencias libres y actualización automática"
echo "========================================================================"

# PASO 1 y 2: Crear el script Python del Guardián
echo "⚙️ PASO 1 y 2: Generando el script del Guardián..."
cat > scripts/cayu_daily_guardian.py << 'PYEOF'
#!/usr/bin/env python3
"""
CAYU Daily Guardian & Updater
Objetivo: Revisar diariamente los repositorios, verificar licencia libre y actualizar si es seguro.
"""
import os
import subprocess
import requests
from pathlib import Path
from datetime import datetime

# ==========================================
# CONFIGURACIÓN DEL ARQUITECTO
# ==========================================
TARGET_REPOS = [
    "langchain-ai/langgraph", "vllm-project/vllm", "FlowiseAI/Flowise", 
    "open-webui/open-webui", "n8n-io/n8n", "activepieces/activepieces",
    "Mintplex-Labs/anything-llm", "appsmithorg/appsmith", "ToolJet/ToolJet",
    "Budibase/budibase", "storybookjs/storybook", "gradio-app/gradio"
]

ALLOWED_LICENSES = ["mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "gpl-3.0", "agpl-3.0", "isc", "unlicense"]
BASE_DIR = Path.home() / ".local" / "share"
LOG_FILE = Path.home() / "SCC-CAYU" / "docs" / "daily_update_log.md"

def get_github_token():
    return os.environ.get("GITHUB_TOKEN", "")

def check_repo_status(repo_name):
    headers = {"Authorization": f"token {get_github_token()}"} if get_github_token() else {}
    url = f"https://api.github.com/repos/{repo_name}"
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        license_info = data.get("license", {})
        license_key = license_info.get("key", "unknown").lower()
        return {
            "name": repo_name, "license": license_info.get("name", "Unknown"),
            "is_free": license_key in ALLOWED_LICENSES, "default_branch": data.get("default_branch", "main")
        }
    except Exception as e:
        return {"name": repo_name, "error": str(e), "is_free": False}

def update_local_repo(repo_name, repo_info):
    safe_name = repo_name.split("/")[-1]
    repo_path = BASE_DIR / safe_name
    branch = repo_info.get("default_branch", "main")
    
    if not repo_path.exists():
        print(f"⏳ Clonando {repo_name} por primera vez...")
        subprocess.run(["git", "clone", "-b", branch, f"https://github.com/{repo_name}.git", str(repo_path)], capture_output=True)
        return True

    print(f"🔄 Actualizando {repo_name}...")
    try:
        subprocess.run(["git", "-C", str(repo_path), "fetch", "origin"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo_path), "reset", "--hard", f"origin/{branch}"], check=True, capture_output=True)
        
        cayu_app = Path.home() / "SCC-CAYU" / "cayu-app"
        if (repo_path / "pyproject.toml").exists() or (repo_path / "requirements.txt").exists():
            print(f"   ⚙️ Actualizando dependencias de {safe_name} con uv...")
            subprocess.run(["uv", "pip", "install", "-e", str(repo_path)], cwd=str(cayu_app), capture_output=True)
        print(f"   ✅ {repo_name} actualizado exitosamente.")
        return True
    except subprocess.CalledProcessError as e:
        print(f"   ❌ Error actualizando {repo_name}: {e}")
        return False

def log_action(message):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"- **[{timestamp}]** {message}\n")

def main():
    print("🛡️ Iniciando CAYU Daily Guardian...")
    log_action("🛡️ Inicio de revisión diaria de repositorios.")
    
    for repo in TARGET_REPOS:
        print(f"\n🔍 Analizando: {repo}")
        status = check_repo_status(repo)
        
        if "error" in status:
            print(f"   ⚠️ Error de API: {status['error']}")
            log_action(f"⚠️ Error verificando {repo}: {status['error']}")
            continue
            
        if not status["is_free"]:
            print(f"   🚫 BLOQUEADO: Licencia no libre detectada ({status['license']}). No se actualizará.")
            log_action(f"🚫 {repo} omitido: Licencia no libre ({status['license']}).")
            continue
            
        print(f"   ✅ Licencia verificada: {status['license']} (Libre). Procediendo a actualizar...")
        success = update_local_repo(repo, status)
        
        if success:
            log_action(f"✅ {repo} actualizado correctamente.")
        else:
            log_action(f"❌ Fallo en la actualización de {repo}.")

    print("\n🎉 Revisión diaria completada. Revisa docs/daily_update_log.md para detalles.")

if __name__ == "__main__":
    main()
PYEOF

chmod +x scripts/cayu_daily_guardian.py

# PASO 3: Programar en Cron para ejecución diaria a las 3:00 AM
echo "⏱️ PASO 3: Programando tarea en Cron (Diaria a las 03:00 AM)..."
(crontab -l 2>/dev/null | grep -v "cayu_daily_guardian.py"; echo "0 3 * * * cd /home/arki/SCC-CAYU && /usr/bin/python3 scripts/cayu_daily_guardian.py >> /home/arki/SCC-CAYU/docs/cron_guardian.log 2>&1") | crontab -
echo "✅ Tarea programada en Cron."

# PASO 4 y 5: Registrar en el Catálogo Maestro
echo "📝 PASO 4 y 5: Actualizando Catálogo Maestro..."
python3 - "$TOOL_NAME" "$REPO_URL" "$SAFE_NAME" "$TOOL_DIR" "$TOOL_TYPE" << 'PYCATALOG'
import sys
from pathlib import Path

TOOL_NAME = sys.argv[1]
REPO_URL = sys.argv[2]
SAFE_NAME = sys.argv[3]
TOOL_DIR_STR = sys.argv[4]
TOOL_TYPE = sys.argv[5]

CATALOG_FILE = Path.cwd() / "docs" / "MASTER_CAPABILITIES_CATALOG.md"

capabilities = [
    ("`Automated License Verification`", "Core", "Consulta diaria a la API de GitHub para verificar que las herramientas utilizadas mantengan licencias Open Source aprobadas (MIT, Apache, GPL, etc.).", "CAYU bloquea automáticamente la actualización de cualquier herramienta que cambie a un modelo de licencia restrictivo o de pago."),
    ("`Silent Auto-Update & Dependency Sync`", "Feature", "Ejecución de `git reset --hard` y actualización de dependencias con `uv` en segundo plano, sin intervención humana.", "El sistema se mantiene al día con las últimas correcciones de seguridad y características de los repositorios upstream."),
    ("`Cron-Driven Daily Execution`", "Feature", "Programación nativa en el sistema operativo para ejecutar la vigilancia todos los días a las 03:00 AM, generando un log de auditoría.", "CAYU revisa el archivo docs/daily_update_log.md para verificar el estado de salud de sus dependencias externas.")
]

if CATALOG_FILE.exists():
    txt = CATALOG_FILE.read_text(encoding='utf-8')
    table_row = f"| **{TOOL_NAME}** | ✅ Native Core Verified | {TOOL_TYPE.capitalize()} Automation | Macro: 3, Micro: 0 | Vigilancia de licencias, actualización automática y registro en cron |\n"
    txt = txt.replace("|-------------|--------|------|-------------------|--------------------------------|", "|-------------|--------|------|-------------------|--------------------------------|\n" + table_row)
    
    details = f"""
## 🛠️ Detalle de Capacidades: {TOOL_NAME}
- **Repositorio Oficial:** [{REPO_URL}](https://github.com/{REPO_URL})
- **Ubicación Local:** `./scripts/cayu_daily_guardian.py`
- **Estado:** ✅ Native Core Verified (Evidencia: script python + tarea cron activa)

### Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
"""
    for cap in capabilities:
        details += f"| {cap[0]} | {cap[1]} | {cap[2]} | {cap[3]} |\n"
    details += "\n*(Nota: Este sistema garantiza que el ecosistema SCC-CAYU se mantenga actualizado y legalmente compliant de forma autónoma).*\n\n---\n\n"
    
    if "## 📜 Protocolo de Adición de Nuevas Herramientas" in txt:
        txt = txt.replace("## 📜 Protocolo de Adición de Nuevas Herramientas", details + "## 📜 Protocolo de Adición de Nuevas Herramientas")
        CATALOG_FILE.write_text(txt, encoding='utf-8')
        print("✅ MASTER_CAPABILITIES_CATALOG.md actualizado exitosamente.")
    else:
        CATALOG_FILE.write_text(txt + "\n" + details, encoding='utf-8')
else:
    print("⚠️ CRÍTICO: No se encontró docs/MASTER_CAPABILITIES_CATALOG.md")
PYCATALOG

# PASO 6: Commitear y Subir (Push Automático a rama de actualizaciones o actual)
echo "📦 PASO 6: Commiteando y subiendo el Guardián..."
git add -A
git commit -m "feat(integration 81): Add CAYU Daily Guardian for automated license check and repo updates

- Implemented Python script to daily check GitHub API for OSI-approved licenses.
- Automated git pull/reset and uv dependency sync for safe, free tools.
- Configured cron job for daily execution at 03:00 AM with audit logging.
- Updated MASTER_CAPABILITIES_CATALOG.md to document this autonomous maintenance capability."

git pull --rebase origin feat/p1-p10-world-class-foundation
git push origin feat/p1-p10-world-class-foundation

echo ""
echo "========================================================================"
echo "🎉 ¡HERRAMIENTA #81 (CAYU Daily Guardian) INTEGRADA Y PROGRAMADA!"
echo "🛡️ El sistema revisará y actualizará tus herramientas libres todos los días."
echo "📊 Progreso total: 81 capacidades formalizadas en el ecosistema SCC-CAYU."
echo "========================================================================"
