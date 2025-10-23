import cv2
import numpy as np
import time
import sys
import os
from hand_detection import HandDetector
from braille_table_detector import BrailleTableDetector
from audio_manager import AudioManager

class BrailleTablaPeriodicaApp:
    def __init__(self):
        """Inicializa la aplicación de tabla periódica en braille."""
        self.hand_detector = HandDetector()
        self.table_detector = BrailleTableDetector()
        self.audio_manager = AudioManager()
        
        # Configuración de la cámara
        self.cap = None
        self.camera_index = 0
        
        # Estado de la aplicación
        self.last_element = None
        self.last_touch_time = 0
        self.touch_cooldown = 2.0  # Segundos entre reproducciones del mismo elemento
        
        # Configuración de la interfaz
        self.window_name = "Tabla Periódica Braille - Detector de Manos"
        self.show_overlay = True
        self.show_info = True
        self.show_grid = False
        self.show_detection_area = False
        self.calibration_mode = True
        
    def initialize_camera(self):
        """Inicializa la cámara web."""
        self.cap = cv2.VideoCapture(self.camera_index)
        
        if not self.cap.isOpened():
            print("Error: No se pudo abrir la cámara.")
            print("Intentando con diferentes índices de cámara...")
            
            # Probar diferentes índices de cámara
            for i in range(5):
                self.cap = cv2.VideoCapture(i)
                if self.cap.isOpened():
                    self.camera_index = i
                    print(f"Cámara encontrada en índice {i}")
                    break
            
            if not self.cap.isOpened():
                print("Error: No se encontró ninguna cámara disponible.")
                return False
        
        # Configurar resolución
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        return True
    
    def draw_info_panel(self, frame, element=None):
        """Dibuja el panel de información en el frame."""
        height, width = frame.shape[:2]
        
        # Panel de información en la parte inferior
        panel_height = 140
        panel_y = height - panel_height
        
        # Fondo del panel
        cv2.rectangle(frame, (0, panel_y), (width, height), (0, 0, 0), -1)
        cv2.rectangle(frame, (0, panel_y), (width, height), (255, 255, 255), 2)
        
        if self.calibration_mode:
            # Modo de calibración
            cv2.putText(frame, "MODO CALIBRACION - TABLA BRAILLE", (10, panel_y + 25), 
                      cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            cv2.putText(frame, "Coloca la tabla periodica en braille en la camara", 
                      (10, panel_y + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            cv2.putText(frame, "y presiona 'c' para calibrar", 
                      (10, panel_y + 75), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            cv2.putText(frame, "Presiona 'q' para salir, 'd' para ver area, 'm' para alternar mask", 
                      (10, panel_y + 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        else:
            if element:
                # Información del elemento
                info_text = f"Elemento: {element['name']} ({element['symbol']})"
                cv2.putText(frame, info_text, (10, panel_y + 25), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                
                info_text2 = f"Número: {element['number']} | Masa: {element['atomic_mass']}"
                cv2.putText(frame, info_text2, (10, panel_y + 50), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
                
                # Indicador de reproducción
                if self.audio_manager.is_audio_playing():
                    cv2.putText(frame, "Reproduciendo audio...", (10, panel_y + 75), 
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                
                # Descripción del elemento
                description = element['description'][:120] + "..." if len(element['description']) > 120 else element['description']
                cv2.putText(frame, description, (10, panel_y + 95), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1)
                
                # Información de accesibilidad
                cv2.putText(frame, "Tabla en Braille - Toca elementos para escuchar informacion", 
                          (10, panel_y + 115), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 255, 100), 1)
            else:
                # Instrucciones
                cv2.putText(frame, "Toca un elemento braille de la tabla periodica para escuchar su informacion", 
                          (10, panel_y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                cv2.putText(frame, "Controles: 'q'=salir, 'o'=overlay, 'g'=cuadricula, 'r'=recalibrar", 
                          (10, panel_y + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
                cv2.putText(frame, "'s'=detener audio, 'i'=info panel, 'd'=area deteccion, 'm'=mask panel", 
                          (10, panel_y + 75), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
                cv2.putText(frame, "Tabla en Braille - Sistema de accesibilidad", 
                          (10, panel_y + 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 255, 100), 1)
    
    def process_frame(self, frame):
        """Procesa un frame de la cámara."""
        if self.calibration_mode:
            # En modo calibración, mostrar la detección de esquinas
            corners = self.table_detector.detect_table_corners(frame)
            if corners is not None:
                cv2.polylines(frame, [corners], True, (0, 255, 0), 2)
                for i, corner in enumerate(corners):
                    cv2.circle(frame, tuple(corner.astype(int)), 8, (255, 0, 0), -1)
                    cv2.putText(frame, f"C{i+1}", tuple(corner.astype(int) + [10, -10]), 
                              cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        else:
            # Modo normal de funcionamiento
            # Detectar elementos braille
            self.table_detector.braille_elements = self.table_detector.detect_braille_elements(frame)
            
            # Detectar posición de la mano
            hand_position = self.hand_detector.detect_hand_position(frame)
            
            if hand_position:
                x, y = hand_position
                
                # Verificar si el dedo está tocando
                if self.hand_detector.is_finger_touching(frame):
                    # Mapear posición de pantalla a tabla periódica
                    table_pos = self.table_detector.map_screen_to_table(x, y)
                    
                    if table_pos:
                        row, col = table_pos
                        
                        # Obtener elemento en esa posición
                        element = self.table_detector.get_element_at_position(row, col)
                        
                        if element:
                            # Dibujar indicador de toque
                            cv2.circle(frame, (x, y), 20, (0, 255, 0), 3)
                            cv2.circle(frame, (x, y), 5, (255, 255, 255), -1)
                            
                            # Verificar si es un elemento nuevo o ha pasado suficiente tiempo
                            current_time = time.time()
                            if (element != self.last_element or 
                                current_time - self.last_touch_time > self.touch_cooldown):
                                
                                # Generar y reproducir audio
                                element_info = self._get_element_info_text(element)
                                self.audio_manager.play_element_info(element_info)
                                
                                self.last_element = element
                                self.last_touch_time = current_time
                                
                                print(f"Elemento braille detectado: {element['name']} ({element['symbol']}) en posición ({row}, {col})")
                        
                        # Dibujar información de la posición
                        cv2.putText(frame, f"Posicion: Fila {row}, Columna {col}", (10, 30), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                        
                        # Dibujar coordenadas de la mano
                        cv2.putText(frame, f"Manos: ({x}, {y})", (10, 60), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
            
            # Dibujar overlay si está habilitado
            if self.show_overlay:
                self.table_detector.draw_table_overlay(frame)
            
            # Dibujar cuadrícula si está habilitada
            if self.show_grid:
                self.table_detector.draw_grid_overlay(frame)
            
            # Dibujar área de detección si está habilitada
            if self.show_detection_area:
                self.table_detector.draw_detection_area(frame)
        
        # Dibujar panel de información
        if self.show_info:
            self.draw_info_panel(frame, self.last_element)
        
        return frame
    
    def _get_element_info_text(self, element):
        """Genera el texto informativo de un elemento para la síntesis de voz."""
        return f"{element['name']}. Símbolo: {element['symbol']}. " \
               f"Número atómico: {element['number']}. " \
               f"Masa atómica: {element['atomic_mass']} unidades de masa atómica. " \
               f"{element['description']}"
    
    def run(self):
        """Ejecuta la aplicación principal."""
        print("Iniciando aplicación de Tabla Periódica en Braille...")
        print("Sistema de accesibilidad para personas con discapacidad visual.")
        print("Asegúrate de que la tabla periódica en braille esté visible en la cámara.")
        
        if not self.initialize_camera():
            return
        
        print("Cámara inicializada correctamente.")
        print("Controles:")
        print("- Presiona 'c' para calibrar la tabla periódica en braille")
        print("- Presiona 'q' para salir")
        print("- Presiona 'o' para mostrar/ocultar overlay de elementos")
        print("- Presiona 'g' para mostrar/ocultar cuadrícula")
        print("- Presiona 'r' para recalibrar")
        print("- Presiona 's' para detener audio")
        print("- Presiona 'i' para mostrar/ocultar panel de información")
        print(f"- Modo actual: {'CALIBRACIÓN' if self.calibration_mode else 'FUNCIONAMIENTO'}")
        print("- Presiona 'c' para calibrar, 'd' para área de detección, 'm' para máscara")
        
        try:
            while True:
                ret, frame = self.cap.read()
                if not ret:
                    print("Error leyendo frame de la cámara.")
                    break
                
                # Procesar frame
                processed_frame = self.process_frame(frame)
                
                # Mostrar frame
                cv2.imshow(self.window_name, processed_frame)
                
                # Manejar teclas
                key = cv2.waitKey(1) & 0xFF
                
                # Debug: mostrar tecla presionada
                if key != 255:  # 255 significa que no se presionó ninguna tecla
                    print(f"Tecla presionada: {chr(key) if key < 128 else key}")
                
                if key == ord('q'):
                    break
                elif key == ord('c'):
                    if self.calibration_mode:
                        print("Iniciando calibración...")
                        # Calibrar tabla
                        if self.table_detector.calibrate_table(frame):
                            self.calibration_mode = False
                            print("Calibración completada. Ahora puedes tocar elementos braille.")
                            print("El sistema detectará automáticamente las posiciones de los elementos.")
                        else:
                            print("Error en la calibración. Intenta de nuevo.")
                    else:
                        print("No estás en modo calibración. Presiona 'r' para recalibrar.")
                elif key == ord('r'):
                    # Recalibrar
                    self.calibration_mode = True
                    self.table_detector.is_calibrated = False
                    print("Modo de recalibración activado.")
                elif key == ord('o'):
                    self.show_overlay = not self.show_overlay
                    print(f"Overlay de elementos: {'ON' if self.show_overlay else 'OFF'}")
                elif key == ord('g'):
                    self.show_grid = not self.show_grid
                    print(f"Cuadrícula: {'ON' if self.show_grid else 'OFF'}")
                elif key == ord('i'):
                    self.show_info = not self.show_info
                    print(f"Panel de información: {'ON' if self.show_info else 'OFF'}")
                elif key == ord('d'):
                    self.show_detection_area = not self.show_detection_area
                    print(f"Área de detección: {'ON' if self.show_detection_area else 'OFF'}")
                elif key == ord('m'):
                    self.table_detector.toggle_panel_mask()
                elif key == ord('s'):
                    # Detener audio actual
                    self.audio_manager.stop_audio()
                    print("Audio detenido.")
        
        except KeyboardInterrupt:
            print("\nAplicación interrumpida por el usuario.")
        
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Limpia recursos y cierra la aplicación."""
        print("Cerrando aplicación...")
        
        if self.cap:
            self.cap.release()
        
        self.hand_detector.release()
        self.audio_manager.cleanup()
        cv2.destroyAllWindows()
        
        print("Aplicación cerrada correctamente.")

def main():
    """Función principal."""
    app = BrailleTablaPeriodicaApp()
    app.run()

if __name__ == "__main__":
    main()
