"""
Nuevo Intérprete de Comandos - Automata Core

Versión refactorizada para usar las interfaces multimodales:
- Voz: Entrada/Salida de audio
- Visión: Cámara, OCR, QR
- Gestos: Reconocimiento de movimientos

Autor: Automata Core Team
"""

import re
import time
from typing import Optional, Callable
import threading
import unicodedata
from ..core.input_manager import input_manager
from ..core.workflow_engine import workflow_engine
from ..core.email_manager import email_manager

# Importar las nuevas interfaces
from ..interfaces import InterfaceManager, VOICE_AVAILABLE, VISION_AVAILABLE, GESTURE_AVAILABLE
from ..utils.logger import logger


class MultimodalInterpreter:
    """
    Intérprete de comandos que soporta múltiples interfaces de entrada.
    
    Procesa comandos de:
    - Texto (teclado)
    - Voz (ASR)
    - Gestos (visión)
    
    Y genera salida en:
    - Texto (consola)
    - Voz (TTS)
    """
    
    def __init__(self):
        """Inicializa el intérprete multimodal."""
        self.interfaces = InterfaceManager()
        
        # Callback para cuando se reconoce voz
        if VOICE_AVAILABLE and self.interfaces.voice:
            self.interfaces.voice.on_speech_recognized = self._on_voice_command
        
        # Historial de comandos
        self._command_history = []
        self._max_history = 50
        self._gestures_running = False
        self._gesture_thread: Optional[threading.Thread] = None
        self._last_gesture: Optional[str] = None
        self._last_shape: Optional[str] = None
        self._last_shape_time: float = 0.0
        self._last_action_time: float = 0.0
        self._action_cooldown: float = 0.6  # segundos para evitar repetidos
        
        logger.info("MultimodalInterpreter inicializado")
        logger.info(f"  - Voz disponible: {VOICE_AVAILABLE}")
        logger.info(f"  - Visión disponible: {VISION_AVAILABLE}")
        logger.info(f"  - Gestos disponible: {GESTURE_AVAILABLE}")
    
    # ============================================================
    # PROCESAMIENTO DE COMANDOS
    # ============================================================
    
    def _normalize(self, s: str) -> str:
        # Normalización robusta: eliminar tildes y convertir a minúsculas
        s = s.lower()
        return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')

    def process_text(self, text: str) -> str:
        """
        Procesa un comando de texto.
        """
        text = text.lower().strip()
        if not text:
            return "No se recibió ningún comando."
            
        norm = self._normalize(text)
        
        # Guardar en historial
        self._add_to_history(text)
        
        logger.info(f"Procesando comando: {text} (norm: {norm})")
        
        # Procesar según el tipo de comando
        response = self._route_command(text, norm)
        
        # Respuesta de voz (TTS) solo si se pide explícitamente "hablar" o "decir"
        if VOICE_AVAILABLE and self.interfaces.voice and any(kw in norm for kw in ['hablar', 'decir']):
            self.interfaces.voice.speak(response, block=False)
        
        return response

    def process_command(self, text: str) -> str:
        return self.process_text(text)
    
    def _route_command(self, text: str, norm: str) -> str:
        """
        Enruta el comando al manejador apropiado.
        
        Args:
            text: Comando normalizado
            
        Returns:
            Respuesta del manejador
        """
        if 'ejecutar flujo' in norm:
            return self._handle_workflow_command(text)

        if 'enviar correo' in norm:
            return self._handle_email_command(text)

        # Comandos de Voz
        if any(kw in norm for kw in ['voz', 'hablar', 'decir', 'escuchar']):
            return self._handle_voice_command(text)
        
        # Comandos de Cámara/Visión
        if any(kw in norm for kw in ['camara', 'foto', 'qr', 'ocr', 'leer', 'escanear']):
            return self._handle_vision_command(text)
        
        # Comandos de Gestos
        if any(kw in norm for kw in ['gesto', 'mano', 'senal']):
            return self._handle_gesture_command(text, norm)
        
        # Comandos de Sistema
        if any(kw in text for kw in ['estado', 'ayuda', 'info']):
            return self._handle_system_command(text)
        
        # Comando no reconocido
        return f"No entendí el comando '{text}'. Usa 'ayuda' para ver los comandos disponibles."
    
    # ============================================================
    # MANEJADORES DE COMANDOS
    # ============================================================
    
    def _handle_voice_command(self, text: str) -> str:
        """Maneja comandos relacionados con voz."""
        if not VOICE_AVAILABLE or not self.interfaces.voice:
            return "La interfaz de voz no está disponible."
        
        # Comando: hablar/decir algo
        match = re.search(r"(hablar|decir)\s+(.+)", text)
        if match:
            mensaje = match.group(2).strip()
            self.interfaces.voice.speak(mensaje)
            return f"He dicho: {mensaje}"
        
        # Comando: escuchar/activar voz
        if any(kw in text for kw in ['escuchar', 'activar', 'iniciar']):
            status = self.interfaces.voice.get_status()
            if not status.get('asr_available'):
                return "El reconocimiento de voz no está disponible en este equipo."
            self.interfaces.voice.calibrate_microphone()
            self.interfaces.voice.start_continuous_listening(
                callback=self._on_voice_command
            )
            return "Escucha de voz activada. Habla claramente."
        
        # Comando: detener/desactivar voz
        if any(kw in text for kw in ['detener', 'desactivar', 'parar']):
            self.interfaces.voice.stop_continuous_listening()
            return "Escucha de voz detenida."
        
        return "Comando de voz no reconocido. Intenta: 'hablar [texto]', 'escuchar', 'detener voz'"

    def _handle_workflow_command(self, text: str) -> str:
        match = re.search(r"ejecutar flujo (.+)", text)
        if match:
            flow_name = match.group(1).strip()
            if workflow_engine.execute_workflow(flow_name):
                return f"Flujo '{flow_name}' completado."
            return f"Error al ejecutar flujo '{flow_name}'."
        return "Comando de workflow no reconocido."

    def _handle_email_command(self, text: str) -> str:
        match = re.search(r"enviar correo a (.+) con asunto (.+) y mensaje (.+)", text)
        if match:
            to = match.group(1).strip()
            subject = match.group(2).strip()
            body = match.group(3).strip()
            if email_manager.send_email(to, subject, body):
                return f"Correo enviado a {to} con asunto: {subject}"
            return "Error al enviar correo."
        return "Comando de correo no reconocido."
    
    def _handle_vision_command(self, text: str) -> str:
        """Maneja comandos relacionados con visión/cámara."""
        if not VISION_AVAILABLE or not self.interfaces.vision:
            return "La interfaz de visión no está disponible."
        
        # Normalizar para búsqueda
        norm = self._normalize(text)
        
        # Comando: iniciar/encender cámara -> Redirigir a UI de Visión
        if any(kw in norm for kw in ['iniciar', 'encender', 'activar']) and 'camara' in norm:
            # Notificar a la UI para cambiar de pestaña y activar cámara
            if hasattr(self, 'on_vision_command'):
                self.on_vision_command('start_camera')
            
            # Intentar iniciar backend también por si acaso
            if self.interfaces.vision.start_camera():
                return "Iniciando cámara y modo visión..."
            return "Error al iniciar la cámara."
        
        # Comando: detener/apagar cámara
        if any(kw in norm for kw in ['detener', 'apagar', 'desactivar']) and 'camara' in norm:
            if hasattr(self, 'on_vision_command'):
                self.on_vision_command('stop_camera')
            self.interfaces.vision.stop_camera()
            return "Cámara detenida."
        
        # Comando: escanear QR
        if 'qr' in norm or 'codigo' in norm:
            codes = self.interfaces.vision.scan_qr()
            if codes:
                return f"Códigos QR detectados: {', '.join(codes)}"
            return "No se detectaron códigos QR."
        
        # Comando: leer texto (OCR)
        if any(kw in norm for kw in ['ocr', 'leer', 'texto']):
            text_read = self.interfaces.vision.read_text()
            if text_read:
                return f"Texto leído:\n{text_read[:200]}" + ("..." if len(text_read) > 200 else "")
            return "No se detectó texto en la imagen."
        
        return "Comando de visión no reconocido. Intenta: 'iniciar cámara', 'escanear qr', 'leer texto'"
    
    def _handle_gesture_command(self, text: str, norm: str) -> str:
        """Maneja comandos relacionados con gestos."""
        if not GESTURE_AVAILABLE or not self.interfaces.gesture:
            return "La interfaz de gestos no está disponible."
        if 'gesto actual' in norm or 'estado' in norm:
            return f"Gesto actual: {self._last_gesture or 'Ninguno'}"
        if any(kw in norm for kw in ['detener', 'parar', 'desactivar']):
            self.stop_gesture_detection()
            return "Detección de gestos detenida."
        if any(kw in norm for kw in ['detectar', 'activar', 'iniciar']):
            if self.start_gesture_detection():
                return "Detección de gestos activada."
            return "No se pudo activar la detección de gestos."
        return "Comando de gestos no reconocido."

    def is_gesture_detection_running(self) -> bool:
        return self._gestures_running

    def start_gesture_detection(self) -> bool:
        if not GESTURE_AVAILABLE or not self.interfaces.gesture:
            return False
        if not VISION_AVAILABLE or not self.interfaces.vision:
            return False
        if self._gestures_running:
            return True
        self._gestures_running = True
        self._gesture_thread = threading.Thread(target=self._gesture_loop, daemon=True)
        self._gesture_thread.start()
        return True

    def stop_gesture_detection(self):
        self._gestures_running = False

    def _gesture_loop(self):
        vis = self.interfaces.vision
        gest = self.interfaces.gesture
        if vis and not vis.is_camera_running():
            vis.start_camera()
        while self._gestures_running:
            frame = vis.get_frame() if vis else None
            if frame is None:
                time.sleep(0.1)
                continue
            try:
                gestures = gest.process_frame(frame)
                if gestures:
                    self._process_gestures(gestures)
            except Exception:
                pass
            time.sleep(0.033)

    def _process_gestures(self, gestures):
        now = time.time()
        for g in gestures:
            gt = getattr(g, 'gesture_type', None)
            if not gt:
                continue
            gval = getattr(gt, 'value', None)
            if not gval:
                continue
            if gval not in ('no_hand', 'unknown'):
                self._last_gesture = gval
            if gval in ('peace_sign', 'pointing', 'hand_open', 'hand_closed'):
                self._last_shape = gval
                self._last_shape_time = now
            if gval in ('swipe_left', 'swipe_right', 'swipe_up', 'swipe_down'):
                if self._last_shape == 'peace_sign' and (now - self._last_shape_time) < 1.2:
                    if now - self._last_action_time >= self._action_cooldown:
                        try:
                            if gval == 'swipe_left':
                                input_manager.hotkey('winleft', 'ctrl', 'right')
                            elif gval == 'swipe_right':
                                input_manager.hotkey('winleft', 'ctrl', 'left')
                            elif gval == 'swipe_up':
                                input_manager.hotkey('winleft', 'up')
                            elif gval == 'swipe_down':
                                input_manager.hotkey('winleft', 'down')
                            self._last_action_time = now
                        except Exception:
                            pass
    
    def _handle_system_command(self, text: str) -> str:
        """Maneja comandos del sistema."""
        if 'ayuda' in text:
            return self._get_help_text()
        
        if 'estado' in text:
            return self._get_status_text()
        
        return "Comando no reconocido. Usa 'ayuda' para ver las opciones."
    
    # ============================================================
    # CALLBACKS Y UTILIDADES
    # ============================================================
    
    def _on_voice_command(self, text: str):
        """Callback para comandos de voz reconocidos."""
        logger.info(f"Comando de voz reconocido: {text}")
        # Solo logueamos, no llamamos a process_text aquí porque ya lo hace la UI
        # si esta conectada al callback on_speech_recognized de VoiceManager
        pass

    
    def _add_to_history(self, command: str):
        """Agrega un comando al historial."""
        self._command_history.append({
            'command': command,
            'timestamp': time.time()
        })
        
        # Limitar tamaño
        while len(self._command_history) > self._max_history:
            self._command_history.pop(0)
    
    def _get_help_text(self) -> str:
        """Genera el texto de ayuda."""
        help_text = """
🤖 AUTOMATA CORE - COMANDOS DISPONIBLES

🎙️ COMANDOS DE VOZ:
  - "hablar [texto]" - El sistema dice el texto
  - "escuchar" - Activa el reconocimiento de voz
  - "detener voz" - Detiene el reconocimiento

📷 COMANDOS DE CÁMARA/VISIÓN:
  - "iniciar cámara" - Enciende la cámara web
  - "detener cámara" - Apaga la cámara
  - "escanear QR" - Lee códigos QR
  - "leer texto" - Extrae texto con OCR

👋 COMANDOS DE GESTOS:
  - "detectar gestos" - Activa el reconocimiento de gestos
  - "gesto actual" - Muestra el gesto detectado

⚙️ COMANDOS DEL SISTEMA:
  - "ayuda" - Muestra esta ayuda
  - "estado" - Estado de las interfaces
        """
        return help_text
    
    def _get_status_text(self) -> str:
        """Genera el texto de estado del sistema."""
        status = self.interfaces.get_status()
        
        status_text = "📊 ESTADO DEL SISTEMA\n\n"
        
        # Voz
        if status['voice']:
            v = status['voice']
            status_text += f"🎙️ Voz:\n"
            status_text += f"   - TTS disponible: {'✅' if v['tts_available'] else '❌'}\n"
            status_text += f"   - ASR disponible: {'✅' if v['asr_available'] else '❌'}\n"
            status_text += f"   - Modo: {v['mode']}\n\n"
        
        # Visión
        if status['vision']:
            v = status['vision']
            status_text += f"📷 Visión:\n"
            status_text += f"   - Cámara: {'✅ Activa' if v['camera_running'] else '❌ Inactiva'}\n"
            status_text += f"   - Resolución: {v['resolution'][0]}x{v['resolution'][1]}\n"
            status_text += f"   - QR histórico: {v['qr_history_count']} códigos\n\n"
        
        # Gestos
        if status['gesture']:
            g = status['gesture']
            status_text += f"👋 Gestos:\n"
            status_text += f"   - Disponible: {'✅' if g['available'] else '❌'}\n"
            status_text += f"   - Gesto actual: {g.get('current_gesture', 'Ninguno')}\n\n"
        
        status_text += f"📜 Comandos procesados: {len(self._command_history)}"
        
        return status_text


# Instancia global del intérprete
interpreter = MultimodalInterpreter()
