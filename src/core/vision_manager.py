import mss
import numpy as np
import cv2
import pyautogui
import pytesseract
import os
from typing import Tuple, Optional, Dict, List
from src.utils.logger import logger
from src.utils.security import security_manager

class VisionManager:
    """
    Gestor de visión por computadora: Captura, Análisis y OCR.
    """

    def __init__(self):
        # MSS se inicializará bajo demanda para evitar problemas de hilos en Windows
        self._tesseract_available = False
        self._check_tesseract()

    def _check_tesseract(self):
        """Verifica si Tesseract está instalado y configurado."""
        try:
            # Intenta ejecutar tesseract para ver versión
            pytesseract.get_tesseract_version()
            self._tesseract_available = True
            logger.info("OCR Tesseract detectado y operativo.")
        except pytesseract.TesseractNotFoundError:
            # Intentar ruta común en Windows si no está en PATH
            common_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
            if os.path.exists(common_path):
                pytesseract.pytesseract.tesseract_cmd = common_path
                self._tesseract_available = True
                logger.info(f"OCR Tesseract configurado desde: {common_path}")
            else:
                logger.warning("Tesseract OCR no encontrado. La funcionalidad de lectura de texto estará deshabilitada.")
                logger.warning("Por favor instale Tesseract desde: https://github.com/UB-Mannheim/tesseract/wiki")

    def capture_screen(self, save_path: Optional[str] = None) -> Optional[np.ndarray]:
        """
        Captura la pantalla actual.
        Retorna una imagen en formato numpy array (BGR para OpenCV).
        """
        security_manager.check_security()
        try:
            # Inicializar MSS en el hilo actual
            with mss.mss() as sct:
                # Capturar monitor 1
                monitor = sct.monitors[1]
                sct_img = sct.grab(monitor)
                
                # Convertir a numpy array
                img = np.array(sct_img)
                # MSS devuelve BGRA, convertir a BGR
                img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

                if save_path:
                    cv2.imwrite(save_path, img)
                    logger.info(f"Captura guardada en: {save_path}")
                
                return img
        except Exception as e:
            logger.error(f"Error capturando pantalla: {e}")
            return None

    def find_template_on_screen(self, template_path: str, threshold: float = 0.8) -> Optional[Tuple[int, int]]:
        """
        Busca una imagen (template) en la pantalla.
        Retorna las coordenadas (x, y) del centro si se encuentra.
        """
        security_manager.check_security()
        try:
            screen = self.capture_screen()
            template = cv2.imread(template_path)
            
            if screen is None or template is None:
                logger.warning("No se pudo cargar pantalla o template.")
                return None

            # Template matching
            result = cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

            if max_val >= threshold:
                # Calcular centro
                h, w = template.shape[:2]
                center_x = max_loc[0] + w // 2
                center_y = max_loc[1] + h // 2
                logger.info(f"Elemento encontrado en ({center_x}, {center_y}) con confianza {max_val:.2f}")
                return (center_x, center_y)
            else:
                logger.debug(f"Elemento no encontrado (max conf: {max_val:.2f})")
                return None
                
        except Exception as e:
            logger.error(f"Error buscando template: {e}")
            return None

    def extract_text_from_screen(self) -> str:
        """Extrae todo el texto visible en la pantalla actual."""
        if not self._tesseract_available:
            logger.error("OCR no disponible. Instale Tesseract.")
            return ""
            
        security_manager.check_security()
        try:
            screen = self.capture_screen()
            if screen is None:
                return ""
            
            # Convertir a RGB para Tesseract
            rgb_img = cv2.cvtColor(screen, cv2.COLOR_BGR2RGB)
            text = pytesseract.image_to_string(rgb_img)
            return text.strip()
        except Exception as e:
            logger.error(f"Error en OCR: {e}")
            return ""

    def find_text_on_screen(self, target_text: str) -> Optional[Tuple[int, int]]:
        """
        Busca un texto específico en la pantalla y devuelve sus coordenadas centrales.
        Útil para 'click en Guardar'.
        """
        if not self._tesseract_available:
            logger.error("OCR no disponible. Instale Tesseract.")
            return None

        security_manager.check_security()
        try:
            screen = self.capture_screen()
            if screen is None:
                return None

            rgb_img = cv2.cvtColor(screen, cv2.COLOR_BGR2RGB)
            
            # Obtener datos detallados (palabra, conf, left, top, width, height)
            data = pytesseract.image_to_data(rgb_img, output_type=pytesseract.Output.DICT)
            
            target_text = target_text.lower()
            n_boxes = len(data['text'])
            
            for i in range(n_boxes):
                text = data['text'][i].lower()
                # Coincidencia exacta o parcial fuerte
                if target_text in text and int(data['conf'][i]) > 60:
                    (x, y, w, h) = (data['left'][i], data['top'][i], data['width'][i], data['height'][i])
                    center_x = x + w // 2
                    center_y = y + h // 2
                    logger.info(f"Texto '{target_text}' encontrado en ({center_x}, {center_y})")
                    return (center_x, center_y)
            
            logger.info(f"Texto '{target_text}' no encontrado en pantalla.")
            return None
            
        except Exception as e:
            logger.error(f"Error buscando texto en pantalla: {e}")
            return None

vision_manager = VisionManager()
