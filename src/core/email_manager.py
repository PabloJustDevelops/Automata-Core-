import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from src.core.auth_manager import secret_manager
from src.utils.logger import logger

class EmailManager:
    """
    Gestor de envío de correos electrónicos.
    Soporta SMTP (Gmail por defecto, configurable).
    """

    def __init__(self):
        self.smtp_server = "smtp.gmail.com"
        self.smtp_port = 587
        
    def configure(self, email_address: str, app_password: str):
        """Guarda las credenciales de correo de forma segura."""
        secret_manager.set_secret("email_user", email_address)
        secret_manager.set_secret("email_pass", app_password)
        logger.info(f"Configuración de correo actualizada para {email_address}")

    def send_email(self, to_email: str, subject: str, body: str) -> bool:
        """
        Envía un correo electrónico usando las credenciales guardadas.
        """
        sender_email = secret_manager.get_secret("email_user")
        password = secret_manager.get_secret("email_pass")

        if not sender_email or not password:
            logger.error("Credenciales de correo no encontradas. Use 'configurar correo' primero.")
            return False

        try:
            # Crear mensaje
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = to_email
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))

            # Conectar al servidor SMTP
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(sender_email, password)
            server.send_message(msg)
            server.quit()

            logger.info(f"Correo enviado a {to_email}")
            return True

        except smtplib.SMTPAuthenticationError as e:
            logger.error(f"Error de autenticación SMTP (Posiblemente necesites una 'Contraseña de Aplicación'): {e}")
            logger.warning("NOTA: Gmail ya no permite usar tu contraseña normal. Debes activar 2FA y generar una 'App Password'.")
            return False
        except Exception as e:
            logger.error(f"Error enviando correo: {e}")
            return False

email_manager = EmailManager()
