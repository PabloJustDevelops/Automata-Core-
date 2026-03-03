import flet as ft
from typing import Optional

class ChatBubble(ft.Container):
    """
    Componente de burbuja de chat estilizado.
    Diferencia visualmente entre mensajes del usuario, sistema y bot.
    """
    def __init__(self, message: str, sender: str = "bot"):
        super().__init__()
        
        is_user = sender == "user"
        is_system = sender == "system"
        
        # Configuración de colores y alineación según el remitente
        if is_user:
            bg_color = ft.Colors.INDIGO_900
            align = ft.MainAxisAlignment.END
            icon = ft.Icons.PERSON
            icon_color = ft.Colors.BLUE_200
            avatar_bg = ft.Colors.BLUE_900
            text_color = ft.Colors.WHITE
            
        elif is_system:
            bg_color = ft.Colors.GREY_900
            align = ft.MainAxisAlignment.CENTER
            icon = ft.Icons.SETTINGS
            icon_color = ft.Colors.GREY_400
            avatar_bg = ft.Colors.GREY_800
            text_color = ft.Colors.GREY_300
            
        else: # Bot
            bg_color = ft.Colors.GREY_800
            align = ft.MainAxisAlignment.START
            icon = ft.Icons.SMART_TOY
            icon_color = ft.Colors.GREEN_400
            avatar_bg = ft.Colors.GREEN_900
            text_color = ft.Colors.WHITE

        # Contenido de la burbuja
        # Usar Markdown para renderizar texto enriquecido (negrita, viñetas, código)
        if is_system:
             # Para sistema, mantener texto simple pero con estilo
             content_control = ft.Text(message, color=text_color, size=12, italic=True)
        else:
             # Para usuario y bot, usar Markdown
             content_control = ft.Markdown(
                 message, 
                 selectable=True, 
                 extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
                 code_theme="atom-one-dark",
                 on_tap_link=lambda e: print(f"Link tap: {e.data}"), # Placeholder
             )

        bubble_container = ft.Container(
            content=content_control,
            bgcolor=bg_color,
            border_radius=ft.border_radius.only(
                top_left=12, top_right=12, 
                bottom_left=12 if is_user else 0, 
                bottom_right=0 if is_user else 12
            ),
            padding=12,
            # constraints=ft.BoxConstraints(max_width=600), # Evitar que sea demasiado ancho
        )

        # Avatar
        avatar = ft.CircleAvatar(
            content=ft.Icon(icon, size=16, color=icon_color),
            bgcolor=avatar_bg,
            radius=16,
        )

        # Estructura de la fila (Avatar + Burbuja o Burbuja + Avatar)
        # NOTA: En Flet, dentro de un Row, para que un elemento sea flexible,
        # NO se usa un wrapper 'Flexible' (eso es Flutter), sino que se establece la propiedad .expand
        # en el control hijo.
        
        # Sin embargo, si ponemos expand=True en bubble_container dentro de un Row, ocupará TODO el espacio restante,
        # lo que hará que la burbuja sea siempre del ancho máximo posible.
        # Para lograr el efecto de "ajustarse al contenido pero saltar de línea si es necesario",
        # necesitamos una estrategia diferente: limitar el ancho máximo.
        
        # Vamos a quitar expand=True para que se ajuste al contenido, PERO limitaremos el ancho 
        # para forzar el wrap.
        
        bubble_container.expand = False 
        # Ancho máximo relativo a la ventana (ajustable)
        # Como no tenemos acceso fácil al ancho de página aquí, usamos un valor fijo seguro o un porcentaje
        bubble_container.width = 500 # Valor seguro para evitar desbordamiento horizontal
        
        row_controls = []
        if is_user:
            row_controls = [bubble_container, avatar]
        elif is_system:
            row_controls = [
                ft.Icon(icon, size=12, color=icon_color),
                content_control
            ]
        else:
            row_controls = [avatar, bubble_container]

        self.content = ft.Row(
            row_controls,
            alignment=align,
            vertical_alignment=ft.CrossAxisAlignment.START if not is_system else ft.CrossAxisAlignment.CENTER,
            spacing=8,
            wrap=True, # Permitir que los elementos salten de línea si es necesario (para system)
            # Para mensajes normales, el wrap ocurre DENTRO de bubble_container gracias a Markdown/Text
        )
        self.padding = ft.padding.symmetric(vertical=4)


class StatusCard(ft.Card):
    """
    Tarjeta para mostrar estado de sensores (Cámara, Gestos, QR).
    """
    def __init__(self, title: str, icon: str, value: str = "Inactivo", active: bool = False):
        super().__init__()
        self.value_text = ft.Text(value, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_400)
        self.icon_control = ft.Icon(icon, size=24, color=ft.Colors.GREY_500)
        
        self.content = ft.Container(
            content=ft.Column([
                ft.Row([
                    self.icon_control,
                    ft.Text(title, size=14, weight=ft.FontWeight.W_600),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                self.value_text
            ]),
            padding=15,
            width=200, # Ancho fijo para tarjetas uniformes
            bgcolor=ft.Colors.GREY_900,
            border_radius=12
        )
    
    def update_status(self, value: str, active: bool = False, color: Optional[str] = None):
        self.value_text.value = value
        
        if color:
            self.value_text.color = color
            self.icon_control.color = color
        elif active:
            self.value_text.color = ft.Colors.GREEN_400
            self.icon_control.color = ft.Colors.GREEN_400
        else:
            self.value_text.color = ft.Colors.GREY_400
            self.icon_control.color = ft.Colors.GREY_500
            
        self.update()
