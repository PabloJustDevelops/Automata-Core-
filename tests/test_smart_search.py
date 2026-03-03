import sys
import os
import time
import shutil

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.file_indexer import file_indexer
from src.core.smart_search import smart_search
from src.nlp.interpreter import interpreter

def create_dummy_files(base_dir):
    """Crea archivos de prueba en una carpeta temporal."""
    test_dir = os.path.join(base_dir, "Automata_Test_Files")
    if not os.path.exists(test_dir):
        os.makedirs(test_dir)
    
    files = [
        "informe_ventas_2023.pdf",
        "foto_vacaciones_verano.jpg",
        "proyecto_automata_plan.docx",
        "lista_compras.txt",
        "presupuesto_anual_2024.xlsx"
    ]
    
    for f in files:
        with open(os.path.join(test_dir, f), 'w') as fh:
            fh.write("Dummy content")
            
    print(f"Archivos creados en: {test_dir}")
    return test_dir

def run_search_tests():
    # 1. Configurar entorno
    # Usamos Documentos para que el indexador lo encuentre
    docs_dir = os.path.join(os.path.expanduser("~"), "Documents")
    test_dir = create_dummy_files(docs_dir)
    
    print("\n--- Iniciando Indexación ---")
    file_indexer.start_indexing()
    
    # Esperar a que termine la indexación (simple polling para el test)
    while file_indexer.is_indexing:
        time.sleep(1)
        print("Indexando...", end="\r")
    print("Indexación completada.\n")
    
    # 2. Casos de Prueba
    test_cases = [
        ("ventas", "informe_ventas_2023.pdf"),
        ("vacaciones", "foto_vacaciones_verano.jpg"),
        ("plan automata", "proyecto_automata_plan.docx"),
        ("compras", "lista_compras.txt"),
        ("presupuesto", "presupuesto_anual_2024.xlsx")
    ]
    
    print("--- Ejecutando Pruebas de Búsqueda ---")
    failures = 0
    
    for query, expected in test_cases:
        print(f"Buscando: '{query}'...")
        results = smart_search.search_file(query)
        
        if results:
            best = results[0]['name']
            score = results[0]['score']
            print(f"  -> Encontrado: {best} (Score: {score})")
            if best == expected:
                print("  [OK]")
            else:
                print(f"  [FALLO] Esperaba {expected}")
                failures += 1
        else:
            print("  [FALLO] No se encontraron resultados")
            failures += 1
            
    # 3. Prueba de NLP
    print("\n--- Prueba de Comando Natural ---")
    cmd = "abrir informe de ventas"
    response = interpreter.process_command(cmd)
    print(f"Comando: '{cmd}'")
    print(f"Respuesta: {response}")
    
    # Limpieza
    # shutil.rmtree(test_dir) # Comentar para verificar manualmente si se desea
    # print(f"\nLimpieza completada: {test_dir} eliminado.")

    if failures == 0:
        print("\nRESULTADO GLOBAL: ÉXITO")
    else:
        print(f"\nRESULTADO GLOBAL: FALLO ({failures} errores)")

if __name__ == "__main__":
    run_search_tests()
