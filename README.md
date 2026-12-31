<img src="site/icono.svg" width="88" alt="Logo de OpenStudio: cuatro teclas, naranja, turquesa, amarilla y azul">

# OpenStudio

[![Versión](https://img.shields.io/github/v/release/Pedroacgc/openstudio?label=versi%C3%B3n&color=f2701c)](https://github.com/Pedroacgc/openstudio/releases) [![Pruebas](https://github.com/Pedroacgc/openstudio/actions/workflows/pruebas.yml/badge.svg?branch=main&event=push)](https://github.com/Pedroacgc/openstudio/actions/workflows/pruebas.yml)

[English](README.en.md) · [Página](https://openstudio.fronios.dev) · [Versiones](CHANGELOG.md) · [Cómo colaborar](CONTRIBUTING.md) · [Licencia MIT](LICENSE)

El estudio de grabación de código abierto, para que cada quien lo modifique a su gusto. Graba, edita, mezcla y masteriza, y está escrito en [Blood](https://github.com/anomalyco/blood).

> [!WARNING]
> Es un **prototipo**. Funciona en una Mac M2 Pro con macOS 26.6 y se ha probado con dispositivos de audio virtuales, no con una interfaz real. Windows y Linux son la meta, pero su audio está sin escribir. Todavía no hay instalador: se compila.

![Ventana](docs/img/ventana.png)

<!-- novedades -->
## Lo nuevo en la 0.2.0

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

[Ver la 0.2.0](https://github.com/Pedroacgc/openstudio/releases/tag/v0.2.0) · [Todas las versiones](CHANGELOG.md)

<!-- /novedades -->

## Abrirlo

Necesitas una Mac con Apple Silicon, macOS 15 o posterior y las Xcode Command Line Tools (`xcode-select --install`). Instala Blood; la versión que usa el proyecto se baja sola:

```bash
curl -fsSL https://blood-lang.org/install.sh | sh
```

Una vez por terminal:

```bash
export PATH="$HOME/.blood/bin:$PATH"
```

Compilar y armar la app:

```bash
blood build bdaw_app.main -o build/openstudio && blood build bdaw_app.ctl.main -o build/openstudioctl && python3 tools/make_app.py
```

```bash
open "build/OpenStudio.app"
```

La primera ventana deja crear o abrir una sesión y elegir micrófono y salida. Las sesiones quedan en `~/Music/OpenStudio`. La firma es local: la app sirve en la Mac donde la compilas, no para repartirla. Usa audífonos si enciendes E (escucharte), o las bocinas se acoplan con el micrófono.

![Inicio](docs/img/inicio.png)

Desde la terminal, sin esa ventana y con la entrada simulada:

```bash
build/openstudio sessions/prueba --sim
```

Con un dispositivo real, `build/openstudio --devices` da la lista:

```bash
build/openstudio sessions/mia --in ENTRADA_UID --out SALIDA_UID --block 128
```

Al arrancar imprime la dirección de la página de control. Empieza respondiendo solo en esta computadora. Para abrirla a tu red usa el botón del celular en la ventana, o `--lan IP` desde la terminal. La conexión va **sin cifrado**: úsala solo en una red tuya.

![Atajos](docs/img/atajos.png)

La tecla **?** muestra todos los atajos dentro del programa. Siguen lo habitual en Logic Pro donde existe la misma función. Los principales:

| Tecla | Hace |
|---|---|
| Espacio, R, Enter | Reproducir o detener, grabar, volver al inicio |
| Coma, punto | Un compás atrás o adelante; con Opción, cuatro |
| C, U, P, K, Mayús K | Ciclo, ciclo sobre lo elegido, punch, metrónomo, cuenta de entrada |
| Izquierda, derecha | Elegir la región anterior o siguiente; con Opción la mueven un tiempo, y con Mayús Opción un compás |
| T, Cmd D, Cmd X, Cmd C, Cmd V | Dividir en el cursor, repetir, cortar, copiar, pegar en el cursor |
| Cmd A, ;, Borrar | Elegir todas, llevar al cursor, quitar |
| Arriba, abajo | Elegir canal; con Mayús cambian el volumen 1 dB |
| M, S, Control R, Control I | Silenciar, solo, preparar para grabar, oír la entrada |
| X, I, A, E | Mezclador, ajustes del canal, automatización, agregar efecto |
| Z, Cmd con flechas | Ver lo elegido o todo; acercar, alejar y altura de las pistas |
| Cmd Opción A, Cmd Opción N | Pista nueva; menú de canales nuevos |
| Cmd I, Cmd B | Importar audio; masterizar y exportar |
| Cmd Z, Mayús Cmd Z | Deshacer, rehacer |

| Con el mouse | Hace |
|---|---|
| Arrastrar una región | Moverla. Los bordes la recortan y las esquinas de arriba le dan entrada o salida suave. Con Opción se copia |
| Clic derecho | Menú del canal o de la región: nombre, color, orden, proteger, borrar |
| Cmd con la rueda | Acercar o alejar el tiempo |
| Doble clic en un fader | Volver a 0 dB |

## Conectar un celular

<img src="docs/img/celular.png" width="300" alt="Panel con el acceso por Wi-Fi, el QR y la lista de conectados">

1. Presiona el botón del celular, arriba a la derecha, y enciende **Acceso por Wi-Fi**. Siempre empieza apagado.
2. Elige con qué papel entra: ingeniero, operador, músico (solo su mezcla de audífonos) u oyente.
3. Escanea el QR desde un celular en la misma red. Cada código sirve una vez y cambia solo.

Abajo del QR ves quién está conectado, su papel y qué escucha, y quitas a uno o a todos. Cada quien puede escribir su nombre en su celular. Al apagar el acceso se desconectan los que entraron por la red. Si macOS pregunta si permites conexiones entrantes, acéptalas.

## Grabar por vueltas y armar la mejor toma

![Tomas](docs/img/tomas.png)

Arrastra en la franja de arriba de la regla para marcar el **ciclo**, y en la de abajo para el **punch**. Al grabar en ciclo, cada vuelta queda como una toma. El botón «4 tomas» de la pista las abre: desliza sobre la parte que quieras de cada una y esa suena. Los cruces se hacen solos. Con punch, la canción arranca dos compases antes y solo entra lo que cae en el tramo rojo. El menú de «+» crea pistas estéreo.

Lo grabado se adelanta lo que tardan los efectos y el aparato. En un dispositivo virtual el error fue de 0 muestras. **Falta medirlo con una interfaz real.**

## Traer audios

![Soltar audios](docs/img/soltar.png)

Jala uno o varios audios desde Finder a la ventana. Una línea marca dónde van a empezar, ajustada al compás si el imán está encendido (N).

- **Sobre una pista:** el audio queda ahí. Si son varios, el primero va en esa pista y cada uno de los demás en una pista nueva, todos en el mismo momento.
- **En el espacio vacío o sobre una pista protegida:** cada audio crea su pista.
- **Fuera de las pistas**, por ejemplo sobre la mezcladora: pistas nuevas desde el inicio, igual que con Cmd I.

Una pista vacía se hace estéreo si el audio lo es. Una pista mono que ya tiene regiones se queda mono y el audio entra mezclado a un canal. Los archivos se copian a la sesión y un solo Cmd Z quita todo lo que soltaste.

## Automatización

![Curvas](docs/img/curvas.png)

La tecla **A** muestra una curva debajo de cada pista. Un clic pone un punto, arrastrarlo lo mueve, dos clics lo quitan y con Alt se dibuja a mano. El primer botón elige qué se mueve: volumen, panorama, silencio, envíos o cualquier control de un efecto. El segundo dice qué pasa si mueves el control:

| Modo | Al mover el control |
|---|---|
| Leer | Sube o baja la curva completa |
| Tocar | Mientras suena, se escribe hasta que lo sueltas |
| Sostener | Mientras suena, se escribe hasta detener |
| Apagada | La curva se guarda y nada la sigue |

Funciona igual desde el celular, cuyos faders siguen la curva. Las curvas todavía no se mueven junto con las regiones.

## Efectos y masterización

![Ecualizador](docs/img/ecualizador.png)

Hay 37 efectos propios, contando dos cajas de ritmos. En el mezclador, «+ Efecto» abre la lista y un clic en un efecto abre su ventana; con clic derecho se apaga. En la imagen, dos clics agregan una banda y arrastrar la mueve. El botón de la diana abre **Masterizar**: mide en LUFS, propone la cadena final, exporta la mezcla o cada pista aparte en WAV, FLAC o AAC, y trae audio de otros programas. Qué cubre y qué falta: [docs/efectos.md](docs/efectos.md).

### Carrete, la máquina de cinta en 3D

![Carrete](docs/img/carrete.png)

Está en «+ Efecto», familia Color. Las perillas se mueven en la propia máquina: arrastra hacia arriba o abajo, con Shift más fino, dos clics las regresan. El botón rojo frena la cinta y el sonido con ella. Un clic en las agujas cambia su referencia entre -12, -14 y -18 dB. Arrastra el fondo para girar la máquina y dos clics la regresan. Todos los controles, con los que no caben en la máquina, están también abajo y se pueden automatizar. Lo que se mueve sale del motor: velocidad de la cinta, nivel, magnetismo y variación de tono.

### El rack de estudio en 3D

![Rack de estudio](docs/img/rack.png)

Once equipos en un solo mueble: **Bulbo** (ecualizador), **Relámpago** (compresor de transistor), **Luciérnaga** (compresor óptico), **Trío** (multibanda), **Pegamento** (compresor de mezcla), **Horizonte** (imagen estéreo), **Techo** (limitador de pico real), **Testigo** (medidor), **Umbral** (control de escucha), **Cometa** (eco de cinta con tres cabezas y resorte) y **Órbita** (bocina giratoria). Están en «+ Efecto», familia Rack 3D, y las cadenas traen «Rack de masterización» ya armada. El mueble muestra los que tiene ese canal, en su orden.

Las perillas se mueven en el propio equipo: arrastra hacia arriba o abajo, con Shift más fino, dos clics las regresan. Un clic en otro equipo lleva la cámara a él, y «Rack completo» o dos clics en una carátula los muestran todos. Un clic en una aguja la cambia entre lo que baja y el nivel de salida. Agujas, luces y pantallas siguen al motor.

Cometa repite lo que entra en una cinta que gira frente a tres cabezas: prende una, dos o las tres, a su tiempo o al de la canción. Sus repeticiones se gastan, bailan y pueden pasar por un resorte. Va muy bien en un canal de efectos, al que se le manda la voz o la guitarra.

Órbita hace girar el sonido en una trompeta y un tambor, cada uno con su peso: cambia de lenta a rápida y los oyes tomar vuelo. Abre a los lados una guitarra, un órgano o un sintetizador grabados en mono.

Umbral solo va en la salida principal: cambia lo que oyes en las bocinas y nunca lo que se exporta, lo que se mide ni lo que va a audífonos.

### Tamborazo 16 y Voltaje 16, las cajas de ritmos en 3D

![Tamborazo 16](docs/img/tamborazo.png)

Están en «+ Efecto», familia Instrumentos, y suman su sonido al canal donde las pongas. **Tamborazo 16** trae 6 kits de 16 sonidos. **Voltaje 16** es analógica: una voz por canal con su volumen a la mano, acento y un remate que entra solo cada 2, 4, 8 o 16 vueltas (toca el patrón H). Ningún sonido es una grabación: todos se calculan mientras suenan.

![Voltaje 16](docs/img/voltaje.png)

- Toca un pad para oírlo y elegirlo. Los 16 botones de abajo prenden sus pasos.
- Arrastra un paso hacia arriba o abajo para cambiarlo: suave, normal, fuerte, dos, tres o cuatro golpes, o a veces.
- Con **Escribir** y la canción sonando, lo que toques queda en su paso.
- **Rejilla** muestra los 16 sonidos a la vez y se pinta arrastrando.
- «Ajustes» trae ritmos para empezar.

También se escriben con una orden, un renglón por sonido: `-` nada, `o` suave, `x` normal, `X` fuerte, `2` `3` `4` repiques, `?` a veces.

```bash
build/openstudioctl do fx_add targets=voz fx=volt
```

```bash
build/openstudioctl do beat_set targets=voz fx=volt param=A1 label=X-----X---x-----
```

### Plugins de otras marcas

En «+ Efecto», el botón «Plugins» muestra los Audio Units instalados. Al elegir uno se abre su propia ventana. Cada plugin corre en su propio proceso: si se cierra, se cuelga o da números inválidos, la grabación y la mezcla siguen sin él, y «Abrir otra vez» lo recupera con sus ajustes.

![Plugin](docs/img/plugin.png)

```bash
build/openstudioctl plugins ozone
build/openstudioctl do fx_add targets=voz fx=aufx.dcmp.appl
build/openstudioctl plugin abrir 5
```

Un plugin suma dos bloques de retraso más el suyo; todo queda emparejado. Todavía no hay sidechain, instrumentos ni automatización de sus parámetros.

## Terminal y asistentes

Con el programa abierto:

```bash
blood build bdaw_app.ctl.main -o build/openstudioctl && build/openstudioctl state
```

```bash
build/openstudioctl do send_set selection="tracks name:voz" bus=hall db=-18
```

```bash
build/openstudioctl import cancion.wav
```

```bash
build/openstudioctl master -14
```

`approve` aplica la propuesta. `export` guarda la mezcla en la carpeta `mezclas` de la sesión: `export 24`, `export flac`, `export aac`. Con `pistas` sale un archivo por pista y por bus, y con `ciclo` solo ese tramo:

```bash
build/openstudioctl export pistas 24 ciclo
```

`build/openstudioctl` sin nada más muestra la ayuda.

### Control de la IA

![Panel del asistente de IA](docs/img/ia.png)

Claude, o cualquier asistente compatible con MCP, puede ver la sesión, oírla y ayudarte a mezclar y masterizar. Abre el panel de la estrella, copia la línea que conecta Claude y pégala una vez en Terminal. Para otro asistente, el comando es la ruta completa de `openstudioctl` con el argumento `mcp`.

- **Apagado**, como empieza cada sesión: ve, escucha y propone. Tú apruebas en la ventana.
- **Encendido**, solo desde la ventana: también aplica cambios, edita, graba, masteriza, importa y exporta. Todo queda en una lista, los cambios de la mezcla se deshacen con Cmd Z y un botón la regresa a como estaba.

Oye sin exportar y sin detener la música: volumen en LUFS, pico real, espectro, resonancias, estéreo, ruido, daños y pistas que chocan. También desde la terminal:

```bash
build/openstudioctl analyze tracks
```

No maneja los parámetros internos de plugins de otros fabricantes, los celulares, el Wi-Fi ni los dispositivos de audio. Sus medidas no sustituyen tu oído.

## Probar

| Comando | Qué prueba |
|---|---|
| `blood test` | Motor, comandos, diagnóstico y ventana |
| `python3 tools/e2e.py` | El programa completo desde fuera: vínculo, grabación, `kill -9`, disco lleno, importar, masterizar y exportar. Unos 25 s |
| `python3 tools/e2e.py --device ENTRADA SALIDA` | Lo mismo por Core Audio |
| `python3 tools/e2e.py --soak 30 --device ENTRADA SALIDA` | Ventana, grabación, escucha y fader a la vez |
| `blood build bdaw_app.draw_bench.main -o build/draw_bench && build/draw_bench` | Tiempo de cada cuadro con 8, 32 y 100 pistas |
| `blood build bdaw_app.deck_bench.main -o build/deck_bench && build/deck_bench` | Las máquinas en 3D en la tarjeta gráfica real y lo que cuesta su sonido |
| `python3 tools/tokens.py` | Tokens de cada ruta de control. Necesita `tiktoken` |
| `blood build bdaw_app.bench.main -o build/bench && build/bench` | 256 pistas, Blood contra C |
| `build/au_host list` y `build/au_host test aufx dcmp appl editor.png` | Un plugin AU con su editor, en otro proceso |

`build/au_host` debe estar junto a `build/openstudio` para usar plugins. `tools/make_app.py` lo compila y lo mete a la app; a mano se compila así:

```bash
clang -fobjc-arc -O2 -Wall -Wno-unguarded-availability-new -o build/au_host plugins/au_host.m -framework AVFoundation -framework AudioToolbox -framework Cocoa -framework CoreAudioKit
```

Si cambias `web/remote.html`, corre `python3 tools/embed_page.py` antes de compilar.

## Dónde está cada cosa

- `engine/`: sesión, mezcla, comandos y diagnóstico. Sin acceso al sistema.
- `app/`: programa, ventana, servidor, disco. `app/native/host.c` es el adaptador de Core Audio.
- `app/solid.blood` y `app/native/scene.m`: dibujo en 3D para cualquier efecto. `app/deck.blood` es la máquina de Carrete, `app/rack.blood` el rack de estudio y `app/tamborazo.blood` las cajas de ritmos, cuyo sonido está en `engine/tamborazo.blood` y `engine/volt.blood`.
- `plugins/`: programa que corre un plugin en su propio proceso. El otro lado está en `app/native/plug.c`.
- `docs/contra-logic.md`: qué falta para competir con Logic Pro y en qué orden.
- `docs/efectos.md`: qué hace cada efecto, qué falta y mediciones.
- `docs/viabilidad.md`: riesgos, matriz por plataforma, mediciones y pendientes.
- `docs/requisitos.md`: mapa de requisitos. `docs/decisiones.md`: decisiones.
- `site/`: la página openstudio.fronios.dev.

Por dentro, los paquetes conservan el nombre corto `bdaw`, del primer nombre del proyecto (Blood DAW). Por eso ves `bdaw_app.main` al compilar y variables como `BDAW_HOME`.

## Colaborar

Todos los cambios entran por pull request, con pruebas y una revisión antes de fusionar. Empieza en [CONTRIBUTING.md](CONTRIBUTING.md). Para reportar una falla de seguridad, sigue [SECURITY.md](SECURITY.md).

## Licencia

[MIT](LICENSE). OpenStudio es un proyecto independiente, sin relación con Apple, Avid, FabFilter, iZotope ni las otras marcas que se mencionan como referencia.
