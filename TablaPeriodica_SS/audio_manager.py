import os
import tempfile
import pygame
from gtts import gTTS
from typing import Optional
import threading
import time

class AudioManager:
    def __init__(self, language: str = 'es'):
        """
        Inicializa el gestor de audio.
        
        Args:
            language: Idioma para la síntesis de voz (por defecto español)
        """
        self.language = language
        self.temp_dir = tempfile.mkdtemp()
        self.current_audio_file = None
        self.is_playing = False
        self.audio_cache = {}  # Cache para evitar regenerar audio
        
        # Inicializar pygame mixer
        pygame.mixer.init()
        
    def text_to_speech(self, text: str, filename: str = None) -> Optional[str]:
        """
        Convierte texto a audio usando Google Text-to-Speech.
        
        Args:
            text: Texto a convertir a audio
            filename: Nombre del archivo de salida (opcional)
            
        Returns:
            Ruta al archivo de audio generado o None si hay error
        """
        try:
            # Verificar si ya tenemos este audio en cache
            if text in self.audio_cache:
                return self.audio_cache[text]
            
            # Generar nombre de archivo si no se proporciona
            if not filename:
                filename = f"element_{hash(text) % 10000}.mp3"
            
            filepath = os.path.join(self.temp_dir, filename)
            
            # Crear el audio
            tts = gTTS(text=text, lang=self.language, slow=False)
            tts.save(filepath)
            
            # Guardar en cache
            self.audio_cache[text] = filepath
            
            return filepath
            
        except Exception as e:
            print(f"Error generando audio: {e}")
            return None
    
    def play_audio(self, filepath: str, block: bool = False) -> bool:
        """
        Reproduce un archivo de audio.
        
        Args:
            filepath: Ruta al archivo de audio
            block: Si True, bloquea hasta que termine la reproducción
            
        Returns:
            True si se reproduce correctamente, False en caso contrario
        """
        try:
            # Detener audio actual si está reproduciéndose
            if self.is_playing:
                pygame.mixer.music.stop()
            
            # Cargar y reproducir el nuevo audio
            pygame.mixer.music.load(filepath)
            pygame.mixer.music.play()
            
            self.is_playing = True
            self.current_audio_file = filepath
            
            if block:
                # Esperar a que termine la reproducción
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)
                self.is_playing = False
            
            return True
            
        except Exception as e:
            print(f"Error reproduciendo audio: {e}")
            return False
    
    def play_element_info(self, element_info: str, block: bool = False) -> bool:
        """
        Convierte y reproduce información de un elemento químico.
        
        Args:
            element_info: Texto con información del elemento
            block: Si True, bloquea hasta que termine la reproducción
            
        Returns:
            True si se reproduce correctamente, False en caso contrario
        """
        # Generar audio
        audio_file = self.text_to_speech(element_info)
        if not audio_file:
            return False
        
        # Reproducir audio
        return self.play_audio(audio_file, block)
    
    def stop_audio(self):
        """Detiene la reproducción de audio actual."""
        if self.is_playing:
            pygame.mixer.music.stop()
            self.is_playing = False
    
    def is_audio_playing(self) -> bool:
        """Verifica si hay audio reproduciéndose."""
        return pygame.mixer.music.get_busy()
    
    def cleanup(self):
        """Limpia los archivos temporales y libera recursos."""
        self.stop_audio()
        pygame.mixer.quit()
        
        # Eliminar archivos temporales
        try:
            for file in os.listdir(self.temp_dir):
                file_path = os.path.join(self.temp_dir, file)
                if os.path.isfile(file_path):
                    os.unlink(file_path)
            os.rmdir(self.temp_dir)
        except Exception as e:
            print(f"Error limpiando archivos temporales: {e}")
