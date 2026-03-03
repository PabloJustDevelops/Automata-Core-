"""
Voice Manager - Gestor Unificado de Interfaz de Voz

Combina Síntesis de Voz (TTS) y Reconocimiento de Voz (ASR)
en una interfaz limpia y unificada.
"""

import threading
import queue
import time
from typing import Callable, Optional, List, Dict, Any
from enum import Enum

# Síntesis de Voz (TTS)
try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError:
    TTS_AVAILABLE = False

# Reconocimiento de Voz (ASR)
try:
    import speech_recognition as sr
    ASR_AVAILABLE = True
except ImportError:
    ASR_AVAILABLE = False

# SoundDevice (Fallback si PyAudio falla)
try:
    import sounddevice as sd
    import numpy as np
    import scipy.io.wavfile as wav
    import io
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    SOUNDDEVICE_AVAILABLE = False

from ...utils.logger import logger


class VoiceMode(Enum):
    """Modos de operación del sistema de voz."""
    IDLE = "idle"                    # Inactivo
    LISTENING = "listening"          # Escuchando
    SPEAKING = "speaking"            # Hablando
    LISTENING_CONTINUOUS = "continuous"  # Escucha continua


class VoiceManager:
    """
    Gestor unificado de interfaz de voz.
    
    Proporciona:
    - Síntesis de Voz (TTS): Texto -> Audio
    - Reconocimiento de Voz (ASR): Audio -> Texto
    """
    
    def __init__(self):
        # Estado del sistema
        self.mode = VoiceMode.IDLE
        self._running = False
        self._lock = threading.Lock()
        self._tts_lock = threading.Lock()
        
        # Flags de configuración
        self.use_sounddevice = False
        
        # Callbacks
        self.on_speech_recognized: Optional[Callable[[str], None]] = None
        self.on_listening_start: Optional[Callable[[], None]] = None
        self.on_listening_end: Optional[Callable[[], None]] = None
        self.on_speaking_start: Optional[Callable[[str], None]] = None
        self.on_speaking_end: Optional[Callable[[], None]] = None
        
        # Inicializar TTS
        self._init_tts()
        
        # Inicializar ASR
        self._init_asr()
        
        logger.info(f"VoiceManager inicializado. TTS: {TTS_AVAILABLE}, ASR: {ASR_AVAILABLE}, SoundDevice: {SOUNDDEVICE_AVAILABLE}")
    
    # ============================================================
    # INICIALIZACIÓN
    # ============================================================
    
    def _init_tts(self):
        """Inicializa el motor de síntesis de voz."""
        if not TTS_AVAILABLE:
            logger.warning("TTS no disponible. Instala: pip install pyttsx3")
            self.tts_engine = None
            return
        
        try:
            self.tts_engine = pyttsx3.init()
            
            # Configurar propiedades por defecto
            self.tts_engine.setProperty('rate', 150)      # Velocidad
            self.tts_engine.setProperty('volume', 0.9)    # Volumen
            
            # Obtener voces disponibles
            try:
                voices = self.tts_engine.getProperty('voices')
                self.available_voices = voices
                
                # Seleccionar voz por defecto (español si está disponible)
                for voice in voices:
                    if 'spanish' in voice.name.lower() or 'español' in voice.name.lower():
                        self.tts_engine.setProperty('voice', voice.id)
                        break
                logger.info(f"TTS inicializado. Voces disponibles: {len(voices)}")
            except Exception:
                # En algunos sistemas getProperty('voices') puede fallar
                self.available_voices = []
                logger.warning("No se pudieron listar las voces TTS, usando defecto.")
            
        except Exception as e:
            logger.error(f"Error inicializando TTS: {e}")
            self.tts_engine = None
    
    def _init_asr(self):
        """Inicializa el motor de reconocimiento de voz."""
        if not ASR_AVAILABLE:
            logger.warning("ASR no disponible. Instala: pip install SpeechRecognition")
            self.recognizer = None
            self.microphone = None
            return
        
        try:
            self.recognizer = sr.Recognizer()
            self.recognizer.energy_threshold = 300
            self.recognizer.dynamic_energy_threshold = True
            self.recognizer.pause_threshold = 0.8
            
            # Intentar inicializar micrófono estándar (PyAudio)
            try:
                self.microphone = sr.Microphone()
                with self.microphone as source:
                    logger.info("Calibrando micrófono (PyAudio)...")
                    self.recognizer.adjust_for_ambient_noise(source, duration=1)
                logger.info("ASR inicializado con PyAudio")
                
            except (OSError, AttributeError, Exception) as e:
                # Si falla PyAudio, intentar SoundDevice
                logger.warning(f"Error inicializando PyAudio ({e}). Intentando fallback a SoundDevice...")
                
                if SOUNDDEVICE_AVAILABLE:
                    self.use_sounddevice = True
                    self.microphone = True # Marcador dummy
                    logger.info("ASR inicializado con SoundDevice (Fallback)")
                else:
                    logger.error("No se pudo inicializar ni PyAudio ni SoundDevice. El reconocimiento de voz no funcionará.")
                    self.microphone = None
            
        except Exception as e:
            logger.error(f"Error fatal inicializando ASR: {e}")
            self.recognizer = None
            self.microphone = None
    
    # ============================================================
    # SÍNTESIS DE VOZ (TTS)
    # ============================================================
    
    def speak(self, text: str, block: bool = True) -> bool:
        """Convierte texto a voz y lo reproduce."""
        if not self.tts_engine:
            logger.error("TTS no disponible")
            return False
        
        if not text or not text.strip():
            return False
        
        def _run(text_to_say: str):
            try:
                with self._lock:
                    self.mode = VoiceMode.SPEAKING
                if self.on_speaking_start:
                    self.on_speaking_start(text_to_say)
                logger.info(f"TTS: {text_to_say[:50]}...")
                with self._tts_lock:
                    self.tts_engine.say(text_to_say)
                    self.tts_engine.runAndWait()
                if self.on_speaking_end:
                    self.on_speaking_end()
            except Exception as e:
                logger.error(f"Error en TTS: {e}")
            finally:
                with self._lock:
                    self.mode = VoiceMode.IDLE
        if block:
            _run(text)
            return True
        t = threading.Thread(target=_run, args=(text,), daemon=True)
        t.start()
        return True
    
    def stop_speaking(self):
        """Detiene la reproducción de voz actual."""
        if self.tts_engine:
            try:
                self.tts_engine.stop()
                logger.info("TTS detenido")
            except Exception as e:
                logger.error(f"Error deteniendo TTS: {e}")
    
    def set_voice_properties(self, rate: int = None, volume: float = None, voice_id: str = None):
        """Configura propiedades de la voz."""
        if not self.tts_engine:
            return
        try:
            if rate is not None:
                self.tts_engine.setProperty('rate', rate)
            if volume is not None:
                self.tts_engine.setProperty('volume', max(0.0, min(1.0, volume)))
            if voice_id is not None:
                self.tts_engine.setProperty('voice', voice_id)
        except Exception as e:
            logger.error(f"Error configurando voz: {e}")
    
    def get_available_voices(self) -> List[Dict[str, str]]:
        """Retorna lista de voces disponibles."""
        if not self.tts_engine or not hasattr(self, 'available_voices'):
            return []
        
        voices = []
        for voice in self.available_voices:
            voices.append({
                'id': voice.id,
                'name': voice.name,
                'languages': getattr(voice, 'languages', []),
                'gender': getattr(voice, 'gender', 'unknown')
            })
        return voices
    
    # ============================================================
    # RECONOCIMIENTO DE VOZ (ASR)
    # ============================================================
    
    def _listen_once_sounddevice(self, timeout: int = 5, phrase_time_limit: int = 10) -> Optional[str]:
        """Implementación de escucha usando sounddevice."""
        try:
            with self._lock:
                self.mode = VoiceMode.LISTENING
            
            if self.on_listening_start:
                self.on_listening_start()
            
            # Duración fija de grabación (simplificación para fallback)
            # Se usa phrase_time_limit si está definido, si no timeout, o defecto 5s
            duration = phrase_time_limit if phrase_time_limit else (timeout if timeout else 5)
            fs = 44100
            
            logger.info(f"Escuchando (SoundDevice) por {duration}s...")
            
            recording = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='int16')
            sd.wait()
            
            if self.on_listening_end:
                self.on_listening_end()
            
            # Convertir a formato compatible con SpeechRecognition
            byte_io = io.BytesIO()
            wav.write(byte_io, fs, recording)
            byte_io.seek(0)
            
            with sr.AudioFile(byte_io) as source:
                audio = self.recognizer.record(source)
            
            text = self.recognizer.recognize_google(audio, language="es-ES")
            logger.info(f"Reconocido: {text}")
            
            if self.on_speech_recognized:
                self.on_speech_recognized(text)
            
            with self._lock:
                self.mode = VoiceMode.IDLE
            return text
            
        except Exception as e:
            logger.warning(f"Error o silencio en SoundDevice ASR: {e}")
            with self._lock:
                self.mode = VoiceMode.IDLE
            return None

    def listen_once(self, timeout: int = 5, phrase_time_limit: int = 10) -> Optional[str]:
        """Escucha una sola vez y retorna el texto reconocido."""
        if not self.recognizer or not self.microphone:
            if not hasattr(self, '_asr_error_logged'):
                logger.error("ASR no disponible")
                self._asr_error_logged = True
            return None
        
        # Usar fallback si está activo
        if self.use_sounddevice:
            return self._listen_once_sounddevice(timeout, phrase_time_limit)
        
        try:
            with self._lock:
                self.mode = VoiceMode.LISTENING
            
            if self.on_listening_start:
                self.on_listening_start()
            
            logger.info("Escuchando... (di algo)")
            
            with self.microphone as source:
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            
            if self.on_listening_end:
                self.on_listening_end()
            
            text = self.recognizer.recognize_google(audio, language="es-ES")
            logger.info(f"Reconocido: {text}")
            
            if self.on_speech_recognized:
                self.on_speech_recognized(text)
            
            with self._lock:
                self.mode = VoiceMode.IDLE
            return text
            
        except sr.WaitTimeoutError:
            logger.warning("Timeout esperando audio")
            with self._lock: self.mode = VoiceMode.IDLE
            return None
        except sr.UnknownValueError:
            logger.warning("No se pudo entender el audio")
            with self._lock: self.mode = VoiceMode.IDLE
            return None
        except Exception as e:
            logger.error(f"Error en ASR: {e}")
            with self._lock: self.mode = VoiceMode.IDLE
            return None
    
    def start_continuous_listening(self, callback: Callable[[str], None]):
        """Inicia escucha continua en segundo plano."""
        if not self.recognizer or not self.microphone:
            logger.error("ASR no disponible - no se inicia escucha continua")
            return
        if self._running:
            logger.warning("La escucha continua ya está activa")
            return
        
        self._running = True
        self.on_speech_recognized = callback
        
        def listen_loop():
            while self._running:
                try:
                    # Usar phrase_time_limit=5 para chunks manejables en fallback
                    self.listen_once(timeout=None, phrase_time_limit=5)
                except Exception as e:
                    logger.error(f"Error en bucle de escucha: {e}")
                    time.sleep(1)
        
        self._listen_thread = threading.Thread(target=listen_loop, daemon=True)
        self._listen_thread.start()
        
        with self._lock:
            self.mode = VoiceMode.LISTENING_CONTINUOUS
        
        logger.info("Escucha continua iniciada")
    
    def stop_continuous_listening(self):
        """Detiene la escucha continua."""
        self._running = False
        # No hacemos join para evitar bloqueos si el hilo está en sd.rec
        with self._lock:
            self.mode = VoiceMode.IDLE
        logger.info("Escucha continua detenida")
    
    def calibrate_microphone(self, duration: int = 1):
        """Calibra el micrófono para el ruido ambiente."""
        if self.use_sounddevice:
            logger.info("Calibración omitida (usando SoundDevice)")
            return
            
        if not self.recognizer or not self.microphone:
            return
        
        try:
            logger.info(f"Calibrando micrófono ({duration}s)...")
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=duration)
        except Exception as e:
            logger.error(f"Error calibrando micrófono: {e}")
    
    def set_recognition_language(self, language_code: str):
        self._recognition_language = language_code
        logger.info(f"Idioma de reconocimiento cambiado a: {language_code}")
    
    def get_status(self) -> Dict[str, Any]:
        return {
            'mode': self.mode.value,
            'tts_available': TTS_AVAILABLE and self.tts_engine is not None,
            'asr_available': ASR_AVAILABLE and self.recognizer is not None,
            'is_listening': self._running,
            'current_language': getattr(self, '_recognition_language', 'es-ES'),
            'using_sounddevice': self.use_sounddevice
        }
