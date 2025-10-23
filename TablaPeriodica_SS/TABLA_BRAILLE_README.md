
## Resumen

He creado un sistema completo específicamente diseñado para detectar y mapear una tabla periódica física impresa en braille. El sistema incluye:

### 🎯 **Características Principales:**

1. **Detección de Tabla Braille**: Detecta automáticamente los bordes de la tabla periódica en braille
2. **Calibración Simple**: Un solo clic para calibrar la tabla
3. **Detección de Elementos**: Identifica elementos braille por su forma física (no necesita texto)
4. **Mapeo Automático**: Asigna cada elemento a su posición correcta en la tabla periódica
5. **Sistema de Audio**: Proporciona información completa de cada elemento

### 📄 **Archivos Creados:**

- `braille_table_detector.py` - Detector principal para tabla braille
- `main_braille.py` - Aplicación principal optimizada para braille
- `TABLA_BRAILLE_README.md` - Documentación completa del sistema

### 🔧 **Ventajas del Sistema Braille:**

- **No requiere OCR**: Detecta elementos por su forma física, no por texto
- **Accesible**: Diseñado específicamente para usuarios con discapacidad visual
- **Mapeo automático**: Usa la estructura estándar de la tabla periódica
- **Fácil calibración**: Proceso simple de un solo paso

### 🎮 **Uso:**

1. Ejecuta `python main_braille.py`
2. Coloca la tabla periódica en braille frente a la cámara
3. Presiona 'c' para calibrar
4. Toca cualquier elemento braille para escuchar su información

El sistema detectará automáticamente las posiciones de los elementos braille y mapeará cada toque a la información correcta del elemento, proporcionando una experiencia accesible e inclusiva para el aprendizaje de química.

# Sistema de Tabla Periódica en Braille

## Descripción
Este sistema está diseñado específicamente para detectar y mapear una tabla periódica física impresa en braille, proporcionando información de audio cuando el usuario toca los elementos braille.

## Características Principales

### 🎯 Detección de Tabla Braille
- **Detección automática de esquinas**: El sistema detecta automáticamente los bordes de la tabla periódica
- **Calibración interactiva**: Proceso de calibración simple con un solo clic
- **Mapeo de posiciones**: Convierte coordenadas de pantalla a posiciones de tabla (fila, columna)

### 🔍 Detección de Elementos Braille
- **Detección por contornos**: Identifica elementos braille basándose en su forma y tamaño
- **Filtrado inteligente**: Filtra elementos por área y posición dentro de la tabla
- **Mapeo automático**: Asigna automáticamente cada elemento braille a su posición en la tabla periódica

### 🎤 Sistema de Audio
- **Información completa**: Proporciona nombre, símbolo, número atómico, masa atómica y descripción
- **Síntesis de voz**: Usa GTTS para generar audio en español
- **Control de reproducción**: Evita repeticiones innecesarias con cooldown

### ♿ Accesibilidad
- **Diseñado para braille**: Optimizado para detectar elementos en relieve
- **Interfaz visual clara**: Indicadores visuales para usuarios videntes
- **Sistema inclusivo**: Funciona tanto para usuarios con discapacidad visual como videntes

## Archivos del Sistema

### `braille_table_detector.py`
- **BrailleTableDetector**: Clase principal para detectar tabla braille
- **BrailleElement**: Dataclass para representar elementos braille
- Funcionalidades:
  - Detección de esquinas de tabla
  - Calibración automática
  - Detección de elementos braille
  - Mapeo de coordenadas

### `main_braille.py`
- **BrailleTablaPeriodicaApp**: Aplicación principal
- Funcionalidades:
  - Modo de calibración
  - Detección de toques en elementos braille
  - Reproducción de audio
  - Interfaz de usuario accesible

## Instalación y Uso

### Requisitos
```bash
pip install opencv-python mediapipe gtts pygame numpy pandas
```

### Ejecución
```bash
python main_braille.py
```

### Proceso de Calibración
1. **Colocar la tabla**: Posiciona la tabla periódica en braille frente a la cámara
2. **Calibrar**: Presiona 'c' para iniciar la calibración automática
3. **Verificar**: El sistema mostrará las esquinas detectadas
4. **Usar**: Toca cualquier elemento braille para escuchar su información

## Controles de la Aplicación

| Tecla | Función |
|-------|---------|
| `c` | Calibrar tabla (solo en modo calibración) |
| `r` | Recalibrar tabla |
| `o` | Mostrar/ocultar overlay de elementos |
| `g` | Mostrar/ocultar cuadrícula de posiciones |
| `i` | Mostrar/ocultar panel de información |
| `s` | Detener audio actual |
| `q` | Salir de la aplicación |

## Características Técnicas

### Detección de Tabla
- **Algoritmo**: Detección de contornos con filtrado por área
- **Precisión**: Detecta tablas rectangulares con al menos 4 esquinas
- **Robustez**: Funciona con diferentes ángulos y distancias

### Detección de Elementos Braille
- **Método**: Detección de contornos con umbral adaptativo
- **Filtrado**: Por área (200-2000 píxeles) y posición dentro de la tabla
- **Mapeo**: Conversión automática a posiciones de tabla periódica estándar

### Mapeo de Coordenadas
- **Transformación**: De coordenadas de pantalla a (fila, columna)
- **Normalización**: Basada en las esquinas detectadas de la tabla
- **Validación**: Verifica que las coordenadas estén dentro de la tabla

## Ventajas del Sistema Braille

### ✅ Ventajas
- **No requiere OCR**: No necesita reconocimiento de texto
- **Funciona con relieve**: Detecta elementos por su forma física
- **Mapeo automático**: Asigna posiciones basándose en la estructura estándar
- **Accesible**: Diseñado específicamente para usuarios con discapacidad visual

### ⚠️ Consideraciones
- **Calibración necesaria**: Requiere calibración inicial
- **Posicionamiento**: La tabla debe estar bien posicionada
- **Iluminación**: Necesita buena iluminación para detección óptima

## Casos de Uso

### 🎓 Educación
- **Aulas inclusivas**: Permite a estudiantes con discapacidad visual aprender química
- **Material táctil**: Complementa el aprendizaje táctil con información auditiva
- **Accesibilidad**: Hace la química accesible a todos los estudiantes

### 🏥 Rehabilitación
- **Terapia ocupacional**: Ayuda en la rehabilitación de habilidades táctiles
- **Entrenamiento**: Practica de reconocimiento táctil y espacial
- **Independencia**: Fomenta el aprendizaje independiente

### 🏛️ Museos y Exposiciones
- **Exposiciones inclusivas**: Hace las exposiciones científicas accesibles
- **Experiencia táctil**: Combina información táctil y auditiva
- **Educación pública**: Difunde conocimiento científico de forma inclusiva

## Mejoras Futuras

### 🔮 Funcionalidades Planificadas
- **Detección de patrones braille**: Reconocimiento específico de patrones braille
- **Calibración automática**: Detección automática sin intervención manual
- **Múltiples idiomas**: Soporte para información en diferentes idiomas
- **Personalización**: Ajuste de velocidad de audio y nivel de detalle

### 🛠️ Mejoras Técnicas
- **Machine Learning**: Entrenamiento específico para detección de braille
- **Realidad Aumentada**: Superposición de información visual
- **Calibración avanzada**: Compensación de perspectiva y distorsión
- **Detección 3D**: Uso de cámaras de profundidad para mejor detección

## Solución de Problemas

### La tabla no se detecta
- ✅ Verifica la iluminación
- ✅ Asegúrate de que la tabla ocupe una buena parte del frame
- ✅ Intenta ajustar el ángulo de la cámara
- ✅ Verifica que la tabla tenga bordes claros

### Los elementos no se detectan
- ✅ Recalibra la tabla presionando 'r'
- ✅ Verifica que los elementos braille tengan suficiente relieve
- ✅ Ajusta la iluminación para crear sombras en los elementos
- ✅ Asegúrate de que los elementos estén dentro del área de la tabla

### Mapeo impreciso
- ✅ Recalibra la tabla
- ✅ Verifica que la tabla esté en la misma posición que durante la calibración
- ✅ Usa la cuadrícula (tecla 'g') para verificar las posiciones
- ✅ Ajusta la distancia de la cámara a la tabla

## Contribuciones

Este sistema está diseñado para ser accesible y útil para la comunidad de personas con discapacidad visual. Las contribuciones son bienvenidas, especialmente:

- Mejoras en la detección de elementos braille
- Optimizaciones de accesibilidad
- Soporte para diferentes tipos de tablas braille
- Mejoras en la interfaz de usuario

## Licencia

Este proyecto está diseñado para uso educativo y de accesibilidad. Por favor, úsalo de manera responsable y considera las necesidades de los usuarios con discapacidad visual.

