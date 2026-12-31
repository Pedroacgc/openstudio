# Mapa de requisitos

La columna «Sección» sigue el documento de alcance con el que empezó el proyecto. La sección 1 es el recorrido completo y se cumple cuando cierran los P0 y REM-04, AI-02 y ENG-03.

Estados: **propuesta** (sin código), **prototipo** (funciona en parte), **validada** (en la combinación que se indica), **lista para distribuir** (ninguna todavía).

| Id | Sección | Caso de uso | Prioridad | Depende de | Estado y evidencia | Prueba | Se acepta cuando |
|---|---|---|---|---|---|---|---|
| CAP-01 | 4.2, 13 | Grabar dos pistas secas | P0 | Core Audio | Validada en macOS arm64 con dispositivo virtual | e2e.py | Archivo igual a la entrada, sin mezcla ni efectos |
| CAP-02 | 4.2, 12 | Recuperar una toma tras un cierre abrupto | P0 | CAP-01 | Validada en macOS arm64 | e2e.py, kill -9 | Se pierde 0.5 s o menos y lo demás es íntegro |
| CAP-03 | 4.2, 12 | Disco lleno durante una toma | P0 | CAP-01 | Validada con imagen de disco | e2e.py | Conserva hasta el último punto seguro y avisa |
| CAP-04 | 4.2 | Corte de entrada visible y en su lugar | P0 | CAP-01 | Validada con corte simulado | e2e.py | Hueco anotado; lo que sigue queda en su tiempo |
| CAP-05 | 4.2 | Archivos de más de 4 GiB (RF64 o BW64), PCM 16 y 24 | P1 | CAP-01 | Propuesta | Falta | Cruce de 4 GiB sin daño |
| ENG-01 | 4.1 | Hilo de audio sin reservas, candados ni disco | P0 | Ninguna | Validada en macOS arm64 | render_tests, e2e.py --soak | 0 reservas; p99.9 bajo 70 % del bloque |
| ENG-02 | 4.1 | Cero cortes en el perfil aprobado | P0 | ENG-01 | Prototipo: 0 en 2 minutos después de fijar los búferes en RAM | e2e.py --soak | 0 en 2 horas |
| ENG-03 | 4.1 | Tempo, compases, cuenta y bucles | P1 | ENG-01 | Prototipo: tempo, compás y metrónomo, que nunca se graba. Cuenta, ciclo, punch y tomas exactos a la muestra. Faltan cambios de tempo | edit_tests, takes_tests, e2e.py | Conversión exacta ida y vuelta |
| ENG-04 | 4.1 | Compensación de retardo de plugins | P1 | PLG-02 | Prototipo: efectos propios, dentro de la mezcla. El viaje por el aparato se compensa al grabar: 0 muestras de error en dispositivos virtuales. Plugins externos: error de cero al exportar. Falta interfaz real | fx_tests | Error de cero muestras |
| ENG-05 | 4.1, 12.1 | 256 pistas, 32 buses, 128 EQ y 64 compresores | P1 | DSP-01 | Prototipo: 256 pistas y 24 buses sin efectos; 16 pistas con 4 efectos | bench | 30 minutos sin cortes, bloque 256 |
| DEV-01 | 4.2 | Interfaz física y latencia medida con cable | P0 | CAP-01 | Pendiente de ensayo físico | Falta | Dato medido junto al declarado |
| DEV-02 | 4.2 | Desconexión, reposo y cambio de reloj | P0 | DEV-01 | Propuesta | Falta | Toma conservada y aviso claro |
| PLT-01 | 3 | Windows x64 con WASAPI y ASIO | P0 | Ninguna | Propuesta | Falta | Matriz H0 completa en máquina real |
| PLT-02 | 3 | Linux x64 con PipeWire, JACK y ALSA | P0 | Ninguna | Propuesta | Falta | Matriz H0 completa en máquina real |
| PLT-03 | 3 | 90 % del código de escritorio compartido | P1 | PLT-01, PLT-02 | Prototipo: 92 %, con un solo sistema hecho | viabilidad.md | 90 % o más |
| MIX-01 | 5 | Fader, pan, mute, solo, bus y envíos pre y post | P0 | ENG-01 | Validada en macOS arm64 | rig_tests, render_tests | Bajar el fader 6 dB baja igual el directo y el envío post; el pre no cambia |
| MIX-02 | 5 | Mezcla de audífonos independiente | P0 | MIX-01 | Validada en escucha por navegador | rig_tests, navegador | No cambia con el fader principal |
| MIX-03 | 5 | Automatización, grupos, VCA e inserts | P1 | MIX-01 | Prototipo: automatización de volumen, panorama, silencio, envíos y efectos. Faltan grupos y VCA | ride_tests, e2e.py | Igualdad entre tiempo real y exportado |
| EDT-01 | 5 | Edición, fundidos, comping y tomas | P1 | CAP-01 | Prototipo: mover, copiar, cortar, recortar, fundidos, ganancia y deshacer, tomas y comping | edit_tests, window_tests, e2e.py | Edición no destructiva con deshacer |
| MID-01 | 5 | MIDI, piano roll y sampler | P1 | ENG-03 | Propuesta | Falta | Grabar y tocar un controlador real |
| PST-01 | 5 | Video, ADR, multicanal, AAF y entrega | P2 | EDT-01 | Propuesta | Falta | Intercambio comprobado con otra DAW |
| PLG-01 | 6 | Abrir un plugin con su editor en otro proceso | P0 | Ninguna | Validada con cuatro AU en macOS; tres con editor propio | au_host | Carga, procesa, restaura estado y muestra editor |
| PLG-02 | 6 | Audio del plugin dentro de la mezcla | P1 | PLG-01 | Validada en una Mac con dispositivos virtuales y Audio Units de Apple y de otras marcas. Faltan interfaz real, sidechain, instrumentos y automatizar sus parámetros | plug_tests, e2e plugins | Si el plugin falla, la grabación sigue |
| PLG-03 | 6 | VST3 y CLAP; licencias | P1 | PLG-02 | Propuesta | Falta | Validadores oficiales sin errores |
| DSP-01 | 7 | EQ, dinámica, reverb, limitador y medidores propios | P1 | ENG-01 | Prototipo: 35 efectos, medidor LUFS y masterización. Falta comparar de oído. Ver efectos.md | fx_tests, dsp_tests, e2e.py | Pruebas de nulidad y curvas publicadas |
| AI-01 | 8 | Encontrar una ruta muda y ofrecer arreglo reversible | P0 | MIX-01 | Validada en macOS arm64 | diagnose_tests, navegador | Explica, muestra el cambio, aplica y deshace |
| AI-02 | 8 | Asistente con proveedor configurable y clave propia | P1 | CMD-01 | Propuesta | Falta | Clave solo en el llavero; límite de gasto |
| AI-03 | 8 | Enrutar 24 pistas a una reverb con una sola orden | P1 | CMD-01 | Prototipo: una orden por terminal o MCP, con propuesta y aprobación, o directo si la persona encendió «Control de la IA» | commands_tests, e2e.py | Vista previa, un cambio y un deshacer |
| CMD-01 | 9 | Un registro de órdenes con permisos, versión y no repetición | P0 | Ninguna | Validada en macOS arm64 | commands_tests, e2e.py | Repetir REC no crea otra toma |
| CMD-02 | 9 | CLI y MCP, con costo de tokens medido | P1 | CMD-01 | Validada en macOS arm64 con el cliente oficial de MCP 2.4.1. Un modelo ya mezcló y masterizó una canción de prueba con sonidos sintéticos. Falta medir éxito y costo en muchas tareas | e2e.py, tokens.py | Mismas órdenes y resultados que la ventana |
| REM-01 | 10 | Controlar y escuchar en estéreo desde una página | P0 | CMD-01 | Validada en la misma computadora con entrada simulada | navegador, e2e.py | Izquierda y derecha correctas; sin huecos |
| REM-02 | 10 | Seguir grabando si el celular se desconecta | P0 | REM-01 | Validada en la misma computadora | e2e.py | La toma no se corta |
| REM-03 | 10 | Celular real en Wi-Fi | P0 | REM-01 | Pendiente de ensayo físico | Falta | Mezcla de 10 minutos sin cortes |
| REM-04 | 10 | QR, HTTPS, permisos por dispositivo y WebRTC | P1 | Decisión de audio remoto | Parcial: QR y acceso a la red desde la ventana, lista de conectados, cuatro papeles, mezclas distintas a la vez y quitar a uno (17 ms), probado con 4 dispositivos simulados. Faltan HTTPS y WebRTC | e2e.py | Sin avisos de certificado; revocar corta al momento |
| REM-05 | 10 | Escucha por internet con ICE y TURN | P2 | REM-04 | Propuesta | Falta | Reconecta al cambiar de red |
| UI-01 | 11 | Ventana con pistas, mezcladora y transporte | P0 | MIX-01 | Prototipo: ventana de 360 a 2560 puntos de ancho, mouse probado sin pantalla y contra el programa corriendo; pantalla de inicio | window_tests, start_tests, e2e.py | Primera toma sin ayuda |
| UI-02 | 11 | Accesibilidad, teclado e idiomas | P1 | UI-01 | Prototipo: etiquetas puestas, sin probar con VoiceOver | Falta | Recorrido H1 completo con VoiceOver |
| REL-01 | 12 | Sesión dañada o archivo faltante | P0 | CAP-02 | Validada en macOS arm64 | e2e.py | Abre la copia buena, conserva la dañada y dice qué falta |
| REL-02 | 12.1 | Reposo: abrir en 2 s, 200 MiB y 2 % de CPU | P1 | UI-01 | Prototipo: 170 a 182 MB; CPU 24 % grabando, reposo sin medir | e2e.py --soak | Metas de la sección 12.1 |
| REL-03 | 12.1, 13 | Instaladores firmados, actualización y migración | P2 | PLT-01, PLT-02 | Propuesta | Falta | Volver a la versión anterior sin perder sesiones |
