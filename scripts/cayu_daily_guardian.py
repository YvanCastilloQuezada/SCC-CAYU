#!/usr/bin/env python3
import os, subprocess, requests, json
from pathlib import Path
from datetime import datetime
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

TARGET_REPOS = ["langchain-ai/langgraph", "vllm-project/vllm", "FlowiseAI/Flowise", "open-webui/open-webui", "n8n-io/n8n", "activepieces/activepieces", "Mintplex-Labs/anything-llm", "appsmithorg/appsmith", "ToolJet/ToolJet", "Budibase/budibase", "storybookjs/storybook", "gradio-app/gradio"]
ALLOWED_LICENSES = ["mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "gpl-3.0", "agpl-3.0", "isc", "unlicense"]
BASE_DIR = Path.home() / ".local" / "share"
LOG_FILE = Path.home() / "SCC-CAYU" / "docs" / "daily_update_log.md"
ALERT_FILE = Path.home() / "SCC-CAYU" / "docs" / "CRITICAL_ALERTS.md"

def get_session():
    session = requests.Session()
    retry = Retry(connect=3, backoff_factor=0.5, status_forcelist=[429, 500, 502, 503, 504])
    session.mount('https://', HTTPAdapter(max_retries=retry))
    token = os.environ.get("GITHUB_TOKEN", "")
    if token: session.headers.update({"Authorization": f"token {token}"})
    return session

def log_action(message, is_alert=False):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f: f.write(f"- **[{timestamp}]** {message}\n")
    if is_alert:
        ALERT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(ALERT_FILE, "a", encoding="utf-8") as f: f.write(f"🚨 **[{timestamp}]** {message}\n")

def check_repo_status(session, repo_name):
    try:
        response = session.get(f"https://api.github.com/repos/{repo_name}", timeout=10)
        response.raise_for_status()
        data = response.json()
        license_key = data.get("license", {}).get("key", "unknown").lower()
        return {"name": repo_name, "license": data.get("license", {}).get("name", "Unknown"), "is_free": license_key in ALLOWED_LICENSES, "branch": data.get("default_branch", "main")}
    except Exception as e:
        return {"name": repo_name, "error": str(e), "is_free": False}

def update_local_repo(repo_name, repo_info):
    safe_name = repo_name.split("/")[-1]
    repo_path = BASE_DIR / safe_name
    branch = repo_info.get("branch", "main")
    if not repo_path.exists():
        subprocess.run(["git", "clone", "-b", branch, f"https://github.com/{repo_name}.git", str(repo_path)], capture_output=True)
        return True
    try:
        subprocess.run(["git", "-C", str(repo_path), "fetch", "origin"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo_path), "reset", "--hard", f"origin/{branch}"], check=True, capture_output=True)
        cayu_app = Path.home() / "SCC-CAYU" / "cayu-app"
        if (repo_path / "pyproject.toml").exists() or (repo_path / "requirements.txt").exists():
            subprocess.run(["uv", "pip", "install", "-e", str(repo_path)], cwd=str(cayu_app), capture_output=True)
        return True
    except subprocess.CalledProcessError as e:
        log_action(f"❌ Fallo endurecido en {repo_name}: {e.stderr}", is_alert=True)
        return False

def main():
    print("🛡️ Iniciando CAYU Daily Guardian (Hardened)...")
    log_action("🛡️ Inicio de revisión diaria endurecida.")
    session = get_session()
    for repo in TARGET_REPOS:
        status = check_repo_status(session, repo)
        if "error" in status:
            log_action(f"⚠️ Error API en {repo}: {status['error']}", is_alert=True)
            continue
        if not status["is_free"]:
            log_action(f"🚫 ALERTA: Licencia no libre en {repo} ({status['license']}). Actualización BLOQUEADA.", is_alert=True)
            continue
        if update_local_repo(repo, status):
            log_action(f"✅ {repo} actualizado y validado.")
        else:
            log_action(f"❌ Fallo en actualización de {repo}.", is_alert=True)
    print("🎉 Revisión endurecida completada.")

if __name__ == "__main__": main()
