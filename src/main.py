import sys
import os

# Asegurar que el directorio raíz está en el path
# Se agrega el directorio padre de 'src' (root) para que 'import src.xxx' funcione
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.ui.main_window import AutomataApp
from src.utils.logger import logger

def main():
    logger.info("Iniciando Automata App...")
    try:
        app = AutomataApp()
        app.run()
    except Exception as e:
        logger.critical(f"Error fatal en la aplicación: {e}")
        raise

if __name__ == "__main__":
    main()
