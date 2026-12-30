# Versiones

Lo que cambió en cada versión de OpenStudio, de la más nueva a la más vieja. Mientras el número empiece con 0 es un prototipo: algo puede cambiar de una versión a otra.

Lo que ya está en `main` y todavía no sale en una versión vive en [`cambios/`](cambios/LEEME.md).

<!-- versiones -->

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
