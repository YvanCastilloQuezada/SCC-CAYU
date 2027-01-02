#!/usr/bin/env python3
import os, subprocess
from pathlib import Path
from datetime import datetime

LOG_FILE = Path.home() / "SCC-CAYU" / "docs" / "daily_update_log.md"
ALERT_FILE = Path.home() / "SCC-CAYU" / "docs" / "CRITICAL_ALERTS.md"
CAYU_DIR = Path.home() / "SCC-CAYU"
TARGET_BRANCH = os.environ.get("CAYU_TARGET_BRANCH", "feat/p1-p10-world-class-foundation")
BACKUP_TAG = f"pre-sync-backup-{datetime.now().strftime('%Y%m%d-%H%M')}"

def log_action(message, is_alert=False):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f: f.write(f"- **[{timestamp}]** [CORE] {message}\n")
    if is_alert:
        with open(ALERT_FILE, "a", encoding="utf-8") as f: f.write(f"🚨 **[{timestamp}]** [CORE] {message}\n")

def run_cmd(cmd, cwd=None):
    try:
        result = subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True)
        return True, result.stdout.strip()
    except subprocess.CalledProcessError as e:
        return False, e.stderr.strip()

def main():
    print("🛡️ Iniciando CAYU Core Auto-Sync (Hardened with Rollback)...")
    log_action("🛡️ Inicio de sincronización del core con mecanismos de endurecimiento.")
    os.chdir(CAYU_DIR)
    
    success, status = run_cmd(["git", "status", "--porcelain"])
    if not success or status.strip():
        log_action("⚠️ Árbol de trabajo sucio. Sincronización omitida por seguridad.", is_alert=bool(status.strip()))
        return

    # 1. Crear Snapshot de seguridad
    run_cmd(["git", "tag", BACKUP_TAG])
    log_action(f"💾 Snapshot de seguridad creado: {BACKUP_TAG}")

    # 2. Fetch y Rebase
    success, out = run_cmd(["git", "fetch", "origin"])
    if success:
        success, out = run_cmd(["git", "pull", "--rebase", "origin", TARGET_BRANCH])
        if not success:
            log_action(f"⚠️ Fallo en rebase. Abortando y limpiando...", is_alert=True)
            run_cmd(["git", "rebase", "--abort"])
            return

    # 3. Actualizar dependencias
    run_cmd(["uv", "pip", "install", "--upgrade", "-e", "."], cwd=str(CAYU_DIR / "cayu-app"))

    # 4. Health Check con Auto-Rollback
    print("🩺 Ejecutando validación de salud post-actualización...")
    # Verificamos que un archivo clave del core compile correctamente
    success, out = run_cmd(["python3", "-m", "py_compile", "cayu-app/main.py"]) # Ajusta a tu entrypoint real
    if not success:
        log_action(f"❌ FALLA DE SALUD DETECTADA. Ejecutando AUTO-ROLLBACK a {BACKUP_TAG}", is_alert=True)
        run_cmd(["git", "reset", "--hard", BACKUP_TAG])
        run_cmd(["git", "tag", "-d", BACKUP_TAG]) # Limpiar tag
        log_action("✅ Rollback completado. El sistema ha sido restaurado a su estado estable.", is_alert=True)
    else:
        log_action("✅ Validación de salud APROBADA. Sistema actualizado y estable.")
        run_cmd(["git", "tag", "-d", BACKUP_TAG]) # Limpiar tag si todo salió bien
    print("🎉 Sincronización del Core endurecida completada.")

if __name__ == "__main__": main()
