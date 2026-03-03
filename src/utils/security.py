import pyautogui
from src.utils.logger import logger

class SecurityManager:
    """
    Gestor de seguridad para la automatización.
    Implementa 'Kill Switch' y verificaciones de seguridad.
    """

    def __init__(self):
        # Configurar FAILSAFE de PyAutoGUI
        # Mover el mouse a la esquina superior izquierda (0,0) abortará la ejecución
        pyautogui.FAILSAFE = True
        logger.info("SecurityManager inicializado. FAILSAFE activado (Mover mouse a esquina superior izquierda para abortar).")
        self._emergency_stop = False

    def trigger_emergency_stop(self):
        """Activa manualmente la parada de emergencia."""
        self._emergency_stop = True
        logger.critical("¡PARADA DE EMERGENCIA ACTIVADA!")

    def check_security(self):
        """
        Verifica si es seguro proceder.
        Lanza excepción si la parada de emergencia está activa.
        """
        if self._emergency_stop:
            raise KeyboardInterrupt("Ejecución detenida por parada de emergencia.")
        
    def reset(self):
        """Reinicia el estado de emergencia."""
        self._emergency_stop = False
        logger.info("Estado de seguridad reiniciado.")

security_manager = SecurityManager()

def check_kill_switch() -> bool:
    """
    Verifica si la parada de emergencia ha sido activada.
    Retorna True si debe detenerse la ejecución.
    """
    try:
        security_manager.check_security()
        return False
    except KeyboardInterrupt:
        return True
