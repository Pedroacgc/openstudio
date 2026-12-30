# Versiones

Lo que cambió en cada versión de OpenStudio, de la más nueva a la más vieja. Mientras el número empiece con 0 es un prototipo: algo puede cambiar de una versión a otra.

Lo que ya está en `main` y todavía no sale en una versión vive en [`cambios/`](cambios/LEEME.md).

<!-- versiones -->

## 0.2.0 · 30 de diciembre de 2026

El rack y las cajas de ritmos se han probado con sonido simulado, todavía no con una interfaz real ni comparados de oído.

### Nuevo

- Tamborazo 16, una caja de ritmos en 3D con 16 pads, 6 kits y 96 sonidos, para armar un ritmo sin salir del estudio.
- Voltaje 16, una caja de ritmos analógica en 3D con 16 voces, cada una con su botón y su volumen a la mano, acento y remates automáticos.
- Ocho patrones de hasta 16 pasos en cada caja, que se tocan solos o uno tras otro.
- Cada paso puede sonar suave, normal, fuerte, repetirse dos, tres o cuatro veces, o sonar solo a veces.
- Vista de rejilla con todos los sonidos y sus pasos a la vez: arrastra a los lados para pintar y hacia arriba para cambiar la fuerza.
- Toca los pads mientras suena la canción y quedan escritos en su paso.
- Volumen, paneo, afinación, caída, tono y saturación para cada sonido, y swing y toque humano para todo el ritmo.
- 18 puntos de partida listos para usar en «Ajustes», y copiar, pegar o borrar un patrón con un clic.
- Una sesión que solo tiene ritmo ya se puede exportar.
- Rack de estudio en 3D: nueve equipos nuevos en un mueble de madera, con perillas, agujas, bulbos y pantallas que siguen al sonido.
- Bulbo, un ecualizador con bulbos y transformador que deja subir y bajar graves a la vez.
- Relámpago, un compresor de transistor muy rápido, con cuatro razones y «todo».
- Luciérnaga, un compresor óptico que suelta como una celda de luz.
- Trío, un compresor de tres bandas con solo y apagado en cada una.
- Pegamento, un compresor para unir la mezcla, con soltar automático.
- Horizonte, para abrir o cerrar el estéreo sin perder el mono, con su pantalla de imagen.
- Techo, un limitador de pico real con tres estilos y dither.
- Testigo, un medidor de LUFS, pico real, rango y correlación con medio minuto de historia.
- Umbral, un control de escucha para la salida principal: volumen, bajito, mono, sin rack y tres tipos de bocina. Nunca cambia lo que se exporta.
- Cadena «Rack de masterización», lista para la salida principal.
- El pico real se mide con más precisión: antes podía quedarse corto unas décimas.

### Mejoras

- Logo e ícono nuevos: cuatro teclas, naranja, turquesa, amarilla y azul, en la app, la ventana, el control del celular y la página.
- Colores nuevos en todo el estudio: carbón cálido de fondo, amarillo claro para lo que está encendido y doce colores de pista más vivos.
- La pantalla de inicio recibe con dieciséis teclas y una luz que las recorre.
- Los botones de cerrar y minimizar de macOS ya no tapan los controles de arriba a la izquierda.
- La página del proyecto usa la misma identidad.
- La página y la portada de GitHub muestran lo nuevo de cada versión, con su lista de mejoras.
- La página muestra el número de la última versión y lleva a la lista de mejoras.

## 0.1.0 · 30 de diciembre de 2026

Primera versión pública. Se compila desde el código en Mac con Apple Silicon y se ha probado con dispositivos de audio virtuales, no con una interfaz real.

### Nuevo

- Grabación de varias pistas con cuenta de entrada, ciclo, punch, pistas estéreo y tomas para armar la mejor. La toma se recupera si el programa se cierra de golpe.
- Edición sin tocar el audio original: mover, cortar, recortar, copiar, fundidos, ganancia y deshacer.
- Mezclador con buses, envíos, mezclas de audífonos y efectos en cualquier orden.
- Automatización de volumen, panorama, silencio, envíos y efectos, dibujada o grabada con la mano.
- 24 efectos propios, entre ellos Carrete, una máquina de cinta en 3D.
- Medidor LUFS y asistente de masterización que propone y espera tu aprobación.
- Audio Units de otras marcas, cada uno en su propio proceso.
- Importar audio y exportar la mezcla o cada pista en WAV, FLAC o AAC.
- Control desde el navegador del celular, con permisos por persona. La conexión por red va sin cifrar.
- Atajos de teclado, con la lista completa en la tecla ?.
- Terminal (`openstudioctl`) y servidor MCP para asistentes de IA.
