import pyautogui
import time
from typing import Tuple
from src.utils.logger import logger
from src.utils.security import security_manager

class InputManager:
    """
    Gestor de entrada: Simulación de Mouse y Teclado.
    """

    def __init__(self):
        pyautogui.PAUSE = 0.1 # Pequeña pausa por defecto para seguridad

    def move_mouse(self, x: int, y: int, duration: float = 0.5):
        """Mueve el mouse a una posición."""
        security_manager.check_security()
        try:
            pyautogui.moveTo(x, y, duration=duration)
            logger.debug(f"Mouse movido a ({x}, {y})")
        except Exception as e:
            logger.error(f"Error moviendo mouse: {e}")

    def click(self, x: int = None, y: int = None, clicks: int = 1, button: str = 'left'):
        """Realiza click(s) de mouse."""
        security_manager.check_security()
        try:
            pyautogui.click(x=x, y=y, clicks=clicks, button=button)
            logger.debug(f"Click {button} en ({x}, {y})")
        except Exception as e:
            logger.error(f"Error haciendo click: {e}")

    def type_text(self, text: str, interval: float = 0.05):
        """Escribe texto."""
        security_manager.check_security()
        try:
            pyautogui.write(text, interval=interval)
            logger.debug(f"Texto escrito: {text}")
        except Exception as e:
            logger.error(f"Error escribiendo texto: {e}")

    def press_key(self, key: str):
        """Presiona una tecla específica."""
        security_manager.check_security()
        try:
            pyautogui.press(key)
            logger.debug(f"Tecla presionada: {key}")
        except Exception as e:
            logger.error(f"Error presionando tecla {key}: {e}")

    def hotkey(self, *keys):
        """Presiona una combinación de teclas (ej: 'ctrl', 'c')."""
        security_manager.check_security()
        try:
            pyautogui.hotkey(*keys)
            logger.debug(f"Hotkey: {keys}")
        except Exception as e:
            logger.error(f"Error en hotkey {keys}: {e}")

input_manager = InputManager()
