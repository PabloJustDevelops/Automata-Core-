import requests
from typing import Optional
from src.core.auth_manager import secret_manager
from src.utils.logger import logger

class LLMManager:
    """
    Gestor de Inteligencia Artificial Genérico (OpenAI Compatible).
    Diseñado para funcionar con proveedores gratuitos como OpenRouter, Groq, Mistral, etc.
    Fuente: https://github.com/cheahjs/free-llm-api-resources
    """

    def __init__(self):
        # Configuración por defecto (puede ser OpenRouter, Groq, etc.)
        # OpenRouter es una buena opción por defecto ya que agrega muchos modelos gratuitos.
        self.base_url = "https://openrouter.ai/api/v1"
        self.model = "z-ai/glm-4.5-air:free" # Modelo gratuito por defecto (OpenRouter)
        self.api_key = None
        
        # Cargar configuración guardada
        self._load_config()

    def _load_config(self):
        """Carga la configuración desde el gestor de secretos."""
        saved_url = secret_manager.get_secret("llm_base_url")
        if saved_url:
            self.base_url = saved_url
            
        saved_model = secret_manager.get_secret("llm_model")
        if saved_model:
            self.model = saved_model
            
        self.api_key = secret_manager.get_secret("llm_api_key")

    def configure(self, api_key: str, base_url: Optional[str] = None, model: Optional[str] = None):
        """
        Configura el proveedor de IA.
        """
        if api_key:
            self.api_key = api_key
            secret_manager.set_secret("llm_api_key", api_key)
            
        if base_url:
            self.base_url = base_url
            secret_manager.set_secret("llm_base_url", base_url)
            
        if model:
            self.model = model
            secret_manager.set_secret("llm_model", model)
            
        logger.info(f"IA Configurada: URL={self.base_url}, Modelo={self.model}")
        return True

    def process_query(self, query: str, context: str = "") -> str:
        """
        Envía una consulta al proveedor configurado usando el formato estándar de OpenAI.
        """
        if not self.api_key:
            return "Falta configurar la API Key. Usa: 'configurar ia key TU_CLAVE'"

        try:
            # Endpoint estándar para completaciones de chat
            endpoint = f"{self.base_url}/chat/completions"
            if "chat/completions" in self.base_url:
                endpoint = self.base_url
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/pablo-automata", 
                "X-Title": "Automata Core"
            }
            
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": f"Eres Automata, un asistente de escritorio útil y preciso.\nContexto: {context}"},
                    {"role": "user", "content": query}
                ],
                "stream": False
            }
            
            response = requests.post(endpoint, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if "choices" in data and len(data["choices"]) > 0:
                    return data["choices"][0]["message"]["content"]
                return "La IA respondió pero sin contenido."
            else:
                error_msg = response.text
                logger.error(f"Error API IA: {response.status_code} - {error_msg}")
                if response.status_code == 404 or "model" in error_msg.lower():
                    return f"Error: El modelo '{self.model}' no es válido o no existe en este proveedor. Intenta cambiarlo con 'configurar ia model <nombre>'."
                return f"Error del proveedor ({response.status_code}): {error_msg}"

        except Exception as e:
            logger.error(f"Error de conexión IA: {e}")
            return f"Error de conexión: {e}"

    def list_models(self) -> str:
        """Intenta listar los modelos disponibles del proveedor."""
        if not self.api_key:
            return "Falta API Key."
            
        try:
            # Endpoint estándar /models
            endpoint = f"{self.base_url}/models"
            if "chat/completions" in self.base_url:
                endpoint = self.base_url.replace("/chat/completions", "/models")
            
            headers = {"Authorization": f"Bearer {self.api_key}"}
            response = requests.get(endpoint, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "data" in data:
                    # Filtrar solo algunos para no saturar
                    models = [m["id"] for m in data["data"] if "free" in m["id"] or "gpt" in m["id"] or "llama" in m["id"]]
                    # Mostrar primeros 10
                    return "Modelos disponibles (Top 10):\n" + "\n".join(models[:10])
                return "No se encontraron modelos en la respuesta."
            return f"Error listando modelos: {response.status_code}"
        except Exception as e:
            return f"Error conexión al listar: {e}"

llm_manager = LLMManager()
