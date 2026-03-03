import os
import threading
import time
from typing import List, Dict
from src.utils.logger import logger

class FileIndexer:
    """
    Servicio de indexación de archivos en segundo plano.
    Escanea recursivamente C:/ respetando permisos del sistema.
    """

    def __init__(self):
        self.index: List[Dict[str, str]] = []
        self.is_indexing = False
        self.lock = threading.Lock()
        
        # Escaneo global (C:/)
        # Nota: Se omitirán archivos sin permisos de lectura.
        self.target_dirs = ["C:\\"]
        
        # Extensiones ignoradas (Archivos de sistema puros, temporales, logs masivos)
        self.ignore_exts = {
            '.ini', '.tmp', '.lnk', '.sys', '.dll', '.dat', '.log', '.cab', '.msi', '.cat'
        }
        
        # Carpetas ignoradas (Directorios de sistema críticos o caché masiva)
        self.ignore_dirs = {
            '$Recycle.Bin', 'System Volume Information', 'Windows', 'ProgramData', 
            '.git', '__pycache__', 'node_modules', 'AppData'
        }

    def start_indexing(self):
        """Inicia el proceso de indexación en un hilo separado."""
        if self.is_indexing:
            return
        
        self.is_indexing = True
        thread = threading.Thread(target=self._scan_directories, daemon=True)
        thread.start()
        logger.info("Indexador global (C:/) iniciado.")

    def _scan_directories(self):
        """Recorre recursivamente los directorios objetivo."""
        temp_index = []
        start_time = time.time()
        skipped_count = 0
        
        for root_dir in self.target_dirs:
            if not os.path.exists(root_dir):
                continue
                
            # os.walk con manejo de errores implícito (topdown=True permite modificar dirs)
            for root, dirs, files in os.walk(root_dir, topdown=True):
                # Filtrar carpetas ignoradas y ocultas para optimizar
                # Modificar dirs in-place evita descender a carpetas ignoradas
                dirs[:] = [d for d in dirs if d not in self.ignore_dirs and not d.startswith('.')]
                
                for file in files:
                    try:
                        name, ext = os.path.splitext(file)
                        if ext.lower() in self.ignore_exts:
                            continue
                        
                        full_path = os.path.join(root, file)
                        
                        # Optimización: No leemos metadatos (size) si no es necesario para búsqueda rápida
                        # esto acelera masivamente el escaneo en C:/
                        # size = os.path.getsize(full_path) 
                        
                        temp_index.append({
                            "name": file,
                            "path": full_path,
                            "ext": ext.lower(),
                            "raw_name": name.lower() # Clave para fuzzy search
                        })
                    except PermissionError:
                        skipped_count += 1
                        continue
                    except OSError:
                        continue

        # Actualizar índice principal de forma segura
        with self.lock:
            self.index = temp_index
            
        self.is_indexing = False
        duration = time.time() - start_time
        logger.info(f"Indexación completada. {len(self.index)} archivos indexados en {duration:.2f}s. (Omitidos por permisos/sistema: {skipped_count})")

    def get_files(self) -> List[Dict[str, str]]:
        """Devuelve una copia del índice actual."""
        with self.lock:
            return list(self.index)

file_indexer = FileIndexer()
