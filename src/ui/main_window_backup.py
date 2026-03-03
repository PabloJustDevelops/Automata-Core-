import flet as ft
import threading
import time
from src.nlp.interpreter import interpreter
from src.core.system_manager import system_manager
from src.utils.logger import logger
from src.ui.help_view import get_help_view
from src.ui.workflow_view import get_workflow_view
from src.ui.camera_controls_view import get_camera_controls_view

class AutomataApp:
    def __init__(self):
        self.page = None
        self.log_view = None
        self.cpu_text = None
        self.ram_text = None
        self.cmd_input = None

    def main(self, page: ft.Page):
        self.page = page
        page.title = "Automata Core - Desktop Automation"
        page.theme_mode = ft.ThemeMode.DARK
        page.window_width = 1000
        page.window_height = 700
        page.padding = 0

        # --- Componentes Comunes ---
        self.cpu_text = ft.Text("CPU: 0%", size=12)
        self.ram_text = ft.Text("RAM: 0%", size=12)
        
        # --- Vista Consola (Original) ---
        self.log_view = ft.ListView(expand=True, spacing=5, padding=10, auto_scroll=True)
        self.cmd_input = ft.TextField(
            hint_text="Escribe un comando...",
            expand=True,
            on_submit=lambda e: self.execute_command(e.control.value)
        )
        
        console_view = ft.Container(
            content=ft.Column([
                ft.Container(
                    content=self.log_view,
                    border=ft.border.all(1, ft.Colors.GREY_800),
                    border_radius=8,
                    expand=True,
                    bgcolor=ft.Colors.BLACK12
                ),
                ft.Row([
                    self.cmd_input,
                    ft.IconButton(ft.Icons.SEND, on_click=lambda e: self.execute_command(self.cmd_input.value))
                ])
            ], expand=True),
            padding=20
        )

        # --- Integración de Vistas ---
        # Contenedor principal para el contenido
        self.body_container = ft.Container(content=console_view, expand=True)
        
        # Placeholder para las vistas
        self.views = []
        self.tab_buttons = []

        def switch_tab(index):
            if not self.views: return
            
            # Actualizar contenido
            self.body_container.content = self.views[index]
            self.body_container.update()
            
            # Actualizar estilo de botones (Feedback visual)
            for i, btn in enumerate(self.tab_buttons):
                is_selected = (i == index)
                btn.style = ft.ButtonStyle(
                    color=ft.Colors.BLUE_200 if is_selected else ft.Colors.WHITE,
                    bgcolor=ft.Colors.WHITE10 if is_selected else None,
                )
                btn.update()

        def execute_from_ui(cmd):
            # Cambiar a tab consola y ejecutar
            switch_tab(0)
            self.cmd_input.value = cmd
            self.execute_command(cmd)
            page.update()

        help_view = get_help_view(page, execute_from_ui)
        workflow_view = get_workflow_view(page, execute_from_ui)
        camera_controls_view = get_camera_controls_view(page, execute_from_ui)
        
        # Llenar lista de vistas
        self.views = [console_view, workflow_view, help_view, camera_controls_view]

        # --- Custom Tabs (Reemplazo de ft.Tabs para compatibilidad) ---
        self.tab_buttons = [
            ft.TextButton("Consola", icon=ft.Icons.TERMINAL, on_click=lambda e: switch_tab(0)),
            ft.TextButton("Workflows", icon=ft.Icons.LIST_ALT, on_click=lambda e: switch_tab(1)),
            ft.TextButton("Ayuda", icon=ft.Icons.HELP_OUTLINE, on_click=lambda e: switch_tab(2)),
            ft.TextButton("Cámara", icon=ft.Icons.VIDEOCAM, on_click=lambda e: switch_tab(3))
        ]
        
        # Estilo inicial
        self.tab_buttons[0].style = ft.ButtonStyle(color=ft.Colors.BLUE_200, bgcolor=ft.Colors.WHITE10)

        tabs_bar = ft.Container(
            content=ft.Row(self.tab_buttons, alignment=ft.MainAxisAlignment.CENTER),
            bgcolor=ft.Colors.BLUE_GREY_900,
            padding=5
        )

        # --- Layout Principal ---
        page.add(
            ft.Column([
                # AppBar con estado del sistema
                ft.Container(
                    content=ft.Row([
                        ft.Text("Automata Core", size=20, weight=ft.FontWeight.BOLD),
                        ft.Row([
                            self.cpu_text,
                            self.ram_text
                        ], spacing=20)
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    bgcolor=ft.Colors.BLUE_GREY_800,
                    padding=15
                ),
                tabs_bar,
                self.body_container
            ], expand=True)
        )

        # --- Hilo de actualización de estado del sistema ---
        def update_system_status():
            while True:
                try:
                    cpu, ram = system_manager.get_system_stats()
                    self.cpu_text.value = f"CPU: {cpu}%"
                    self.ram_text.value = f"RAM: {ram}%"
                    page.update()
                except Exception as e:
                    logger.error(f"Error actualizando estado del sistema: {e}")
                time.sleep(2)

        threading.Thread(target=update_system_status, daemon=True).start()

    def execute_command(self, command: str):
        """Ejecuta un comando y actualiza la UI."""
        if not command.strip():
            return

        # Limpiar input
        self.cmd_input.value = ""
        self.cmd_input.update()

        # Agregar comando al log
        self.log_view.controls.append(
            ft.Container(
                content=ft.Text(f"> {command}", color=ft.Colors.BLUE_200, weight=ft.FontWeight.BOLD),
                padding=ft.padding.only(left=5)
            )
        )
        self.log_view.update()

        # Ejecutar comando
        try:
            response = interpreter.process_command(command)
            
            # Agregar respuesta al log
            self.log_view.controls.append(
                ft.Container(
                    content=ft.Text(response, color=ft.Colors.GREEN_200),
                    padding=ft.padding.only(left=15, top=2, bottom=2)
                )
            )
            
        except Exception as e:
            logger.error(f"Error ejecutando comando: {e}")
            self.log_view.controls.append(
                ft.Container(
                    content=ft.Text(f"Error: {str(e)}", color=ft.Colors.RED_200),
                    padding=ft.padding.only(left=15, top=2, bottom=2)
                )
            )

        self.log_view.update()

def run_app():
    """Función principal para ejecutar la aplicación."""
    app = AutomataApp()
    ft.app(target=app.main)
