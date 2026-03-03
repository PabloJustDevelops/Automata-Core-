import flet as ft
from src.core.workflow_engine import workflow_engine

def get_workflow_view(page: ft.Page, on_execute_command):
    """
    Genera la vista de workflows disponibles con diseño moderno.
    """
    
    # Contenedor principal de la lista para poder actualizarlo
    wf_list_container = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=15)

    def load_workflows(e=None):
        """Carga y renderiza los workflows en la lista."""
        wf_list_container.controls.clear()
        
        # Recargar desde disco
        workflow_engine.load_workflows()
        workflows = workflow_engine.workflows
        
        if not workflows:
            wf_list_container.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.SENTIMENT_DISSATISFIED, size=64, color=ft.Colors.GREY_500),
                        ft.Text("No se encontraron workflows", size=18, color=ft.Colors.GREY_400),
                        ft.Text("Añade archivos .json en la carpeta /workflows", color=ft.Colors.GREY_600)
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    alignment=ft.alignment.center,
                    expand=True,
                    padding=40
                )
            )
            if e is not None and wf_list_container.page:
                wf_list_container.update()
            return

        for name, data in workflows.items():
            desc = data.get("description", "Sin descripción disponible.")
            steps = data.get("steps", [])
            steps_count = len(steps)
            
            # Crear tarjeta de workflow
            card_content = ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.ACCOUNT_TREE_ROUNDED, color=ft.Colors.BLUE_400, size=28),
                        ft.Column([
                            ft.Text(name, weight=ft.FontWeight.BOLD, size=16),
                            ft.Text(desc, size=12, color=ft.Colors.GREY_400, italic=True),
                        ], spacing=2, expand=True),
                        ft.Container(
                            content=ft.Text(f"{steps_count}", weight=ft.FontWeight.BOLD, size=12),
                            padding=8,
                            bgcolor=ft.Colors.BLUE_GREY_900,
                            border_radius=50,
                            tooltip=f"{steps_count} pasos definidos"
                        )
                    ], alignment=ft.MainAxisAlignment.START),
                    
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    
                    ft.Row([
                        # Mostrar primeros 3 pasos como preview
                        ft.Row(
                            [
                                ft.Container(
                                    content=ft.Text(s.get("action", "?"), size=10, color=ft.Colors.WHITE70),
                                    bgcolor=ft.Colors.GREY_800,
                                    padding=ft.padding.symmetric(horizontal=8, vertical=4),
                                    border_radius=4
                                ) for s in steps[:3]
                            ], 
                            spacing=5
                        ),
                        ft.Text("..." if steps_count > 3 else "", size=12, color=ft.Colors.GREY_500),
                        
                        ft.Container(expand=True), # Spacer
                        
                        ft.ElevatedButton(
                            "Ejecutar", 
                            icon=ft.Icons.PLAY_ARROW_ROUNDED,
                            color=ft.Colors.WHITE,
                            bgcolor=ft.Colors.GREEN_700,
                            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                            on_click=lambda e, n=name: on_execute_command(f"ejecutar flujo {n}")
                        )
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                ]),
                padding=20,
                bgcolor=ft.Colors.GREY_900,
                border_radius=12,
                border=ft.border.all(1, ft.Colors.GREY_800),
            )
            
            wf_list_container.controls.append(card_content)
        
        if e is not None and wf_list_container.page:
            wf_list_container.update()

    # Cargar inicialmente
    # load_workflows() <- Eliminado de aquí para evitar el error de "Control must be added to page first"

    view = ft.Container(
        content=ft.Column([
            ft.Row([
                ft.Row([
                    ft.Icon(ft.Icons.SCHEMA, size=28, color=ft.Colors.PRIMARY),
                    ft.Text("Biblioteca de Workflows", size=24, weight=ft.FontWeight.BOLD),
                ]),
                ft.IconButton(
                    ft.Icons.REFRESH_ROUNDED, 
                    tooltip="Recargar workflows",
                    on_click=lambda e: load_workflows()
                )
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            
            ft.Divider(height=20, color=ft.Colors.GREY_800),
            
            wf_list_container
        ], expand=True),
        padding=20,
        expand=True
    )
    
    # Usar un hack para llamar a load_workflows cuando el contenedor se monte
    # Flet no tiene un evento on_mount explícito en Container, pero podemos usar did_mount si extendemos UserControl.
    # Como estamos usando funciones, llamamos a load_workflows() PERO sin update() la primera vez.
    
    # IMPORTANTE: Llamamos a load_workflows() INMEDIATAMENTE para que se creen los controles en memoria
    # ANTES de retornar la vista.
    load_workflows()
    
    return view
