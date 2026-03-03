"""
Vision Interface - Gestor Unificado de Entrada Visual

Combina:
- Cámara Web: Captura de video en tiempo real
- OCR: Reconocimiento óptico de caracteres
- QR: Lectura de códigos QR y barras

Autor: Automata Core Team
"""

import cv2
import numpy as np
import threading
import time
from typing import Optional, Callable, List, Dict, Any, Tuple
from datetime import datetime
from enum import Enum

# Cámara Web
try:
    import cv2
    CAMERA_AVAILABLE = True
except ImportError:
    CAMERA_AVAILABLE = False

# QR Codes
try:
    from pyzbar import pyzbar
    from pyzbar.pyzbar import ZBarSymbol
    QR_AVAILABLE = True
except ImportError:
    QR_AVAILABLE = False

# OCR
try:
    import pytesseract
    from PIL import Image
    # Configurar ruta de Tesseract para Windows
    pytesseract.pytesseract.tesseract_cmd = r'C:\Users\User\AppData\Local\Programs\Tesseract-OCR\tesseract.exe'
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

from ...utils.logger import logger


class VisionMode(Enum):
    """Modos de operación de la interfaz de visión."""
    IDLE = "idle"                    # Inactivo
    CAMERA_ACTIVE = "camera"         # Solo cámara
    QR_SCANNING = "qr"              # Escaneo de QR
    OCR_READING = "ocr"             # Lectura OCR
    COMBINED = "combined"           # Todos los modos activos


class VisionInterface:
    """
    Interfaz unificada de entrada visual.
    
    Gestiona:
    - Captura de video desde cámara web
    - Detección y decodificación de códigos QR/barras
    - Reconocimiento óptico de caracteres (OCR)
    """
    
    def __init__(self, camera_id: int = 0):
        """
        Inicializa la interfaz de visión.
        
        Args:
            camera_id: ID de la cámara a usar (0 = predeterminada)
        """
        # Estado
        self.mode = VisionMode.IDLE
        self._camera_id = camera_id
        self._is_running = False
        self._lock = threading.Lock()
        
        # Objetos de cámara
        self._camera: Optional[cv2.VideoCapture] = None
        self._frame: Optional[np.ndarray] = None
        self._frame_thread: Optional[threading.Thread] = None
        
        # Configuración de cámara
        self._resolution = (640, 480)
        self._fps = 30
        
        # Resultados de detección
        self._last_qr_codes: List[str] = []
        self._last_ocr_text: str = ""
        self._detection_callbacks: List[Callable] = []
        
        # Disponibilidad de funcionalidades
        self._capabilities = {
            'camera': CAMERA_AVAILABLE,
            'qr': QR_AVAILABLE,
            'ocr': OCR_AVAILABLE and self._check_tesseract()
        }
        
        logger.info(f"VisionInterface inicializado. Capacidades: {self._capabilities}")
    
    # ============================================================
    # INICIALIZACIÓN Y CONFIGURACIÓN
    # ============================================================
    
    def _check_tesseract(self) -> bool:
        """Verifica si Tesseract OCR está disponible."""
        try:
            pytesseract.get_tesseract_version()
            return True
        except:
            # Intentar ruta común en Windows
            import os
            common_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
            if os.path.exists(common_path):
                pytesseract.pytesseract.tesseract_cmd = common_path
                try:
                    pytesseract.get_tesseract_version()
                    return True
                except:
                    pass
            return False
    
    def get_capabilities(self) -> Dict[str, bool]:
        """Retorna las capacidades disponibles de la interfaz."""
        return self._capabilities.copy()
    
    def is_available(self, capability: str) -> bool:
        """Verifica si una capacidad específica está disponible."""
        return self._capabilities.get(capability, False)
    
    # ============================================================
    # CÁMARA WEB
    # ============================================================
    
    def start_camera(self) -> bool:
        """
        Inicia la cámara web.
        
        Returns:
            True si la cámara se inició correctamente
        """
        if not self._capabilities['camera']:
            logger.error("Cámara no disponible. Instala OpenCV.")
            return False
        
        if self._is_running:
            logger.warning("La cámara ya está activa")
            return True
        
        try:
            # Intentar backend por defecto primero (más compatible)
            self._camera = cv2.VideoCapture(self._camera_id)
            if not self._camera or not self._camera.isOpened():
                if self._camera: self._camera.release()
                # Intentar DSHOW
                self._camera = cv2.VideoCapture(self._camera_id, cv2.CAP_DSHOW)
            
            if not self._camera or not self._camera.isOpened():
                if self._camera:
                    self._camera.release()
                
                # Intentar con índices alternativos
                opened = False
                for alt in [1, 0, 2]: # Probar 1 primero, luego 0 otra vez, luego 2
                    if alt == self._camera_id: continue
                    
                    cap = cv2.VideoCapture(alt)
                    if cap and cap.isOpened():
                        self._camera = cap
                        self._camera_id = alt
                        opened = True
                        logger.info(f"Cámara encontrada en índice {alt}")
                        break
                    if cap: cap.release()
                
                if not opened:
                    logger.error(f"No se pudo abrir ninguna cámara")
                    return False
            
            # Configurar resolución y FPS
            self._camera.set(cv2.CAP_PROP_FRAME_WIDTH, self._resolution[0])
            self._camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self._resolution[1])
            self._camera.set(cv2.CAP_PROP_FPS, self._fps)
            
            # Iniciar hilo de captura
            self._is_running = True
            self._frame_thread = threading.Thread(target=self._capture_loop, daemon=True)
            self._frame_thread.start()
            
            self.mode = VisionMode.CAMERA_ACTIVE
            logger.info(f"Cámara iniciada: {self._resolution[0]}x{self._resolution[1]}@{self._fps}fps")
            
            return True
            
        except Exception as e:
            logger.error(f"Error iniciando cámara: {e}")
            return False
    
    def stop_camera(self):
        """Detiene la cámara web."""
        if not self._is_running:
            return
        
        self._is_running = False
        
        # Esperar a que termine el hilo
        if self._frame_thread and self._frame_thread.is_alive():
            self._frame_thread.join(timeout=2)
        
        # Liberar cámara
        if self._camera:
            self._camera.release()
            self._camera = None
        
        self._frame = None
        self.mode = VisionMode.IDLE
        
        logger.info("Cámara detenida")
    
    def _capture_loop(self):
        """Bucle de captura de frames en segundo plano."""
        failure_streak = 0
        logger.info(f"Iniciando bucle de captura en cámara {self._camera_id}")
        while self._is_running and self._camera:
            try:
                ret, frame = self._camera.read()
                if ret:
                    self._frame = frame
                    failure_streak = 0
                else:
                    failure_streak += 1
                    if failure_streak % 10 == 0:
                        logger.warning(f"Fallo al leer frame (intento {failure_streak})")
                    
                    if failure_streak >= 30: # Aumentar tolerancia antes de reinicio
                        logger.error("Demasiados fallos consecutivos. Reiniciando cámara...")
                        if self._camera:
                            self._camera.release()
                        
                        # Reintentar abrir con backend estable
                        time.sleep(1)
                        self._camera = cv2.VideoCapture(self._camera_id, cv2.CAP_DSHOW)
                        if not self._camera or not self._camera.isOpened():
                             # Intentar backend por defecto
                             self._camera = cv2.VideoCapture(self._camera_id)
                        
                        failure_streak = 0
                        if not self._camera or not self._camera.isOpened():
                            logger.error("No se pudo recuperar la cámara")
                            break
                time.sleep(0.01) # Reducir sleep para más fluidez
            except Exception as e:
                logger.error(f"Excepción en bucle de captura: {e}")
                time.sleep(1)
    
    def get_frame(self) -> Optional[np.ndarray]:
        """
        Obtiene el frame actual de la cámara.
        
        Returns:
            Frame actual o None si la cámara no está activa
        """
        return self._frame.copy() if self._frame is not None else None
    
    def is_camera_running(self) -> bool:
        """Verifica si la cámara está activa."""
        return self._is_running
    
    def get_camera_id(self) -> int:
        return int(self._camera_id)
    
    def get_available_cameras(self, max_index: int = 5) -> List[int]:
        """Devuelve índices de cámaras disponibles."""
        available = []
        for idx in range(max_index + 1):
            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
            if cap and cap.isOpened():
                available.append(idx)
                cap.release()
                continue
            if cap:
                cap.release()
            cap = cv2.VideoCapture(idx)
            if cap and cap.isOpened():
                available.append(idx)
            if cap:
                cap.release()
        return available
    
    def set_camera_id(self, camera_id: int) -> bool:
        """Cambia el id de la cámara, reiniciando si está en marcha."""
        self._camera_id = int(camera_id)
        if self._is_running:
            try:
                self.stop_camera()
                return self.start_camera()
            except Exception:
                return False
        return True
    
    # ============================================================
    # DETECCIÓN DE QR
    # ============================================================
    
    def scan_qr(self, frame: np.ndarray = None, continuous: bool = False) -> List[str]:
        """
        Escanea códigos QR en un frame.
        
        Args:
            frame: Frame a analizar. Si es None, usa el frame actual de la cámara
            continuous: Si True, almacena los códigos para evitar duplicados
            
        Returns:
            Lista de códigos QR detectados
        """
        if not self._capabilities['qr']:
            logger.error("Detección de QR no disponible. Instala pyzbar.")
            return []
        
        if frame is None:
            frame = self.get_frame()
        
        if frame is None:
            logger.warning("No hay frame disponible para escanear QR")
            return []
        
        try:
            # Decodificar códigos
            barcodes = pyzbar.decode(frame)
            
            detected = []
            for barcode in barcodes:
                data = barcode.data.decode('utf-8')
                if data:
                    detected.append(data)
            
            # Almacenar si es modo continuo
            if continuous:
                # Agregar nuevos códigos sin duplicados
                for code in detected:
                    if code not in self._last_qr_codes:
                        self._last_qr_codes.append(code)
                        
                        # Limitar historial
                        if len(self._last_qr_codes) > 100:
                            self._last_qr_codes.pop(0)
                        
                        # Notificar callbacks
                        for callback in self._detection_callbacks:
                            try:
                                callback('qr', code)
                            except Exception as e:
                                logger.error(f"Error en callback QR: {e}")
            
            if detected:
                logger.info(f"QR detectados: {len(detected)}")
            
            return detected
            
        except Exception as e:
            logger.error(f"Error escaneando QR: {e}")
            return []
    
    def get_qr_history(self) -> List[str]:
        """Retorna el historial de códigos QR detectados."""
        return self._last_qr_codes.copy()
    
    def clear_qr_history(self):
        """Limpia el historial de códigos QR."""
        self._last_qr_codes.clear()
        logger.info("Historial de QR limpiado")
    
    def add_detection_callback(self, callback: Callable[[str, Any], None]):
        """
        Agrega un callback para eventos de detección.
        
        Args:
            callback: Función que recibe (tipo, dato)
        """
        self._detection_callbacks.append(callback)
    
    # ============================================================
    # OCR - RECONOCIMIENTO ÓPTICO DE CARACTERES
    # ============================================================
    
    def read_text(self, frame: np.ndarray = None, region: Tuple[int, int, int, int] = None, 
                  preprocess: bool = True) -> str:
        """
        Extrae texto de una imagen usando OCR.
        
        Args:
            frame: Imagen a analizar. Si es None, usa el frame actual
            region: Región específica (x, y, w, h). Si es None, analiza toda la imagen
            preprocess: Si True, aplica preprocesamiento para mejorar OCR
            
        Returns:
            Texto extraído
        """
        if not self._capabilities['ocr']:
            logger.error("OCR no disponible. Instala pytesseract y Tesseract OCR.")
            return ""
        
        started_temporarily = False
        if frame is None:
            frame = self.get_frame()
        if frame is None and not self.is_camera_running():
            if self.start_camera():
                started_temporarily = True
                for _ in range(10):
                    time.sleep(0.1)
                    frame = self.get_frame()
                    if frame is not None:
                        break
        if frame is None:
            logger.warning("No hay frame disponible para OCR")
            if started_temporarily:
                self.stop_camera()
            return ""
        
        try:
            # Recortar región si se especificó
            if region:
                x, y, w, h = region
                frame = frame[y:y+h, x:x+w]
            
            # Preprocesamiento
            if preprocess:
                # Convertir a escala de grises
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                
                # Aplicar umbral adaptativo
                _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                
                # Opcional: denoising
                denoised = cv2.fastNlMeansDenoising(thresh, None, 10, 7, 21)
                
                frame_for_ocr = denoised
            else:
                frame_for_ocr = frame
            
            # Realizar OCR
            text = pytesseract.image_to_string(frame_for_ocr, lang='spa+eng')
            
            # Limpiar resultado
            text = text.strip()
            
            if text:
                logger.info(f"OCR completado. Texto extraído: {len(text)} caracteres")
                self._last_ocr_text = text
            else:
                logger.info("OCR completado. No se detectó texto")
            
            if started_temporarily:
                self.stop_camera()
            return text
            
        except Exception as e:
            logger.error(f"Error en OCR: {e}")
            if started_temporarily:
                self.stop_camera()
            return ""
    
    def find_text_on_screen(self, text: str) -> Optional[Tuple[int, int]]:
        """
        Busca texto específico en la pantalla y retorna sus coordenadas.
        
        Args:
            text: Texto a buscar
            
        Returns:
            Coordenadas (x, y) del centro del texto encontrado, o None
        """
        # Capturar pantalla
        frame = self.get_frame()
        if frame is None:
            return None
        
        try:
            # Obtener datos de OCR con posiciones
            data = pytesseract.image_to_data(frame, output_type=pytesseract.Output.DICT)
            
            n_boxes = len(data['text'])
            for i in range(n_boxes):
                if int(data['conf'][i]) > 60:  # Confianza > 60%
                    detected_text = data['text'][i].strip().lower()
                    if text.lower() in detected_text:
                        x = data['left'][i] + data['width'][i] // 2
                        y = data['top'][i] + data['height'][i] // 2
                        return (x, y)
            
            return None
            
        except Exception as e:
            logger.error(f"Error buscando texto: {e}")
            return None
    
    def get_last_ocr_text(self) -> str:
        """Retorna el último texto extraído por OCR."""
        return self._last_ocr_text
    
    # ============================================================
    # ESTADO Y CONFIGURACIÓN
    # ============================================================
    
    def get_status(self) -> Dict[str, Any]:
        """Retorna el estado actual de la interfaz de visión."""
        return {
            'mode': self.mode.value,
            'camera_running': self._is_running,
            'capabilities': self._capabilities.copy(),
            'resolution': self._resolution,
            'fps': self._fps,
            'qr_history_count': len(self._last_qr_codes),
            'last_ocr_length': len(self._last_ocr_text)
        }
    
    def set_resolution(self, width: int, height: int):
        """Cambia la resolución de la cámara."""
        self._resolution = (width, height)
        if self._is_running and self._camera:
            self._camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self._camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        logger.info(f"Resolución cambiada a: {width}x{height}")
    
    def set_fps(self, fps: int):
        """Cambia los FPS de la cámara."""
        self._fps = fps
        if self._is_running and self._camera:
            self._camera.set(cv2.CAP_PROP_FPS, fps)
        logger.info(f"FPS cambiados a: {fps}")


# Instancia global
vision_interface = VisionInterface()
