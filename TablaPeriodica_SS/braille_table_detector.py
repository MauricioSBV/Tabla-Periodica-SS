import cv2
import numpy as np
import json
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

@dataclass
class BrailleElement:
    """Representa un elemento en braille con su posición física."""
    symbol: str
    center_x: int
    center_y: int
    braille_area: Tuple[int, int, int, int]  # (x, y, width, height)
    row: int
    column: int

class BrailleTableDetector:
    def __init__(self, elements_data_file: str = "data/elements.json"):
        """
        Inicializa el detector de tabla periódica en braille.
        
        Args:
            elements_data_file: Ruta al archivo JSON con los datos de elementos
        """
        self.elements_data = self._load_elements_data(elements_data_file)
        self.braille_elements = {}
        self.table_corners = None
        self.is_calibrated = False
        
        # Configuración para detección de braille
        self.min_braille_area = 200
        self.max_braille_area = 2000
        self.braille_spacing = 50  # Espacio mínimo entre elementos braille
        
        # Configuración para detección de tabla
        self.panel_height = 140  # Altura del panel de información
        self.min_table_area = 5000  # Área mínima para considerar una tabla (reducida para ser más flexible)
        self.use_panel_mask = False  # Desactivar máscara del panel de información
        
        # Estructura de la tabla periódica estándar
        self.table_structure = self._create_table_structure()
        
    def _load_elements_data(self, data_file: str) -> Dict:
        """Carga los datos de elementos desde el archivo JSON."""
        try:
            with open(data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return {elem['symbol']: elem for elem in data['elements']}
        except FileNotFoundError:
            print(f"Error: No se encontró el archivo {data_file}")
            return {}
        except json.JSONDecodeError:
            print(f"Error: El archivo {data_file} no es un JSON válido")
            return {}
    
    def _create_table_structure(self) -> Dict[Tuple[int, int], str]:
        """Crea la estructura estándar de la tabla periódica."""
        structure = {}
        for symbol, element in self.elements_data.items():
            row = element.get('row', 0)
            column = element.get('column', 0)
            if row > 0 and column > 0:
                structure[(row, column)] = symbol
        return structure
    
    def detect_table_corners(self, frame) -> Optional[np.ndarray]:
        """
        Detecta las esquinas de la tabla periódica en braille.
        
        Args:
            frame: Frame de la cámara
            
        Returns:
            Array de 4 esquinas de la tabla o None si no se detecta
        """
        # Convertir a escala de grises
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Aplicar filtro gaussiano para suavizar
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Detectar bordes con parámetros más sensibles
        edges = cv2.Canny(blurred, 30, 100)
        
        # Excluir el área del panel de información (parte inferior del frame)
        height, width = frame.shape[:2]
        panel_y = height - self.panel_height
        
        # Crear una máscara para excluir el panel de información (opcional)
        if self.use_panel_mask:
            mask = np.ones(edges.shape, dtype=np.uint8) * 255
            mask[panel_y:, :] = 0  # Excluir la parte inferior donde está el panel
            edges = cv2.bitwise_and(edges, mask)
        
        # Encontrar contornos
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Buscar el contorno más grande que podría ser la tabla
        largest_contour = None
        max_area = 0
        
        print(f"Detectando tabla: {len(contours)} contornos encontrados")
        print(f"Área mínima requerida: {self.min_table_area}")
        print(f"Dimensiones del frame: {width}x{height}")
        
        # Filtrar contornos por área y posición
        valid_contours = []
        for i, contour in enumerate(contours):
            area = cv2.contourArea(contour)
            print(f"Contorno {i}: área = {area}")
            
            if area > self.min_table_area:  # Área mínima para tabla
                # Calcular el centroide para verificar posición
                M = cv2.moments(contour)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    
                    # Rechazar contornos muy cerca del borde o del panel
                    if (cy > 20 and cy < height - 100 and 
                        cx > 20 and cx < width - 20):
                        valid_contours.append((contour, area, i))
                        print(f"Contorno {i} válido: área={area}, centro=({cx}, {cy})")
                    else:
                        print(f"Contorno {i} rechazado por posición: centro=({cx}, {cy})")
        
        print(f"Contornos válidos encontrados: {len(valid_contours)}")
        
        # Buscar el contorno más grande entre los válidos
        for contour, area, i in valid_contours:
            if area > max_area:
                # Verificar si es aproximadamente rectangular
                epsilon = 0.02 * cv2.arcLength(contour, True)
                approx = cv2.approxPolyDP(contour, epsilon, True)
                
                print(f"Contorno {i}: {len(approx)} esquinas detectadas")
                
                if len(approx) >= 4:  # Al menos cuatro esquinas
                    # Verificar que sea aproximadamente rectangular
                    x, y, w, h = cv2.boundingRect(contour)
                    aspect_ratio = w / h
                    area_ratio = area / (w * h)
                    
                    # Debe ser aproximadamente rectangular (aspect ratio entre 0.3 y 3.0)
                    # y llenar al menos 40% del rectángulo delimitador
                    if 0.3 < aspect_ratio < 3.0 and area_ratio > 0.4:
                        largest_contour = approx
                        max_area = area
                        print(f"Contorno {i} seleccionado como tabla (área: {area}, aspect: {aspect_ratio:.2f})")
                    else:
                        print(f"Contorno {i} rechazado: aspect={aspect_ratio:.2f}, fill={area_ratio:.2f}")
        
        if largest_contour is not None:
            # Simplificar a 4 esquinas si hay más
            if len(largest_contour) > 4:
                epsilon = 0.02 * cv2.arcLength(largest_contour, True)
                largest_contour = cv2.approxPolyDP(largest_contour, epsilon, True)
            
            # Asegurar que tengamos exactamente 4 esquinas
            if len(largest_contour) == 4:
                corners = self._order_corners(largest_contour.reshape(4, 2))
                print("Tabla detectada exitosamente")
                return corners
            else:
                print(f"Error: Se esperaban 4 esquinas, se encontraron {len(largest_contour)}")
        else:
            print("No se encontró ningún contorno válido para la tabla")
        
        return None
    
    def toggle_panel_mask(self):
        """Alterna el uso de la máscara del panel de información."""
        self.use_panel_mask = not self.use_panel_mask
        print(f"Máscara del panel: {'ON' if self.use_panel_mask else 'OFF'}")
    
    def draw_detection_area(self, frame):
        """Dibuja el área de detección para debugging."""
        height, width = frame.shape[:2]
        panel_y = height - self.panel_height
        
        if self.use_panel_mask:
            # Dibujar línea que separa el área de detección del panel
            cv2.line(frame, (0, panel_y), (width, panel_y), (0, 255, 255), 2)
            cv2.putText(frame, "Detection Area (Panel Masked)", (10, panel_y - 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        else:
            cv2.putText(frame, "Detection Area (Full Frame)", (10, 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
    
    def _order_corners(self, corners: np.ndarray) -> np.ndarray:
        """Ordena las esquinas en el orden correcto."""
        # Calcular el centroide
        center = np.mean(corners, axis=0)
        
        # Ordenar por ángulo desde el centro
        angles = np.arctan2(corners[:, 1] - center[1], corners[:, 0] - center[0])
        sorted_indices = np.argsort(angles)
        
        # Reorganizar para obtener: top-left, top-right, bottom-right, bottom-left
        ordered_corners = corners[sorted_indices]
        
        # Asegurar que el primer punto sea el top-left
        if ordered_corners[0][0] > ordered_corners[1][0]:
            ordered_corners = np.roll(ordered_corners, -1, axis=0)
        
        return ordered_corners
    
    def calibrate_table(self, frame) -> bool:
        """
        Calibra la tabla periódica detectando sus esquinas.
        
        Args:
            frame: Frame de la cámara
            
        Returns:
            True si la calibración fue exitosa, False en caso contrario
        """
        corners = self.detect_table_corners(frame)
        
        if corners is not None:
            self.table_corners = corners
            self.is_calibrated = True
            print("Tabla periódica en braille calibrada correctamente.")
            return True
        else:
            print("No se pudo detectar la tabla periódica. Asegúrate de que esté visible.")
            return False
    
    def detect_braille_elements(self, frame) -> List[BrailleElement]:
        """
        Detecta los elementos braille en la tabla.
        
        Args:
            frame: Frame de la cámara
            
        Returns:
            Lista de elementos braille detectados
        """
        if not self.is_calibrated:
            return []
        
        # Convertir a escala de grises
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Aplicar umbral adaptativo para detectar elementos braille
        thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                     cv2.THRESH_BINARY_INV, 11, 2)
        
        # Encontrar contornos
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        braille_elements = []
        
        for contour in contours:
            area = cv2.contourArea(contour)
            
            # Filtrar por área (elementos braille típicos)
            if self.min_braille_area < area < self.max_braille_area:
                # Obtener el rectángulo delimitador
                x, y, w, h = cv2.boundingRect(contour)
                center_x, center_y = x + w//2, y + h//2
                
                # Verificar si está dentro de la tabla
                if self._is_inside_table(center_x, center_y):
                    # Mapear a posición de tabla
                    table_pos = self._map_to_table_position(center_x, center_y)
                    
                    if table_pos:
                        row, col = table_pos
                        symbol = self.table_structure.get((row, col))
                        
                        if symbol:
                            braille_element = BrailleElement(
                                symbol=symbol,
                                center_x=center_x,
                                center_y=center_y,
                                braille_area=(x, y, w, h),
                                row=row,
                                column=col
                            )
                            braille_elements.append(braille_element)
        
        return braille_elements
    
    def _is_inside_table(self, x: int, y: int) -> bool:
        """Verifica si un punto está dentro de la tabla periódica."""
        if self.table_corners is None:
            return False
        
        # Usar cv2.pointPolygonTest para verificar si el punto está dentro
        result = cv2.pointPolygonTest(self.table_corners, (x, y), False)
        return result >= 0
    
    def _map_to_table_position(self, x: int, y: int) -> Optional[Tuple[int, int]]:
        """
        Mapea coordenadas de pantalla a posiciones de la tabla periódica.
        
        Args:
            x: Coordenada X en pantalla
            y: Coordenada Y en pantalla
            
        Returns:
            Tuple con (fila, columna) de la tabla periódica o None
        """
        if self.table_corners is None:
            return None
        
        # Calcular los límites de la tabla
        min_x = np.min(self.table_corners[:, 0])
        max_x = np.max(self.table_corners[:, 0])
        min_y = np.min(self.table_corners[:, 1])
        max_y = np.max(self.table_corners[:, 1])
        
        # Normalizar coordenadas
        rel_x = (x - min_x) / (max_x - min_x)
        rel_y = (y - min_y) / (max_y - min_y)
        
        # Mapear a filas y columnas (tabla periódica estándar: 7 filas, 18 columnas)
        table_rows = 7
        table_cols = 18
        
        row = int(rel_y * table_rows) + 1
        col = int(rel_x * table_cols) + 1
        
        # Asegurar que esté dentro de los límites
        row = max(1, min(row, table_rows))
        col = max(1, min(col, table_cols))
        
        return (row, col)
    
    def map_screen_to_table(self, screen_x: int, screen_y: int) -> Optional[Tuple[int, int]]:
        """
        Mapea coordenadas de pantalla a posiciones de la tabla periódica.
        
        Args:
            screen_x: Coordenada X en pantalla
            screen_y: Coordenada Y en pantalla
            
        Returns:
            Tuple con (fila, columna) de la tabla periódica o None
        """
        return self._map_to_table_position(screen_x, screen_y)
    
    def get_element_at_position(self, row: int, col: int) -> Optional[Dict]:
        """
        Obtiene el elemento en una posición específica de la tabla.
        
        Args:
            row: Número de fila (1-7)
            col: Número de columna (1-18)
            
        Returns:
            Diccionario con datos del elemento o None
        """
        symbol = self.table_structure.get((row, col))
        if symbol:
            return self.elements_data.get(symbol)
        return None
    
    def draw_table_overlay(self, frame):
        """Dibuja la superposición de la tabla detectada."""
        if self.table_corners is not None:
            # Dibujar contorno de la tabla
            cv2.polylines(frame, [self.table_corners], True, (0, 255, 0), 2)
            
            # Dibujar esquinas
            for i, corner in enumerate(self.table_corners):
                cv2.circle(frame, tuple(corner.astype(int)), 5, (255, 0, 0), -1)
                cv2.putText(frame, f"C{i}", tuple(corner.astype(int)), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Dibujar elementos braille detectados
        for element in self.braille_elements:
            x, y, w, h = element.braille_area
            center_x, center_y = element.center_x, element.center_y
            
            # Dibujar rectángulo del elemento braille
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 2)
            
            # Dibujar centro
            cv2.circle(frame, (center_x, center_y), 5, (255, 0, 0), -1)
            
            # Dibujar símbolo del elemento
            cv2.putText(frame, element.symbol, (x, y - 10), 
                      cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Dibujar posición
            cv2.putText(frame, f"({element.row},{element.column})", (x, y + h + 20), 
                      cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
    
    def draw_grid_overlay(self, frame):
        """Dibuja una cuadrícula superpuesta para visualizar las posiciones."""
        if self.table_corners is None:
            return
        
        # Calcular dimensiones de la cuadrícula
        min_x = int(np.min(self.table_corners[:, 0]))
        max_x = int(np.max(self.table_corners[:, 0]))
        min_y = int(np.min(self.table_corners[:, 1]))
        max_y = int(np.max(self.table_corners[:, 1]))
        
        # Dibujar líneas de la cuadrícula (7 filas, 18 columnas)
        rows, cols = 7, 18
        
        # Líneas horizontales
        for i in range(rows + 1):
            y = min_y + int((max_y - min_y) * i / rows)
            cv2.line(frame, (min_x, y), (max_x, y), (100, 100, 100), 1)
        
        # Líneas verticales
        for j in range(cols + 1):
            x = min_x + int((max_x - min_x) * j / cols)
            cv2.line(frame, (x, min_y), (x, max_y), (100, 100, 100), 1)
        
        # Dibujar números de filas y columnas
        for i in range(1, rows + 1):
            y = min_y + int((max_y - min_y) * (i - 0.5) / rows)
            cv2.putText(frame, str(i), (min_x - 30, y), 
                      cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        for j in range(1, cols + 1):
            x = min_x + int((max_x - min_x) * (j - 0.5) / cols)
            cv2.putText(frame, str(j), (x, min_y - 10), 
                      cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
