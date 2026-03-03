import json
import os
import time
import datetime
import webbrowser
import shutil
import PyPDF2
import docx
from pathlib import Path
from typing import Dict, List, Any
from src.core.system_manager import system_manager
from src.core.input_manager import input_manager
from src.core.email_manager import email_manager
from src.core.vision_manager import vision_manager
from src.core.clipboard_manager import clipboard_manager
from src.core.llm_service import llm_service
from src.utils.logger import logger

class WorkflowEngine:
    """
    Motor de ejecución de flujos de trabajo (Workflows).
    Carga, valida y ejecuta secuencias de pasos definidas en JSON.
    """

    def __init__(self, workflows_dir: str = "workflows"):
        self.workflows_dir = workflows_dir
        self.workflows: Dict[str, Dict] = {}
        self.load_workflows()

    def load_workflows(self):
        """Carga todos los archivos .json del directorio de workflows."""
        if not os.path.exists(self.workflows_dir):
            os.makedirs(self.workflows_dir)
            
        loaded_count = 0
        for filename in os.listdir(self.workflows_dir):
            if filename.endswith(".json"):
                try:
                    path = os.path.join(self.workflows_dir, filename)
                    with open(path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        if "name" in data and "steps" in data:
                            self.workflows[data["name"]] = data
                            loaded_count += 1
                except Exception as e:
                    logger.error(f"Error cargando workflow {filename}: {e}")
        
        logger.info(f"Cargados {loaded_count} workflows.")

    def execute_workflow(self, name: str) -> bool:
        """
        Ejecuta un workflow por su nombre.
        """
        if name not in self.workflows:
            logger.error(f"Workflow '{name}' no encontrado.")
            return False

        workflow = self.workflows[name]
        logger.info(f"Iniciando workflow: {name}")
        
        context = {
            "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        for i, step in enumerate(workflow["steps"]):
            action = step.get("action")
            params = step.get("params", {})
            
            # Reemplazo de variables en params
            for k, v in params.items():
                if isinstance(v, str) and "{" in v:
                    try:
                        params[k] = v.format(**context)
                    except KeyError:
                        pass # Ignorar si falta la variable
            
            logger.info(f"Ejecutando paso {i+1}: {action}")
            
            try:
                if not self._execute_step(action, params):
                    logger.error(f"Fallo en paso {i+1} ({action}). Abortando workflow.")
                    return False
            except Exception as e:
                logger.error(f"Excepción en paso {i+1}: {e}")
                return False

        logger.info(f"Workflow '{name}' completado exitosamente.")
        return True

    def _execute_step(self, action: str, params: Dict[str, Any]) -> bool:
        """Despacha la acción al manager correspondiente."""
        
        # --- Acciones Básicas ---
        if action == "run_command":
            return system_manager.run_command(params.get("command"))
            
        elif action == "type_text":
            input_manager.type_text(params.get("text"))
            return True
            
        elif action == "wait":
            time.sleep(params.get("seconds", 1))
            return True
            
        elif action == "send_email":
            return email_manager.send_email(
                params.get("to"),
                params.get("subject"),
                params.get("body")
            )
            
        elif action == "click_text":
            coords = vision_manager.find_text_on_screen(params.get("text"))
            if coords:
                input_manager.click(coords[0], coords[1])
                return True
            return False

        elif action == "copy_to_clipboard":
            return clipboard_manager.copy(params.get("text"))

        elif action == "paste_from_clipboard":
            content = clipboard_manager.paste()
            input_manager.type_text(content)
            return True

        # --- Nuevas Acciones (Morning Routine, Organizer, Summarizer) ---
        
        elif action == "open_browser":
            urls = params.get("urls", [])
            if isinstance(urls, str): urls = [urls]
            for url in urls:
                webbrowser.open(url)
                time.sleep(0.5) # Pequeña pausa entre pestañas
            return True

        elif action == "organize_files":
            return self._action_organize_files(params.get("directory"))

        elif action == "summarize_document":
            path = params.get("file_path")
            # Si no hay path definido en el JSON (viene vacío), pedirlo al usuario interactivamente
            # NOTA: Esto requiere integración con UI, pero el engine es core.
            # Solución: Si path está vacío, retornamos False o manejamos una señal especial.
            # Mejor opción rápida: Usar tkinter oculto solo para el diálogo si no hay UI bridge, 
            # o mejor aún, asumir que la UI debe inyectar el parámetro antes de llamar.
            
            # Para simplificar y que funcione ya:
            if not path:
                # Importar aquí para evitar dependencias circulares si fuera necesario
                # Usar filepicker de flet es complejo desde aquí sin referencia a page.
                # Usaremos un fallback simple con tkinter para seleccionar archivo si no se provee
                try:
                    import tkinter as tk
                    from tkinter import filedialog
                    root = tk.Tk()
                    root.withdraw()
                    root.attributes('-topmost', True)
                    path = filedialog.askopenfilename(
                        title="Selecciona documento para resumir",
                        filetypes=[("Documentos", "*.pdf *.docx *.txt")]
                    )
                    root.destroy()
                except:
                    logger.error("No se pudo abrir diálogo de archivo")
                    return False
            
            if not path: return False # Cancelado por usuario

            return self._action_summarize_document(
                path, 
                params.get("output_format", "docx")
            )
            
        else:
            logger.warning(f"Acción desconocida: {action}")
            return False

    def _action_organize_files(self, directory: str) -> bool:
        """Organiza archivos en carpetas según extensión."""
        if not directory: 
            directory = os.path.join(os.path.expanduser("~"), "Downloads")
        
        if not os.path.exists(directory):
            logger.error(f"Directorio no existe: {directory}")
            return False
            
        # Mapeo de extensiones
        folders = {
            "Documentos": [".pdf", ".docx", ".doc", ".txt", ".xlsx", ".pptx"],
            "Imágenes": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg"],
            "Instaladores": [".exe", ".msi", ".dmg", ".pkg", ".deb"],
            "Comprimidos": [".zip", ".rar", ".7z", ".tar", ".gz"],
            "Audio_Video": [".mp3", ".wav", ".mp4", ".mov", ".avi", ".mkv"]
        }
        
        try:
            count = 0
            for filename in os.listdir(directory):
                file_path = os.path.join(directory, filename)
                if not os.path.isfile(file_path) or filename.startswith("."):
                    continue
                    
                ext = os.path.splitext(filename)[1].lower()
                target_folder = None
                
                for folder, extensions in folders.items():
                    if ext in extensions:
                        target_folder = folder
                        break
                
                if target_folder:
                    target_path = os.path.join(directory, target_folder)
                    if not os.path.exists(target_path):
                        os.makedirs(target_path)
                    
                    shutil.move(file_path, os.path.join(target_path, filename))
                    count += 1
            
            logger.info(f"Organizados {count} archivos en {directory}")
            return True
        except Exception as e:
            logger.error(f"Error organizando archivos: {e}")
            return False

    def _action_summarize_document(self, file_path: str, output_format: str) -> bool:
        """Resume un documento usando IA y guarda el resultado."""
        if not file_path or not os.path.exists(file_path):
            logger.error("Archivo para resumir no encontrado")
            return False
            
        try:
            # 1. Extraer texto
            text = ""
            ext = os.path.splitext(file_path)[1].lower()
            
            if ext == '.pdf':
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    for page in reader.pages[:15]: # Límite 15 pgs
                        text += page.extract_text() + "\n"
            elif ext == '.docx':
                doc = docx.Document(file_path)
                for para in doc.paragraphs:
                    text += para.text + "\n"
            elif ext == '.txt':
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    text = f.read()
            
            if not text.strip():
                logger.warning("Documento vacío")
                return False

            # 2. Resumir con IA (Solicitando formato Markdown explícito)
            prompt = (
                "Resume el siguiente documento. "
                "Estructura la respuesta en formato Markdown con: "
                "# Título del Documento, ## Resumen Ejecutivo, ## Puntos Clave (usando viñetas), "
                "y ## Conclusiones. Usa negritas para resaltar conceptos importantes."
            )
            summary = llm_service.summarize_text(text[:25000], prompt) # Limite caracteres
            
            # 3. Guardar resultado
            output_dir = os.path.dirname(file_path)
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            
            if output_format == 'docx':
                out_path = os.path.join(output_dir, f"Resumen_{base_name}.docx")
                doc = docx.Document()
                doc.add_heading(f"Resumen: {base_name}", 0)
                # Parseo simple de MD a Docx (mejorable)
                for line in summary.split('\n'):
                    if line.startswith('# '): doc.add_heading(line[2:], 1)
                    elif line.startswith('## '): doc.add_heading(line[3:], 2)
                    elif line.startswith('* ') or line.startswith('- '): doc.add_paragraph(line[2:], style='List Bullet')
                    else: doc.add_paragraph(line)
                doc.save(out_path)
                
            else: # txt o md
                ext_out = '.md' if output_format == 'md' else '.txt'
                out_path = os.path.join(output_dir, f"Resumen_{base_name}{ext_out}")
                with open(out_path, 'w', encoding='utf-8') as f:
                    f.write(summary)
            
            logger.info(f"Resumen guardado en: {out_path}")
            # Intentar abrir el archivo generado
            try:
                os.startfile(out_path)
            except:
                pass
            return True
            
        except Exception as e:
            logger.error(f"Error resumiendo documento: {e}")
            return False

workflow_engine = WorkflowEngine()
