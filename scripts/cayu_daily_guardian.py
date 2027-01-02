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
