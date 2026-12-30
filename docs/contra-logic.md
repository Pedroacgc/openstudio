# OpenStudio contra Logic Pro · 30 de diciembre de 2026

Comparado con el índice de la [guía de Logic Pro 13](https://support.apple.com/guide/logicpro/welcome/mac) y su [página de producto](https://www.apple.com/logic-pro/specs/). Lo nuestro se revisó en el código.

**Conclusión:** hoy se puede grabar, editar lo básico, mezclar con efectos propios y sacar un máster. Todavía no reemplaza a Logic en un trabajo pagado. Lo impiden dos cosas:

1. Nadie ha grabado con micrófono, interfaz y bocinas reales.
2. No hay afinación ni ajuste de tiempo de la voz.

**Ya resuelto el 30 de diciembre (etapa 1, prototipo):** cuenta de entrada, ciclo, punch, tomas para armar la mejor, pista estéreo, fundido cruzado y compensación de latencia. Probado con entrada simulada y con dispositivos virtuales de Core Audio, no con una interfaz.

**Ya resuelto el 30 de diciembre (etapa 2, primera parte, prototipo):** automatización de volumen, panorama, silencio, envíos y efectos, dibujada o grabada con la mano desde la ventana o el celular.

## Grabar

| Función | Logic | OpenStudio | Prioridad |
|---|---|---|---|
| Grabar varias pistas secas y recuperar tras un cierre | Sí | Sí, probado con dispositivos virtuales | Falta equipo real |
| Cuenta de entrada, ciclo, punch, reemplazar | Sí | Sí, exacto a la muestra | Falta equipo real |
| Carpetas de tomas y comping | Sí | Sí: cada vuelta es una toma y se desliza sobre la parte que se quiere. Falta guardar varias versiones armadas | 2 |
| Pista estéreo | Sí | Sí, un archivo de dos canales | |
| Compensar la latencia de la interfaz | Sí | Sí, con lo que reporta el controlador. Falta un ajuste a mano si la interfaz reporta mal | Falta equipo real |
| Capturar lo que tocaste sin haber grabado | Sí | No | 2 |
| Monitoreo de baja latencia (saltar efectos lentos) | Sí | No | 2 |
| Archivos de 24 bits y de más de 4 GB | Sí | Solo 32 flotante, hasta 4 GB | 2 |
| Mezcla propia de audífonos para cada músico | Con envíos y Logic Remote | Sí, desde el navegador con permiso por persona | Ventaja nuestra |

## Editar

| Función | Logic | OpenStudio | Prioridad |
|---|---|---|---|
| Mover, copiar, cortar, recortar, fundidos, ganancia, deshacer | Sí | Sí | |
| Fundido cruzado automático | Sí | Sí, 10 ms de igual potencia. Se cambia por orden, falta el control en la ventana | 2 |
| Marcadores y secciones de la canción | Sí | No | 2 |
| Cambios de tempo y compás | Sí | Uno para toda la sesión | 2 |
| Afinar y ajustar tiempo (Flex) | Sí | No | 2 |
| Quitar silencios, normalizar, invertir | Sí | No | 2 |
| Detectar el tempo de una grabación | Sí | No | 3 |

## Mezclar

| Función | Logic | OpenStudio | Prioridad |
|---|---|---|---|
| Fader, panorama, buses, envíos, inserts, disparo externo | Sí | Sí | |
| Automatización de volumen, panorama y efectos | Sí | Sí, con leer, tocar, sostener y apagada. Falta que siga a las regiones, curvas suaves y ver varias a la vez | 2 |
| Audio Units de otras marcas en la mezcla | Sí | Sí, cada uno en su proceso. Faltan sidechain, instrumentos y automatizar sus parámetros | 1 |
| Grupos y VCA | Sí | No | 2 |
| Carpetas de pistas, congelar, convertir a audio | Sí | No | 2 |
| Panorama estéreo y binaural | Sí | Solo balance | 2 |
| Superficies de control (Mackie, teclados) | Sí | No | 3 |
| Reverb con espacios grabados, pedales y amplificadores | Sí | No | 3 |

## Masterizar y entregar

| Función | Logic | OpenStudio | Prioridad |
|---|---|---|---|
| Medidor LUFS y pico real, maximizador, asistente | Sí | Sí. El nuestro propone y espera aprobación | |
| Exportar la mezcla | Varios formatos | WAV de 16, 24 y 32, FLAC y AAC | |
| Exportar cada pista por separado | Sí | Sí, pistas y buses con sus efectos, alineados. Sumados dan la mezcla antes del máster | |
| Elegir el tramo | Sí | Sí, el del ciclo | |
| MP3 y elegir la frecuencia | Sí | No. macOS no trae codificador de MP3: pide una biblioteca externa | 2 |
| Ordenar varias canciones de un disco | No es su fuerte | No | 3 |
| Dolby Atmos | Sí | No | Después |

## Componer

Logic trae instrumentos, sonidos, editor de notas, secuenciador, partitura, músicos virtuales, separación de voces y asistente. Nosotros tenemos dos cajas de ritmos con secuenciador y nada de MIDI. Es la parte más grande y la que menos ayuda a grabar, mezclar y masterizar, así que va al final: entrada MIDI, editor de notas, sampler y un sintetizador.

## Confianza

| Función | Estado |
|---|---|
| Sesión de 2 horas con 24 entradas | Sin probar |
| Desconectar la interfaz, dormir la Mac, cambio de reloj | Sin probar |
| Comparar los efectos de oído | Sin probar |
| Copias por versión de la sesión | Una copia anterior |
| Firma para repartir la app y actualizaciones | No existe |
| Windows y Linux | Sin empezar |

## Orden de trabajo

1. **Grabar en serio (hecho, falta equipo real):** cuenta, ciclo, punch, tomas y comping, pista estéreo, latencia, fundido cruzado.
2. **Mezclar en serio:** automatización (hecha), exportar pistas (hecho), plugins AU (hecho), grupos y VCA.
3. **Pulir la voz:** afinación, tiempo, quitar silencios, marcadores, cambios de tempo.
4. **Aguante:** 2 horas con 24 entradas, desconexiones, archivos grandes, instalador firmado.
5. **Componer:** MIDI, editor de notas, sampler y sintetizador.

La prueba con equipo real corre en paralelo desde el paso 1, porque necesita a una persona con interfaz, micrófono y bocinas.

## En qué podemos ganar

No en cantidad de sonidos. Sí en: mezcla por músico desde cualquier celular sin instalar nada, órdenes claras para asistentes de IA con aprobación, un máster medido y explicado, y más adelante la misma app en Windows y Linux, donde Logic no existe.
