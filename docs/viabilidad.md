# Viabilidad (H0) · 29 de diciembre de 2026

Equipo: Mac M2 Pro, 16 GB, macOS 26.6, Apple clang 21, Blood 0.0.27.

**Conclusión:** Blood sirve para seguir en macOS con Apple Silicon. Windows y Linux están sin probar.

## Los tres riesgos mayores

1. **Blood es prealfa.** Rompe compatibilidad antes de 1.0 y su verificador de propiedad tiene huecos conocidos. Contención: versión fija en `workspace.blood`, `engine/` separado del sistema y una referencia en C que da el mismo audio.
2. **La escucha remota no tiene base en Blood.** No hay WebRTC, Opus ni DTLS-SRTP, y su TLS no está auditado. Hoy se escucha PCM por WebSocket, sin cifrar y en la misma máquina. Contención: adaptador acotado para H2 (decisión pendiente, ver `decisiones.md`).
3. **Plugins y las otras dos plataformas.** Los Audio Units ya suenan dentro de la mezcla, cada uno en su proceso. VST3 y CLAP no están empezados. Windows es experimental en Blood y no tiene `staticlib`. Contención: probar en máquinas reales antes de crecer.

## Matriz por plataforma

| Prueba | macOS arm64 | Windows x64 | Linux x64 | Mac Intel, Windows y Linux ARM |
|---|---|---|---|---|
| Compila | Validado | Pendiente | Pendiente | Pendiente |
| Ventana con pistas y medidores | Validado | Pendiente | Pendiente | Pendiente |
| Hilo externo entra a Blood | Validado | Pendiente | Pendiente | Pendiente |
| Audio dúplex | Validado con dispositivo virtual. Falta interfaz física | Falta escribir WASAPI y ASIO | Falta escribir PipeWire, JACK y ALSA | Pendiente |
| Toma recuperable | Validado | Pendiente | Pendiente | Pendiente |
| Plugin con su editor | Validado con AU | Pendiente | Pendiente | Pendiente |
| Escucha en navegador | Validado en el navegador integrado de Claude (Chromium) | Pendiente | Pendiente | Pendiente |

## Mediciones

**Real** quiere decir Core Audio con el dispositivo virtual «Pro Tools Audio Bridge». El hilo y el controlador son reales; no hubo convertidores, micrófono ni bocina.

| Prueba | Tipo | Resultado |
|---|---|---|
| Ida y vuelta digital, bloque 64 | Real | 128 muestras (2.7 ms), nivel exacto |
| Ida y vuelta digital, bloque 256 | Real | 512 muestras (10.7 ms) |
| Grabar lo que suena y ver dónde cae, bloques 64 y 256, con y sin limitador en el máster | Real, la salida virtual regresa a su propia entrada | 0 muestras de error. Se compensaron 128, 376, 512 y 760 |
| Cuenta, ciclo de 4 vueltas, punch y estéreo | Simulada y real | La señal simulada queda exacta a la muestra |
| Todo a la vez, 20 s, con cuenta, ciclo y tomas ya en el motor | Real | 0 tarde, 0 cortes, p99.9 2.5 %, máximo 51 µs, 12 % de un núcleo |
| Todo a la vez, 20 s, con automatización ya en el motor (sin curvas puestas) | Real | 0 tarde, 0 cortes, p99.9 2.5 %, máximo 34 µs, 19 % de un núcleo |
| Curva de volumen de 0 a -20 dB y silencio, medida en el archivo exportado | Simulada y real | -20.00, -20.00 y 0.00 dB; en silencio, -165 dB |
| Fader del celular siguiendo una curva (cliente de prueba) | Simulada y real | 25 valores en 2.3 s, siempre bajando |
| Todo a la vez, 35 s, bloque 64 | Real | 0 bloques tarde, **1 sobrecarga y 1 corte del dispositivo**, p99.9 4.0 % del bloque |
| Todo a la vez, 25 s, bloque 64 | Real | 0 cortes, **1 bloque tarde** de 21,810 (1.50 ms contra 1.33 ms), p99.9 3.5 % |
| Todo a la vez, 2 corridas de 60 s, **búferes fijos en RAM** | Real | 0 tarde, 0 cortes, p99.9 1.0 % y máximo 17 µs |
| Igual, versión anterior, alternada en la misma Mac | Real | 4 tarde, 2 cortes, máximo 2,688 µs |
| Memoria del hilo de audio | Real | 0 reservas de Blood en todas las corridas |
| CPU y memoria con ventana | Real | 14 a 15 % de un núcleo, 102 a 106 MB |
| 256 pistas, 32 buses, 256 envíos, bloque 64 | Cálculo | Blood p50 40 µs y p99.9 93 µs (7.0 %). C p50 27 µs y p99.9 44 µs |
| Igual, bloque 128 | Cálculo | Blood p50 72 µs. C p50 48 µs |
| Diferencia entre Blood y C | Cálculo | 0.0000076 con pico de 15.9 |
| `kill -9` grabando | Simulada y real | Se pierden 45 a 55 ms. Lo recuperado es idéntico muestra a muestra (comprobado con la señal simulada) |
| Estéreo en el navegador | Simulada | Más de 90 dB de separación entre lados |
| Toma reproducida y recibida por el canal del celular (cliente de prueba, no navegador) | Simulada | Idéntica a lo grabado, con la ganancia de panorama esperada |

El 30 de diciembre se repitió el banco de 256 pistas con la automatización ya en el motor, sin curvas puestas: Blood p50 42 µs, p99.9 70 µs y máximo 101 µs; C p50 27 µs, p99.9 47 µs y máximo 98 µs. Otros programas usaban la Mac (carga de 8 a 11), así que los máximos son orientativos.

La carga de 256 pistas no incluye EQ, compresores ni curvas puestas, que es lo que pide el banco «Mezcla».

El criterio «cero cortes» se cumple en 2 minutos. Falta la prueba de 2 horas con 24 entradas. La memoria sube a 168 MB porque unos 70 MB quedan fijos en RAM.

## Tokens por ruta (24 envíos)

Texto real del programa contado con `o200k_base`. No corrió ningún modelo, así que no dice nada del éxito, los reintentos ni el precio.

| Ruta | Inicio | Intercambio | Total |
|---|---:|---:|---:|
| MCP con una herramienta por operación (40) | 2,353 | 71 | 2,424 |
| MCP de OpenStudio, buscando primero | 894 | 121 | 1,015 |
| MCP de OpenStudio, sin buscar | 894 | 82 | 976 |
| Terminal con su ayuda leída | 371 | 55 | 426 |

## Interfaz

Medido en la M2 Pro. La lista de dibujo no incluye la tarjeta gráfica.

| Medida | Resultado |
|---|---|
| Preparar un cuadro a 1920 × 1080 con 8, 32 y 100 pistas | 0.7, 2.1 y 6.2 ms (peor 6.9 ms). A 60 por segundo hay 16.7 ms |
| Ventana real grabando 2 pistas por un dispositivo virtual, con escucha y un fader en movimiento, 20 s | 14 a 24 % de un núcleo, 169 a 182 MB, 0 cortes. La meta de reposo de 2 % sigue sin cumplirse |
| Silenciar desde la página, ida y confirmación en la misma Mac | 7.3 ms (peor 7.7 ms) |

## Lo que todavía no existe

- El tempo es uno para toda la sesión. No hay cambios de tempo.
- Los efectos están probados con señales medidas (curva, umbral, caída), **no de oído** por un ingeniero.
- Nadie ha grabado aún con micrófono y bocinas reales: las pruebas usan dispositivos virtuales de Core Audio.
- Con la entrada simulada la Mac no suena. Se escucha desde la página.
- El diagnóstico son reglas locales, no un modelo de IA.

## Fallos encontrados y corregidos

- **Impacto ensuciaba notas sostenidas.** Su detector seguía la onda y no el volumen. Se vio en el analizador; una prueba con cuatro notas lo cuida ahora.
- **Cortes con poca memoria.** Con el swap casi lleno (15.3 de 16 GB), macOS sacaba de la RAM los búferes de audio y el hilo esperaba a que volvieran: bloques con 30 µs de trabajo tardaban hasta 2.7 ms. Ahora quedan fijos con `mlock` y lo que está por sonar se lee 2 s antes. `--trace` lista cada bloque lento.
- **Entrada equivocada.** Con aparatos distintos de entrada y salida, «Entrada 1» era la del aparato de salida, así que las tomas salían en silencio. Las pruebas anteriores no lo vieron porque no revisaban el contenido con dispositivos. Ahora se comprueba con un clic real.
- Un corte del dispositivo durante una toma se contaba, pero no se anotaba en ella y lo que seguía quedaba adelantado. Ahora la toma deja silencio en su lugar y lo avisa. Probado con un corte simulado.
- Una sesión dañada podía copiarse sobre la última versión buena. Ahora se guarda aparte.
- Dos copias del programa podían abrir la misma sesión y pisarse. Ahora la segunda avisa y no abre.
- Un arrastre cuyo primer paso no cambiaba nada no se podía deshacer. Lo encontró `--check manos`, que hace en el programa corriendo lo que hace el mouse.
- El botón de diagnóstico del celular quedaba apagado después de reconectar.

## Código compartido

Líneas propias, sin pruebas ni herramientas:

| Parte | Líneas |
|---|---|
| Compartido (Blood y la página) | 11,861 |
| Solo macOS (`host.c`, `host.h`, `au_host.m`) | 937 |

Queda en 93 % compartido contra la meta de 90 %. Sube porque creció lo compartido: falta ver cuánto pesan Windows y Linux. Los adaptadores de Windows y Linux se cuentan aparte cuando existan. Generado: `app/page.blood`. Dependencias: 16 paquetes de Blood fijados en `package.lock`.

## Ensayos físicos pendientes

1. Micrófono y bocinas o una interfaz, con cable de loopback para medir la latencia total.
2. Desconectar la interfaz a media toma, reposo de la Mac y cambio de frecuencia.
3. Un celular real por Wi-Fi, en Safari y Chrome.
4. Tracking de 24 entradas durante 2 horas y mezcla de 30 minutos.
5. Todo en Windows x64 y Linux x64.
6. Archivos de más de 4 GiB (falta RF64).
