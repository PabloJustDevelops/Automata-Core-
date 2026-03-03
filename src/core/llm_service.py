import os
import google.generativeai as genai
from groq import Groq
from typing import Optional
from ..utils.logger import logger
from .config_manager import config_manager

class LLMService:
    """
    Servicio para interactuar con Modelos de Lenguaje (LLMs).
    Soporta Google Gemini y Groq (Open Source models).
    """
    
    def __init__(self):
        self.provider = "none" # 'gemini' o 'groq'
        self.client = None
        self.is_initialized = False
        
        # Intentar cargar desde ConfigManager primero, luego variables de entorno
        gemini_key = config_manager.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
        groq_key = config_manager.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY")
        
        if groq_key:
            self.initialize_groq(groq_key)
        elif gemini_key:
            self.initialize_gemini(gemini_key)
            
    def initialize_gemini(self, api_key: str) -> bool:
        """Inicializa el servicio con Google Gemini."""
        try:
            genai.configure(api_key=api_key)
            self.client = genai.GenerativeModel('gemini-pro')
            self.provider = 'gemini'
            self.is_initialized = True
            # Guardar en configuración persistente si es exitoso
            config_manager.set("GEMINI_API_KEY", api_key)
            logger.info("LLMService inicializado con Google Gemini")
            return True
        except Exception as e:
            logger.error(f"Error inicializando Gemini: {e}")
            return False

    def initialize_groq(self, api_key: str) -> bool:
        """Inicializa el servicio con Groq (Llama 3, Mixtral, etc.)."""
        try:
            self.client = Groq(api_key=api_key)
            self.provider = 'groq'
            self.is_initialized = True
            # Guardar en configuración persistente si es exitoso
            config_manager.set("GROQ_API_KEY", api_key)
            logger.info("LLMService inicializado con Groq")
            return True
        except Exception as e:
            logger.error(f"Error inicializando Groq: {e}")
            return False

    def summarize_text(self, text: str, prompt_prefix: str = "Resumen:") -> str:
        """
        Envía texto al LLM para ser resumido/explicado.
        """
        if not self.is_initialized:
            return "⚠️ El servicio de IA no está configurado."
            
        try:
            full_prompt = f"{prompt_prefix}\n\n{text}"
            
            if self.provider == 'gemini':
                response = self.client.generate_content(full_prompt)
                return response.text
                
            elif self.provider == 'groq':
                chat_completion = self.client.chat.completions.create(
                    messages=[
                        {
                            "role": "user",
                            "content": full_prompt,
                        }
                    ],
                    model="llama-3.3-70b-versatile", # Modelo actualizado y potente
                )
                return chat_completion.choices[0].message.content
                
        except Exception as e:
            logger.error(f"Error generando contenido con LLM ({self.provider}): {e}")
            return f"Error al procesar con IA: {str(e)}"

# Instancia global
llm_service = LLMService()
