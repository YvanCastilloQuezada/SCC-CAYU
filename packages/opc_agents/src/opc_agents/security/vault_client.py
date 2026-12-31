"""
Cliente de HashiCorp Vault para gestión segura de secretos.
Incluye fallback a variables de entorno para desarrollo local.
"""
import os
from typing import Optional, Dict, Any
from dataclasses import dataclass

@dataclass
class SecretResult:
    """Resultado de una operación de secretos."""
    value: Optional[str]
    source: str  # "vault" | "env" | "default"
    path: str

class VaultClientError(Exception):
    """Error en operaciones de Vault."""
    pass

class VaultClient:
    """
    Cliente de Vault con fallback automático a variables de entorno.
    En desarrollo local, usa variables de entorno.
    En producción, se conecta a HashiCorp Vault.
    """
    
    def __init__(
        self,
        vault_url: Optional[str] = None,
        vault_token: Optional[str] = None,
        mount_point: str = "secret"
    ):
        self.vault_url = vault_url or os.getenv("VAULT_ADDR")
        self.vault_token = vault_token or os.getenv("VAULT_TOKEN")
        self.mount_point = mount_point
        self._client = None
        
        # Intentar conectar a Vault si hay credenciales
        if self.vault_url and self.vault_token:
            try:
                import hvac
                self._client = hvac.Client(url=self.vault_url, token=self.vault_token)
                if not self._client.is_authenticated():
                    print("⚠️  Vault no autenticado, usando fallback a env vars")
                    self._client = None
            except ImportError:
                print("⚠️  hvac no instalado, usando fallback a env vars")
                self._client = None
            except Exception as e:
                print(f"⚠️  Error conectando a Vault: {e}, usando fallback a env vars")
                self._client = None
    
    def get_secret(self, path: str, key: str, default: Optional[str] = None) -> SecretResult:
        """
        Obtiene un secreto de Vault o de variables de entorno.
        
        Args:
            path: Ruta del secreto en Vault (ej: "database/scc-cayu")
            key: Clave del secreto (ej: "password")
            default: Valor por defecto si no se encuentra
        
        Returns:
            SecretResult con el valor y la fuente
        """
        # Intentar obtener de Vault primero
        if self._client:
            try:
                secret = self._client.secrets.kv.v2.read_secret_version(
                    path=path,
                    mount_point=self.mount_point
                )
                value = secret['data']['data'].get(key)
                if value is not None:
                    return SecretResult(value=value, source="vault", path=f"{path}/{key}")
            except Exception as e:
                print(f"⚠️  Error leyendo de Vault: {e}, intentando env vars")
        
        # Fallback a variables de entorno
        env_key = f"{path.replace('/', '_').upper()}_{key.upper()}"
        env_value = os.getenv(env_key)
        if env_value is not None:
            return SecretResult(value=env_value, source="env", path=env_key)
        
        # Fallback a valor por defecto
        if default is not None:
            return SecretResult(value=default, source="default", path="default")
        
        raise VaultClientError(f"Secret not found: {path}/{key}")
    
    def set_secret(self, path: str, data: Dict[str, Any]) -> bool:
        """
        Guarda un secreto en Vault (solo si Vault está disponible).
        
        Args:
            path: Ruta del secreto
            data: Diccionario con los secretos
        
        Returns:
            True si se guardó correctamente
        """
        if not self._client:
            print("⚠️  Vault no disponible, no se puede guardar secreto")
            return False
        
        try:
            self._client.secrets.kv.v2.create_or_update_secret(
                path=path,
                secret=data,
                mount_point=self.mount_point
            )
            return True
        except Exception as e:
            print(f"❌ Error guardando secreto en Vault: {e}")
            return False

# Instancia global del cliente
vault_client = VaultClient()
