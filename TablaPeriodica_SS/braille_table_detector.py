import cv2
import numpy as np
import json
from typing import Dict, List, Optional, Tuple

class BrailleTableDetector:
    def __init__(self, elements_data_file: str = "elements.json"):
        """
        Inicializa el detector de la tabla periódica.
        """
        self.elements_by_number = self._load_elements_data(elements_data_file)
        self.element_map = self._create_element_map()
        
        self.table_corners = None
        self.is_calibrated = False
        self.transform_matrix = None
        
        self.grid_rows = 10
        self.grid_cols = 18
        
        self.panel_height = 140
        self.min_table_area = 5000 # Mantenemos esto como referencia
        self.use_panel_mask = False

        # --- NUEVA SECCIÓN: Definir el rango de color ---
        # Estos valores son para un color MAGENTA/FUCSIA brillante.
        # Es posible que necesites ajustarlos.
        # Formato: (HUE, SATURATION, VALUE)
        # HUE: 0-179 (en OpenCV), SAT: 0-255, VAL: 0-255
        self.color_lower_bound = np.array([90, 70, 70])
        self.color_upper_bound = np.array([120, 255, 255])
        # --------------------------------------------------

    def _load_elements_data(self, data_file: str) -> Dict:
        """Carga los datos de elementos desde el archivo JSON y los mapea por número."""
        try:
            with open(data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return {elem['number']: elem for elem in data['elements']}
        except FileNotFoundError:
            print(f"Error: No se encontró el archivo {data_file}")
            return {}
        except json.JSONDecodeError:
            print(f"Error: El archivo {data_file} no es un JSON válido")
            return {}
    
    def _create_element_map(self) -> Dict[Tuple[int, int], int]:
        """Crea el mapeo de la cuadrícula 10x18 al número de elemento."""
        return {
            (0, 0): 1, (0, 17): 2,
            (1, 0): 3, (1, 1): 4, (1, 12): 5, (1, 13): 6, (1, 14): 7, (1, 15): 8, (1, 16): 9, (1, 17): 10,
            (2, 0): 11, (2, 1): 12, (2, 12): 13, (2, 13): 14, (2, 14): 15, (2, 15): 16, (2, 16): 17, (2, 17): 18,
            (3, 0): 19, (3, 1): 20, (3, 2): 21, (3, 3): 22, (3, 4): 23, (3, 5): 24, (3, 6): 25, (3, 7): 26, (3, 8): 27, (3, 9): 28, (3, 10): 29, (3, 11): 30, (3, 12): 31, (3, 13): 32, (3, 14): 33, (3, 15): 34, (3, 16): 35, (3, 17): 36,
            (4, 0): 37, (4, 1): 38, (4, 2): 39, (4, 3): 40, (4, 4): 41, (4, 5): 42, (4, 6): 43, (4, 7): 44, (4, 8): 45, (4, 9): 46, (4, 10): 47, (4, 11): 48, (4, 12): 49, (4, 13): 50, (4, 14): 51, (4, 15): 52, (4, 16): 53, (4, 17): 54,
            (5, 0): 55, (5, 1): 56, (5, 2): 57, (5, 3): 72, (5, 4): 73, (5, 5): 74, (5, 6): 75, (5, 7): 76, (5, 8): 77, (5, 9): 78, (5, 10): 79, (5, 11): 80, (5, 12): 81, (5, 13): 82, (5, 14): 83, (5, 15): 84, (5, 16): 85, (5, 17): 86,
            (6, 0): 87, (6, 1): 88, (6, 2): 89, (6, 3): 104, (6, 4): 105, (6, 5): 106, (6, 6): 107, (6, 7): 108, (6, 8): 109, (6, 9): 110, (6, 10): 111, (6, 11): 112, (6, 12): 113, (6, 13): 114, (6, 14): 115, (6, 15): 116, (6, 16): 117, (6, 17): 118,
            (8, 2): 58, (8, 3): 59, (8, 4): 60, (8, 5): 61, (8, 6): 62, (8, 7): 63, (8, 8): 64, (8, 9): 65, (8, 10): 66, (8, 11): 67, (8, 12): 68, (8, 13): 69, (8, 14): 70, (8, 15): 71,
            (9, 2): 90, (9, 3): 91, (9, 4): 92, (9, 5): 93, (9, 6): 94, (9, 7): 95, (9, 8): 96, (9, 9): 97, (9, 10): 98, (9, 11): 99, (9, 12): 100, (9, 13): 101, (9, 14): 102, (9, 15): 103,
        }

    # --- LÓGICA DE DETECCIÓN DE ESQUINAS MODIFICADA ---
    def detect_table_corners(self, frame) -> Optional[np.ndarray]:
        """
        Detecta las 4 esquinas de la tabla buscando 4 marcadores de color.
        Retorna los CENTROS (centroides) de los 4 marcadores de color.
        """
        # 1. Convertir a espacio de color HSV
        hsv_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # 2. Crear una máscara solo con los píxeles del color deseado
        mask = cv2.inRange(hsv_frame, self.color_lower_bound, self.color_upper_bound)
        
        # 3. Limpiar la máscara de "ruido"
        # MORPH_OPEN elimina pequeños puntos de ruido
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        # MORPH_CLOSE rellena huecos dentro de los marcadores
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        
        # Opcional: Mostrar la máscara para depuración
        # cv2.imshow("Mask", mask) 

        # 4. Encontrar los contornos de los marcadores
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        corner_centroids = []
        
        # 5. Filtrar contornos y encontrar sus centros
        for c in contours:
            area = cv2.contourArea(c)
            # Filtrar por un área mínima para ignorar ruido (ajústala si es necesario)
            if area > 100: 
                # Calcular el centro (centroide) del contorno
                M = cv2.moments(c)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    corner_centroids.append((cx, cy))
                    
                    # Dibujar un círculo en el centro detectado (para depuración)
                    cv2.circle(frame, (cx, cy), 7, (0, 255, 0), -1)

        # 6. Verificar que encontramos exactamente 4 esquinas
        if len(corner_centroids) == 4:
            # Convertir a array de numpy para que funcione con el resto del código
            return np.array(corner_centroids, dtype="float32")
        else:
            # Si no encontramos 4, mostramos cuántos encontramos
            cv2.putText(frame, f"Marcadores detectados: {len(corner_centroids)}/4", 
                        (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            return None
    
    def _order_corners(self, corners: np.ndarray) -> np.ndarray:
        """Ordena las esquinas: TL, TR, BR, BL."""
        # Esta función de ordenado funciona perfectamente con los centroides
        s = corners.sum(axis=1)
        tl = corners[np.argmin(s)]
        br = corners[np.argmax(s)]
        
        diff = np.diff(corners, axis=1)
        tr = corners[np.argmin(diff)]
        bl = corners[np.argmax(diff)]
        
        return np.array([tl, tr, br, bl], dtype="float32")

    def calibrate_table(self, frame) -> bool:
        """
        Calibra la tabla detectando sus esquinas y creando la matriz de transformación.
        Esta función NO necesita cambios.
        """
        corners_centroids = self.detect_table_corners(frame)
        
        if corners_centroids is not None:
            # Ordenamos los 4 centroides
            self.table_corners = self._order_corners(corners_centroids)
            
            # Puntos de destino (la cuadrícula 10x18)
            dst_pts = np.array([
                [0, 0],
                [self.grid_cols, 0],           # <-- CAMBIO AQUÍ
                [self.grid_cols, self.grid_rows], # <-- CAMBIO AQUÍ
                [0, self.grid_rows]            # <-- CAMBIO AQUÍ
            ], dtype="float32")
            
            # Calcular la matriz de transformación
            self.transform_matrix = cv2.getPerspectiveTransform(self.table_corners, dst_pts)
            self.is_calibrated = True
            print("Tabla periódica calibrada (Color Markers) correctamente.")
            return True
        else:
            print("No se pudieron detectar 4 marcadores de color. Asegúrate de que estén visibles.")
            return False
            
    def map_screen_to_table(self, screen_x: int, screen_y: int) -> Optional[Tuple[int, int]]:
        """
        Mapea coordenadas de pantalla (x, y) a la celda de la cuadrícula (fila, col).
        Esta función NO necesita cambios.
        """
        if not self.is_calibrated or self.transform_matrix is None:
            return None
        
        point_to_transform = np.array([[[screen_x, screen_y]]], dtype="float32")
        transformed_point = cv2.perspectiveTransform(point_to_transform, self.transform_matrix)
        col_f, row_f = transformed_point[0][0]
        
        if 0 <= col_f < self.grid_cols and 0 <= row_f < self.grid_rows:
            return (int(row_f), int(col_f))
            
        return None

    def get_element_at_position(self, row: int, col: int) -> Optional[Dict]:
        """
        Obtiene el elemento en una posición (fila, col) de la cuadrícula 10x18.
        Esta función NO necesita cambios.
        """
        element_number = self.element_map.get((row, col))
        if element_number:
            return self.elements_by_number.get(element_number)
        return None
    
    def draw_table_overlay(self, frame):
        """Dibuja el contorno de la tabla detectada (los 4 centros)."""
        if self.table_corners is not None:
            # Dibujar un polígono que une los 4 centros
            cv2.polylines(frame, [self.table_corners.astype(int)], True, (0, 255, 0), 2)
            
            # Dibujar esquinas (los centros ya se dibujan en detect_table_corners)
            for i, corner in enumerate(self.table_corners):
                cv2.putText(frame, f"C{i}", tuple(corner.astype(int) + np.array([10, 0])), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    # --- Resto de funciones (sin cambios) ---
    
    def draw_grid_overlay(self, frame):
        """Dibuja la cuadrícula 10x18 superpuesta."""
        if not self.is_calibrated or self.transform_matrix is None:
            return
        try:
            inv_transform_matrix = np.linalg.inv(self.transform_matrix)
        except np.linalg.LinAlgError:
            return

        for r in range(self.grid_rows + 1):
            p1_grid = np.array([[[0, r]]], dtype="float32")
            p2_grid = np.array([[[self.grid_cols, r]]], dtype="float32")
            p1_screen = cv2.perspectiveTransform(p1_grid, inv_transform_matrix)[0][0]
            p2_screen = cv2.perspectiveTransform(p2_grid, inv_transform_matrix)[0][0]
            cv2.line(frame, tuple(p1_screen.astype(int)), tuple(p2_screen.astype(int)), (100, 100, 100), 1)

        for c in range(self.grid_cols + 1):
            p1_grid = np.array([[[c, 0]]], dtype="float32")
            p2_grid = np.array([[[c, self.grid_rows]]], dtype="float32")
            p1_screen = cv2.perspectiveTransform(p1_grid, inv_transform_matrix)[0][0]
            p2_screen = cv2.perspectiveTransform(p2_grid, inv_transform_matrix)[0][0]
            cv2.line(frame, tuple(p1_screen.astype(int)), tuple(p2_screen.astype(int)), (100, 100, 100), 1)
        
        for (r, c), num in self.element_map.items():
            center_grid = np.array([[[c + 0.5, r + 0.5]]], dtype="float32")
            center_screen = cv2.perspectiveTransform(center_grid, inv_transform_matrix)[0][0]
            cv2.putText(frame, str(num), tuple(center_screen.astype(int)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
    
    def detect_braille_elements(self, frame) -> List:
        return []

    def toggle_panel_mask(self):
        self.use_panel_mask = not self.use_panel_mask
        print(f"Máscara del panel: {'ON' if self.use_panel_mask else 'OFF'}")
    
    def draw_detection_area(self, frame):
        height, width = frame.shape[:2]
        panel_y = height - self.panel_height
        
        if self.use_panel_mask:
            cv2.line(frame, (0, panel_y), (width, panel_y), (0, 255, 255), 2)
            cv2.putText(frame, "Area de Deteccion (Panel Enmascarado)", (10, panel_y - 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        else:
            cv2.putText(frame, "Area de Deteccion (Frame Completo)", (10, 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)