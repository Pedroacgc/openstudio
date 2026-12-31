# Efectos y masterización

Estado general: **prototipo medido**. Cada efecto pasa pruebas con señales de laboratorio en una Mac M2 Pro. Ningún ingeniero los ha comparado de oído con los productos de referencia, así que no decimos que suenen igual ni mejor.

## Cómo se hicieron

La referencia fueron los manuales y reseñas públicas de FabFilter y iZotope, y la lista de controles que el sistema publica de Ozone 10. No se desarmó ningún programa ni se copiaron código, presets, modelos, gráficos o nombres. El sonido está escrito desde cero en Blood con técnicas publicadas. Todos los ajustes de fábrica son nuestros.

## Qué cubre cada referencia

| Referencia | Aquí | Lo que hace | Lo que falta |
|---|---|---|---|
| Pro-Q | Ecualizador | 24 bandas, 10 formas, 6 a 96 dB por octava, bandas dinámicas y espectrales, fase lineal, estéreo, izquierda, derecha, centro y lados, carácter, analizador antes y después | Fase «natural», pendientes intermedias y corte vertical, dibujar la curva, ver choques entre canales, tomar un pico del espectro |
| Pro-C | Compresor | 14 estilos, umbral, soltar y nivel automáticos, carácter, disparo desde otro canal o por tempo, ecualizador del disparo | Disparo por MIDI, sobremuestreo elegible |
| Pro-L | Maximizador | 9 estilos, pico real, unión de canales en dos tiempos, dither con forma, escucha al mismo volumen | Audio envolvente, elegir hasta 32x |
| Pro-MB | Multibanda | 6 bandas, comprimir o expandir hacia arriba y abajo, rango, disparo externo | Bandas sueltas que no se tocan, fase lineal, disparo distinto por banda |
| Pro-DS | De-esser | Voz sola o cualquier sonido, por banda o completo, anticipación, oír lo que quita | |
| Pro-G | Compuerta | 6 estilos, histéresis, anticipación, disparo externo filtrado | |
| Pro-R | Reverb | Sala, placa y ambiente, duración por tono, distancia, cola cortada, agacharse, congelar | Cargar un espacio grabado (IR), envolvente, ecualizador completo de la cola |
| Saturn | Saturación | 4 bandas, 16 colores, dinámica, realimentación, tono por banda, sin armónicos falsos | 6 bandas, 28 estilos, modulación libre |
| Timeless | Delay | Tempo, ping-pong, cruce, congelar, difuminar, vaivén, filtros | Varias cabezas, modulación libre |
| Volcano | Filtro | 2 filtros, serie o paralelo, 5 ondas, seguidor | 4 filtros, modulación libre |
| Ozone: Maximizer, Dynamics, EQ, Match EQ, Imager, Exciter | Maximizador, Multibanda, Ecualizador, Igualar tono, Imagen estéreo, Excitador | Las funciones centrales de cada módulo | |
| Ozone: Stabilizer, Clarity | Balance | Corrige el tono en 32 bandas hacia 7 metas | |
| Ozone: Spectral Shaper | Suavizador | Baja resonancias por frecuencia | |
| Ozone: Impact, Low End Focus, Bass Control | Impacto, Graves | Golpe por 4 bandas, contraste de graves | |
| Ozone: Vintage Tape, EQ, Limiter, Compressor | Cinta, EQ de bulbos, estilos del Maximizador y del Compresor | Color y curvas de ese tipo | No imitan un aparato en particular |
| Máquinas de cinta en general (Studer A800 de UAD, VTM, T-RackS, CHOW) | Carrete | Memoria magnética (Jiles y Atherton), 4 cintas, 4 velocidades, 3 anchos, calibración, NAB o IEC, polarización, golpe grave, pérdidas de la cabeza, cruce, soplido, vaivén, temblor, desgaste y freno | Eco entre cabezas, cintas de marca. No imita la máquina de nadie |
| Ecualizadores pasivos con bulbos, en general | Bulbo | Subir y bajar graves a la vez, agudos con ancho, recorte, etapa de bulbos y transformador | No imita un aparato en particular |
| Compresores de transistor, en general | Relámpago | Umbral fijo, 4 razones y «todo», ataque desde 20 µs, disparo sin graves | No imita un aparato en particular |
| Compresores ópticos, en general | Luciérnaga | Celda con memoria: suelta rápido al principio y lento después, más lento tras un tramo largo | No imita un aparato en particular |
| Compresores de mezcla, en general | Pegamento | Pasos de ataque y soltar, soltar automático, disparo sin graves, nivel automático | No imita un aparato en particular |
| Multibanda, imagen y limitador de rack | Trío, Horizonte, Techo | Tres bandas con solo y apagado; ancho por zonas con cuidado de mono; limitador de pico real con tres estilos y dither | |
| Medidor de sonoridad | Testigo | LUFS de toda la canción, de 3 s y del momento, rango, pico real, correlación y medio minuto de historia | |
| Control de monitores | Umbral | Volumen, bajito, silencio, mono, sin rack al mismo volumen, tres tipos de bocina | La ganancia de entrada y oírse siguen en cada pista |
| Ecos de cinta con varias cabezas y resorte, en general | Cometa | Tres cabezas a T, 2T y 3T, siete combinaciones, tempo o tiempo libre, repeticiones que se gastan y saturan, vaivén, resorte de dos hilos, ancho y agacharse | No imita un aparato en particular; el resorte suena más limpio que uno de verdad |
| Bocinas giratorias, en general | Órbita | Trompeta y tambor con giro contrario, inercia propia, efecto Doppler, dos micrófonos con distancia y separación, empuje de bulbos | No imita un aparato en particular; sin ruido de motor ni caja de madera |
| Ozone: Master Rebalance, Stem EQ | Rebalance | Voz, bajo y batería, aproximado por posición, tono y golpe | Separación real con un modelo entrenado |
| Ozone: Master Assistant | Masterizar | Escucha toda la mezcla, prepara ecualizador, compresor, maximizador y lo que haga falta, prueba el resultado y lo propone | Aprender de referencias en un paso, metas con modelo |
| Ozone: Unlimiter, Codec Preview, Audiolens | | | No existe |
| Otros que un DAW necesita | Modulación, Utilería, Quitar ruido | Chorus, flanger, phaser, trémolo, paneo, vibrato; polaridad, mono, ancho; ruido parejo | Corrección de tono, amplificadores con cabina |
| Cajas de ritmos en general | Tamborazo 16, Voltaje 16 | 96 sonidos en 6 kits y 16 voces analógicas, todos calculados; 8 patrones de 16 pasos, fuerza, repiques, probabilidad, swing, toque humano, acento, remates, escribir tocando | Notas MIDI, sonidos propios desde un archivo, salida aparte por pad. No imitan el nombre ni el aspecto de ninguna |
| Twin (sintetizador) | | | No existe. Va con MIDI |

## En qué es distinto

- Una sola ventana para todos: mover puntos en la imagen, A y B, ajustes propios y deshacer completo de cada arrastre.
- **Todos** tienen mezcla con lo original, solo centro o lados, igualar volumen y oír solo la diferencia.
- El celular, la terminal y un asistente mueven los mismos controles con los mismos permisos.
- El asistente de masterización enseña antes y después en LUFS, y nada cambia hasta que apruebas.
- El retraso de cada efecto se compensa en toda la mezcla.

## Mediciones

| Prueba | Resultado |
|---|---|
| Ecualizador de fase lineal contra el normal | Menos de 0.6 dB de diferencia |
| Efecto apagado | Idéntico, con el retraso exacto que declara |
| Maximizador | Nunca pasa el techo, ni entre muestras |
| Saturación con 9 kHz | Armónicos falsos a -87 dB |
| Impacto con notas sostenidas | Menos de -60 dB de distorsión, después de corregirlo (antes -32 dB) |
| Masterizar una canción sintética a -14 LUFS | -14.3 LUFS y -1.0 dB de pico real. `ffmpeg` mide lo mismo |
| Exportar 20 s | 0.3 s |
| 16 pistas con 4 efectos cada una y 2 en el máster, 24 s, dispositivos virtuales, bloque 128 | 0 bloques tarde; 99.9 % usa 34 % o menos del tiempo; 0 reservas de memoria en el hilo de audio |
| Carrete a 15 ips, de 100 Hz a 15 kHz | Plano dentro de 1.25 dB |
| Carrete, variación de tono: nada, de fábrica y al máximo | 0.00002 %, 0.04 % y 1.73 % |
| Carrete, soplido en 0, 40 y 100 % | -140, -76 y -51 dB |
| Carrete en una pista, bloque de 128 a 48 kHz | 54 µs, 2 % del tiempo. La Cinta sencilla usa 27 µs |
| Dibujar Carrete en 2312x1232 | 3.4 ms de tarjeta gráfica y 0.03 ms de procesador por cuadro. Abrirlo la primera vez toma 0.2 s |
| Tamborazo 16 y Voltaje 16 en una pista, bloque de 128 a 48 kHz | 34 y 13 µs, 1.3 % y 0.5 % del tiempo |
| Dibujar Tamborazo 16 y Voltaje 16 en 2312x1232 | 2.8 y 2.4 ms de tarjeta gráfica, 0.1 ms de procesador por cuadro |
| Cajas de ritmos: el mismo ritmo en bloques de 128 y de 1024 | El golpe cae en su muestra, y lo exportado repite lo que se oyó |
| Carrete con la ventana abierta y sonido simulado, 28 s | 0 bloques tarde y 0 reservas de memoria. En corridas cortas a veces hubo de 1 a 3 bloques tarde al abrir la ventana |
| Relámpago, 6 dB más de entrada, por razón | Salen 1.52, 0.77, 0.52, 0.32 y 0.32 dB más |
| Relámpago, armónicos falsos | De -119 a -142 dB |
| Bulbo, segundo armónico a 0 VU | -39 dB |
| Luciérnaga, lo que sigue bajando 60 ms y 1 s después | 44 y 26 % tras un golpe corto; 48 y 39 % tras uno largo |
| Testigo contra el medidor de Masterizar | Mismos valores |
| Los once equipos juntos, bloque de 128 a 48 kHz | 220 µs de mediana, 8 % del tiempo |
| Cometa y Órbita en una pista, bloque de 128 a 48 kHz | 47 y 30 µs, 1.8 y 1.1 % del tiempo |
| Órbita, cuánto dobla el tono: frenada, lenta y rápida | 0, 0.33 y 1.95 % |
| Órbita, 1 s después de pedir la rápida | La trompeta va al 76 % de su vuelo y el tambor al 32 % |
| Cometa y Órbita, bloques de 64 y de 1000 | El mismo sonido, sin diferencia |
| Dibujar el rack en 2312x1200 | 3 a 5 ms de tarjeta gráfica y 0.15 ms de procesador por cuadro. Abrirlo la primera vez toma 0.2 s |
| Los nueve con la ventana abierta y sonido simulado, 8 corridas de 13 a 45 s | De 0 a 4 bloques tarde por corrida. El hilo simulado no es de tiempo real; en dos corridas medidas aparte el cálculo nunca pasó de 0.52 ms de 2.67. Falta probarlo con una interfaz real |

## Límites

- El disparo externo desde un canal con más retraso que el que escucha llega tarde.
- Elegir un archivo con ventana y abrir formatos distintos de WAV solo funciona en macOS.
- La salida a audífonos y la principal se compensan por separado.
- Las señales de prueba son sintéticas. Faltan canciones reales y oído.

## Fuentes

[Pro-Q](https://www.fabfilter.com/help/pro-q), [Pro-C](https://www.fabfilter.com/help/pro-c), [Pro-L](https://www.fabfilter.com/help/pro-l), [Pro-MB](https://www.fabfilter.com/help/pro-mb), [Pro-DS](https://www.fabfilter.com/help/pro-ds), [Pro-G](https://www.fabfilter.com/help/pro-g), [Pro-R](https://www.fabfilter.com/help/pro-r), [Saturn](https://www.fabfilter.com/help/saturn), [Timeless](https://www.fabfilter.com/help/timeless), [Ozone](https://www.izotope.com/en/products/ozone/getting-started) y reseñas de Sound on Sound. Para Carrete: [Studer A800 de UAD](https://www.uaudio.com/uad-plugins/products/studer-a800-tape-recorder), [Virtual Tape Machines](https://slatedigital.com/virtual-tape-machines/), [T-RackS Tape](https://www.soundonsound.com/reviews/ik-multimedia-t-racks-tape-machine-collection) y el [artículo de Chowdhury](https://dafx.de/paper-archive/details/Z5Ow_E5YHVxvndTAyeEuzA). Su programa tiene licencia GPL y no se leyó.
