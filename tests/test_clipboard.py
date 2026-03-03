import sys
import os
import unittest
import time

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.clipboard_manager import clipboard_manager

class TestClipboard(unittest.TestCase):

    def test_copy_paste(self):
        text = "Texto de prueba para portapapeles"
        
        # 1. Copiar
        result = clipboard_manager.copy(text)
        self.assertTrue(result, "Debería retornar True al copiar")
        
        # Esperar un poco para asegurar que el SO procese
        time.sleep(0.5)
        
        # 2. Pegar
        content = clipboard_manager.paste()
        self.assertEqual(content, text, "El contenido pegado debe coincidir con lo copiado")
        
    def test_history(self):
        # Limpiar historial previo si lo hubiera (en el objeto, no SO)
        clipboard_manager.history = []
        
        t1 = "Historia 1"
        t2 = "Historia 2"
        
        clipboard_manager.copy(t1)
        clipboard_manager.copy(t2)
        
        history = clipboard_manager.get_history()
        self.assertIn(t1, history)
        self.assertIn(t2, history)
        self.assertEqual(history[-1], t2)

if __name__ == '__main__':
    unittest.main()
