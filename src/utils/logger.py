import logging
import os
from datetime import datetime

# Crear directorio de logs si no existe
LOG_DIR = "logs"
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

def setup_logger(name: str = "AutomataCore") -> logging.Logger:
    """
    Configura y devuelve un logger con formato estandarizado.
    Guarda logs en archivo y muestra en consola.
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # Evitar duplicar handlers si ya existen
    if logger.handlers:
        return logger

    # Formato de log
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler de archivo (rotativo por día sería ideal, pero simple por ahora)
    log_file = os.path.join(LOG_DIR, f"automata_{datetime.now().strftime('%Y%m%d')}.log")
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Handler de consola
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger

# Instancia global para importación fácil
logger = setup_logger()
