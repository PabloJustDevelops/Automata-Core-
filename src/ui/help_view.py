import flet as ft
from src.nlp.interpreter import interpreter
from src.core.command_registry import command_registry

def get_help_view(page: ft.Page, on_execute_command):
    """
    Genera la vista de ayuda con tarjetas de comandos.
    """
    
    commands = command_registry.get_commands()
    categories = command_registry.get_categories()
    
    # Filtro (futuro)
    
    command_list = ft.ListView(expand=True, spacing=10)
    
    for cmd in commands:
        card = ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.TERMINAL),
                        title=ft.Text(cmd["command"], weight=ft.FontWeight.BOLD),
                        subtitle=ft.Text(cmd["description"]),
                    ),
                    ft.Row(
                        [
                            ft.Container(
                                content=ft.Text(f"Ej: {cmd['example']}", font_family="Consolas", color=ft.Colors.CYAN_200),
                                bgcolor=ft.Colors.BLACK54,
                                padding=5,
                                border_radius=5,
                                expand=True
                            ),
                            ft.TextButton(
                                "Probar", 
                                icon=ft.Icons.PLAY_ARROW,
                                on_click=lambda e, txt=cmd['example']: on_execute_command(txt)
                            )
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    )
                ]),
                padding=10
            )
        )
        command_list.controls.append(card)
        
    return ft.Container(
        content=ft.Column([
            ft.Text("Comandos Disponibles", size=20, weight=ft.FontWeight.BOLD),
            ft.Divider(),
            command_list
        ], expand=True),
        padding=20
    )
