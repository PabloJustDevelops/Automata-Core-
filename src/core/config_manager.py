import json
import os
from typing import Any, Dict, Optional
from ..utils.logger import logger

SETTINGS_FILE = "settings.json"

class ConfigManager:
    """
    Gestor de configuración persistente usando un archivo JSON.
    Permite guardar y recuperar configuraciones como API Keys, preferencias, etc.
    """
    
    def __init__(self):
        self.config: Dict[str, Any] = {}
        self._load_config()
        
    def _load_config(self):
        """Carga la configuración desde el archivo JSON."""
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                    self.config = json.load(f)
                logger.info(f"Configuración cargada desde {SETTINGS_FILE}")
            except Exception as e:
                logger.error(f"Error cargando configuración: {e}")
                self.config = {}
        else:
            logger.info("Archivo de configuración no encontrado. Se creará uno nuevo.")
            self.config = {}

    def save_config(self):
        """Guarda la configuración actual en el archivo JSON."""
        try:
            with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4)
            logger.info("Configuración guardada correctamente.")
        except Exception as e:
            logger.error(f"Error guardando configuración: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """Obtiene un valor de configuración."""
        return self.config.get(key, default)

    def set(self, key: str, value: Any):
        """Establece un valor de configuración y guarda los cambios."""
        self.config[key] = value
        self.save_config()

# Instancia global
config_manager = ConfigManager()