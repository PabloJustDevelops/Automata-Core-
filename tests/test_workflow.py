import sys
import os
import unittest
from unittest.mock import patch, MagicMock

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.workflow_engine import workflow_engine
from src.nlp.interpreter import interpreter

class TestWorkflowEngine(unittest.TestCase):

    def setUp(self):
        # Recargar workflows para asegurar que test_flow existe
        workflow_engine.load_workflows()

    @patch('src.core.system_manager.system_manager.run_command')
    @patch('src.core.input_manager.input_manager.type_text')
    def test_demo_workflow_execution(self, mock_type, mock_run):
        """Prueba la ejecución del flujo 'demo_notepad'."""
        print("\n--- Test: Ejecución de Workflow ---")
        
        # Configurar mocks
        mock_run.return_value = True
        
        # Ejecutar flujo
        success = workflow_engine.execute_workflow("demo_notepad")
        self.assertTrue(success, "El workflow debería completarse exitosamente")
        
        # Verificar acciones
        mock_run.assert_called_with("notepad")
        self.assertTrue(mock_type.called, "Debería haber llamado a type_text")
        
        # Verificar sustitución de variable {date}
        args, _ = mock_type.call_args
        typed_text = args[0]
        self.assertIn("Hola! Esto es una prueba", typed_text)
        self.assertIn("Fecha:", typed_text) # Verificar que la variable existe
        print("Workflow ejecutado y verificado.")

    @patch('src.core.workflow_engine.workflow_engine.execute_workflow')
    def test_nlp_workflow_command(self, mock_exec):
        """Prueba el comando NLP para lanzar flujos."""
        print("\n--- Test: Comando NLP de Workflow ---")
        
        mock_exec.return_value = True
        
        cmd = "ejecutar flujo demo_notepad"
        response = interpreter.process_command(cmd)
        
        print(f"Comando: {cmd}")
        print(f"Respuesta: {response}")
        
        mock_exec.assert_called_with("demo_notepad")
        self.assertIn("completado", response)

if __name__ == '__main__':
    unittest.main()
