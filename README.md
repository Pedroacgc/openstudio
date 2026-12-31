<img src="site/icono.svg" width="88" alt="Logo de OpenStudio: cuatro teclas, naranja, turquesa, amarilla y azul">

# OpenStudio

[![Versión](https://img.shields.io/github/v/release/Pedroacgc/openstudio?label=versi%C3%B3n&color=f2701c)](https://github.com/Pedroacgc/openstudio/releases) [![Pruebas](https://github.com/Pedroacgc/openstudio/actions/workflows/pruebas.yml/badge.svg?branch=main&event=push)](https://github.com/Pedroacgc/openstudio/actions/workflows/pruebas.yml)

[English](README.en.md) · [Página](https://openstudio.fronios.dev) · [Versiones](CHANGELOG.md) · [Cómo colaborar](CONTRIBUTING.md) · [Licencia MIT](LICENSE)

El estudio de grabación de código abierto, para que cada quien lo modifique a su gusto. Graba, edita, mezcla y masteriza, y está escrito en [Blood](https://github.com/anomalyco/blood).

> [!WARNING]
> Es un **prototipo**. Funciona en una Mac M2 Pro con macOS 26.6 y se ha probado con dispositivos de audio virtuales, no con una interfaz real. Windows y Linux son la meta, pero su audio está sin escribir. Todavía no hay instalador: se compila.

![Ventana](docs/img/ventana.png)

<!-- novedades -->
## Lo nuevo en la 0.3.0

Todo esto se ha probado con sonido simulado, todavía no con una interfaz real ni de oído. Tampoco se ha probado el QR con un celular real por Wi-Fi.

### Nuevo

- Conecta un celular con un QR sin salir de la ventana: enciende «Acceso por Wi-Fi», elige el papel y escanea. Empieza apagado en cada sesión.
- Lista de conectados con nombre, papel, qué escucha cada quien y desde cuándo, con un botón para quitar a uno o a todos.
- Cada persona escribe su nombre en su celular y así aparece en el estudio.
- Control de la IA: con tu permiso, Claude mezcla, edita, graba, masteriza, importa y exporta. Se enciende en la ventana y empieza apagado en cada sesión.
- La IA oye cada pista y la mezcla sin exportar: volumen, espectro, resonancias, estéreo, ruido, daños y pistas que chocan.
- Lista de todo lo que hizo la IA, con un botón para volver la mezcla a como estaba.
- Panel para conectar Claude copiando una sola línea.
- Cometa, un eco de cinta en el rack 3D: tres cabezas, repeticiones que se gastan y un resorte. Un cometa recorre la cinta y ves el resorte temblar.
- Órbita, una bocina giratoria en el rack 3D: la trompeta y el tambor toman vuelo cada uno a su paso y abren a los lados lo que grabaste en mono.
- Seis ajustes listos para Cometa y seis para Órbita.
- Jala uno o varios audios desde Finder y suéltalos en la pista y el momento que quieras. Una línea marca dónde van a empezar; en el espacio vacío se crean pistas nuevas y todo se deshace con Cmd Z.

### Mejoras

- El panel del celular tiene un diseño nuevo, y el código se renueva solo mientras está abierto.

[Ver la 0.3.0](https://github.com/Pedroacgc/openstudio/releases/tag/v0.3.0) · [Todas las versiones](CHANGELOG.md)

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
