"""
Módulo de Interfaz de Gestos - Automata Core

Proporciona capacidades de entrada gestual:
- Detección de manos y pose
- Reconocimiento de gestos predefinidos
- Gestos personalizables
- Seguimiento en tiempo real

Autor: Automata Core Team
"""

from .gesture_manager import GestureInterface, GestureType

__all__ = ['GestureInterface', 'GestureType']
