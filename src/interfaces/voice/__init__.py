"""
Módulo de Voz - Automata Core

Proporciona interfaces de entrada y salida de voz:
- Text-to-Speech (TTS): Síntesis de voz
- Speech-to-Text (STT): Reconocimiento de voz
"""

from .voice_manager import VoiceManager, VoiceMode

__all__ = ['VoiceManager', 'VoiceMode']
