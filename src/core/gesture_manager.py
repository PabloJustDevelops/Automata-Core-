"""
Reconocimiento de manos y gestos para control por gestos.
"""
import cv2
import numpy as np
# MediaPipe import removed to avoid compatibility issues with Python 3.14
# import mediapipe as mp
import threading
import time
from typing import Optional, Callable, List, Dict, Any, Tuple
from datetime import datetime
from collections import deque

from ..utils.logger import logger
from ..utils.security import check_kill_switch
 

class GestureManager:
    """Gestiona reconocimiento de manos y gestos para control."""
    
    def __init__(self):
        # MediaPipe attributes removed
        # self.mp_hands = None
        # self.mp_drawing = None
        self.hands = None
        self.is_running = False
        self.thread: Optional[threading.Thread] = None
        self.callbacks: List[Callable[[Dict[str, Any]], None]] = []
        
        # Configuración de MediaPipe (Legacy)
        self.min_detection_confidence = 0.7
        self.min_tracking_confidence = 0.5
        self.max_num_hands = 2
        
        # Estado de gestos
        self.current_gestures = {}
        self.gesture_history = deque(maxlen=10)
        self.last_gesture_time = {}
        
        # Gestos válidos
        self.validated_gestures = {
            'one_finger': 'Un dedo - Ir al Chat',
            'two_fingers': 'Dos dedos - Ir a Workflows',
            'three_fingers': 'Tres dedos - Ir a Visión',
            'four_fingers': 'Cuatro dedos - Ir a Ajustes',
            'open_palm': 'Mano abierta (5 dedos) - Logout',
            'closed_fist': 'Puño cerrado - Mostrar Ayuda',
        }
        
        # Gestos detectados actualmente (pendientes de validación)
        self.detected_gestures = {}
        self.gesture_confidence = {}
        
        # Umbral de confianza para considerar un gesto válido
        self.confidence_threshold = 0.8
        self.gesture_cooldown = 0.5  # Reducido para mejor respuesta
        
    def initialize(self) -> bool:
        """Inicializa el detector de manos (Placeholder para evitar errores)."""
        logger.info("GestureManager Core inicializado (Modo Pasivo - Detección delegada a Interfaz)")
        return True
    
    def add_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Añade un callback para recibir eventos de gestos."""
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
    
    def _calculate_distance(self, point1: Tuple[float, float], point2: Tuple[float, float]) -> float:
        """Calcula distancia euclidiana entre dos puntos."""
        return np.sqrt((point1[0] - point2[0])**2 + (point1[1] - point2[1])**2)
    
    def _is_finger_extended(self, landmarks, finger_tip_idx, finger_pip_idx, wrist_idx=0):
        """Determina si un dedo está extendido comparando distancias a la muñeca."""
        wrist = landmarks[wrist_idx]
        tip = landmarks[finger_tip_idx]
        pip = landmarks[finger_pip_idx]
        
        dist_tip = self._calculate_distance(tip, wrist)
        dist_pip = self._calculate_distance(pip, wrist)
        
        return dist_tip > dist_pip

    def _detect_basic_gestures(self, hand_landmarks, image_shape) -> Dict[str, float]:
        """Detecta gestos básicos de la mano con lógica mejorada."""
        h, w = image_shape[:2]
        gestures = {}
        
        # Convertir landmarks a coordenadas normalizadas
        landmarks_norm = [] 
        for landmark in hand_landmarks.landmark:
            landmarks_norm.append((landmark.x, landmark.y))
            
        # Índices de landmarks
        # Pulgar: 1-4 (Tip: 4, IP: 3)
        # Índice: 5-8 (Tip: 8, PIP: 6)
        # Medio: 9-12 (Tip: 12, PIP: 10)
        # Anular: 13-16 (Tip: 16, PIP: 14)
        # Meñique: 17-20 (Tip: 20, PIP: 18)
        
        # Determinar estado de cada dedo (extendido o no)
        thumb_tip = landmarks_norm[4]
        index_mcp = landmarks_norm[5]
        # Lógica especial para pulgar: comparar posición relativa al índice
        # Pulgar extendido si tip está lejos de la base del índice
        thumb_extended = self._calculate_distance(thumb_tip, index_mcp) > 0.15
        
        index_extended = self._is_finger_extended(landmarks_norm, 8, 6)
        middle_extended = self._is_finger_extended(landmarks_norm, 12, 10)
        ring_extended = self._is_finger_extended(landmarks_norm, 16, 14)
        pinky_extended = self._is_finger_extended(landmarks_norm, 20, 18)
        
        # Contar dedos extendidos (excluyendo pulgar a veces para conteo simple)
        # Para "1 dedo", "2 dedos", etc., incluimos pulgar si está muy claro, o usamos solo los principales.
        # Generalmente, el conteo humano incluye pulgar para "5", pero para "1" suele ser índice.
        
        extended_fingers_count = 0
        if thumb_extended: extended_fingers_count += 1
        if index_extended: extended_fingers_count += 1
        if middle_extended: extended_fingers_count += 1
        if ring_extended: extended_fingers_count += 1
        if pinky_extended: extended_fingers_count += 1
        
        # --- Detección de Gestos por Conteo ---
        
        # 0 Dedos: Puño Cerrado -> Ayuda
        if extended_fingers_count == 0:
             gestures['closed_fist'] = 1.0
        
        # 1 Dedo: Índice extendido -> Chat
        elif extended_fingers_count == 1:
            if index_extended: # Priorizar índice para "1"
                gestures['one_finger'] = 1.0
        
        # 2 Dedos: Índice y Medio -> Workflows
        elif extended_fingers_count == 2:
            if index_extended and middle_extended:
                gestures['two_fingers'] = 1.0
        
        # 3 Dedos: Índice, Medio, Anular (o Pulgar, Índice, Medio) -> Visión
        elif extended_fingers_count == 3:
            # Opción A: Índice, Medio, Anular (Estilo scout/europeo)
            if index_extended and middle_extended and ring_extended:
                gestures['three_fingers'] = 1.0
            # Opción B: Pulgar, Índice, Medio (Estilo anglosajón "3")
            elif thumb_extended and index_extended and middle_extended:
                gestures['three_fingers'] = 1.0
                
        # 4 Dedos: Todos menos Pulgar (o Pulgar dentro) -> Ajustes
        elif extended_fingers_count == 4:
            # Típicamente los 4 dedos largos
            if index_extended and middle_extended and ring_extended and pinky_extended:
                gestures['four_fingers'] = 1.0
        
        # 5 Dedos: Mano Abierta -> Logout
        elif extended_fingers_count == 5:
             gestures['open_palm'] = 1.0
             gestures['five_fingers'] = 1.0 # Alias

        return gestures
    
    def _process_gestures(self, hand_landmarks, prev_landmarks, image_shape):
        """Procesa y valida gestos detectados."""
        current_time = time.time()
        
        # Detectar gestos básicos
        basic_gestures = self._detect_basic_gestures(hand_landmarks, image_shape)
        
        # Detectar gestos de deslizamiento (ELIMINADO)
        # swipe_gestures = self._detect_swipe_gestures(hand_landmarks, prev_landmarks)
        
        # Combinar todos los gestos
        all_gestures = {**basic_gestures}
        
        # Filtrar por confianza y cooldown
        valid_gestures = {}
        for gesture, confidence in all_gestures.items():
            if confidence > self.confidence_threshold:
                # Verificar cooldown
                last_time = self.last_gesture_time.get(gesture, 0)
                if current_time - last_time > self.gesture_cooldown:
                    valid_gestures[gesture] = confidence
                    self.last_gesture_time[gesture] = current_time
        
        return valid_gestures
    
    def process_frame(self, frame: np.ndarray) -> Dict[str, Any]:
        """Procesa un frame para detectar gestos."""
        if not self.hands:
            return {}
        
        try:
            # Convertir BGR a RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Procesar con MediaPipe
            results = self.hands.process(rgb_frame)
            
            detected_gestures = {}
            
            if results.multi_hand_landmarks:
                for hand_idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
                    # Obtener gestos previos para este índice de mano
                    prev_landmarks = self.detected_gestures.get(hand_idx)
                    
                    # Procesar gestos
                    gestures = self._process_gestures(hand_landmarks, prev_landmarks, frame.shape)
                    
                    if gestures:
                        detected_gestures[hand_idx] = {
                            'gestures': gestures,
                            'landmarks': hand_landmarks
                        }
                        
                        # Notificar cada gesto detectado
                        for gesture, confidence in gestures.items():
                            gesture_data = {
                                'gesture': gesture,
                                'confidence': confidence,
                                'hand_index': hand_idx,
                                'description': self.validated_gestures.get(gesture, 'Gesto no validado')
                            }
                            self._notify_callbacks('gesture_detected', gesture_data)
                            logger.info(f"Gesto detectado: {gesture} (confianza: {confidence:.2f})")
                    
                    # Guardar landmarks para próximo frame
                    self.detected_gestures[hand_idx] = hand_landmarks
            
            return detected_gestures
            
        except Exception as e:
            logger.error(f"Error procesando frame para gestos: {e}")
            return {}
    
    def draw_gestures(self, frame: np.ndarray, detected_gestures: Dict[str, Any]) -> np.ndarray:
        """Dibuja información de gestos en el frame."""
        if not self.hands or not detected_gestures:
            return frame
        
        try:
            for hand_idx, hand_data in detected_gestures.items():
                hand_landmarks = hand_data['landmarks']
                gestures = hand_data['gestures']
                
                # Dibujar landmarks de la mano con estilos de MediaPipe
                if hasattr(self, 'mp_drawing_styles'):
                    self.mp_drawing.draw_landmarks(
                        frame, 
                        hand_landmarks, 
                        self.mp_hands.HAND_CONNECTIONS,
                        self.mp_drawing_styles.get_default_hand_landmarks_style(),
                        self.mp_drawing_styles.get_default_hand_connections_style()
                    )
                else:
                    self.mp_drawing.draw_landmarks(
                        frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS
                    )
                
                # Mostrar gestos detectados
                if gestures:
                    # Obtener el gesto con mayor confianza
                    best_gesture = max(gestures.items(), key=lambda x: x[1])
                    gesture_name = best_gesture[0]
                    confidence = best_gesture[1]
                    
                    # Obtener descripción amigable (solo la parte del nombre)
                    full_desc = self.validated_gestures.get(gesture_name, gesture_name)
                    desc = full_desc.split(' - ')[0] if ' - ' in full_desc else full_desc
                    
                    display_text = f"{desc} ({int(confidence*100)}%)"
                    
                    # Obtener posición de la muñeca para dibujar texto
                    wrist = hand_landmarks.landmark[0]
                    h, w, _ = frame.shape
                    x, y = int(wrist.x * w), int(wrist.y * h)
                    
                    # Ajustar posición para que no se salga de pantalla
                    # Asegurar margen para el texto
                    (text_w, text_h), _ = cv2.getTextSize(display_text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
                    
                    x = max(10, min(x, w - text_w - 20))
                    y = max(text_h + 20, min(y, h - 10))
                    
                    # Dibujar fondo para el texto (Negro con borde verde)
                    cv2.rectangle(frame, (x - 10, y - text_h - 10), (x + text_w + 10, y + 10), (0, 0, 0), -1)
                    cv2.rectangle(frame, (x - 10, y - text_h - 10), (x + text_w + 10, y + 10), (0, 255, 0), 2)
                    
                    # Texto blanco
                    cv2.putText(frame, display_text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 
                               0.7, (255, 255, 255), 2)
            
            return frame
            
        except Exception as e:
            logger.error(f"Error dibujando gestos: {e}")
            return frame
    
    def validate_gestures(self, gesture_list: List[str]) -> Dict[str, str]:
        """Valida una lista de gestos antes de implementarlos."""
        valid_gestures = {}
        invalid_gestures = []
        
        for gesture in gesture_list:
            if gesture in self.validated_gestures:
                valid_gestures[gesture] = self.validated_gestures[gesture]
            else:
                invalid_gestures.append(gesture)
        
        if invalid_gestures:
            logger.warning(f"Gestos no validados: {invalid_gestures}")
        
        logger.info(f"Gestos validados: {list(valid_gestures.keys())}")
        return valid_gestures
    
    def get_validated_gestures(self) -> Dict[str, str]:
        """Obtiene los gestos actualmente validados."""
        return self.validated_gestures.copy()
    
    def add_validated_gesture(self, gesture: str, description: str):
        """Añade un nuevo gesto a la lista de gestos validados."""
        self.validated_gestures[gesture] = description
        logger.info(f"Gesto validado añadido: {gesture} - {description}")
    
    def get_status(self) -> Dict[str, Any]:
        """Obtiene el estado del gestor de gestos."""
        return {
            'is_running': self.is_running,
            'validated_gestures_count': len(self.validated_gestures),
            'detected_hands_count': len(self.detected_gestures),
            'confidence_threshold': self.confidence_threshold,
            'gesture_cooldown': self.gesture_cooldown,
            'last_gestures': list(self.last_gesture_time.keys())
        }
