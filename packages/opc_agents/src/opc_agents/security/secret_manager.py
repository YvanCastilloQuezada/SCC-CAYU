"""
Gestor centralizado de secretos para SCC-CAYU.
Proporciona una API unificada para acceder a credenciales y configuraciones sensibles.
"""
from typing import Optional
from opc_agents.security.vault_client import vault_client, SecretResult

class SecretManager:
    """
    Gestor de secretos de alto nivel.
    Centraliza el acceso a todas las credenciales del sistema.
    """
    
    @staticmethod
    def get_database_password() -> str:
        """Obtiene la contraseña de la base de datos."""
        result = vault_client.get_secret(
            path="database/scc-cayu",
            key="password",
            default="dev_password"  # Solo para desarrollo
        )
        return result.value
    
    @staticmethod
    def get_llm_api_key() -> str:
        """Obtiene la API key del LLM."""
        result = vault_client.get_secret(
            path="llm/deepseek",
            key="api_key",
            default="dev_api_key"  # Solo para desarrollo
        )
        return result.value
    
    @staticmethod
    def get_llm_base_url() -> str:
        """Obtiene la URL base del LLM."""
        result = vault_client.get_secret(
            path="llm/deepseek",
            key="base_url",
            default="http://localhost:11800"
        )
        return result.value
    
    @staticmethod
    def get_jwt_secret() -> str:
        """Obtiene el secreto para firmar JWTs."""
        result = vault_client.get_secret(
            path="auth/jwt",
            key="secret",
            default="dev_jwt_secret_change_in_production"
        )
        return result.value

# Instancia global
secret_manager = SecretManager()
