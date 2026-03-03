import webbrowser
from typing import List
from googlesearch import search
from src.utils.logger import logger
from src.utils.security import security_manager

class NetworkManager:
    """
    Gestor de red: Búsquedas y navegación.
    """

    def open_url(self, url: str):
        """Abre una URL en el navegador predeterminado."""
        security_manager.check_security()
        try:
            webbrowser.open(url)
            logger.info(f"Abriendo URL: {url}")
        except Exception as e:
            logger.error(f"Error abriendo URL: {e}")

    def google_search_browser(self, query: str):
        """Realiza una búsqueda en Google abriendo el navegador."""
        url = f"https://www.google.com/search?q={query}"
        self.open_url(url)

    def google_search_data(self, query: str, num_results: int = 5) -> List[str]:
        """
        Realiza una búsqueda y devuelve las URLs de los resultados.
        """
        security_manager.check_security()
        results = []
        try:
            for url in search(query, num_results=num_results):
                results.append(url)
            logger.info(f"Búsqueda '{query}' retornó {len(results)} resultados.")
            return results
        except Exception as e:
            logger.error(f"Error en búsqueda web: {e}")
            return []

network_manager = NetworkManager()
