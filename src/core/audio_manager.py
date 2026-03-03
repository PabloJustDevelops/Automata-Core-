"""
Gestión de audio: comandos por voz (STT) y respuesta hablada (TTS).
"""
import speech_recognition as sr
import pyttsx3
import threading
import time
import queue
from typing import Optional, Callable, List, Dict, Any
from datetime import datetime

from ..utils.logger import logger
from ..utils.security import check_kill_switch


class AudioManager:
    """Gestiona reconocimiento de voz (STT) y síntesis de voz (TTS)."""
    
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = None
        self.tts_engine = None
        self.is_listening = False
        self.is_speaking = False
        self.listen_thread: Optional[threading.Thread] = None
        self.speak_queue = queue.Queue()
        self.speak_thread: Optional[threading.Thread] = None
        self.callbacks: List[Callable[[Dict[str, Any]], None]] = []
        self.wake_words = ["automata", "asistente", "ordenador"]
        self.use_wake_word = True
        self.language = "es-ES"
        self.commands = {
            "iniciar": "start_camera",
            "detener": "stop_camera", 
            "capturar": "capture_screen",
            "buscar": "search_text",
            "ejecutar": "execute_workflow",
            "ayuda": "show_help",
            "salir": "exit_app"
        }
        
    def initialize_tts(self):
        """Inicializa el motor de síntesis de voz."""
        try:
            self.tts_engine = pyttsx3.init()
            # Configurar voz en español si está disponible
            voices = self.tts_engine.getProperty('voices')
            spanish_voice = None
            for voice in voices:
                if 'spanish' in voice.languages[0].lower() or 'es' in voice.id.lower():
                    spanish_voice = voice.id
                    break
            
            if spanish_voice:
                self.tts_engine.setProperty('voice', spanish_voice)
            
            # Configurar velocidad y volumen
            self.tts_engine.setProperty('rate', 180)  # Palabras por minuto
            self.tts_engine.setProperty('volume', 0.9)  # Volumen (0-1)
            
            logger.info("Motor TTS inicializado")
            
        except Exception as e:
            logger.error(f"Error inicializando TTS: {e}")
            self.tts_engine = None
    
    def add_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Añade un callback para recibir eventos de voz."""
        self.callbacks.append(callback)
    
    def _notify_callbacks(self, event_type: str, data: Any):
        """Notifica a todos los callbacks registrados."""
        event = {
            'type': event_type,
            'data': data,
            'timestamp': datetime.now().isoformat()
        }
        for callback in self.callbacks:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"Error en callback: {e}")
    
    def speak(self, text: str, block: bool = False):
        """Habla el texto especificado."""
        if not text or not self.tts_engine:
            return
        
        if block:
            # Hablar de forma bloqueante
            try:
                self.tts_engine.say(text)
                self.tts_engine.runAndWait()
            except Exception as e:
                logger.error(f"Error hablando: {e}")
        else:
            # Encolar para hablar en segundo plano
            self.speak_queue.put(text)
    
    def _speak_worker(self):
        """Worker para procesar cola de mensajes de voz."""
        logger.info("Iniciando worker de síntesis de voz")
        
        while self.is_speaking or not self.speak_queue.empty():
            try:
                text = self.speak_queue.get(timeout=1)
                if text:
                    self.is_speaking = True
                    self.tts_engine.say(text)
                    self.tts_engine.runAndWait()
                    self.is_speaking = False
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Error en worker de voz: {e}")
                self.is_speaking = False
        
        logger.info("Worker de síntesis de voz finalizado")
    
    def _process_voice_command(self, text: str) -> Optional[Dict[str, Any]]:
        """Procesa el comando de voz y extrae acción y parámetros."""
        text_lower = text.lower().strip()
        
        # Verificar wake word si está habilitado
        if self.use_wake_word:
            has_wake_word = any(word in text_lower for word in self.wake_words)
            if not has_wake_word:
                return None
        
        # Buscar comando en el texto
        for command, action in self.commands.items():
            if command in text_lower:
                # Extraer parámetros después del comando
                parts = text_lower.split(command, 1)
                params = parts[1].strip() if len(parts) > 1 else ""
                
                return {
                    'action': action,
                    'command': command,
                    'parameters': params,
                    'raw_text': text
                }
        
        # Si no se reconoce comando específico, devolver texto completo
        return {
            'action': 'unknown_command',
            'command': None,
            'parameters': text,
            'raw_text': text
        }
    
    def _listen_worker(self):
        """Worker para escuchar comandos de voz."""
        logger.info("Iniciando worker de reconocimiento de voz")
        
        try:
            with self.microphone as source:
                # Calibrar para ruido ambiental
                logger.info("Calibrando micrófono para ruido ambiental...")
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                logger.info("Calibración completada")
                
                # Bucle principal manteniendo el contexto del micrófono
                while self.is_listening:
                    if check_kill_switch():
                        logger.warning("Kill switch activado - deteniendo reconocimiento de voz")
                        self.stop_listening()
                        break
                    
                    try:
                        # logger.debug("Escuchando...") # Demasiado verboso
                        # Aumentar timeout para escucha continua
                        audio = self.recognizer.listen(source, timeout=None, phrase_time_limit=5)
                        
                        # Reconocer voz
                        try:
                            text = self.recognizer.recognize_google(audio, language=self.language)
                            logger.info(f"Voz reconocida: {text}")
                            
                            # Procesar comando
                            command_data = self._process_voice_command(text)
                            if command_data:
                                self._notify_callbacks('voice_command', command_data)
                                
                                # Confirmación de voz solo si es comando válido
                                if command_data['action'] != 'unknown_command':
                                    self.speak(f"Comando '{command_data['command']}' recibido")
                                elif self.use_wake_word:
                                    # Si usó wake word pero no se entendió el comando
                                    self.speak("No entendí el comando")
                            
                        except sr.UnknownValueError:
                            # logger.debug("No se pudo entender el audio")
                            pass
                        except sr.RequestError as e:
                            logger.error(f"Error en el servicio de reconocimiento: {e}")
                            
                    except sr.WaitTimeoutError:
                        continue
                    except Exception as e:
                        logger.error(f"Error en ciclo de escucha: {e}")
                        time.sleep(0.5)
                        
        except Exception as e:
            logger.error(f"Error fatal en worker de voz: {e}")
            self.is_listening = False
        
        logger.info("Worker de reconocimiento de voz finalizado")
    
    def start_listening(self) -> bool:
        """Inicia el reconocimiento de voz en segundo plano."""
        if self.is_listening:
            logger.warning("Ya se está escuchando")
            return True
        
        try:
            # Inicializar TTS si no está listo
            if not self.tts_engine:
                self.initialize_tts()
            
            # Inicializar micrófono bajo demanda
            if self.microphone is None:
                try:
                    self.microphone = sr.Microphone()
                except Exception as e:
                    logger.error(f"Micrófono no disponible (PyAudio): {e}")
                    return False
            
            # Verificar disponibilidad
            with self.microphone as source:
                pass
            
            self.is_listening = True
            self.listen_thread = threading.Thread(target=self._listen_worker, daemon=True)
            self.listen_thread.start()
            
            # Iniciar worker de síntesis
            self.is_speaking = True
            self.speak_thread = threading.Thread(target=self._speak_worker, daemon=True)
            self.speak_thread.start()
            
            logger.info("Reconocimiento de voz iniciado")
            self.speak("Asistente de voz activado", block=True)
            return True
            
        except Exception as e:
            logger.error(f"Error iniciando reconocimiento de voz: {e}")
            self.is_listening = False
            return False
    
    def stop_listening(self):
        """Detiene el reconocimiento de voz."""
        if not self.is_listening:
            return
        
        logger.info("Deteniendo reconocimiento de voz")
        self.is_listening = False
        self.is_speaking = False
        
        if self.listen_thread:
            self.listen_thread.join(timeout=2)
        
        if self.speak_thread:
            self.speak_thread.join(timeout=2)
        
        # Limpiar cola de voz
        while not self.speak_queue.empty():
            try:
                self.speak_queue.get_nowait()
            except queue.Empty:
                break
        
        logger.info("Reconocimiento de voz detenido")
    
    def add_command(self, phrase: str, action: str):
        """Añade un nuevo comando de voz."""
        self.commands[phrase.lower()] = action
        logger.info(f"Comando de voz añadido: '{phrase}' -> '{action}'")
    
    def remove_command(self, phrase: str):
        """Elimina un comando de voz."""
        if phrase.lower() in self.commands:
            del self.commands[phrase.lower()]
            logger.info(f"Comando de voz eliminado: '{phrase}'")
    
    def set_wake_words(self, words: List[str]):
        """Configura las palabras de activación."""
        self.wake_words = [word.lower() for word in words]
        logger.info(f"Palabras de activación configuradas: {self.wake_words}")
    
    def enable_wake_word(self, enabled: bool = True):
        """Habilita/deshabilita palabras de activación."""
        self.use_wake_word = enabled
        logger.info(f"Palabras de activación {'habilitadas' if enabled else 'deshabilitadas'}")
    
    def get_status(self) -> Dict[str, Any]:
        """Obtiene el estado del gestor de audio."""
        return {
            'is_listening': self.is_listening,
            'is_speaking': self.is_speaking,
            'use_wake_word': self.use_wake_word,
            'wake_words': self.wake_words,
            'language': self.language,
            'commands_count': len(self.commands),
            'speak_queue_size': self.speak_queue.qsize()
        }
