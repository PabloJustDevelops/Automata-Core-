"""
Gestión de webcam y lectura de códigos QR/OCR en tiempo real.
"""
import cv2
import numpy as np
from pyzbar import pyzbar
import pytesseract
import threading
import time
import os  # Añadido import os
from typing import Optional, Callable, List, Dict, Any
from datetime import datetime

from ..utils.logger import logger
from ..utils.security import check_kill_switch
 

class CameraManager:
    """Gestiona captura de webcam, lectura QR y OCR en tiempo real."""
    
    def __init__(self):
        self.camera: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self.thread: Optional[threading.Thread] = None
        self.callbacks: List[Callable[[Dict[str, Any]], None]] = []
        self.frame_width = 640
        self.frame_height = 480
        self.fps = 30
        self.qr_codes: List[str] = []
        self.ocr_texts: List[str] = []
        self.last_frame: Optional[np.ndarray] = None
        self._frame_counter = 0
        self._camera_id = 0
        
    def _open_camera(self, camera_id: int) -> Optional[cv2.VideoCapture]:
        """Intenta abrir la cámara de forma robusta con backends alternativos en Windows."""
        try:
            cap: Optional[cv2.VideoCapture] = None
            # En Windows, CAP_DSHOW suele ser más estable
            cap = cv2.VideoCapture(camera_id, cv2.CAP_DSHOW)
            if cap and cap.isOpened():
                return cap
            # Fallback a backend por defecto
            if cap:
                cap.release()
            cap = cv2.VideoCapture(camera_id)
            if cap and cap.isOpened():
                return cap
            if cap:
                cap.release()
            # Intentar otros índices comunes
            for alt_id in [1, 2, 3]:
                cap = cv2.VideoCapture(alt_id, cv2.CAP_DSHOW)
                if cap and cap.isOpened():
                    self._camera_id = alt_id
                    return cap
                if cap:
                    cap.release()
            return None
        except Exception as e:
            logger.error(f"Error abriendo cámara: {e}")
            return None
    
    def initialize_camera(self, camera_id: int = 0) -> bool:
        """Inicializa la cámara."""
        try:
            if check_kill_switch():
                logger.warning("Kill switch activado - cámara no iniciada")
                return False
                
            self._camera_id = camera_id
            self.camera = self._open_camera(camera_id)
            if not self.camera.isOpened():
                logger.error(f"No se pudo abrir la cámara {camera_id}")
                return False
                
            # Configurar resolución y FPS
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.frame_width)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.frame_height)
            self.camera.set(cv2.CAP_PROP_FPS, self.fps)
            
            logger.info(f"Cámara {camera_id} inicializada: {self.frame_width}x{self.frame_height}@{self.fps}fps")
            return True
            
        except Exception as e:
            logger.error(f"Error inicializando cámara: {e}")
            return False
    
    def add_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Añade un callback para recibir eventos de detección."""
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
    
    def _detect_qr_codes(self, frame: np.ndarray) -> List[str]:
        """Detecta códigos QR en el frame."""
        try:
            barcodes = pyzbar.decode(frame)
            detected = []
            for barcode in barcodes:
                data = barcode.data.decode("utf-8")
                if data and data not in self.qr_codes:
                    detected.append(data)
                    logger.info(f"QR detectado: {data}")
            return detected
        except Exception as e:
            logger.error(f"Error detectando QR: {e}")
            return []
    
    def perform_ocr(self, frame: np.ndarray) -> List[str]:
        """Realiza OCR bajo demanda (público)."""
        return self._perform_ocr(frame)

    def _perform_ocr(self, frame: np.ndarray) -> List[str]:
        """Realiza OCR en el frame."""
        try:
            # Convertir a escala de grises
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            # Aplicar umbralización adaptativa para mejor OCR en condiciones variables
            # Adaptive Thresholding: Calcula el umbral para cada pequeña región (11x11)
            # Esto es mucho mejor que el umbral global para papel blanco con sombras
            thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                          cv2.THRESH_BINARY, 11, 2)
            
            # Denoising opcional (Morphology)
            # kernel = np.ones((1,1), np.uint8)
            # thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
            
            # Configurar path de Tesseract si no está en PATH
            tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
            if os.path.exists(tesseract_cmd):
                pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
            
            # Upscaling (Escalado) para leer texto pequeño
            # Duplicar el tamaño de la imagen ayuda enormemente a Tesseract
            thresh = cv2.resize(thresh, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
            
            # --- DEBUG OCR: Guardar lo que ve Tesseract ---
            # Guardar 1 de cada 5 intentos para no llenar el disco
            if self._frame_counter % 75 == 0:
                try:
                    debug_path = f"debug_ocr/ocr_{int(time.time())}.png"
                    cv2.imwrite(debug_path, thresh)
                    logger.info(f"DEBUG OCR: Imagen guardada en {debug_path}")
                except: pass
            # ---------------------------------------------
            
            # Realizar OCR
            # psm 6: Asume un bloque de texto uniforme (bueno para párrafos)
            # psm 3: Fully automatic page segmentation (más lento pero más general)
            # Probamos psm 3 si psm 6 falla
            text = pytesseract.image_to_string(thresh, lang='spa+eng', config='--psm 3')
            
            # Filtrar y limpiar texto
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            new_texts = []
            
            # Filtro RELAJADO: Aceptamos cualquier cosa con más de 2 letras
            for line in lines:
                if len(line) > 2: # Antes era > 3 y alfanumérico estricto
                    if line not in self.ocr_texts:
                        new_texts.append(line)
            
            if new_texts:
                logger.info(f"Texto OCR detectado: {new_texts}")
            
            return new_texts
            
        except Exception as e:
            logger.error(f"Error en OCR: {e}")
            return []
    
    def _capture_loop(self):
        """Bucle principal de captura y procesamiento."""
        logger.info("Iniciando bucle de captura de cámara")
        
        failure_streak = 0
        self._frame_counter = 0
        while self.is_running and self.camera and self.camera.isOpened():
            try:
                if check_kill_switch():
                    logger.warning("Kill switch activado - deteniendo cámara")
                    self.stop()
                    break
                
                ret, frame = self.camera.read()
                if not ret:
                    logger.warning("No se pudo leer frame de la cámara")
                    failure_streak += 1
                    if failure_streak >= 10:
                        logger.warning("Reintentando inicializar cámara por fallos de lectura")
                        if self.camera:
                            self.camera.release()
                        self.camera = self._open_camera(self._camera_id)
                        failure_streak = 0
                        if not (self.camera and self.camera.isOpened()):
                            logger.error("No se pudo recuperar la cámara, deteniendo bucle")
                            break
                    time.sleep(0.05)
                    continue
                
                # Guardar último frame para acceso externo
                self.last_frame = frame.copy()
                self._frame_counter += 1
                failure_streak = 0
                
                # Detectar QR codes
                qr_detected = self._detect_qr_codes(frame)
                for qr_data in qr_detected:
                    self.qr_codes.append(qr_data)
                    self._notify_callbacks('qr_detected', qr_data)
                
                # Realizar OCR cada N frames para optimizar rendimiento (independiente de QR)
                if self._frame_counter % 15 == 0:
                    ocr_detected = self._perform_ocr(frame)
                    for ocr_text in ocr_detected:
                        self.ocr_texts.append(ocr_text)
                        self._notify_callbacks('ocr_detected', ocr_text)
                
                # Pequeña pausa para no saturar CPU
                time.sleep(0.033)  # ~30 FPS
                
            except Exception as e:
                logger.error(f"Error en bucle de captura: {e}")
                time.sleep(0.1)
        
        logger.info("Bucle de captura finalizado")
    
    def start(self, camera_id: int = 0) -> bool:
        """Inicia la captura de cámara en segundo plano."""
        if self.is_running:
            logger.warning("La cámara ya está en funcionamiento")
            return True
        
        if not self.initialize_camera(camera_id):
            return False
        
        self.is_running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()
        
        logger.info("Cámara iniciada en segundo plano")
        return True
    
    def stop(self):
        """Detiene la captura de cámara."""
        if not self.is_running:
            return
        
        logger.info("Deteniendo cámara")
        self.is_running = False
        
        if self.thread:
            self.thread.join(timeout=2)
        
        if self.camera:
            self.camera.release()
            self.camera = None
        
        logger.info("Cámara detenida")
    
    def get_frame(self) -> Optional[np.ndarray]:
        """Obtiene el último frame capturado."""
        return self.last_frame.copy() if self.last_frame is not None else None
    
    def get_qr_codes(self) -> List[str]:
        """Obtiene lista de códigos QR detectados."""
        return self.qr_codes.copy()
    
    def get_ocr_texts(self) -> List[str]:
        """Obtiene lista de textos OCR detectados."""
        return self.ocr_texts.copy()
    
    def clear_detections(self):
        """Limpia las listas de detecciones."""
        self.qr_codes.clear()
        self.ocr_texts.clear()
        logger.info("Detecciones limpiadas")
    
    def save_frame(self, filepath: str) -> bool:
        """Guarda el frame actual en archivo."""
        if self.last_frame is None:
            logger.warning("No hay frame para guardar")
            return False
        
        try:
            cv2.imwrite(filepath, self.last_frame)
            logger.info(f"Frame guardado en {filepath}")
            return True
        except Exception as e:
            logger.error(f"Error guardando frame: {e}")
            return False
    
    def is_available(self) -> bool:
        """Verifica si la cámara está disponible."""
        test_cam = cv2.VideoCapture(0)
        available = test_cam.isOpened()
        test_cam.release()
        return available
    
    def get_camera_info(self) -> Dict[str, Any]:
        """Obtiene información de la cámara."""
        if not self.camera:
            return {}
        
        return {
            'width': int(self.camera.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'fps': self.camera.get(cv2.CAP_PROP_FPS),
            'brightness': self.camera.get(cv2.CAP_PROP_BRIGHTNESS),
            'contrast': self.camera.get(cv2.CAP_PROP_CONTRAST),
            'saturation': self.camera.get(cv2.CAP_PROP_SATURATION),
            'is_running': self.is_running
        }
