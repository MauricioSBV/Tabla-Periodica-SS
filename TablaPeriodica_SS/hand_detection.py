import cv2
import mediapipe as mp
import numpy as np
from typing import Tuple, Optional

class HandDetector:
    def __init__(self):
        """Inicializa el detector de manos usando MediaPipe."""
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_draw = mp.solutions.drawing_utils
        
    def detect_hand_position(self, frame) -> Optional[Tuple[int, int]]:
        """
        Detecta la posición del dedo índice en el frame.
        
        Args:
            frame: Frame de la cámara
            
        Returns:
            Tuple con coordenadas (x, y) del dedo índice, o None si no se detecta
        """
        # Convertir BGR a RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Procesar el frame
        results = self.hands.process(rgb_frame)
        
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Obtener coordenadas del dedo índice (landmark 8)
                index_finger = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
                
                # Convertir coordenadas normalizadas a píxeles
                h, w, _ = frame.shape
                x = int(index_finger.x * w)
                y = int(index_finger.y * h)
                
                # Dibujar el punto del dedo índice
                cv2.circle(frame, (x, y), 10, (0, 255, 0), -1)
                
                # Dibujar landmarks de la mano
                self.mp_draw.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
                
                return (x, y)
        
        return None
    
    # --- Función eliminada ---
    # def is_finger_touching(self, frame, threshold: int = 50) -> bool:
    #     """
    #     Esta función fue eliminada. La lógica de "toque" ahora se maneja
    #     con un temporizador de 2 segundos en main_braille.py.
    #     """
    #     pass
    
    def release(self):
        """Libera los recursos del detector."""
        self.hands.close()