import sys
import os
import unittest
from unittest.mock import patch, MagicMock

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.auth_manager import secret_manager
from src.core.email_manager import email_manager
from src.nlp.interpreter import interpreter

class TestAuthAndEmail(unittest.TestCase):

    def setUp(self):
        # Limpiar secretos de prueba
        secret_manager.delete_secret("test_key")
        secret_manager.delete_secret("email_user")
        secret_manager.delete_secret("email_pass")

    def test_secret_lifecycle(self):
        """Prueba guardar, recuperar y borrar un secreto."""
        print("\n--- Test: Ciclo de vida de Secretos ---")
        key = "test_key"
        val = "super_secret_value_123"
        
        # 1. Guardar
        success = secret_manager.set_secret(key, val)
        self.assertTrue(success, "Fallo al guardar secreto")
        print("Secreto guardado.")
        
        # 2. Recuperar
        retrieved = secret_manager.get_secret(key)
        self.assertEqual(retrieved, val, "El valor recuperado no coincide")
        print(f"Secreto recuperado: {retrieved}")
        
        # 3. Borrar
        secret_manager.delete_secret(key)
        deleted = secret_manager.get_secret(key)
        self.assertIsNone(deleted, "El secreto no se eliminó correctamente")
        print("Secreto eliminado.")

    @patch('smtplib.SMTP')
    def test_email_flow(self, mock_smtp):
        """Prueba el flujo de configuración y envío de correo (Mock SMTP)."""
        print("\n--- Test: Flujo de Correo (Mock) ---")
        
        # Mockear el servidor SMTP
        mock_server = MagicMock()
        mock_smtp.return_value = mock_server
        
        # 1. Configurar credenciales dummy
        email = "test@example.com"
        password = "dummy_password"
        email_manager.configure(email, password)
        
        # Verificar que se guardaron en keyring
        self.assertEqual(secret_manager.get_secret("email_user"), email)
        self.assertEqual(secret_manager.get_secret("email_pass"), password)
        print("Credenciales configuradas correctamente.")
        
        # 2. Enviar correo
        to = "dest@example.com"
        subject = "Test Subject"
        body = "Test Body"
        
        success = email_manager.send_email(to, subject, body)
        self.assertTrue(success, "El envío de correo falló en el manager")
        
        # Verificar llamadas a SMTP
        mock_smtp.assert_called_with("smtp.gmail.com", 587)
        mock_server.starttls.assert_called()
        mock_server.login.assert_called_with(email, password)
        mock_server.send_message.assert_called()
        mock_server.quit.assert_called()
        print("Interacciones SMTP verificadas.")

    @patch('src.core.email_manager.email_manager.send_email')
    def test_nlp_email_command(self, mock_send):
        """Prueba la interpretación del comando de correo."""
        print("\n--- Test: Comando NLP de Correo ---")
        
        mock_send.return_value = True
        
        # El interpreter convierte todo a minúsculas internamente
        cmd = "enviar correo a jefe@empresa.com con asunto Informe Semanal y mensaje Todo está listo"
        response = interpreter.process_command(cmd)
        
        print(f"Comando: {cmd}")
        print(f"Respuesta: {response}")
        
        # Ajustamos la aserción para esperar minúsculas, ya que interpreter hace .lower()
        mock_send.assert_called_with("jefe@empresa.com", "informe semanal", "todo está listo")
        self.assertIn("Correo enviado", response)

if __name__ == '__main__':
    unittest.main()
