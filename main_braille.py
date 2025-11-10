import cv2
import numpy as np
import time
import sys
import os
from hand_detection import HandDetector
from braille_table_detector import BrailleTableDetector
from audio_manager import AudioManager

def resource_path(relative_path):
    """ Obtiene la ruta absoluta al recurso, funciona para desarrollo y para PyInstaller """
    try:
        # PyInstaller crea una carpeta temporal y guarda la ruta en _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        # No se está ejecutando en un paquete de PyInstaller, usar la ruta normal
        base_path = os.path.dirname(os.path.abspath(__file__))

    return os.path.join(base_path, relative_path)

class BrailleTablaPeriodicaApp:
    def __init__(self):
        """Inicializa la aplicación de tabla periódica."""
        self.hand_detector = HandDetector()
        # Asegurarse de que busque 'elements.json' en la carpeta raíz
        json_path = resource_path("elements.json") # Llama a la nueva función
        self.table_detector = BrailleTableDetector(elements_data_file=json_path)
        self.audio_manager = AudioManager()
        
        # Configuración de la cámara
        self.cap = None
        self.camera_index = 0
        
        # --- Nueva lógica de estado ---
        self.current_hover_element = None # Qué elemento está siendo apuntado
        self.last_played_element = None   # Qué elemento se reprodujo por última vez
        self.hover_start_time = None      # Cuándo se empezó a apuntar al elemento
        self.HOVER_DURATION = 2.0         # 2 segundos para activar, como solicitaste
        
        # Estado de la interfaz
        self.last_element_info = None # Para mostrar en el panel
        
        # Configuración de la interfaz
        self.window_name = "Tabla Periódica Interactiva"
        self.show_overlay = True
        self.show_info = True
        self.show_grid = True # Activar la cuadrícula por defecto
        self.show_detection_area = False
        self.calibration_mode = True
        
    def initialize_camera(self):
        """Inicializa la cámara web."""
        self.cap = cv2.VideoCapture(self.camera_index)
        
        if not self.cap.isOpened():
            print("Error: No se pudo abrir la cámara.")
            print("Intentando con diferentes índices de cámara...")
            
            for i in range(5):
                self.cap = cv2.VideoCapture(i)
                if self.cap.isOpened():
                    self.camera_index = i
                    print(f"Cámara encontrada en índice {i}")
                    break
            
            if not self.cap.isOpened():
                print("Error: No se encontró ninguna cámara disponible.")
                return False
        
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        return True
    
    def draw_info_panel(self, frame, element=None):
        """Dibuja el panel de información en el frame."""
        height, width = frame.shape[:2]
        panel_height = 140
        panel_y = height - panel_height
        
        cv2.rectangle(frame, (0, panel_y), (width, height), (0, 0, 0), -1)
        cv2.rectangle(frame, (0, panel_y), (width, height), (255, 255, 255), 2)
        
        if self.calibration_mode:
            cv2.putText(frame, "MODO CALIBRACION - TABLA PERIODICA", (10, panel_y + 25), 
                      cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            cv2.putText(frame, "Coloca la tabla periodica en la camara", 
                      (10, panel_y + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            cv2.putText(frame, "y presiona 'c' para calibrar", 
                      (10, panel_y + 75), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            cv2.putText(frame, "Presiona 'q' para salir, 'd' para ver area, 'm' para alternar mask", 
                      (10, panel_y + 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        else:
            if element:
                info_text = f"Elemento: {element['name']} ({element['symbol']})"
                cv2.putText(frame, info_text, (10, panel_y + 25), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                
                info_text2 = f"Numero: {element['number']} | Masa: {element['atomic_mass']}"
                cv2.putText(frame, info_text2, (10, panel_y + 50), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
                
                if self.audio_manager.is_audio_playing():
                    cv2.putText(frame, "Reproduciendo audio...", (10, panel_y + 75), 
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                
                description = element['description'][:120] + "..." if len(element['description']) > 120 else element['description']
                cv2.putText(frame, description, (10, panel_y + 95), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1)
                
                cv2.putText(frame, "Apunta a un elemento por 2 segundos para escuchar informacion", 
                          (10, panel_y + 115), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 255, 100), 1)
            else:
                cv2.putText(frame, "Apunta a un elemento de la tabla periodica", 
                          (10, panel_y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                cv2.putText(frame, "Controles: 'q'=salir, 'o'=overlay, 'g'=cuadricula, 'r'=recalibrar", 
                          (10, panel_y + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
                cv2.putText(frame, "'s'=detener audio, 'i'=info panel, 'd'=area deteccion, 'm'=mask panel", 
                          (10, panel_y + 75), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
                cv2.putText(frame, "Sistema de Tabla Periodica Interactiva", 
                          (10, panel_y + 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 255, 100), 1)
    
    def process_frame(self, frame):
        """Procesa un frame de la cámara."""
        if self.calibration_mode:
            corners = self.table_detector.detect_table_corners(frame)
            if corners is not None:
                cv2.polylines(frame, [corners.astype(int)], True, (0, 255, 0), 2)
                for i, corner in enumerate(corners):
                    cv2.circle(frame, tuple(corner.astype(int)), 8, (255, 0, 0), -1)
        else:
            # --- Lógica de detección principal ---
            hand_position = self.hand_detector.detect_hand_position(frame)
            
            element_at_finger = None
            
            if hand_position:
                x, y = hand_position
                
                # Mapear posición de pantalla a la cuadrícula de la tabla
                table_pos = self.table_detector.map_screen_to_table(x, y)
                
                if table_pos:
                    row, col = table_pos
                    element_at_finger = self.table_detector.get_element_at_position(row, col)
                    
                    # Dibujar coordenadas de la mano y celda
                    cv2.putText(frame, f"Mano: ({x}, {y})", (10, 60), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
                    cv2.putText(frame, f"Celda: (Fila {row}, Col {col})", (10, 90), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

            # --- Lógica de reproducción de audio (Hover de 2 segundos) ---
            if element_at_finger:
                element_number = element_at_finger['number']
                
                if self.current_hover_element != element_number:
                    # El dedo se movió a un NUEVO elemento
                    self.current_hover_element = element_number
                    self.hover_start_time = time.time()
                    self.last_element_info = element_at_finger # Actualizar panel
                    print(f"Apuntando a: {element_at_finger['name']}. Esperando {self.HOVER_DURATION}s...")
                
                else:
                    # El dedo SIGUE sobre el MISMO elemento

                    # --- AÑADE ESTA COMPROBACIÓN ---
                    if self.hover_start_time is not None and (time.time() - self.hover_start_time >= self.HOVER_DURATION):
                        # Pasaron los 2 segundos
                        if (self.last_played_element != element_number and 
                            not self.audio_manager.is_audio_playing()):
                            
                            # Reproducir audio solo si no se ha reproducido ya
                            print(f"Reproduciendo audio para: {element_at_finger['name']}")
                            element_info_text = self._get_element_info_text(element_at_finger)
                            self.audio_manager.play_element_info(element_info_text)
                            self.last_played_element = element_number
                            
            else:
                # El dedo no está sobre ningún elemento válido
                if self.current_hover_element is not None:
                    print("Dedo retirado de la tabla.")
                self.current_hover_element = None
                self.hover_start_time = None
                self.last_played_element = None # Permitir que se vuelva a reproducir si se retira el dedo
                self.last_element_info = None # Limpiar panel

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
            self.draw_info_panel(frame, self.last_element_info)
        
        return frame
    
    def _get_element_info_text(self, element):
        """Genera el texto informativo de un elemento para la síntesis de voz."""
        return f"{element['name']}. Símbolo: {element['symbol']}. " \
               f"Número atómico: {element['number']}. " \
               f"Masa atómica: {element['atomic_mass']}. " \
               f"{element['description']}. " \
               f"Configuración electrónica: {element['electronic config']}. "
    
    def run(self):
        """Ejecuta la aplicación principal."""
        print("Iniciando aplicación de Tabla Periódica Interactiva...")
        
        if not self.initialize_camera():
            return
        
        print("Cámara inicializada correctamente.")
        print("--- MODO CALIBRACION ---")
        print("Apunta la cámara a la tabla periódica y presiona 'c' para calibrar.")
        
        try:
            while True:
                ret, frame = self.cap.read()
                if not ret:
                    print("Error leyendo frame de la cámara.")
                    break
                
                # Voltear horizontalmente para efecto espejo
                #frame = cv2.flip(frame, 1)
                
                processed_frame = self.process_frame(frame)
                
                cv2.imshow(self.window_name, processed_frame)
                
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord('q'):
                    break
                elif key == ord('c'):
                    if self.calibration_mode:
                        print("Iniciando calibración...")
                        if self.table_detector.calibrate_table(frame):
                            self.calibration_mode = False
                            print("Calibración completada. Modo de detección activado.")
                        else:
                            print("Error en la calibración. Intenta de nuevo.")
                elif key == ord('r'):
                    self.calibration_mode = True
                    self.table_detector.is_calibrated = False
                    self.table_detector.transform_matrix = None
                    print("Modo de recalibración activado.")
                elif key == ord('o'):
                    self.show_overlay = not self.show_overlay
                    print(f"Overlay de tabla: {'ON' if self.show_overlay else 'OFF'}")
                elif key == ord('g'):
                    self.show_grid = not self.show_grid
                    print(f"Cuadrícula 18x10: {'ON' if self.show_grid else 'OFF'}")
                elif key == ord('i'):
                    self.show_info = not self.show_info
                elif key == ord('d'):
                    self.show_detection_area = not self.show_detection_area
                elif key == ord('m'):
                    self.table_detector.toggle_panel_mask()
                elif key == ord('s'):
                    self.audio_manager.stop_audio()
                    print("Audio detenido.")
        
        except KeyboardInterrupt:
            print("\nAplicación interrumpida.")
        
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
        print("Aplicación cerrada.")

def main():
    """Función principal."""
    app = BrailleTablaPeriodicaApp()
    app.run()

if __name__ == "__main__":
    main()