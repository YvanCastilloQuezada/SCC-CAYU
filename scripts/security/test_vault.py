"""
Script de prueba del cliente de Vault.
Demuestra el fallback automático a variables de entorno.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "packages" / "opc_agents" / "src"))

from opc_agents.security.secret_manager import SecretManager

print("🔍 Probando Secret Manager con fallback a env vars...\n")

manager = SecretManager()

# Probar obtención de secretos (usará fallback a env vars o defaults)
print("📌 Obteniendo contraseña de BD...")
db_password = manager.get_database_password()
print(f"   ✅ Obtenida (longitud: {len(db_password)} chars)")

print("\n📌 Obteniendo API key del LLM...")
llm_key = manager.get_llm_api_key()
print(f"   ✅ Obtenida (longitud: {len(llm_key)} chars)")

print("\n📌 Obteniendo URL base del LLM...")
llm_url = manager.get_llm_base_url()
print(f"   ✅ Obtenida: {llm_url}")

print("\n📌 Obteniendo secreto JWT...")
jwt_secret = manager.get_jwt_secret()
print(f"   ✅ Obtenido (longitud: {len(jwt_secret)} chars)")

print("\n🎉 Secret Manager funcionando correctamente con fallback.")
