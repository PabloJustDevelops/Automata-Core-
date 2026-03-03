"""
Módulo de Interfaz de Visión - Automata Core

Proporciona capacidades de entrada visual:
- Cámara Web: Captura de video en tiempo real
- OCR: Reconocimiento óptico de caracteres
- QR: Lectura de códigos QR y barras

Autor: Automata Core Team
"""

from .vision_manager import VisionInterface

__all__ = ['VisionInterface']
