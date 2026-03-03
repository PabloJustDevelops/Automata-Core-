"""
Vista de cámara, voz y controles avanzados para Automata.
"""
import flet as ft
import cv2
import numpy as np
import webbrowser
from typing import Optional, Callable, Any
from datetime import datetime
import time

from ..core.camera_manager import CameraManager
from ..core.audio_manager import AudioManager
from ..core.gesture_manager import GestureManager
from ..utils.logger import logger

class CameraControlsView:
    """Vista de controles de cámara y audio."""
    
    def __init__(self, page: ft.Page, execute_command: Callable[[str], None]):
        self.page = page
        self.execute_command = execute_command
        self.camera_manager: Optional[CameraManager] = None
        self.audio_manager: Optional[AudioManager] = None
        self.gesture_manager: Optional[GestureManager] = None
        
        self.is_camera_running = False
        self.is_voice_listening = False
        self.is_gestures_active = False
        
        # Controles UI
        self.camera_image = None
        self.status_chip = None
        self.qr_list = None
        self.ocr_list = None
        self.voice_indicator = None
        self.gesture_indicator = None
        
    def build(self) -> ft.Container:
        """Construye la vista de controles."""
        # Obtener managers del intérprete
        from ..nlp.interpreter import interpreter
        
        # En la nueva implementación de MultimodalInterpreter, los managers están dentro de 'interfaces'
        if hasattr(interpreter, 'interfaces'):
            self.camera_manager = interpreter.interfaces.vision
            self.audio_manager = interpreter.interfaces.voice
            self.gesture_manager = interpreter.interfaces.gesture
        else:
            # Fallback para compatibilidad si la estructura es diferente
            self.camera_manager = getattr(interpreter, 'camera_manager', None)
            self.audio_manager = getattr(interpreter, 'audio_manager', None)
            self.gesture_manager = getattr(interpreter, 'gesture_manager', None)
        
        self._setup_callbacks()
        
        # --- Sección Cámara ---
        self.camera_image = ft.Image(
            src=self._get_placeholder_image(),
            width=640,
            height=480,
            fit="contain",
            gapless_playback=True,
            border_radius=12,
        )
        
        self.status_chip = ft.Chip(
            label=ft.Text("Cámara Inactiva"),
            bgcolor=ft.Colors.GREY_800,
            leading=ft.Icon(ft.Icons.VIDEOCAM_OFF, size=16),
        )

        camera_controls = ft.Row([
            ft.IconButton(
                icon=ft.Icons.POWER_SETTINGS_NEW,
                tooltip="Iniciar/Detener Cámara",
                icon_color=ft.Colors.GREEN_400 if not self.is_camera_running else ft.Colors.RED_400,
                on_click=lambda _: self._toggle_camera(),
                style=ft.ButtonStyle(bgcolor=ft.Colors.GREY_800, shape=ft.CircleBorder())
            ),
            ft.IconButton(
                icon=ft.Icons.CLEANING_SERVICES,
                tooltip="Limpiar Detecciones",
                on_click=lambda _: self._clear_detections(),
                style=ft.ButtonStyle(bgcolor=ft.Colors.GREY_800, shape=ft.CircleBorder())
            ),
        ])

        camera_section = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Text("Monitor de Visión", size=18, weight=ft.FontWeight.BOLD),
                    self.status_chip
                ], alignment="spaceBetween", vertical_alignment="center"),
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                ft.Container(
                    content=self.camera_image,
                    # alignment=ft.alignment.center, # Eliminado por causar error en algunas versiones
                    bgcolor=ft.Colors.BLACK,
                    border_radius=12,
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                ),
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                camera_controls
            ]),
            padding=20,
            bgcolor=ft.Colors.GREY_900,
            border_radius=16,
            expand=True,
            col={"md": 12, "lg": 8} # Responsive grid
        )

        # --- Panel Lateral (Detecciones y Controles Extra) ---
        self.qr_list = ft.Column(spacing=5, scroll=ft.ScrollMode.AUTO, height=150)
        self.ocr_list = ft.Column(spacing=5, scroll=ft.ScrollMode.AUTO, height=150)
        
        detections_panel = ft.Container(
            content=ft.Column([
                ft.Text("Detecciones en vivo", weight=ft.FontWeight.BOLD),
                ft.Tabs(
                    selected_index=0,
                    animation_duration=300,
                    tabs=[
                        ft.Tab(
                            text="QR Codes",
                            icon=ft.Icons.QR_CODE,
                            content=ft.Container(content=self.qr_list, padding=10)
                        ),
                        ft.Tab(
                            text="Texto OCR",
                            icon=ft.Icons.TEXT_FIELDS,
                            content=ft.Container(content=self.ocr_list, padding=10)
                        ),
                    ],
                    expand=True,
                )
            ]),
            padding=15,
            bgcolor=ft.Colors.GREY_900,
            border_radius=16,
            height=300,
        )

        # --- Controles de Audio y Gestos ---
        self.voice_indicator = ft.Icon(ft.Icons.MIC_OFF, color=ft.Colors.GREY_500)
        self.gesture_indicator = ft.Icon(ft.Icons.DO_NOT_TOUCH, color=ft.Colors.GREY_500)

        toggles_panel = ft.Container(
            content=ft.Column([
                ft.Text("Sensores Activos", weight=ft.FontWeight.BOLD),
                ft.ListTile(
                    leading=self.voice_indicator,
                    title=ft.Text("Comandos de Voz"),
                    subtitle=ft.Text("Control por micrófono"),
                    trailing=ft.Switch(
                        value=False, 
                        on_change=lambda e: self._toggle_voice(e.control.value)
                    )
                ),
                ft.ListTile(
                    leading=self.gesture_indicator,
                    title=ft.Text("Control Gestual"),
                    subtitle=ft.Text("Mano alzada/Puño"),
                    trailing=ft.Switch(
                        value=False, 
                        on_change=lambda e: self._toggle_gestures(e.control.value)
                    )
                ),
                ft.ElevatedButton(
                    "Ver Lista de Gestos", 
                    icon=ft.Icons.HELP_OUTLINE,
                    on_click=lambda _: self._show_gesture_list(),
                    width=200
                )
            ]),
            padding=15,
            bgcolor=ft.Colors.GREY_900,
            border_radius=16,
        )

        sidebar = ft.Column([
            detections_panel,
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            toggles_panel
        ], col={"md": 12, "lg": 4}, spacing=20)

        # Layout Principal (Responsive Row)
        self._start_sync_loop()
        return ft.Container(
            content=ft.ResponsiveRow([
                camera_section,
                sidebar
            ]),
            padding=20,
            expand=True
        )

    # --- Callbacks y Lógica (Adaptados) ---

    def _setup_callbacks(self):
        # Visión (Cámara)
        if self.camera_manager:
            if hasattr(self.camera_manager, 'add_detection_callback'):
                 self.camera_manager.add_detection_callback(self._on_camera_event)
            elif hasattr(self.camera_manager, 'add_callback'):
                 self.camera_manager.add_callback(self._on_camera_event)
            
        # Audio
        if self.audio_manager:
            if hasattr(self.audio_manager, 'add_callback'):
                self.audio_manager.add_callback(self._on_audio_event)
            elif hasattr(self.audio_manager, 'on_speech_recognized'):
                # Enlazar callback de reconocimiento directamente
                original_callback = self.audio_manager.on_speech_recognized
                def wrapper(text):
                    if original_callback: original_callback(text)
                    self._on_audio_event({'type': 'voice_command', 'data': {'text': text}})
                self.audio_manager.on_speech_recognized = wrapper

        # Gestos
        if self.gesture_manager:
            if hasattr(self.gesture_manager, 'add_gesture_callback'):
                self.gesture_manager.add_gesture_callback(self._on_gesture_event)
            elif hasattr(self.gesture_manager, 'add_callback'):
                self.gesture_manager.add_callback(self._on_gesture_event)
    
    def _on_camera_event(self, type_or_event: str, data: Any = None):
        try:
            # Adaptador para diferentes firmas de callbacks
            event_type = type_or_event
            event_data = data
            
            # Si viene como dict (antiguo)
            if isinstance(type_or_event, dict):
                event_type = type_or_event.get('type')
                event_data = type_or_event.get('data')
            
            if event_type == 'qr' or event_type == 'qr_detected': 
                self._add_qr_code(event_data)
            elif event_type == 'ocr' or event_type == 'ocr_detected': 
                self._add_ocr_text(event_data)
            
            # Evitar actualización duplicada si ya se hace en el loop principal
            # if self.camera_manager and self.is_camera_running:
            #    frame = self.camera_manager.get_frame()
            #    if frame is not None: self._update_camera_image(frame)
        except Exception: pass
    
    def _on_audio_event(self, event: dict):
        if event.get('type') == 'voice_command': 
            data = event.get('data', {})
            if 'text' in data:
                # Texto reconocido
                pass
            else:
                self._handle_voice_command(data)
    
    def _on_gesture_event(self, event: Any):
        # Evento puede ser dict o GestureEvent object
        gesture_data = {}
        if hasattr(event, 'gesture_type'):
            # Es un objeto GestureEvent
            gesture_data = {
                'gesture': event.gesture_type.value if hasattr(event.gesture_type, 'value') else str(event.gesture_type),
                'confidence': event.confidence
            }
        elif isinstance(event, dict):
            if event.get('type') == 'gesture_detected':
                gesture_data = event.get('data', {})
            else:
                gesture_data = event
                
        self._handle_gesture(gesture_data)

    def _handle_voice_command(self, command_data: dict):
        action = command_data.get('action')
        if action == 'start_camera' and not self.is_camera_running: self._toggle_camera()
        elif action == 'stop_camera' and self.is_camera_running: self._toggle_camera()

    def _handle_gesture(self, gesture_data: dict):
        gesture = gesture_data.get('gesture')
        confidence = gesture_data.get('confidence', 0)
        
        # Ignorar gestos de baja confianza
        if confidence < 0.6: return
        
        # Evitar ejecutar gestos muy seguido
        current_time = time.time()
        if not hasattr(self, '_last_gesture_time'):
            self._last_gesture_time = 0
        
        # Cooldown de 2 segundos entre acciones
        if current_time - self._last_gesture_time < 2.0:
            return
            
        action_triggered = False
        
        # Mapeo de gestos a acciones (Actualizado)
        if gesture == 'one_finger' or gesture == 'pointing':
            # ☝️ 1 Dedo: Chat
            self.page.show_snack_bar(ft.SnackBar(ft.Text("☝️ Navegando a Chat...")))
            self._navigate_to_index(0)
            action_triggered = True

        elif gesture == 'two_fingers':
            # ✌️ 2 Dedos: Workflows
            self.page.show_snack_bar(ft.SnackBar(ft.Text("✌️ Navegando a Workflows...")))
            self._navigate_to_index(1)
            action_triggered = True

        elif gesture == 'three_fingers':
            # 🤟 3 Dedos: Visión (Ya estamos aquí, pero feedback visual)
            self.page.show_snack_bar(ft.SnackBar(ft.Text("🤟 Ya estás en Visión")))
            self._navigate_to_index(2)
            action_triggered = True

        elif gesture == 'four_fingers':
            # 🖖 4 Dedos: Ajustes
            self.page.show_snack_bar(ft.SnackBar(ft.Text("🖖 Navegando a Ajustes...")))
            self._navigate_to_index(3)
            action_triggered = True

        elif gesture == 'open_palm' or gesture == 'five_fingers' or gesture == 'hand_open':
            # 🖐️ 5 Dedos: Logout
            self.page.show_snack_bar(ft.SnackBar(ft.Text("🖐️ Cerrando sesión...")))
            self._navigate_to_index(4)
            action_triggered = True

        elif gesture == 'closed_fist' or gesture == 'hand_closed':
            # ✊ Puño Cerrado: Mostrar Ayuda
            self._show_gesture_list()
            action_triggered = True
            
        if action_triggered:
            self._last_gesture_time = current_time

    def _navigate_to_index(self, index: int):
        """Intenta navegar cambiando el índice del NavigationRail principal."""
        try:
            # Buscar el NavigationRail en la estructura de la página
            # Estructura esperada: Page -> Row -> [NavigationRail, VerticalDivider, Container]
            if not self.page.controls: return
            
            main_row = self.page.controls[0]
            if isinstance(main_row, ft.Row) and len(main_row.controls) > 0:
                rail = main_row.controls[0]
                if isinstance(rail, ft.NavigationRail):
                    if rail.selected_index != index:
                        rail.selected_index = index
                        rail.update()
                        # Disparar evento de cambio manualmente
                        if rail.on_change:
                            e = ft.ControlEvent(target="rail", name="change", data=str(index), control=rail, page=self.page)
                            rail.on_change(e)
        except Exception as e:
            logger.error(f"Error navegando desde gestos: {e}")

    def _navigate_relative(self, delta: int):
        try:
            if not self.page.controls: return
            main_row = self.page.controls[0]
            if isinstance(main_row, ft.Row) and len(main_row.controls) > 0:
                rail = main_row.controls[0]
                if isinstance(rail, ft.NavigationRail):
                    new_index = max(0, min(4, rail.selected_index + delta))
                    if new_index != rail.selected_index:
                        self._navigate_to_index(new_index)
        except Exception: pass

    def start_camera_public(self):
        """Método público para iniciar cámara desde fuera (NLP)."""
        # Forzar activación si estaba inactiva
        if not self.is_camera_running:
            self._toggle_camera(True)

    def stop_camera_public(self):
        """Método público para detener cámara desde fuera (NLP)."""
        # Forzar desactivación si estaba activa
        if self.is_camera_running:
            self._toggle_camera(False)

    def _toggle_camera(self, e=None):
        if not self.camera_manager: return
        
        # Determine target state
        target_state = not self.is_camera_running
        if isinstance(e, bool):
            target_state = e
        elif hasattr(e, 'control') and hasattr(e.control, 'value'):
            target_state = e.control.value # Si viene de un Switch (aunque aquí es IconButton, no aplica directo)
        
        # Verificar métodos start/stop (VisionInterface vs CameraManager)
        start_method = getattr(self.camera_manager, 'start_camera', getattr(self.camera_manager, 'start', None))
        stop_method = getattr(self.camera_manager, 'stop_camera', getattr(self.camera_manager, 'stop', None))
        
        if target_state:
            if not self.is_camera_running:
                if start_method and start_method():
                    self.is_camera_running = True
                    self.status_chip.label = ft.Text("Cámara Activa")
                    self.status_chip.bgcolor = ft.Colors.GREEN_900
                    self.status_chip.leading = ft.Icon(ft.Icons.VIDEOCAM, color=ft.Colors.GREEN_400)
                    self._start_camera_update()
                else:
                    self.page.snack_bar = ft.SnackBar(ft.Text("Error iniciando cámara"))
                    self.page.snack_bar.open = True
        else:
            if self.is_camera_running:
                if stop_method: stop_method()
                self.is_camera_running = False
                self.status_chip.label = ft.Text("Cámara Inactiva")
                self.status_chip.bgcolor = ft.Colors.GREY_800
                self.status_chip.leading = ft.Icon(ft.Icons.VIDEOCAM_OFF)
                
                # Forzar limpieza visual inmediata
                self.camera_image.src = "" # Limpiar source
                self.camera_image.src_base64 = self._get_placeholder_image().split(",")[1] # Usar placeholder base64
                self.camera_image.update()
        
        self.status_chip.update()
        self.camera_image.update()
        self.page.update()

    def _start_camera_update(self):
        def update_loop():
            # Intentar obtener el método para capturar frames
            get_frame = getattr(self.camera_manager, 'get_frame', None)
            scan_qr = getattr(self.camera_manager, 'scan_qr', None)
            
            if not get_frame: return

            frame_count = 0
            while self.is_camera_running and self.camera_manager:
                try:
                    # Verificar estado real
                    real_state = True
                    if hasattr(self.camera_manager, 'is_camera_running'):
                        real_state = self.camera_manager.is_camera_running()
                    elif hasattr(self.camera_manager, 'is_running'):
                        real_state = self.camera_manager.is_running
                        
                    if not real_state:
                         self.is_camera_running = False
                         try:
                             self.status_chip.label = ft.Text("Cámara Inactiva")
                             self.status_chip.bgcolor = ft.Colors.GREY_800
                             self.status_chip.leading = ft.Icon(ft.Icons.VIDEOCAM_OFF)
                             self.status_chip.update()
                         except: pass
                         break

                    frame = get_frame()
                    if frame is not None: 
                        # Procesar QR y OCR
                        if frame_count % 15 == 0:
                            scan_qr = getattr(self.camera_manager, 'scan_qr', None)
                            if scan_qr: scan_qr(frame, continuous=True)
                            
                            # Llamada explícita a OCR si existe el método público
                            perform_ocr = getattr(self.camera_manager, 'perform_ocr', None)
                            if perform_ocr:
                                texts = perform_ocr(frame)
                                if texts:
                                    for t in texts: self._add_ocr_text(t)
        
                        # Procesar Gestos si está activo
                        if self.is_gestures_active and self.gesture_manager:
                            try:
                                # GestureInterface
                                if hasattr(self.gesture_manager, 'process_frame'):
                                    gestures = self.gesture_manager.process_frame(frame)
                                    # Dibujar gestos (simple texto por ahora si no hay draw_gestures)
                                    if gestures:
                                        for g in gestures:
                                            # Dibujar texto en frame
                                            g_type = g.gesture_type.value if hasattr(g, 'gesture_type') else str(g)
                                            cv2.putText(frame, g_type, (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                                            
                                # CameraManager antiguo
                                elif hasattr(self.gesture_manager, 'process_frame') and hasattr(self.gesture_manager, 'draw_gestures'):
                                    detected = self.gesture_manager.process_frame(frame)
                                    if detected:
                                        frame = self.gesture_manager.draw_gestures(frame, detected)
                            except Exception as e:
                                pass # logger.error(f"Error gestos UI: {e}")

                        self._update_camera_image(frame)
                    else:
                        if frame_count % 20 == 0: # Log cada ~1 seg
                            logger.warning("Frame de cámara es None")
                    
                    frame_count += 1
                    time.sleep(0.05)
                except Exception as e: 
                    logger.error(f"Error en bucle de UI cámara: {e}")
                    break
        import threading
        threading.Thread(target=update_loop, daemon=True).start()
    
    def _update_camera_image(self, frame: np.ndarray):
        try:
            # Reducir resolución para UI si es muy grande
            if frame.shape[1] > 640:
                 frame = cv2.resize(frame, (640, 480))
                 
            _, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
            import base64
            jpg_as_text = base64.b64encode(buffer).decode('utf-8')
            self.camera_image.src_base64 = jpg_as_text
            self.camera_image.update()
        except Exception as e:
            # logger.error(f"Error actualizando imagen: {e}")
            pass

    def _clear_detections(self):
        if self.camera_manager and hasattr(self.camera_manager, 'clear_qr_history'):
            self.camera_manager.clear_qr_history()
        self.qr_list.controls.clear()
        self.ocr_list.controls.clear()
        self.page.update()

    def _add_qr_code(self, qr_data: str):
        # Crear contenido clickeable si es URL
        if qr_data.startswith("http://") or qr_data.startswith("https://"):
            content = ft.TextButton(
                text=qr_data, 
                on_click=lambda _: webbrowser.open(qr_data),
                style=ft.ButtonStyle(color=ft.Colors.BLUE_400)
            )
        else:
            content = ft.Text(qr_data, size=12, selectable=True)

        self.qr_list.controls.insert(0, ft.Container(
            content=content,
            bgcolor=ft.Colors.BLACK54,
            padding=8,
            border_radius=6
        ))
        self.qr_list.update()

    def _add_ocr_text(self, ocr_text: str):
        self.ocr_list.controls.insert(0, ft.Container(
            content=ft.Text(ocr_text, size=12, selectable=True),
            bgcolor=ft.Colors.BLACK54,
            padding=8,
            border_radius=6
        ))
        self.ocr_list.update()

    def _toggle_voice(self, value: bool):
        if not self.audio_manager: 
            self.page.show_snack_bar(ft.SnackBar(ft.Text("Gestor de audio no disponible")))
            return
        
        # Adaptar a VoiceManager (start_continuous_listening)
        start_method = getattr(self.audio_manager, 'start_continuous_listening', getattr(self.audio_manager, 'start_listening', None))
        stop_method = getattr(self.audio_manager, 'stop_continuous_listening', getattr(self.audio_manager, 'stop_listening', None))
        
        if value:
            if start_method:
                # VoiceManager requiere callback
                if 'continuous' in start_method.__name__:
                    start_method(callback=lambda text: self._on_audio_event({'type': 'voice_command', 'data': {'text': text}}))
                else:
                    start_method()
                    
                self.is_voice_listening = True
                self.voice_indicator.icon = ft.Icons.MIC
                self.voice_indicator.color = ft.Colors.BLUE_400
            else:
                self.page.show_snack_bar(ft.SnackBar(ft.Text("Método de inicio de voz no encontrado")))
        else:
            if stop_method: stop_method()
            self.is_voice_listening = False
            self.voice_indicator.icon = ft.Icons.MIC_OFF
            self.voice_indicator.color = ft.Colors.GREY_500
        self.voice_indicator.update()

    def _toggle_gestures(self, value: bool):
        if not self.gesture_manager:
            self.page.show_snack_bar(ft.SnackBar(ft.Text("Gestor de gestos no disponible")))
            return
        
        # GestureInterface no necesita start/stop, solo flag en UI
        # Pero intentamos llamar initialize si existe (GestureManager antiguo)
        init_method = getattr(self.gesture_manager, 'initialize', None)
        if value and init_method: init_method()
        
        self.is_gestures_active = value
        if value:
            # ft.Icons.BACK_HAND puede no existir en algunas versiones, usar uno seguro
            self.gesture_indicator.icon = ft.Icons.PAN_TOOL 
            self.gesture_indicator.color = ft.Colors.PURPLE_400
        else:
            self.gesture_indicator.icon = ft.Icons.DO_NOT_TOUCH
            self.gesture_indicator.color = ft.Colors.GREY_500
        self.gesture_indicator.update()

    def _show_gesture_list(self):
        # Mostrar diálogo con gestos
        dlg = ft.AlertDialog(
            title=ft.Text("Gestos Disponibles"),
            content=ft.Column([
                ft.Text("☝️ 1 Dedo: Ir a Chat"),
                ft.Text("✌️ 2 Dedos: Ir a Workflows"),
                ft.Text("🤟 3 Dedos: Ir a Visión"),
                ft.Text("🖖 4 Dedos: Ir a Ajustes"),
                ft.Text("🖐️ 5 Dedos (Mano Abierta): Cerrar Sesión"),
                ft.Text("✊ Puño Cerrado: Mostrar esta Ayuda"),
            ], height=200),
        )
        self.page.dialog = dlg
        dlg.open = True
        self.page.update()

    def _start_sync_loop(self):
        """Sincroniza el estado de la UI con el estado real de los managers."""
        def sync_loop():
            while True:
                try:
                    # Sincronizar Cámara
                    if self.camera_manager:
                        real_cam_state = False
                        if hasattr(self.camera_manager, 'is_camera_running'):
                            # VisionInterface usa método
                            val = self.camera_manager.is_camera_running
                            real_cam_state = val() if callable(val) else val
                        elif hasattr(self.camera_manager, 'is_running'):
                            # CameraManager antiguo usa propiedad
                            real_cam_state = self.camera_manager.is_running
                            
                        if real_cam_state != self.is_camera_running:
                            # Cambio de estado detectado externamente
                            self.is_camera_running = real_cam_state
                            if real_cam_state:
                                # Se activó
                                try:
                                    self.status_chip.label = ft.Text("Cámara Activa")
                                    self.status_chip.bgcolor = ft.Colors.GREEN_900
                                    self.status_chip.leading = ft.Icon(ft.Icons.VIDEOCAM, color=ft.Colors.GREEN_400)
                                    self.status_chip.update()
                                    self._start_camera_update()
                                except: pass
                            else:
                                # Se desactivó
                                try:
                                    self.status_chip.label = ft.Text("Cámara Inactiva")
                                    self.status_chip.bgcolor = ft.Colors.GREY_800
                                    self.status_chip.leading = ft.Icon(ft.Icons.VIDEOCAM_OFF)
                                    self.status_chip.update()
                                except: pass
                    
                    # Sincronizar Voz
                    if self.audio_manager:
                        real_voice_state = getattr(self.audio_manager, 'is_listening', False)
                        if real_voice_state != self.is_voice_listening:
                            self.is_voice_listening = real_voice_state
                            try:
                                if real_voice_state:
                                    self.voice_indicator.icon = ft.Icons.MIC
                                    self.voice_indicator.color = ft.Colors.BLUE_400
                                else:
                                    self.voice_indicator.icon = ft.Icons.MIC_OFF
                                    self.voice_indicator.color = ft.Colors.GREY_500
                                self.voice_indicator.update()
                            except: pass
                            
                    time.sleep(1)
                except Exception as e:
                    # logger.error(f"Error en sync loop: {e}")
                    time.sleep(1)
        
        import threading
        threading.Thread(target=sync_loop, daemon=True).start()

    def _get_placeholder_image(self) -> str:
        # Imagen negra 1x1 base64
        return "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="

def get_camera_controls_view(page: ft.Page, execute_command: Callable[[str], None]) -> tuple[ft.Container, CameraControlsView]:
    view = CameraControlsView(page, execute_command)
    return view.build(), view
