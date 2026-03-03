"""
Main Window - Automata Core (Versión Rediseñada - Professional Dashboard)

Interfaz gráfica modernizada con navegación lateral, chat mejorado y tarjetas de estado.
"""

import flet as ft
import threading
import os
import webbrowser
import json
import PyPDF2
import docx
import pyperclip
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Optional, Callable
from ..core.llm_service import llm_service
from ..core.config_manager import config_manager

from ..nlp.interpreter import interpreter
from ..utils.logger import logger
from ..core.system_manager import system_manager

# Importar vistas y componentes
from .workflow_view import get_workflow_view
from .camera_controls_view import get_camera_controls_view
from .components import ChatBubble, StatusCard


# --- Servidor de Gestos (Mantenido igual por compatibilidad) ---
_gesture_callback: Optional[Callable[[str], None]] = None
_qr_callback: Optional[Callable[[str], None]] = None
_gesture_server: Optional[HTTPServer] = None

class _GestureRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/", "/camera"):
            self.send_response(404)
            self.end_headers()
            return
        try:
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            camera_path = os.path.join(base_dir, "assets", "camera.html")
            with open(camera_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except Exception as ex:
            logger.error(f"Error sirviendo camera.html: {ex}")
            self.send_response(500)
            self.end_headers()

    def do_POST(self):
        global _gesture_callback, _qr_callback
        
        if self.path == "/gesture":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length or 0)
            try:
                data = json.loads(raw.decode("utf-8"))
                gesture = data.get("gesture")
                if _gesture_callback and gesture:
                    _gesture_callback(str(gesture))
            except Exception:
                pass
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status": "ok"}')

        elif self.path == "/qr":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length or 0)
            try:
                data = json.loads(raw.decode("utf-8"))
                qr_data = data.get("qr_data")
                if _qr_callback and qr_data:
                    _qr_callback(str(qr_data))
            except Exception:
                pass
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status": "ok"}')
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return

def _start_gesture_server(gesture_callback, qr_callback, host="127.0.0.1", port=8765):
    global _gesture_callback, _qr_callback, _gesture_server
    if _gesture_server: return
    _gesture_callback = gesture_callback
    _qr_callback = qr_callback
    try:
        server = HTTPServer((host, port), _GestureRequestHandler)
        _gesture_server = server
        threading.Thread(target=server.serve_forever, daemon=True).start()
        logger.info(f"Servidor de gestos/QR HTML escuchando en http://{host}:{port}/")
    except Exception as ex:
        logger.error(f"Error iniciando servidor gestos: {ex}")


class AutomataApp:
    """Aplicación principal de Automata Core con diseño Dashboard."""
    
    def __init__(self):
        self.page: Optional[ft.Page] = None
        
        # Controles principales
        self.rail: Optional[ft.NavigationRail] = None
        self.content_area: Optional[ft.Container] = None
        
        # Vistas
        self.chat_view_container: Optional[ft.Container] = None
        self.workflow_view_container: Optional[ft.Container] = None
        self.vision_view_container: Optional[ft.Container] = None
        self.settings_view_container: Optional[ft.Container] = None
        
        # Componentes de Chat
        self.log_list: Optional[ft.ListView] = None
        self.cmd_input: Optional[ft.TextField] = None
        self.mic_button: Optional[ft.IconButton] = None
        
        # Estado
        self.last_qr_content: str = ""
        self.camera_auto_opened: bool = False
        self.camera_opened_on_gesture: bool = False
        
        # File Picker
        self.file_picker: Optional[ft.FilePicker] = None
        
        # Tarjetas de estado (Status Cards)
        self.gesture_card: Optional[StatusCard] = None
        self.qr_card: Optional[StatusCard] = None
        
    def main(self, page: ft.Page):
        self.page = page
        
        # File Picker para PDFs
        self.file_picker = ft.FilePicker()
        self.file_picker.on_result = self._on_file_picked
        page.overlay.append(self.file_picker)
        
        # Configuración del Tema (Recomendación Técnica 1)
        page.title = "Automata Core - Dashboard"
        page.theme_mode = ft.ThemeMode.DARK
        page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO) # Color semilla profesional
        page.window_width = 1200
        page.window_height = 850
        page.padding = 0 # Padding controlado por contenedores internos
        
        self._build_ui()
        
        # Conectar UI con Intérprete para comandos de visión
        interpreter.on_vision_command = self._on_vision_command_ui
        
        # Iniciar servidor gestos
        _start_gesture_server(self._on_gesture_http, self._on_qr_http)
        
        # Bienvenida
        self._log_message("¡Bienvenido a Automata Core!", sender="system")
        self._log_message("Sistema inicializado correctamente. Selecciona una opción del menú lateral.", sender="bot")
        
        logger.info("Interfaz gráfica Dashboard inicializada")

    def _build_ui(self):
        # 1. Navigation Rail (Barra lateral)
        self.rail = ft.NavigationRail(
            selected_index=0,
            label_type=ft.NavigationRailLabelType.ALL,
            min_width=80,
            min_extended_width=200,
            group_alignment=-0.9,
            destinations=[
                ft.NavigationRailDestination(
                    icon=ft.Icons.CHAT_BUBBLE_OUTLINE, 
                    selected_icon=ft.Icons.CHAT_BUBBLE, 
                    label="Chat",
                    padding=ft.padding.symmetric(vertical=15) # Más espacio vertical
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.SCHEMA_OUTLINED, 
                    selected_icon=ft.Icons.SCHEMA, 
                    label="Workflows",
                    padding=ft.padding.symmetric(vertical=15)
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.CAMERA_ALT_OUTLINED, 
                    selected_icon=ft.Icons.CAMERA_ALT, 
                    label="Visión",
                    padding=ft.padding.symmetric(vertical=15)
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.SETTINGS_OUTLINED, 
                    selected_icon=ft.Icons.SETTINGS, 
                    label="Ajustes",
                    padding=ft.padding.symmetric(vertical=15)
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.LOGOUT, 
                    label="Cerrar Sesión",
                    padding=ft.padding.symmetric(vertical=15)
                ),
            ],
            on_change=self._on_nav_change,
            bgcolor=ft.Colors.GREY_900,
        )

        # 2. Vistas
        self.chat_view_container = self._build_chat_view()
        self.settings_view_container = self._build_settings_view()
        # Cargar vistas diferidas o al inicio
        self.workflow_view_container = get_workflow_view(self.page, self._process_command_wrapper)
        
        # CameraControlsView devuelve (Container, Instance)
        self.vision_view_container, self.camera_view_instance = get_camera_controls_view(self.page, self._process_command_wrapper)

        # 3. Área de contenido principal
        self.content_area = ft.Container(
            content=self.chat_view_container, # Vista por defecto
            expand=True,
            padding=20,
        )

        # 4. Layout Principal
        self.page.add(
            ft.Row(
                [
                    self.rail,
                    ft.VerticalDivider(width=1, color=ft.Colors.GREY_800),
                    self.content_area,
                ],
                expand=True,
                spacing=0,
            )
        )

    def _build_chat_view(self) -> ft.Container:
        """Construye la vista de Chat con estilo moderno."""
        
        # Lista de mensajes (Burbujas)
        self.log_list = ft.ListView(
            expand=True,
            spacing=12,
            padding=20,
            auto_scroll=True,
        )
        
        # Tarjetas de estado flotantes (parte superior del chat)
        self.gesture_card = StatusCard(title="Gestos", icon=ft.Icons.WAVING_HAND, value="Esperando...")
        self.qr_card = StatusCard(title="Escáner QR", icon=ft.Icons.QR_CODE_SCANNER, value="Inactivo")
        
        status_row = ft.Row(
            [self.gesture_card, self.qr_card],
            alignment=ft.MainAxisAlignment.END,
            spacing=10
        )

        # Input Area
        self.cmd_input = ft.TextField(
            hint_text="Escribe un comando o usa voz...",
            expand=True,
            border_radius=25,
            filled=True,
            bgcolor=ft.Colors.GREY_800,
            border_color=ft.Colors.TRANSPARENT,
            content_padding=ft.padding.symmetric(horizontal=20, vertical=15),
            on_submit=self._on_command_submit,
        )
        
        self.mic_button = ft.IconButton(
            icon=ft.Icons.MIC,
            icon_color=ft.Colors.PRIMARY,
            bgcolor=ft.Colors.GREY_800,
            tooltip="Activar Voz",
            on_click=self._on_mic_click,
            width=50, height=50,
        )
        
        # Botón para subir archivos (PDF, DOCX, TXT, JPG, PNG)
        add_button = ft.IconButton(
            icon=ft.Icons.ADD_CIRCLE_OUTLINE,
            icon_color=ft.Colors.GREY_400,
            tooltip="Adjuntar archivo (PDF, DOCX, TXT, Imágenes)",
            on_click=lambda _: self.file_picker.pick_files(
                allow_multiple=False,
                allowed_extensions=["pdf", "docx", "txt", "jpg", "jpeg", "png"]
            ),
            width=50, height=50,
        )
        
        send_button = ft.IconButton(
            icon=ft.Icons.SEND_ROUNDED,
            icon_color=ft.Colors.PRIMARY,
            tooltip="Enviar",
            on_click=self._on_send_click,
            width=50, height=50,
        )

        input_container = ft.Container(
            content=ft.Row(
                [add_button, self.cmd_input, self.mic_button, send_button],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            padding=ft.padding.only(top=10, bottom=10),
        )

        return ft.Container(
            content=ft.Column(
                [
                    status_row,
                    ft.Divider(height=1, color=ft.Colors.GREY_800),
                    self.log_list,
                    ft.Divider(height=1, color=ft.Colors.GREY_800),
                    input_container
                ],
                expand=True
            ),
            expand=True
        )

    def _build_settings_view(self) -> ft.Container:
        """Construye la vista de Ajustes."""
        
        # Obtener claves actuales desde ConfigManager (o variables de entorno como fallback)
        gemini_key = config_manager.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY", "")
        groq_key = config_manager.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY", "")
        
        # Si llm_service ya tiene una key en memoria, usar esa
        if llm_service.provider == 'gemini' and llm_service.client:
             pass
        
        def create_api_field(label, current_value, env_var_name):
            txt_field = ft.TextField(
                label=label, 
                value=current_value, 
                password=True, 
                can_reveal_password=True,
                expand=True,
                read_only=True
            )
            
            def on_edit_click(e):
                txt_field.read_only = False
                txt_field.focus()
                txt_field.update()
                
            def on_save_click(e):
                new_key = txt_field.value.strip()
                if not new_key: return
                
                # Actualizar servicio
                success = False
                if "Gemini" in label:
                    success = llm_service.initialize_gemini(new_key)
                    provider = "Gemini"
                    if success: config_manager.set("GEMINI_API_KEY", new_key)
                else:
                    success = llm_service.initialize_groq(new_key)
                    provider = "Groq"
                    if success: config_manager.set("GROQ_API_KEY", new_key)
                
                if success:
                    txt_field.read_only = True
                    txt_field.update()
                    self.page.show_snack_bar(ft.SnackBar(ft.Text(f"✅ API Key de {provider} guardada correctamente")))
                    # Actualizar variable de entorno en memoria para esta sesión
                    os.environ[env_var_name] = new_key
                else:
                    self.page.show_snack_bar(ft.SnackBar(ft.Text(f"❌ Error al validar API Key de {provider}")))

            def on_copy_click(e):
                pyperclip.copy(txt_field.value)
                self.page.show_snack_bar(ft.SnackBar(ft.Text("Clave copiada al portapapeles")))

            return ft.Container(
                content=ft.Row([
                    txt_field,
                    ft.IconButton(ft.Icons.EDIT, tooltip="Editar", on_click=on_edit_click),
                    ft.IconButton(ft.Icons.SAVE, tooltip="Guardar", on_click=on_save_click),
                    ft.IconButton(ft.Icons.COPY, tooltip="Copiar", on_click=on_copy_click),
                ]),
                padding=10,
                bgcolor=ft.Colors.GREY_900,
                border_radius=10
            )

        return ft.Container(
            content=ft.Column([
                ft.Text("Ajustes del Sistema", size=24, weight=ft.FontWeight.BOLD),
                ft.Divider(),
                ft.Text("Configuración de IA (LLM)", size=18, weight=ft.FontWeight.W_500),
                ft.Text("Gestiona tus claves API para el análisis de documentos y chat inteligente.", size=14, color=ft.Colors.GREY_400),
                
                ft.Container(height=20),
                create_api_field("Google Gemini API Key", gemini_key, "GEMINI_API_KEY"),
                ft.Container(height=10),
                create_api_field("Groq API Key", groq_key, "GROQ_API_KEY"),
                
                ft.Container(height=30),
                ft.Text("Enlaces útiles:", size=16),
                ft.Text(
                    spans=[
                        ft.TextSpan("• Obtener Gemini Key (No EU): "),
                        ft.TextSpan("https://aistudio.google.com/app/apikey", 
                                   style=ft.TextStyle(color=ft.Colors.BLUE_400, decoration=ft.TextDecoration.UNDERLINE),
                                   url="https://aistudio.google.com/app/apikey"),
                    ]
                ),
                ft.Text(
                    spans=[
                        ft.TextSpan("• Obtener Groq Key (Recomendado EU): "),
                        ft.TextSpan("https://console.groq.com/keys", 
                                   style=ft.TextStyle(color=ft.Colors.BLUE_400, decoration=ft.TextDecoration.UNDERLINE),
                                   url="https://console.groq.com/keys"),
                    ]
                ),

            ], scroll=ft.ScrollMode.AUTO),
            padding=30,
            expand=True
        )

    def _on_nav_change(self, e):
        """Maneja el cambio de navegación."""
        idx = e.control.selected_index
        
        # Logout
        if idx == 4:
            self._show_logout_dialog()
            # Restaurar selección anterior mientras se confirma
            # Para evitar que se quede seleccionado "Cerrar Sesión" si cancela
            e.control.selected_index = 0 # O volver al anterior
            e.control.update()
            return

        if idx == 0:
            self.content_area.content = self.chat_view_container
        elif idx == 1:
            self.content_area.content = self.workflow_view_container
        elif idx == 2:
            self.content_area.content = self.vision_view_container
        elif idx == 3:
            self.content_area.content = self.settings_view_container
        
        self.content_area.update()

    def _show_logout_dialog(self):
        """Muestra un diálogo de confirmación para cerrar sesión con animación."""
        
        def close_dlg(e):
            self.page.dialog.open = False
            self.page.update()
            
        def confirm_logout(e):
            # Animación de cierre gradual
            self.page.dialog.open = False
            self.page.update()
            
            # Fade out del contenido principal
            self.page.clean()
            self.page.add(
                ft.Container(
                    content=ft.Column([
                        ft.ProgressRing(),
                        ft.Text("Cerrando sesión...", size=20)
                    ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    alignment=ft.alignment.center,
                    expand=True
                )
            )
            self.page.update()
            
            # Simular proceso de cierre y salir
            import time
            threading.Timer(1.5, self.page.window_close).start()

        self.page.dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("¿Cerrar Sesión?"),
            content=ft.Text("¿Estás seguro de que quieres salir de la aplicación?"),
            actions=[
                ft.TextButton("Cancelar", on_click=close_dlg),
                ft.ElevatedButton("Cerrar Sesión", on_click=confirm_logout, bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.dialog.open = True
        self.page.update()
    
    # --- Manejador de eventos de visión desde NLP ---
    def _on_vision_command_ui(self, action: str):
        """Recibe comandos de visión desde el intérprete (ej: 'iniciar cámara')."""
        
        # 1. Cambiar a pestaña de Visión (siempre, para feedback visual)
        if self.rail and self.rail.selected_index != 2:
            self.rail.selected_index = 2
            self.rail.update()
            e = ft.ControlEvent(target="rail", name="change", data="2", control=self.rail, page=self.page)
            self._on_nav_change(e)
            
        # 2. Acceder a CameraControlsView
        # En Flet no es fácil acceder a los hijos de un contenedor si no guardamos referencia.
        # Pero vision_view_container tiene el contenido.
        if self.vision_view_container and self.vision_view_container.content:
            # El contenido es el ResponsiveRow devuelto por build()
            # Necesitamos la instancia de la clase CameraControlsView.
            # Como get_camera_controls_view devuelve un Container, no tenemos la instancia fácilmente.
            
            # SOLUCIÓN: Usar un Singleton o variable global para CameraControlsView
            # O mejor, inyectar la instancia en AutomataApp.
            
            # Por ahora, usaremos un truco: buscar la instancia en globals si es posible,
            # o confiar en que CameraControlsView se suscribe a eventos.
            pass
            
        # Plan B: Usar eventos globales (si tuviéramos un EventBus).
        # Plan C (Rápido): Modificar get_camera_controls_view para devolver la instancia también.
        
        # Vamos a usar la instancia global singleton si existiera, pero como no existe,
        # vamos a modificar main_window para guardar la referencia al crear la vista.
        
        if hasattr(self, 'camera_view_instance') and self.camera_view_instance:
             if action == 'start_camera':
                 self.camera_view_instance.start_camera_public()
             elif action == 'stop_camera':
                 self.camera_view_instance.stop_camera_public()

    def _process_command_wrapper(self, command: str):
        """Wrapper para llamar a _process_command desde otras vistas."""
        self._process_command(command)

    def _log_message(self, message: str, sender: str = "bot", image_path: str = None):
        """Agrega un mensaje al chat usando ChatBubble."""
        
        # Crear burbuja base
        bubble = ChatBubble(message, sender=sender)
        
        # Si hay imagen, necesitamos inyectarla en la burbuja
        if image_path:
            try:
                # 1. Crear el control de imagen
                img_control = ft.Container(
                    content=ft.Image(
                        src=image_path,
                        width=250,
                        height=180,
                        fit=ft.ImageFit.CONTAIN,
                        border_radius=8,
                    ),
                    padding=ft.padding.only(bottom=8),
                    on_click=lambda _: os.startfile(image_path) if os.name == 'nt' else None,
                    tooltip="Clic para abrir original",
                    alignment=ft.alignment.center_left
                )
                
                # 2. Acceder al contenedor interno de la burbuja (ChatBubble es un Container)
                # Su contenido es un Row -> [Avatar, BubbleContainer] o al revés
                row = bubble.content
                
                # Buscar el BubbleContainer (que tiene bgcolor)
                bubble_container = None
                for control in row.controls:
                    if isinstance(control, ft.Container) and getattr(control, 'bgcolor', None):
                        bubble_container = control
                        break
                
                if bubble_container:
                    # El contenido del BubbleContainer es Markdown o Text
                    # Necesitamos convertirlo en una Columna para añadir la imagen
                    original_content = bubble_container.content
                    
                    # Crear nueva columna con [Imagen, TextoOriginal]
                    new_column = ft.Column(
                        controls=[img_control, original_content],
                        spacing=5,
                        alignment=ft.MainAxisAlignment.START,
                        horizontal_alignment=ft.CrossAxisAlignment.START
                    )
                    
                    # Reemplazar contenido
                    bubble_container.content = new_column
                    
            except Exception as e:
                logger.error(f"Error inyectando imagen en burbuja: {e}")

        self.log_list.controls.append(bubble)
        self.page.update()

    def _delete_message(self, control):
        if control in self.log_list.controls:
            self.log_list.controls.remove(control)
            self.page.update()

    def _on_command_submit(self, e):
        text = self.cmd_input.value
        # Limpiar inmediatamente para evitar problemas de UI
        self.cmd_input.value = ""
        self.page.update()
        
        if text:
            self._process_command(text)

    def _on_send_click(self, e):
        text = self.cmd_input.value
        self.cmd_input.value = ""
        self.page.update()
        
        if text:
            self._process_command(text)

    def _on_mic_click(self, e):
        self._log_message("Escuchando... Di 'detener voz' para parar.", sender="system")
        if interpreter.interfaces.voice:
            # Feedback visual
            self.mic_button.icon_color = ft.Colors.RED
            self.mic_button.update()
            
            interpreter.interfaces.voice.start_continuous_listening(callback=self._on_voice_recognized)

    def _on_voice_recognized(self, text: str):
        if not text or not text.strip(): return
        
        # Detectar comandos de parada (incluyendo 'detener voz')
        text_lower = text.lower()
        is_stop = any(kw in text_lower for kw in ['detener voz', 'parar voz', 'detener', 'parar'])
        
        if is_stop:
            self.mic_button.icon_color = ft.Colors.PRIMARY
            self.mic_button.update()
            # Opcional: Detener escucha explícitamente si se detecta aquí
            # interpreter.interfaces.voice.stop_continuous_listening()
            
        if not is_stop:
            # NO poner el texto en el input para evitar duplicados
            # self.cmd_input.value = text 
            # self.page.update()
            pass
        
        self._process_command(text, is_voice=True)

    def _process_command(self, command: str, is_voice: bool = False):
        if not command or not command.strip(): return
        command = command.strip()
        
        if not is_voice:
            self._log_message(command, sender="user")
        else:
            self._log_message(f"🎤 {command}", sender="user")
            
        # self.cmd_input.value = "" # Ya se limpia en el evento de envío
        # self.page.update()
        
        def process():
            try:
                response = interpreter.process_text(command)
                if response:
                    self._log_message(response, sender="bot")
            except Exception as e:
                logger.error(f"Error: {e}")
                self._log_message(f"Error procesando comando: {str(e)}", sender="system")
        
        threading.Thread(target=process, daemon=True).start()

    def _on_gesture_http(self, gesture: str):
        # Actualizar tarjeta de estado
        if self.gesture_card:
            self.gesture_card.update_status(f"Gesto: {gesture}", active=True)
            
        # Lógica de Navegación por Gestos (Dedos)
        target_index = -1
        
        if gesture == 'one_finger' or gesture == 'pointing':
            # ☝️ 1 Dedo: Ir a Chat
            target_index = 0
            self._log_message("☝️ Gesto: 1 Dedo -> Chat", sender="system")
            
        elif gesture == 'two_fingers':
            # ✌️ 2 Dedos: Ir a Workflows
            target_index = 1
            self._log_message("✌️ Gesto: 2 Dedos -> Workflows", sender="system")
            
        elif gesture == 'three_fingers':
            # 🤟 3 Dedos: Ir a Visión
            target_index = 2
            self._log_message("🤟 Gesto: 3 Dedos -> Visión", sender="system")
            
        elif gesture == 'four_fingers':
            # 🖖 4 Dedos: Ir a Ajustes
            target_index = 3
            self._log_message("🖖 Gesto: 4 Dedos -> Ajustes", sender="system")
            
        elif gesture == 'open_palm' or gesture == 'five_fingers' or gesture == 'hand_open':
            # 🖐️ 5 Dedos (Mano Abierta): Logout
            target_index = 4
            self._log_message("🖐️ Gesto: 5 Dedos -> Cerrar Sesión", sender="system")

        # Ejecutar cambio de navegación si corresponde
        if target_index != -1 and self.rail:
            if self.rail.selected_index != target_index:
                self.rail.selected_index = target_index
                self.rail.update()
                # Simular evento de cambio
                e = ft.ControlEvent(target="rail", name="change", data=str(target_index), control=self.rail, page=self.page)
                self._on_nav_change(e)
            return

        # Otros Gestos de Acción
        if gesture == 'closed_fist' or gesture == 'hand_closed':
            # ✊ Puño Cerrado: Mostrar Ayuda de Gestos
            self._log_message("✊ Gesto: Puño Cerrado -> Ayuda", sender="system")
            self._show_gesture_help_dialog()
            
    def _show_gesture_help_dialog(self):
        """Muestra un diálogo con la lista de gestos disponibles."""
        self.page.dialog = ft.AlertDialog(
            title=ft.Text("Gestos Disponibles"),
            content=ft.Column([
                ft.Text("☝️ 1 Dedo: Ir a Chat"),
                ft.Text("✌️ 2 Dedos: Ir a Workflows"),
                ft.Text("🤟 3 Dedos: Ir a Visión"),
                ft.Text("🖖 4 Dedos: Ir a Ajustes"),
                ft.Text("🖐️ 5 Dedos (Mano Abierta): Cerrar Sesión"),
                ft.Text("✊ Puño Cerrado: Mostrar esta Ayuda"),
            ], height=200),
            actions=[
                ft.TextButton("Entendido", on_click=lambda e: setattr(self.page.dialog, 'open', False) or self.page.update()),
            ],
        )
        self.page.dialog.open = True
        self.page.update()

    def _on_qr_http(self, qr_data: str):
        if qr_data == self.last_qr_content: return
        self.last_qr_content = qr_data
        
        if self.qr_card:
            self.qr_card.update_status(f"Código: {qr_data[:15]}...", active=True)
            
        self._log_message(f"QR Detectado: {qr_data}", sender="system")
        if qr_data.startswith("http"):
             # Opcional: abrir navegador
             pass

    def _on_file_picked(self, e):
        if not e.files: return
        
        file_path = e.files[0].path
        filename = e.files[0].name
        
        self._log_message(f"📂 Archivo adjuntado: {filename}", sender="user")
        
        ext = filename.lower().split('.')[-1]
        
        if ext == 'pdf':
            self._process_file_with_llm(file_path, 'pdf')
        elif ext == 'docx':
            self._process_file_with_llm(file_path, 'docx')
        elif ext == 'txt':
            self._process_file_with_llm(file_path, 'txt')
        elif ext in ['jpg', 'jpeg', 'png']:
            self._log_message(f"📂 Imagen adjuntada: {filename}", sender="user", image_path=file_path)
            self._process_file_with_llm(file_path, 'image')
        else:
            self._log_message("Formato no soportado (solo PDF, DOCX, TXT, Imágenes)", sender="system")

    def _process_file_with_llm(self, path: str, file_type: str):
        # Verificar API Key primero
        if not llm_service.is_initialized:
            self._request_api_key(lambda: self._process_file_with_llm(path, file_type))
            return
            
        def process_background():
            try:
                text = ""
                if file_type == 'pdf':
                    with open(path, 'rb') as f:
                        reader = PyPDF2.PdfReader(f)
                        max_pages = min(len(reader.pages), 10) # Aumentado a 10 páginas
                        for i in range(max_pages):
                            page_text = reader.pages[i].extract_text()
                            if page_text: text += page_text + "\n"
                
                elif file_type == 'docx':
                    doc = docx.Document(path)
                    for para in doc.paragraphs:
                        text += para.text + "\n"
                        
                elif file_type == 'txt':
                    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                        text = f.read()
                        
                elif file_type == 'image':
                    self._log_message(f"📷 Procesando imagen OCR: {os.path.basename(path)}...", sender="system")
                    try:
                        import cv2
                        import pytesseract
                        
                        # Cargar imagen
                        img = cv2.imread(path)
                        if img is None:
                            raise Exception("No se pudo cargar la imagen")
                            
                        # Preprocesamiento para OCR (Igual que en CameraManager)
                        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                        thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                                      cv2.THRESH_BINARY, 11, 2)
                        
                        # Configurar Tesseract si es necesario
                        tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
                        if os.path.exists(tesseract_cmd):
                            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
                            
                        # Ejecutar OCR
                        text = pytesseract.image_to_string(thresh, lang='spa+eng', config='--psm 3')
                        
                        if not text.strip():
                            # Intento 2: Sin thresholding (imagen original)
                            text = pytesseract.image_to_string(gray, lang='spa+eng', config='--psm 3')
                            
                        self._log_message(f"📝 Texto extraído ({len(text)} caracteres)", sender="system")
                        
                    except ImportError:
                        self._log_message("Error: Librerías de visión no instaladas (cv2/pytesseract)", sender="system")
                        return
                
                if not text.strip():
                    self._log_message("El archivo parece estar vacío o no contiene texto extraíble.", sender="system")
                    return

                # Limitar texto para evitar tokens excesivos si es muy largo
                if len(text) > 20000:
                    text = text[:20000] + "... [truncado]"
                
                self._log_message(f"🤖 Analizando documento con IA ({len(text)} caracteres)...", sender="system")
                
                summary = llm_service.summarize_text(text, 
                    "Eres un asistente experto. Resume el siguiente documento y explica sus puntos clave de manera clara:")
                
                self._log_message(summary, sender="bot")
                
            except Exception as e:
                logger.error(f"Error procesando archivo {file_type}: {e}")
                self._log_message(f"Error al procesar archivo: {str(e)}", sender="system")
        
        threading.Thread(target=process_background, daemon=True).start()

    def _request_api_key(self, on_success: Callable):
        """Muestra un diálogo para pedir la API Key (Gemini o Groq)."""
        def close_dlg(e):
            self.page.dialog.open = False
            self.page.update()
            
        def save_key(e):
            key = key_field.value
            if not key:
                key_field.error_text = "La clave no puede estar vacía"
                key_field.update()
                return

            # Intentar inicializar con Groq primero (si empieza por 'gsk_') o Gemini
            if key.startswith("gsk_"):
                success = llm_service.initialize_groq(key)
                provider = "Groq"
            else:
                success = llm_service.initialize_gemini(key)
                provider = "Gemini"
                
            if success:
                close_dlg(e)
                self._log_message(f"✅ API Key de {provider} configurada correctamente.", sender="system")
                if on_success: on_success()
            else:
                key_field.error_text = "Clave inválida o error de conexión"
                key_field.update()

        key_field = ft.TextField(label="API Key (Gemini o Groq)", password=True, can_reveal_password=True)
        
        self.page.dialog = ft.AlertDialog(
            title=ft.Text("Configuración de IA"),
            content=ft.Column([
                ft.Text("Para analizar documentos, necesitas una API Key."),
                ft.Text("Opciones gratuitas disponibles:"),
                ft.Text(
                    spans=[
                        ft.TextSpan("1. Google Gemini (No disponible en EU): "),
                        ft.TextSpan(
                            "Obtener Key",
                            ft.TextStyle(color=ft.Colors.BLUE_400, decoration=ft.TextDecoration.UNDERLINE),
                            url="https://aistudio.google.com/app/apikey"
                        ),
                    ],
                    size=12,
                ),
                ft.Text(
                    spans=[
                        ft.TextSpan("2. Groq (Funciona en España, muy rápido): "),
                        ft.TextSpan(
                            "Obtener Key",
                            ft.TextStyle(color=ft.Colors.BLUE_400, decoration=ft.TextDecoration.UNDERLINE),
                            url="https://console.groq.com/keys"
                        ),
                    ],
                    size=12,
                ),
                ft.Divider(),
                key_field
            ], height=220),
            actions=[
                ft.TextButton("Cancelar", on_click=close_dlg),
                ft.TextButton("Guardar", on_click=save_key),
            ],
        )
        self.page.dialog.open = True
        self.page.update()

    def _process_pdf(self, path: str):
        # DEPRECATED: Reemplazado por _process_file_with_llm
        pass

    def run(self):
        ft.app(target=self.main, assets_dir="assets")

def main():
    app = AutomataApp()
    app.run()

if __name__ == "__main__":
    main()
