"""
Core modules for the automation application.
"""

from .system_manager import SystemManager
from .network_manager import NetworkManager
from .input_manager import InputManager
from .vision_manager import VisionManager
from .email_manager import EmailManager
from .clipboard_manager import ClipboardManager
from .scheduler_manager import SchedulerManager
from .workflow_engine import WorkflowEngine
from .smart_search import SmartSearch
from .llm_manager import LLMManager
from .auth_manager import SecretManager
from .camera_manager import CameraManager
from .audio_manager import AudioManager
from .gesture_manager import GestureManager

__all__ = [
    'SystemManager',
    'NetworkManager', 
    'InputManager',
    'VisionManager',
    'EmailManager',
    'ClipboardManager',
    'SchedulerManager',
    'WorkflowEngine',
    'SmartSearch',
    'LLMManager',
    'SecretManager',
    'CameraManager',
    'AudioManager',
    'GestureManager'
]
