# Automata Core - Asistente Multimodal Inteligente

## 📋 Descripción del Proyecto
**Automata Core** es una aplicación de escritorio avanzada desarrollada en Python que integra **Inteligencia Artificial Generativa (LLMs)**, **Visión por Computador** y **Reconocimiento de Voz** en una interfaz unificada. 

El objetivo principal es crear un asistente capaz de interactuar con el usuario a través de múltiples canales (texto, voz, gestos manuales e imágenes), permitiendo automatizar tareas y analizar información en tiempo real.

---

## 🏗️ Arquitectura del Sistema

El sistema sigue una arquitectura modular donde la interfaz gráfica (UI) está desacoplada de la lógica de negocio y los servicios de IA.

```mermaid
graph TD
    subgraph Frontend
        Dashboard["Flet Dashboard"]
        ChatView["Vista de Chat"]
        VisionView["Monitor de Visión"]
    end

    subgraph Core
        Main["Main Controller"]
        NLP["Intérprete de Comandos NLP"]
        Config["Gestor de Configuración"]
    end

    subgraph Interfaces
        Voice["Módulo de Voz"]
        Vision["Módulo de Visión"]
        Gestures["Reconocimiento de Gestos"]
    end

    subgraph External
        LLM["API LLM (Groq / Gemini)"]
        OCR["Motor OCR (Tesseract)"]
        QR["Decodificador QR"]
    end

    Dashboard <--> Main
    Main --> NLP
    NLP --> Voice
    NLP --> Vision
    
    Vision --> Gestures
    Vision --> OCR
    Vision --> QR
    
    Main <--> LLM
    
    User((Usuario)) <-->|Voz/Texto| Dashboard
    User <-->|Gestos/Cámara| VisionView
```

---

## 📂 Estructura del Proyecto

A continuación se detalla la organización del código fuente:

```ascii
proyecto-automata-app/
│
├── assets/                 # Recursos estáticos (imágenes, iconos, HTML)
├── logs/                   # Registros de depuración y errores
├── debug_ocr/              # Imágenes temporales para diagnóstico de OCR
│
├── src/
│   ├── core/               # Lógica central del sistema
│   │   ├── config_manager.py   # Gestión de configuración y variables
│   │   ├── llm_service.py      # Conexión con APIs de IA (Groq/Gemini)
│   │   ├── camera_manager.py   # Procesamiento de imagen (OpenCV)
│   │   └── system_manager.py   # Control de estado global
│   │
│   ├── interfaces/         # Controladores de hardware
│   │   ├── gesture/            # Algoritmos de detección de gestos
│   │   ├── voice/              # Reconocimiento y síntesis de voz
│   │   └── vision/             # Interfaz unificada de cámara
│   │
│   ├── nlp/                # Procesamiento de Lenguaje Natural
│   │   └── interpreter.py      # Interpretación de comandos de texto/voz
│   │
│   ├── ui/                 # Interfaz Gráfica (Flet)
│   │   ├── main_window.py      # Ventana principal y navegación
│   │   ├── chat_view.py        # Lógica del chat multimodal
│   │   ├── camera_controls_view.py # Panel de control de visión
│   │   └── components.py       # Widgets reutilizables (Burbujas, Tarjetas)
│   │
│   └── utils/              # Utilidades transversales
│       ├── logger.py           # Sistema de logging
│       └── security.py         # Failsafe y seguridad
│
├── requirements.txt        # Dependencias del proyecto
└── main.py                 # Punto de entrada de la aplicación
```

---

## ✨ Funcionalidades Clave Programadas

### 1. 👁️ Módulo de Visión Avanzada
Se ha implementado un sistema robusto de visión por computador utilizando **OpenCV**:
*   **Reconocimiento de Gestos Geométrico (SOTA)**: Algoritmo personalizado que analiza la convexidad de la mano y los defectos entre dedos para contar (1-5) y detectar puños, independiente de librerías externas pesadas.
*   **OCR (Reconocimiento Óptico de Caracteres)**: Integración con **Tesseract** utilizando preprocesamiento avanzado (Umbralización Adaptativa + Escalado x2) para leer texto pequeño o con baja iluminación.
*   **Detección de QR**: Lectura automática de códigos en tiempo real.

### 2. 🧠 Chat Multimodal con IA
El chat no es solo texto; permite interacción completa:
*   **Análisis de Documentos**: Soporte para subir PDF, DOCX y TXT, que son leídos y resumidos por la IA.
*   **Análisis de Imágenes**: Al subir una imagen (JPG/PNG), el sistema aplica OCR automáticamente y envía el texto extraído a la IA para su análisis.
*   **Memoria de Conversación**: Mantiene el contexto de la charla.

### 3. 🎙️ Sistema de Voz Bidireccional
*   **Comandos de Voz**: Detección de palabras clave ("iniciar cámara", "detener voz", "estado").
*   **Feedback Inteligente**: El sistema responde por voz solo cuando es necesario o se le solicita explícitamente.
*   **Sincronización UI**: El estado del micrófono se sincroniza visualmente con la interfaz.

### 4. ⚙️ Ingeniería de Software
*   **Manejo de Errores**: Sistema de recuperación ante fallos de hardware (cámara no encontrada, micrófono desconectado).
*   **Debug Visual**: Carpeta `debug_ocr` para inspeccionar qué "ve" el algoritmo de visión.
*   **Arquitectura Escalable**: Uso de patrones de diseño para facilitar la adición de nuevas funcionalidades (Workflows).

## 🚀 Requisitos
*   Python 3.10+
*   Tesseract-OCR (Instalado en el sistema)
*   Cámara Web y Micrófono

## 👨‍💻 Autor
Desarrollado para la asignatura de Proyectos de Programación.
