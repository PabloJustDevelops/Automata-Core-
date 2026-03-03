import sys
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.vision_manager import vision_manager

def create_test_image(text="Guardar", filename="test_ocr.png"):
    """Crea una imagen con texto para probar el OCR."""
    width, height = 400, 200
    image = Image.new('RGB', (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(image)
    
    # Intentar cargar fuente por defecto
    try:
        font = ImageFont.truetype("arial.ttf", 40)
    except IOError:
        font = ImageFont.load_default()
        
    # Dibujar texto centrado
    text_bbox = draw.textbbox((0, 0), text, font=font)
    text_w = text_bbox[2] - text_bbox[0]
    text_h = text_bbox[3] - text_bbox[1]
    
    x = (width - text_w) / 2
    y = (height - text_h) / 2
    
    draw.text((x, y), text, fill=(0, 0, 0), font=font)
    image.save(filename)
    return filename, (width//2, height//2) # Retorna centro esperado

def test_ocr_functionality():
    print("--- Verificando Disponibilidad de Tesseract ---")
    if not vision_manager._tesseract_available:
        print("[ADVERTENCIA] Tesseract no detectado. Saltando prueba de OCR.")
        return

    print("Tesseract detectado. Iniciando prueba...")
    
    # 1. Crear imagen de prueba
    img_path, expected_center = create_test_image("CONFIRMAR")
    print(f"Imagen de prueba creada: {img_path}")
    
    # 2. Simular que esta imagen es la "pantalla"
    # Como vision_manager.find_text_on_screen captura la pantalla real,
    # vamos a hacer un monkey patch temporal de capture_screen para inyectar nuestra imagen
    
    original_capture = vision_manager.capture_screen
    
    def mock_capture(save_path=None):
        return cv2.imread(img_path)
        
    vision_manager.capture_screen = mock_capture
    
    try:
        # 3. Buscar texto
        print("Buscando texto 'CONFIRMAR'...")
        coords = vision_manager.find_text_on_screen("CONFIRMAR")
        
        if coords:
            print(f"  -> Texto encontrado en: {coords}")
            # Verificar cercanía al centro esperado
            dist = ((coords[0] - expected_center[0])**2 + (coords[1] - expected_center[1])**2)**0.5
            if dist < 20: # 20px de tolerancia
                print("  [OK] Coordenadas precisas.")
            else:
                print(f"  [FALLO] Coordenadas desviadas. Esperado: {expected_center}")
        else:
            print("  [FALLO] Texto no encontrado.")
            
    finally:
        # Restaurar función original y limpiar
        vision_manager.capture_screen = original_capture
        if os.path.exists(img_path):
            os.remove(img_path)
            
    print("\n--- Prueba Finalizada ---")

if __name__ == "__main__":
    test_ocr_functionality()
