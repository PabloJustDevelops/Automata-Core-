import time
import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.system_manager import system_manager
from src.nlp.interpreter import interpreter

def run_stress_test():
    """
    Ejecuta 100 acciones consecutivas para validar estabilidad y latencia.
    """
    print("Iniciando prueba de estrés (100 acciones)...")
    
    actions = [
        ("Obtener estado", lambda: system_manager.get_system_stats()),
        ("Listar archivos", lambda: system_manager.list_files(".")),
        ("Procesar comando NLP", lambda: interpreter.process_command("estado del sistema")),
        ("Crear directorio test", lambda: system_manager.create_directory("test_dir")),
        ("Borrar directorio test", lambda: system_manager.delete_path("test_dir"))
    ]

    total_start = time.time()
    failures = 0
    max_latency = 0

    for i in range(20): # 20 iteraciones * 5 acciones = 100 acciones
        for name, action in actions:
            start = time.time()
            try:
                action()
                duration = (time.time() - start) * 1000 # ms
                max_latency = max(max_latency, duration)
                if duration > 500:
                    print(f"Advertencia: Acción '{name}' lenta ({duration:.2f}ms)")
            except Exception as e:
                print(f"Fallo en iteración {i}, acción '{name}': {e}")
                failures += 1

    total_time = time.time() - total_start
    
    print(f"\n--- Resultados ---")
    print(f"Tiempo total: {total_time:.2f}s")
    print(f"Acciones ejecutadas: 100")
    print(f"Fallos: {failures}")
    print(f"Latencia máxima: {max_latency:.2f}ms")
    
    if failures == 0 and max_latency < 500:
        print("ESTADO: ÉXITO (Cumple criterios)")
    else:
        print("ESTADO: FALLO (Revisar criterios)")

if __name__ == "__main__":
    run_stress_test()
