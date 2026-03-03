import re
import os
from src.core.auth_manager import secret_manager
from src.core.system_manager import system_manager
from src.core.input_manager import input_manager
from src.core.vision_manager import vision_manager
from src.core.network_manager import network_manager
from src.core.file_indexer import file_indexer
from src.core.smart_search import smart_search
from src.core.email_manager import email_manager
from src.core.clipboard_manager import clipboard_manager
from src.core.scheduler_manager import scheduler_manager
from src.core.workflow_engine import workflow_engine
from src.core.llm_manager import llm_manager
from src.core.camera_manager import CameraManager
from src.core.audio_manager import AudioManager
from src.core.gesture_manager import GestureManager
from src.utils.logger import logger

class CommandInterpreter:
    """
    Intérprete de comandos de lenguaje natural.
    Traduce texto a llamadas de funciones del Core.
    """

    def __init__(self):
        # Iniciar indexador al cargar
        file_indexer.start_indexing()
        
        # Inicializar managers de nuevas funcionalidades
        self.camera_manager = CameraManager()
        self.audio_manager = AudioManager()
        self.gesture_manager = GestureManager()

    def process_command(self, text: str) -> str:
        """
        Procesa un comando de texto y ejecuta la acción correspondiente.
        Retorna un mensaje de estado.
        """
        text = text.lower().strip()
        logger.info(f"Procesando comando: {text}")

        # --- Reglas Simples (Regex) ---

        # -1. Ejecutar Workflow
        match = re.search(r"ejecutar flujo (.+)", text)
        if match:
            flow_name = match.group(1).strip()
            if workflow_engine.execute_workflow(flow_name):
                return f"Flujo '{flow_name}' completado."
            return f"Error al ejecutar flujo '{flow_name}'."
        
        # 0. Interacción UI (Click en texto)
        match = re.search(r"(click|clic) (en|sobre) ['\"]?(.+?)['\"]?$", text)
        if match:
            target_text = match.group(3).strip()
            coords = vision_manager.find_text_on_screen(target_text)
            if coords:
                input_manager.click(coords[0], coords[1])
                return f"Clic en '{target_text}' realizado."
            return f"Texto '{target_text}' no encontrado en pantalla."
        
        # 1. Cámara y QR/OCR
        if "iniciar camara" in text or "encender camara" in text:
            if self.camera_manager.start():
                return "Cámara iniciada. Escaneando QR y texto..."
            return "Error al iniciar la cámara."
        
        if "detener camara" in text or "apagar camara" in text:
            self.camera_manager.stop()
            return "Cámara detenida."
        
        if "capturar frame" in text or "foto camara" in text:
            if self.camera_manager.save_frame("camera_capture.jpg"):
                return "Frame capturado y guardado como camera_capture.jpg"
            return "Error al capturar frame."
        
        if "limpiar detecciones" in text:
            self.camera_manager.clear_detections()
            return "Detecciones de QR y OCR limpiadas."
        
        if "qr detectados" in text:
            qr_codes = self.camera_manager.get_qr_codes()
            if qr_codes:
                return f"QR detectados: {', '.join(qr_codes)}"
            return "No se han detectado códigos QR."
        
        if "texto ocr" in text or "ocr detectado" in text:
            ocr_texts = self.camera_manager.get_ocr_texts()
            if ocr_texts:
                return f"Textos OCR: {', '.join(ocr_texts[:3])}" + ("..." if len(ocr_texts) > 3 else "")
            return "No se ha detectado texto por OCR."
        
        # 2. Comandos de voz
        if "activar voz" in text or "iniciar voz" in text:
            if self.audio_manager.start_listening():
                return "Reconocimiento de voz activado. Puedes usar comandos de voz."
            return "Error al activar reconocimiento de voz."
        
        if "desactivar voz" in text or "detener voz" in text:
            self.audio_manager.stop_listening()
            return "Reconocimiento de voz desactivado."
        
        if "hablar" in text or "decir" in text:
            # Extraer texto a decir
            match = re.search(r"(hablar|decir) ['\"]?(.+?)['\"]?$", text)
            if match:
                speak_text = match.group(2)
                self.audio_manager.speak(speak_text)
                return f"Diciendo: {speak_text}"
            return "Por favor especifica qué decir."
        
        # 3. Gestos
        if "activar gestos" in text or "iniciar gestos" in text:
            if self.gesture_manager.initialize():
                return "Sistema de gestos activado. Gestos validados disponibles."
            return "Error al activar sistema de gestos."
        
        if "gestos validados" in text or "lista gestos" in text:
            validated = self.gesture_manager.get_validated_gestures()
            if validated:
                gesture_list = [f"{g}: {d}" for g, d in validated.items()]
                return "Gestos validados:\n" + "\n".join(gesture_list)
            return "No hay gestos validados disponibles."
        
        if "validar gesto" in text:
            # Extraer gesto a validar
            match = re.search(r"validar gesto ['\"]?(.+?)['\"]?$", text)
            if match:
                gesture_name = match.group(1)
                # Aquí se implementaría la lógica de validación
                return f"Gesto '{gesture_name}' pendiente de validación manual."
            return "Por favor especifica el gesto a validar."

        # 1. Sistema (apagar, reiniciar, hibernar)
        if "apagar" in text:
            system_manager.shutdown()
            return "Apagando el sistema..."
        if "reiniciar" in text:
            system_manager.restart()
            return "Reiniciando el sistema..."
        if "hibernar" in text:
            system_manager.hibernate()
            return "Hibernando el sistema..."

        # 2. Aplicaciones (abrir/cerrar)
        match = re.search(r"abrir (.+)", text)
        if match:
            app_name = match.group(1).strip()
            if system_manager.open_app(app_name):
                return f"Abriendo {app_name}..."
            return f"No se pudo abrir {app_name}."
        
        match = re.search(r"cerrar (.+)", text)
        if match:
            app_name = match.group(1).strip()
            if system_manager.close_app(app_name):
                return f"Cerrando {app_name}..."
            return f"No se pudo cerrar {app_name}."

        # 3. Entrada (mouse/teclado)
        match = re.search(r"escribir ['\"]?(.+?)['\"]?$", text)
        if match:
            text_to_write = match.group(1)
            input_manager.write(text_to_write)
            return f"Escribiendo: {text_to_write}"
        
        match = re.search(r"presionar (.+)", text)
        if match:
            key = match.group(1).strip()
            input_manager.press_key(key)
            return f"Presionando tecla: {key}"
        
        if "click" in text and "en" not in text:
            input_manager.click()
            return "Click realizado."
        
        if "doble click" in text:
            input_manager.double_click()
            return "Doble click realizado."

        # 4. Búsqueda web
        match = re.search(r"buscar (.+)", text)
        if match:
            query = match.group(1).strip()
            network_manager.search_google(query)
            return f"Buscando: {query}"
        
        if "abrir navegador" in text:
            network_manager.open_browser()
            return "Abriendo navegador..."

        # 5. Visión (OCR, búsqueda visual)
        if "leer pantalla" in text or "ocr" in text:
            text_found = vision_manager.read_screen_text()
            if text_found:
                return f"Texto encontrado:\n{text_found}"
            return "No se encontró texto en pantalla."
        
        if "buscar imagen (.+)" in text:
            match = re.search(r"buscar imagen (.+)", text)
            if match:
                template_name = match.group(1).strip()
                coords = vision_manager.find_image_on_screen(template_name)
                if coords:
                    return f"Imagen encontrada en: {coords}"
                return f"Imagen '{template_name}' no encontrada."

        # 6. Portapapeles
        if "copiar" in text and "portapapeles" in text:
            clipboard_manager.copy_to_clipboard()
            return "Contenido copiado al portapapeles."
        
        if "pegar" in text and "portapapeles" in text:
            clipboard_manager.paste_from_clipboard()
            return "Contenido pegado desde portapapeles."
        
        if "limpiar portapapeles" in text:
            clipboard_manager.clear_clipboard()
            return "Portapapeles limpiado."

        # 7. Programar tareas
        match = re.search(r"programar (.+) en (.+)", text)
        if match:
            task = match.group(1).strip()
            time_str = match.group(2).strip()
            scheduler_manager.schedule_task(task, time_str)
            return f"Tarea '{task}' programada para {time_str}"
        
        if "ver tareas" in text:
            tasks = scheduler_manager.get_scheduled_tasks()
            if tasks:
                return f"Tareas programadas:\n{tasks}"
            return "No hay tareas programadas."

        # 8. Email
        match = re.search(r"enviar email a (.+) con asunto (.+)", text)
        if match:
            recipient = match.group(1).strip()
            subject = match.group(2).strip()
            email_manager.send_email(recipient, subject, "")
            return f"Email enviado a {recipient} con asunto: {subject}"

        # 9. Archivos y carpetas
        if "crear carpeta" in text:
            match = re.search(r"crear carpeta ['\"]?(.+?)['\"]?$", text)
            if match:
                folder_name = match.group(1).strip()
                os.makedirs(folder_name, exist_ok=True)
                return f"Carpeta '{folder_name}' creada."
            return "Por favor especifica el nombre de la carpeta."
        
        if "buscar archivo" in text:
            match = re.search(r"buscar archivo ['\"]?(.+?)['\"]?$", text)
            if match:
                filename = match.group(1).strip()
                results = smart_search.search_files(filename)
                if results:
                    return f"Archivos encontrados:\n{results}"
                return f"No se encontraron archivos con '{filename}'."
            return "Por favor especifica el nombre del archivo."

        # 10. Configuración IA
        if "configurar ia" in text:
            match = re.search(r"configurar ia (url|key|modelo) ['\"]?(.+?)['\"]?$", text)
            if match:
                param_type = match.group(1).strip()
                value = match.group(2).strip()
                
                if param_type == "url":
                    llm_manager.configure(api_key="", base_url=value)
                    return f"URL de IA actualizada a: {value}"
                elif param_type == "key":
                    llm_manager.configure(api_key=value)
                    return "API Key de IA actualizada."
                elif param_type == "modelo":
                    llm_manager.configure(api_key="", model=value)
                    return f"Modelo de IA actualizado a: {value}"

        if "listar modelos ia" in text:
            return llm_manager.list_models()

        # 11. Fallback a IA (si está configurada)
        # Si ningún regex coincide, le preguntamos al LLM
        response = llm_manager.process_query(text, context="El usuario está usando Automata Core.")
        if "Falta configurar la API Key" not in response:
            return f"IA: {response}"

        return "Comando no reconocido. Para usar IA gratis, obtén una key en OpenRouter y escribe: 'configurar ia key TU_CLAVE'"

    def get_camera_manager(self) -> CameraManager:
        """Obtiene el gestor de cámara."""
        return self.camera_manager
    
    def get_audio_manager(self) -> AudioManager:
        """Obtiene el gestor de audio."""
        return self.audio_manager
    
    def get_gesture_manager(self) -> GestureManager:
        """Obtiene el gestor de gestos."""
        return self.gesture_manager

interpreter = CommandInterpreter()