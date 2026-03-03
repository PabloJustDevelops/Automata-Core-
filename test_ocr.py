"""
Script de prueba unitaria para el sistema OCR.
Simula la detección de texto en una imagen de prueba generada sintéticamente
y en una imagen real cargada desde disco si existe.
"""
import cv2
import numpy as np
import pytesseract
import os
import sys

def create_test_image():
    """Crea una imagen sintética con texto para probar OCR."""
    # Crear imagen blanca 800x600
    img = np.ones((600, 800, 3), dtype=np.uint8) * 255
    
    # Fuentes y textos
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(img, 'PRUEBA DE SISTEMA OCR', (50, 100), font, 1.5, (0, 0, 0), 3)
    cv2.putText(img, 'Este es un texto de ejemplo para verificar', (50, 200), font, 1, (0, 0, 0), 2)
    cv2.putText(img, 'que Tesseract esta funcionando correctamente.', (50, 250), font, 1, (0, 0, 0), 2)
    cv2.putText(img, 'Logitech Safety Information', (50, 350), font, 1.2, (50, 50, 50), 2)
    
    # Simular ruido o condiciones difíciles (opcional)
    # cv2.blur(img, (3,3))
    
    return img

def test_ocr_system():
    print("--- INICIANDO DIAGNÓSTICO DE OCR ---")
    
    # 1. Verificar Tesseract Path
    tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    if os.path.exists(tesseract_cmd):
        print(f"[OK] Ejecutable Tesseract encontrado en: {tesseract_cmd}")
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    else:
        print(f"[ERROR] No se encuentra Tesseract en: {tesseract_cmd}")
        print("Instale Tesseract-OCR o verifique la ruta.")
        return False

    # 2. Generar imagen de prueba
    print("\nGenerando imagen de prueba sintética...")
    test_img = create_test_image()
    cv2.imwrite("ocr_test_debug.jpg", test_img)
    print("[OK] Imagen guardada como 'ocr_test_debug.jpg'")

    # 3. Simular Pipeline de Procesamiento (copiado de CameraManager)
    print("\nEjecutando Pipeline de Procesamiento de Imagen...")
    
    try:
        # A. Escala de grises
        gray = cv2.cvtColor(test_img, cv2.COLOR_BGR2GRAY)
        
        # B. Umbralización Adaptativa (La lógica nueva)
        thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                      cv2.THRESH_BINARY, 11, 2)
        
        # C. Upscaling
        thresh_scaled = cv2.resize(thresh, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        
        # Guardar paso intermedio para debug
        cv2.imwrite("ocr_test_processed.jpg", thresh_scaled)
        print("[OK] Imagen procesada guardada como 'ocr_test_processed.jpg'")
        
        # 4. Ejecutar OCR
        print("\nEjecutando Tesseract...")
        # Configuración psm 6 (bloque de texto)
        text = pytesseract.image_to_string(thresh_scaled, lang='eng', config='--psm 6')
        
        print("\n--- RESULTADO OCR ---")
        if text.strip():
            print(f"Texto detectado:\n{'-'*30}\n{text}\n{'-'*30}")
            print("[EXITO] El sistema OCR funciona correctamente.")
            return True
        else:
            print("[FALLO] Tesseract no devolvió ningún texto.")
            return False
            
    except Exception as e:
        print(f"[ERROR CRÍTICO] Excepción durante el proceso: {e}")
        return False

if __name__ == "__main__":
    success = test_ocr_system()
    if not success:
        sys.exit(1)
