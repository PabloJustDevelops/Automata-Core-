from typing import List, Dict

class CommandRegistry:
    """
    Registro central de comandos disponibles para la generación de ayuda y documentación.
    """
    
    def __init__(self):
        self.commands: List[Dict[str, str]] = [
            # Cámara y Visión
            {
                "category": "Cámara y Visión",
                "command": "iniciar camara",
                "description": "Activa la webcam y comienza escaneo de QR y texto OCR.",
                "example": "iniciar camara"
            },
            {
                "category": "Cámara y Visión", 
                "command": "detener camara",
                "description": "Desactiva la webcam.",
                "example": "detener camara"
            },
            {
                "category": "Cámara y Visión",
                "command": "capturar frame",
                "description": "Toma una foto con la cámara y la guarda.",
                "example": "capturar frame"
            },
            {
                "category": "Cámara y Visión",
                "command": "qr detectados",
                "description": "Muestra los códigos QR detectados por la cámara.",
                "example": "qr detectados"
            },
            {
                "category": "Cámara y Visión",
                "command": "texto ocr",
                "description": "Muestra el texto detectado por OCR en la cámara.",
                "example": "texto ocr"
            },
            {
                "category": "Cámara y Visión",
                "command": "limpiar detecciones",
                "description": "Limpia las detecciones de QR y OCR.",
                "example": "limpiar detecciones"
            },
            
            # Comandos de Voz
            {
                "category": "Voz y Audio",
                "command": "activar voz",
                "description": "Activa el reconocimiento de voz para comandos.",
                "example": "activar voz"
            },
            {
                "category": "Voz y Audio",
                "command": "desactivar voz",
                "description": "Desactiva el reconocimiento de voz.",
                "example": "desactivar voz"
            },
            {
                "category": "Voz y Audio",
                "command": "hablar <texto>",
                "description": "Hace que el asistente diga algo en voz alta.",
                "example": "hablar Hola, soy tu asistente"
            },
            {
                "category": "Voz y Audio",
                "command": "decir <texto>",
                "description": "Alias para el comando hablar.",
                "example": "decir Bienvenido a Automata"
            },
            
            # Gestos
            {
                "category": "Gestos y Manos",
                "command": "activar gestos",
                "description": "Activa el reconocimiento de gestos de mano.",
                "example": "activar gestos"
            },
            {
                "category": "Gestos y Manos",
                "command": "gestos validados",
                "description": "Muestra la lista de gestos validados disponibles.",
                "example": "gestos validados"
            },
            {
                "category": "Gestos y Manos",
                "command": "validar gesto <nombre>",
                "description": "Valida un gesto para su uso (requiere confirmación manual).",
                "example": "validar gesto pulgar_arriba"
            },
            
            # Comandos existentes
            {
                "category": "Automatización",
                "command": "abrir <app/archivo>",
                "description": "Abre una aplicación del sistema o busca un archivo inteligente.",
                "example": "abrir bloc de notas"
            },
            {
                "category": "Automatización",
                "command": "ejecutar flujo <nombre>",
                "description": "Ejecuta una secuencia de tareas predefinida (workflow).",
                "example": "ejecutar flujo demo_notepad"
            },
            {
                "category": "Interacción UI",
                "command": "click en <texto>",
                "description": "Busca un texto en la pantalla y hace clic sobre él.",
                "example": "click en Guardar"
            },
            {
                "category": "Correo",
                "command": "enviar correo",
                "description": "Envía un email (requiere configuración previa).",
                "example": "enviar correo a user@mail.com con asunto Hola y mensaje Prueba"
            },
            {
                "category": "Correo",
                "command": "configurar correo",
                "description": "Configura las credenciales SMTP de forma segura.",
                "example": "configurar correo mi@gmail.com mipassword"
            },
            {
                "category": "Sistema",
                "command": "escribir <texto>",
                "description": "Escribe el texto simulando el teclado.",
                "example": "escribir Hola Mundo"
            },
            {
                "category": "Sistema",
                "command": "crear carpeta <nombre>",
                "description": "Crea un nuevo directorio.",
                "example": "crear carpeta ProyectoX"
            },
            {
                "category": "Web",
                "command": "buscar <consulta>",
                "description": "Realiza una búsqueda en Google.",
                "example": "buscar precio bitcoin"
            },
            {
                "category": "Portapapeles",
                "command": "copiar <texto>",
                "description": "Copia texto al portapapeles del sistema.",
                "example": "copiar Hola Mundo"
            },
            {
                "category": "Portapapeles",
                "command": "pegar",
                "description": "Pega el contenido del portapapeles (lo escribe).",
                "example": "pegar"
            },
            {
                "category": "Programación",
                "command": "ejecutar flujo <nombre> cada <tiempo>",
                "description": "Programa una tarea repetitiva.",
                "example": "ejecutar flujo reporte cada 10 minutos"
            },
            {
                "category": "Inteligencia Artificial",
                "command": "configurar ia key <clave>",
                "description": "Configura la API Key para la IA (OpenRouter/Gemini).",
                "example": "configurar ia key sk-or-v1-..."
            },
            {
                "category": "Inteligencia Artificial",
                "command": "configurar ia model <nombre>",
                "description": "Cambia el modelo de IA utilizado.",
                "example": "configurar ia model google/gemini-2.0-flash-lite:free"
            },
            {
                "category": "Inteligencia Artificial",
                "command": "listar modelos ia",
                "description": "Muestra los modelos disponibles en el proveedor.",
                "example": "listar modelos ia"
            },
            {
                "category": "Sistema",
                "command": "captura / screenshot",
                "description": "Guarda una captura de pantalla.",
                "example": "toma una captura"
            }
        ]

    def get_commands(self) -> List[Dict[str, str]]:
        return self.commands

    def get_categories(self) -> List[str]:
        return list(set(cmd["category"] for cmd in self.commands))

command_registry = CommandRegistry()