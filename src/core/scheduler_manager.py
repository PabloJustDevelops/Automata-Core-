import schedule
import time
import threading
from typing import Callable
from src.utils.logger import logger

class SchedulerManager:
    """
    Gestor de tareas programadas.
    Permite ejecutar acciones (workflows, comandos) en momentos específicos.
    """

    def __init__(self):
        self.running = False
        self.thread = None

    def start(self):
        """Inicia el hilo del planificador."""
        if self.running:
            return
            
        self.running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        logger.info("Scheduler iniciado.")

    def stop(self):
        """Detiene el planificador."""
        self.running = False
        logger.info("Scheduler detenido.")

    def _run_loop(self):
        while self.running:
            schedule.run_pending()
            time.sleep(1)

    def schedule_task(self, interval_str: str, action: Callable, *args):
        """
        Programa una tarea.
        Formatos soportados (simplificado):
        - "every 10 seconds"
        - "every 1 minutes"
        - "at 10:30" (diario)
        """
        try:
            # Parseo muy básico para demo. 
            # En producción se usaría un parser más robusto o parámetros directos.
            
            job = None
            parts = interval_str.split()
            
            if parts[0] == "every":
                amount = int(parts[1])
                unit = parts[2] # seconds, minutes, hours
                
                if "second" in unit:
                    job = schedule.every(amount).seconds
                elif "minute" in unit:
                    job = schedule.every(amount).minutes
                elif "hour" in unit:
                    job = schedule.every(amount).hours
            
            elif parts[0] == "at":
                time_str = parts[1]
                job = schedule.every().day.at(time_str)

            if job:
                job.do(action, *args)
                logger.info(f"Tarea programada: {interval_str}")
                return True
            else:
                logger.error(f"Formato de intervalo no soportado: {interval_str}")
                return False

        except Exception as e:
            logger.error(f"Error programando tarea: {e}")
            return False

    def list_jobs(self):
        return schedule.get_jobs()

scheduler_manager = SchedulerManager()
scheduler_manager.start()
