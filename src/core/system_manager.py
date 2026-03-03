import os
import shutil
import psutil
import pyautogui
from typing import List, Dict, Any
from src.utils.logger import logger
from src.utils.security import security_manager
from pywinauto import Desktop

class SystemManager:
    """
    Gestor de operaciones del sistema: Archivos, Procesos y Estado.
    """

    def __init__(self):
        # Pila de ventanas minimizadas para poder restaurar la última
        self._minimized_stack = []

    # --- Gestión de Archivos ---

    def list_files(self, path: str = ".") -> List[str]:
        """Lista archivos y directorios en una ruta."""
        security_manager.check_security()
        try:
            files = os.listdir(path)
            logger.info(f"Listado archivos en: {path}")
            return files
        except Exception as e:
            logger.error(f"Error listando archivos en {path}: {e}")
            return []

    def create_directory(self, path: str) -> bool:
        """Crea un directorio."""
        security_manager.check_security()
        try:
            os.makedirs(path, exist_ok=True)
            logger.info(f"Directorio creado: {path}")
            return True
        except Exception as e:
            logger.error(f"Error creando directorio {path}: {e}")
            return False

    def delete_path(self, path: str) -> bool:
        """Elimina archivo o directorio."""
        security_manager.check_security()
        try:
            if os.path.isfile(path):
                os.remove(path)
            elif os.path.isdir(path):
                shutil.rmtree(path)
            logger.info(f"Eliminado: {path}")
            return True
        except Exception as e:
            logger.error(f"Error eliminando {path}: {e}")
            return False

    def write_file(self, path: str, content: str) -> bool:
        """Escribe contenido a un archivo."""
        security_manager.check_security()
        try:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.info(f"Escrito archivo: {path}")
            return True
        except Exception as e:
            logger.error(f"Error escribiendo archivo {path}: {e}")
            return False
            
    # --- Gestión de Procesos ---

    def list_processes(self) -> List[Dict[str, Any]]:
        """Lista procesos activos (nombre y PID)."""
        security_manager.check_security()
        processes = []
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                processes.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        return processes

    def kill_process(self, process_name: str) -> bool:
        """Termina un proceso por nombre."""
        security_manager.check_security()
        killed = False
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if proc.info['name'] and process_name.lower() in proc.info['name'].lower():
                    proc.kill()
                    logger.info(f"Proceso eliminado: {proc.info['name']} (PID: {proc.info['pid']})")
                    killed = True
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess) as e:
                logger.error(f"Error eliminando proceso {process_name}: {e}")
        return killed

    def run_command(self, command: str) -> bool:
        """Ejecuta un comando de sistema (abrir aplicación)."""
        security_manager.check_security()
        try:
            # Usar subprocess para mejor control si fuera necesario, os.system es simple
            os.system(f"start {command}") # 'start' para Windows para no bloquear
            logger.info(f"Comando ejecutado: {command}")
            return True
        except Exception as e:
            logger.error(f"Error ejecutando comando {command}: {e}")
            return False

    # --- Estado del Sistema ---
    
    def get_system_stats(self) -> Any:
        """Obtiene estadísticas de CPU y Memoria (tupla para compatibilidad)."""
        cpu = psutil.cpu_percent(interval=0.1)
        mem = psutil.virtual_memory().percent
        return cpu, mem

    def maximize_window(self) -> bool:
        security_manager.check_security()
        try:
            pyautogui.hotkey("win", "up")
            logger.info("Ventana actual maximizada.")
            return True
        except Exception as e:
            logger.error(f"Error al maximizar ventana: {e}")
            return False

    def minimize_window(self) -> bool:
        security_manager.check_security()
        try:
            pyautogui.hotkey("win", "down")
            logger.info("Ventana actual minimizada.")
            return True
        except Exception as e:
            logger.error(f"Error al minimizar ventana: {e}")
            return False

    def minimize_current_window(self) -> bool:
        """Minimiza la ventana activa y la guarda en la pila para poder restaurarla luego."""
        security_manager.check_security()
        try:
            win = Desktop(backend="uia").active_window()
            if win is None:
                # Fallback: menú de ventana y minimizar
                pyautogui.hotkey("alt", "space")
                pyautogui.press("n")
                logger.info("Minimizar (fallback) ejecutado.")
                return True
            try:
                # Guardar referencia antes de minimizar
                self._minimized_stack.append(win)
                win.minimize()
                logger.info(f"Ventana minimizada y guardada: {getattr(win, 'window_text', lambda: 'unknown')()}")
                return True
            except Exception as ex:
                logger.error(f"Error minimizando ventana activa: {ex}")
                return False
        except Exception as e:
            logger.error(f"Error obteniendo ventana activa: {e}")
            return False

    def restore_last_minimized(self) -> bool:
        """Restaura la última ventana minimizada desde la pila."""
        security_manager.check_security()
        try:
            if not self._minimized_stack:
                # Fallback: alternar al último foco
                pyautogui.hotkey("alt", "tab")
                logger.info("No hay pila; restaurar (fallback) con Alt+Tab.")
                return True
            win = self._minimized_stack.pop()
            try:
                win.restore()
                win.set_focus()
                logger.info(f"Ventana restaurada: {getattr(win, 'window_text', lambda: 'unknown')()}")
                return True
            except Exception as ex:
                logger.error(f"Error restaurando ventana: {ex}")
                # Fallback si falla
                pyautogui.hotkey("alt", "tab")
                return False
        except Exception as e:
            logger.error(f"Error en restore_last_minimized: {e}")
            return False

    def minimize_previous_window_safely(self, camera_title: str = "Vista de cámara") -> bool:
        """
        Minimiza la ventana anterior sin cerrar la cámara:
        - Si la ventana activa es la cámara, alterna a la ventana anterior, la minimiza, y vuelve a la cámara.
        - Si no es la cámara, minimiza la ventana activa normalmente.
        """
        security_manager.check_security()
        try:
            active = Desktop(backend="uia").active_window()
            active_title = ""
            try:
                active_title = active.window_text()
            except Exception:
                active_title = ""

            if active_title and camera_title.lower() in active_title.lower():
                # Cambiar a la ventana anterior
                pyautogui.hotkey("alt", "tab")
                pyautogui.sleep(0.2)
                # Minimizar la ventana actual (que es la anterior a cámara)
                pyautogui.hotkey("alt", "space")
                pyautogui.sleep(0.1)
                pyautogui.press("n")
                pyautogui.sleep(0.2)
                # Volver a enfocar la cámara
                try:
                    cam = None
                    for w in Desktop(backend="uia").windows():
                        try:
                            if camera_title.lower() in w.window_text().lower():
                                cam = w
                                break
                        except Exception:
                            continue
                    if cam:
                        cam.set_focus()
                    else:
                        # Fallback: Alt+Tab para intentar volver
                        pyautogui.hotkey("alt", "tab")
                except Exception as ex:
                    logger.error(f"No se pudo volver a enfocar cámara: {ex}")
                logger.info("Ventana anterior minimizada sin cerrar la cámara.")
                return True

            # Si la activa no es la cámara, minimizar normalmente y guardar en pila
            return self.minimize_current_window()
        except Exception as e:
            logger.error(f"Error en minimize_previous_window_safely: {e}")
            return False

    def next_desktop(self) -> bool:
        security_manager.check_security()
        try:
            pyautogui.hotkey("ctrl", "win", "right")
            logger.info("Cambiado al siguiente escritorio virtual.")
            return True
        except Exception as e:
            logger.error(f"Error al cambiar al siguiente escritorio: {e}")
            return False

    def previous_desktop(self) -> bool:
        security_manager.check_security()
        try:
            pyautogui.hotkey("ctrl", "win", "left")
            logger.info("Cambiado al escritorio virtual anterior.")
            return True
        except Exception as e:
            logger.error(f"Error al cambiar al escritorio anterior: {e}")
            return False

system_manager = SystemManager()
