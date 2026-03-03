"""
Módulo de Interfaces de Usuario - Automata Core

Este módulo proporciona interfaces de usuario multimodales
que permiten la interacción con el sistema a través de
diferentes canales de entrada y salida.

Interfaces Disponibles:
- Voz (Voice): Entrada y salida de audio
- Visión (Vision): Entrada visual (cámara, OCR, QR)
- Gestos (Gesture): Entrada gestual y corporal

Autor: Automata Core Team
"""

# Importar interfaces individuales
try:
    from .voice import VoiceManager
    VOICE_AVAILABLE = True
except ImportError:
    VOICE_AVAILABLE = False
    VoiceManager = None

try:
    from .vision import VisionInterface
    VISION_AVAILABLE = True
except ImportError:
    VISION_AVAILABLE = False
    VisionInterface = None

try:
    from .gesture import GestureInterface
    GESTURE_AVAILABLE = True
except ImportError:
    GESTURE_AVAILABLE = False
    GestureInterface = None

# Clase unificadora que gestiona todas las interfaces
class InterfaceManager:
    """
    Gestor central de interfaces de usuario.
    
    Proporciona acceso unificado a todas las interfaces
    disponibles y gestiona su inicialización y configuración.
    """
    
    def __init__(self):
        self.voice = VoiceManager() if VOICE_AVAILABLE else None
        self.vision = VisionInterface() if VISION_AVAILABLE else None
        self.gesture = GestureInterface() if GESTURE_AVAILABLE else None
        
        # Estado de las interfaces
        self._active_interfaces = set()
        
    def get_status(self) -> dict:
        """Retorna el estado de todas las interfaces."""
        return {
            'voice': self.voice.get_status() if self.voice else None,
            'vision': self.vision.get_status() if self.vision else None,
            'gesture': self.gesture.get_status() if self.gesture else None,
            'active_count': len(self._active_interfaces)
        }
    
    def activate_interface(self, interface_name: str) -> bool:
        """Activa una interfaz específica."""
        if interface_name == 'voice' and self.voice:
            self._active_interfaces.add('voice')
            return True
        elif interface_name == 'vision' and self.vision:
            self._active_interfaces.add('vision')
            return True
        elif interface_name == 'gesture' and self.gesture:
            self._active_interfaces.add('gesture')
            return True
        return False
    
    def deactivate_interface(self, interface_name: str):
        """Desactiva una interfaz específica."""
        self._active_interfaces.discard(interface_name)


# Exportar componentes públicos
__all__ = [
    # Clases principales
    'InterfaceManager',
    'VoiceManager',
    'VisionInterface', 
    'GestureInterface',
    
    # Disponibilidad
    'VOICE_AVAILABLE',
    'VISION_AVAILABLE',
    'GESTURE_AVAILABLE',
]
