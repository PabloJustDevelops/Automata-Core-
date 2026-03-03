# Diseño de Sistema Integral de Automatización - Automata Core

## 1. Visión General
Automata Core es una plataforma de orquestación de tareas diseñada para actuar como un agente autónomo en el entorno de escritorio del usuario. Su objetivo es replicar interacciones humanas (uso de mouse, teclado, visión) combinadas con integraciones programáticas (APIs) para ejecutar flujos de trabajo complejos de manera eficiente y segura.

## 2. Arquitectura Técnica

El sistema sigue una arquitectura modular en capas (Layered Architecture):

### 2.1 Capa de Presentación (UI)
- **Tecnología**: Flet (Python framework basado en Flutter).
- **Responsabilidad**: Interfaz de usuario para entrada de comandos, visualización de logs, configuración y monitorización de estado.

### 2.2 Capa de Procesamiento de Lenguaje Natural (NLP)
- **Componentes**: `CommandInterpreter`, Integración LLM (Futuro).
- **Responsabilidad**: Traducir intenciones humanas ("reserva un vuelo") a secuencias de comandos técnicos ejecutables.
- **Flujo**: Input Texto -> Tokenización/Intent Recognition -> Mapeo de Acción -> Ejecución.

### 2.3 Capa de Lógica de Negocio (Core)
- **Orquestador**: Gestiona la secuencia de tareas y el estado global.
- **Módulos**:
    - `SystemManager`: Archivos y Procesos.
    - `NetworkManager`: Navegación y peticiones HTTP.
    - `AutomationEngine`: Lógica de flujos complejos (Reservas, Emails).

### 2.4 Capa de Interacción con el Sistema (HAL - Hardware Abstraction Layer)
- **InputManager**: Wrappers seguros sobre `pyautogui` para mouse/teclado.
- **VisionManager**: Captura de pantalla (`mss`) y análisis (`opencv`, OCR).
- **Drivers**: Controladores específicos para aplicaciones (Webdriver, UIAutomation).

## 3. Especificaciones de Seguridad y Privacidad

### 3.1 Mecanismos de Seguridad Activa
- **Kill-Switch (Failsafe)**: Movimiento forzado del ratón a la esquina superior izquierda (0,0) detiene inmediatamente cualquier ejecución automática. Implementado en `src/utils/security.py`.
- **Sandboxing (Futuro)**: Ejecución de scripts de terceros en contenedores aislados.

### 3.2 Privacidad de Datos
- **Almacenamiento Local**: Todos los logs, capturas de pantalla y credenciales se almacenan localmente en el dispositivo del usuario. No hay envío de telemetría a la nube por defecto.
- **Cifrado**: Las credenciales (API Keys, contraseñas) deben almacenarse utilizando el `Keyring` del sistema operativo o archivos cifrados (AES-256).

## 4. Protocolos de Autenticación e Integración

### 4.1 Gestión de Identidad
- **OAuth 2.0**: Protocolo estándar para acceso a servicios como Gmail, Google Calendar o Microsoft 365. Evita almacenar contraseñas directas.
- **API Keys**: Gestión segura mediante variables de entorno (`.env`) no versionadas.

### 4.2 Métodos de Integración
- **APIs REST/GraphQL**: Para servicios que lo soporten (Twilio, SendGrid, OpenTable).
- **RPA (Robotic Process Automation)**: Para aplicaciones legacy sin API, utilizando reconocimiento visual y control de inputs.

## 5. Flujos de Trabajo de Automatización

### 5.1 Envío de Correos Electrónicos y Mensajes
1.  **Input**: "Envía un correo a Juan sobre la reunión".
2.  **Resolución de Contacto**: Búsqueda en libreta de direcciones local o conectada.
3.  **Generación de Contenido**: Uso de plantillas o generación por LLM.
4.  **Transporte**:
    - *Email*: SMTP (con TLS) o API de Gmail.
    - *SMS*: API de Twilio o integración con "Enlace Móvil" de Windows.
5.  **Confirmación**: Verificación de envío exitoso y registro en log.

### 5.2 Realización de Reservas
1.  **Navegación**: Abrir navegador o app específica.
2.  **Interacción UI**:
    - Detectar campos de formulario (Fecha, Hora, Pax) usando OCR o selectores DOM.
    - Inyectar datos mediante `InputManager`.
3.  **Transacción**: Confirmar clic en botones de reserva.
4.  **Verificación**: Capturar confirmación visual o recibo por email.

## 6. Mecanismos de Control y Reconocimiento

### 6.1 Control de Ratón y Teclado
- **Simulación Humanizada**: Introducir variaciones aleatorias (jitter) y curvas de Bezier en el movimiento del ratón para evitar detección antibot.
- **Typing**: Simulación de velocidad de escritura variable.

### 6.2 Reconocimiento de Interfaces
- **Computer Vision**: Template Matching para encontrar iconos/botones estáticos.
- **OCR (Tesseract)**: Para leer texto en pantalla y localizar elementos por su etiqueta ("Click en 'Aceptar'").
- **Accessibility Tree**: Uso de `pywinauto` o `UIAutomation` para interactuar con objetos nativos de Windows de forma fiable.

## 7. Manejo de Errores y Logs de Auditoría

### 7.1 Gestión de Excepciones
- **Reintentos (Retries)**: Política de reintento exponencial para fallos transitorios (red, UI lenta).
- **Recuperación**: Estrategias de "Vuelta al inicio" (cerrar y reabrir app) en caso de estado inconsistente.

### 7.2 Logs de Auditoría
- **Traceabilidad**: Cada acción atómica (click, tecla, petición API) se registra con Timestamp, Actor y Resultado.
- **Evidencia**: Capturas de pantalla automáticas en caso de error crítico.

## 8. Consideraciones Éticas y Legales

### 8.1 Consentimiento y Responsabilidad
- **Usuario en el Bucle (Human-in-the-loop)**: Para acciones críticas (pagos, envíos masivos), el sistema debe solicitar confirmación explícita.
- **Transparencia**: El bot debe identificarse como tal cuando interactúa con terceros (chats, correos).

### 8.2 Marco Legal
- **Uso de Datos**: Cumplimiento con GDPR/CCPA. Los datos procesados (ej. contenido de correos) no deben usarse para entrenar modelos sin consentimiento.
- **Términos de Servicio**: Respetar los ToS de las plataformas objetivo (evitar scraping agresivo o spam).

## 9. Hoja de Ruta de Implementación Programática

1.  **Fase 1 (Actual)**: Core básico, Sistema de Archivos, Navegación Web simple.
2.  **Fase 2**: Integración de OCR avanzado y manejo de ventanas nativas (`pywinauto`).
3.  **Fase 3**: Módulo de Autenticación (Gestor de Secretos) e Integración de APIs de correo/mensajería.
4.  **Fase 4**: Motor de Flujos (Workflow Engine) para encadenar tareas complejas con lógica condicional.
