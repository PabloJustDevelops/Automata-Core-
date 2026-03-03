import keyring
import os
from dotenv import load_dotenv
from src.utils.logger import logger

class SecretManager:
    """
    Gestor de secretos y credenciales.
    Utiliza el llavero del sistema operativo (Windows Credential Manager) para máxima seguridad.
    """
    
    SERVICE_NAME = "AutomataCore"

    def __init__(self):
        load_dotenv() # Cargar variables de entorno si existen (.env)

    def set_secret(self, key: str, value: str):
        """
        Guarda una credencial de forma segura.
        Args:
            key: Identificador del secreto (ej: 'email_password')
            value: El secreto a guardar
        """
        try:
            keyring.set_password(self.SERVICE_NAME, key, value)
            logger.info(f"Secreto '{key}' guardado exitosamente.")
            return True
        except Exception as e:
            logger.error(f"Error guardando secreto '{key}': {e}")
            return False

    def get_secret(self, key: str) -> str:
        """
        Recupera una credencial.
        Retorna None si no existe.
        """
        try:
            secret = keyring.get_password(self.SERVICE_NAME, key)
            if secret:
                return secret
            return None
        except Exception as e:
            logger.error(f"Error recuperando secreto '{key}': {e}")
            return None

    def delete_secret(self, key: str):
        """Elimina una credencial."""
        try:
            keyring.delete_password(self.SERVICE_NAME, key)
            logger.info(f"Secreto '{key}' eliminado.")
            return True
        except Exception as e:
            logger.error(f"Error eliminando secreto '{key}': {e}")
            return False

secret_manager = SecretManager()
