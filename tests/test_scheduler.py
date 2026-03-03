import sys
import os
import unittest
import time
import schedule

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.scheduler_manager import scheduler_manager

class TestScheduler(unittest.TestCase):

    def test_schedule_task(self):
        # Limpiar jobs previos
        schedule.clear()
        
        counter = {"val": 0}
        
        def increment():
            counter["val"] += 1
            print(f"Incrementado: {counter['val']}")
            
        # Programar cada 1 segundo
        result = scheduler_manager.schedule_task("every 1 seconds", increment)
        self.assertTrue(result)
        
        # Simular loop por 2.5 segundos (debería ejecutarse 2 veces)
        start_time = time.time()
        while time.time() - start_time < 2.5:
            schedule.run_pending()
            time.sleep(0.1)
            
        self.assertGreaterEqual(counter["val"], 2)
        
        # Limpiar al terminar
        scheduler_manager.stop()

if __name__ == '__main__':
    unittest.main()
