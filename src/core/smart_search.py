from typing import List, Dict, Optional
from thefuzz import process, fuzz
from src.core.file_indexer import file_indexer
from src.utils.logger import logger

class SmartSearch:
    """
    Motor de búsqueda inteligente para emparejar intenciones de usuario con archivos.
    """

    def __init__(self):
        pass

    def search_file(self, query: str, limit: int = 3, threshold: int = 60) -> List[Dict]:
        """
        Busca archivos que coincidan con la consulta usando lógica difusa.
        
        Args:
            query: Texto del usuario (ej: "reporte ventas")
            limit: Máximo de resultados a devolver
            threshold: Puntuación mínima de similitud (0-100)
            
        Returns:
            Lista de diccionarios de archivos encontrados, ordenados por relevancia.
        """
        files = file_indexer.get_files()
        if not files:
            logger.warning("El índice de archivos está vacío.")
            return []

        query = query.lower().strip()
        
        # Mapa de nombres de archivo para búsqueda rápida
        # Usamos el nombre sin extensión para mejor coincidencia semántica
        file_map = {f['path']: f['raw_name'] for f in files}
        
        # 1. Búsqueda Exacta (si existe)
        exact_matches = [f for f in files if query == f['raw_name']]
        if exact_matches:
            logger.info(f"Coincidencia exacta encontrada: {exact_matches[0]['name']}")
            return exact_matches[:limit]

        # 2. Fuzzy Matching con 'thefuzz'
        # Usamos WRatio que maneja mayúsculas/minúsculas y puntuación
        # Ajuste: token_sort_ratio suele funcionar mejor para nombres de archivos desordenados
        # Ajuste 2: Aumentar el límite interno de extraction para filtrar después mejor
        results = process.extract(query, file_map, limit=10, scorer=fuzz.token_set_ratio)
        
        matched_files = []
        # process.extract devuelve lista de tuplas (match_string, score, key) cuando se pasa un dict
        for match_name, score, path in results:
            if score >= threshold:
                # Buscar el objeto archivo original por path
                file_obj = next((f for f in files if f['path'] == path), None)
                if file_obj:
                    # Penalizar nombres muy cortos (ruido)
                    if len(file_obj['raw_name']) < 4 and len(query) > 3:
                        score -= 20
                    
                    # Bonificar si la query está contenida en el nombre
                    if query in file_obj['raw_name']:
                        score += 10
                        
                    # Añadir score al objeto para referencia
                    file_obj_copy = file_obj.copy()
                    file_obj_copy['score'] = score
                    matched_files.append(file_obj_copy)
        
        # Reordenar por score ajustado y devolver top N
        matched_files.sort(key=lambda x: x['score'], reverse=True)
        matched_files = matched_files[:limit]
        
        if matched_files:
            logger.info(f"Búsqueda '{query}' encontró {len(matched_files)} candidatos.")
        else:
            logger.info(f"Búsqueda '{query}' sin resultados relevantes.")
            
        return matched_files

smart_search = SmartSearch()
