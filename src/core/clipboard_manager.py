import pyperclip
import time
from typing import List, Optional
from src.utils.logger import logger

class ClipboardManager:
    """
    Gestor del portapapeles del sistema.
    Permite leer, escribir y mantener un historial local.
    """

    def __init__(self):
        self.history: List[str] = []
        self.max_history = 10

    def copy(self, text: str):
        """Copia texto al portapapeles."""
        try:
            pyperclip.copy(text)
            self._add_to_history(text)
            logger.info(f"Copiado al portapapeles: {text[:20]}...")
            return True
        except Exception as e:
            logger.error(f"Error al copiar al portapapeles: {e}")
            return False

    def paste(self) -> str:
        """Lee el contenido actual del portapapeles."""
        try:
            content = pyperclip.paste()
            # Actualizar historial si es contenido nuevo externo
            if content and (not self.history or content != self.history[-1]):
                self._add_to_history(content)
            return content
        except Exception as e:
            logger.error(f"Error al leer portapapeles: {e}")
            return ""

    def clear(self):
        """Limpia el portapapeles."""
        try:
            pyperclip.copy("")
            logger.info("Portapapeles limpiado.")
        except Exception as e:
            logger.error(f"Error limpiando portapapeles: {e}")

    def get_history(self) -> List[str]:
        """Retorna el historial reciente de copias."""
        return self.history

    def _add_to_history(self, text: str):
        """Añade texto al historial interno, evitando duplicados consecutivos."""
        if not text:
            return
        if self.history and self.history[-1] == text:
            return
        
        self.history.append(text)
        if len(self.history) > self.max_history:
            self.history.pop(0)

clipboard_manager = ClipboardManager()
