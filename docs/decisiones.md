# Decisiones

| # | Decisión | Por qué | Cuándo revisarla |
|---|---|---|---|
| 1 | Blood 0.0.27 fijo | Es prealfa y cambia sin aviso | Al subir de versión, con todas las pruebas |
| 2 | El mezclador corre en Blood dentro del hilo de audio | Cero reservas medidas y 1.5 veces el tiempo de C | Si una versión nueva reserva memoria o traba el hilo |
| 3 | C solo para Core Audio y Objective-C solo para AU | Blood no tiene esas interfaces | Si Blood las ofrece |
| 4 | El plan de mezcla es un arreglo plano que se cambia con un atómico | El hilo de audio no espera a nadie | |
| 5 | Ventana, celular y pruebas usan el mismo registro de órdenes | Un solo sistema de permisos, deshacer y no repetir | |
| 6 | La toma seca se copia antes de la mezcla, en WAV flotante de 32 bits | Nada del monitoreo la altera | Agregar RF64 y PCM 24 |
| 7 | Deshacer regresa la mezcla y nunca esconde una toma | Primero la integridad de la toma | Con comping |
| 8 | Página solo en esta computadora por defecto | No hay cifrado confiable todavía | En H2 |
| 9 | Diagnóstico de silencio con reglas, sin modelo | Funciona sin internet ni pago | |
| 10 | Cada plugin en su proceso | Una falla no tumba el estudio | Medido: cuatro plugins en fila a 64 muestras, 0 bloques tarde y 85 µs de máximo |
| 11 | MCP con pocas herramientas generales, no una por orden: buscar, consultar, diagnosticar, escuchar, proponer, aplicar y trabajos | Un catálogo corto, y una orden nueva no agrega herramientas | Con la prueba de tareas en un modelo real |
| 12 | Un asistente por MCP empieza sin poder aplicar: propone y la persona aprueba en la ventana. Ver la 48 | Un nombre de pista malicioso no puede cambiar la mezcla | |
| 13 | La terminal usa un puerto propio en esta computadora y una clave nueva en cada arranque | Compartir la página en la red nunca comparte la terminal | Cambiar a socket Unix si Blood lo permite |
| 14 | Ventana con la organización de Logic Pro (inspector, pistas, mezclador, transporte) y diseño propio | Quien viene de otro estudio la reconoce. No se copian íconos ni gráficos: los íconos se dibujan en `parts.blood` | |
| 15 | Un músico solo mueve los envíos a su mezcla y el volumen de ella, y solo escucha esa | La regla vive en el registro de órdenes, no en la página | |
| 16 | Editar una región nunca toca su archivo: guarda desde dónde y cuánto se oye | Todo recorte se puede deshacer | |
| 17 | Una región borrada sale de la mezcla, pero su archivo se queda en la carpeta | Primero la integridad de la toma | Al agregar «limpiar archivos sin usar» |
| 18 | Reemplazada por la 22 | | |
| 19 | El metrónomo sale por la salida y la escucha, después de la mezcla | No puede quedar grabado ni exportado | |
| 20 | Desde la primera ventana, la salida toma la frecuencia de la sesión y al cerrar recupera la suya | Sin eso una sesión a 48 kHz no abre con bocinas a 44.1 | Si molesta a otras apps que estén sonando |
| 21 | Una sesión nueva empieza con E apagado en todas las pistas | Micrófono y bocinas de la laptop se acoplan | |
| 22 | Cada canal tiene una cadena de efectos en cualquier orden, con repetidos | Una suite completa pide armar cadenas libres | |
| 23 | Los efectos se escriben desde manuales públicos y técnicas publicadas. No se desarma ni se copia código, presets, nombres ni aspecto de FabFilter o iZotope | Son de otros | |
| 24 | El asistente de masterización usa reglas y mide su resultado, sin modelo | Funciona sin internet ni pago, y explica qué hizo | Al tener proveedor de IA |
| 25 | Separar voz y batería es aproximado y así se anuncia | Hacerlo bien pide un modelo entrenado | Con un modelo de licencia clara |
| 26 | Una toma es un solo archivo continuo, también en ciclo, con punch y con cuenta. Las vueltas y el tramo son ventanas sobre él | Nada se pierde al dar la vuelta, y se puede alargar una región hasta lo que se tocó antes de entrar | Con archivos de más de 4 GB |
| 27 | Las tomas viven en una lista aparte que no suena. Elegir una parte crea una región encima de lo que había | Armar la mejor toma nunca toca el audio y se deshace | Al guardar varias versiones armadas |
| 28 | La toma se adelanta lo que tardan los efectos, el controlador y el aparato, según Core Audio | Lo tocado cae donde se oyó | Tras medir con cable en una interfaz real |
| 29 | Ciclo, punch y cuenta no entran a Deshacer y no cambian durante una toma | Son la forma de grabar, no la música | |
| 30 | Un archivo estéreo importado entra como una pista estéreo, no como dos mono | Es lo que se espera de un DAW | |
| 31 | Las curvas de fader, panorama y envíos se calculan cada 32 muestras de la canción, y las de los efectos una vez por bloque de 128 o menos | Lo exportado suena como en vivo, sin importar el bloque del aparato | Si un efecto necesita más detalle |
| 32 | En modo Leer, mover un fader con curva sube o baja la curva completa | El fader no se le escapa de la mano y no se pierde lo dibujado | Si a la gente le estorba |
| 33 | Un celular que se desconecta suelta los controles que tenía | Un fader no se queda grabando solo | |
| 34 | Cada pista exportada sale después de sus efectos, fader y panorama, y los buses salen aparte | Las pistas que van directo al máster más los buses suman la mezcla | Si se piden pistas secas |
| 35 | FLAC y AAC los escribe macOS, detrás de una sola función | No hay que empacar bibliotecas | Windows y Linux necesitan su propio codificador |
| 36 | El sonido va y vuelve de cada plugin por memoria compartida, con dos bloques de viaje que se compensan | El hilo de audio nunca espera a un plugin | Monitorear con un plugin encendido suma esos dos bloques. Si estorba, ofrecer un modo de baja latencia |
| 37 | Si un plugin falla, el canal sigue con el mismo sonido, a tiempo y sin pasar del nivel que dejaba el plugin | Ni silencio de golpe ni un golpe de volumen cuando falla un limitador | Cuando haya instrumentos: ellos pasan a silencio |
| 38 | Exportar abre copias propias de los plugins y se detiene si una falla | Una mezcla mala no se guarda como buena | |
| 39 | Los ajustes de un plugin se guardan en `plugins/` de la sesión y no entran en Deshacer | Son datos cerrados de cada fabricante | Cuando sus parámetros se vean en el estudio |
| 40 | Reemplazada por la 43 | | |
| 41 | Los atajos salen de una sola tabla (`app/keys.blood`), con las teclas habituales de otros estudios | La ayuda nunca promete una tecla que no existe, y una prueba presiona cada una | Cuando se puedan cambiar a gusto |
| 42 | Las máquinas en 3D se describen en Blood y las dibuja la tarjeta gráfica con un archivo por sistema (`scene.m` en macOS) | El procesador queda libre para el audio, y la escena sirve igual en otro sistema | Al llevar la ventana a Windows o Linux: falta su archivo. Mientras, ahí se ve la gráfica plana |
| 43 | Las superficies siguen planas, ahora en carbón cálido. El amarillo claro marca lo que está encendido, el naranja la acción principal y cada pista tiene su color. El logo son cuatro teclas en los primeros cuatro colores de pista (`site/icono.svg`, `mark` en `app/parts.blood`) | El estudio debe sentirse como un lugar creativo, y es la misma identidad de su hermano web en 3D | Si los colores cansan la vista en sesiones largas |
| 44 | Las cajas de ritmos son efectos de la cadena que suman su sonido, con sus patrones guardados como parámetros | Se deshacen, se comparan, se exportan y se mueven desde el celular igual que todo lo demás | Cuando haya MIDI: podrán recibir notas |
| 45 | Las cajas de ritmos no llevan grabaciones, y su nombre, frente, colores, kits y ritmos son nuestros. Los 16 pasos son de un solo color | El repositorio es público. La secuencia de colores rojo, naranja, amarillo y blanco de otra máquina es [una marca solicitada](https://cdm.link/roland-303-808-trademarks/) | |
| 46 | La red local se abre con un interruptor de la ventana, apagado en cada sesión, en una segunda entrada aparte de la de esta computadora | Abrirla es un acto claro de la persona, y cerrarla corta al momento a quien entró por ahí | Cuando la conexión vaya cifrada |
| 47 | Los audios de Finder los recibe la vista de la ventana desde `app/native/drop.m`, porque el toolkit no avisa de archivos soltados. Varios audios van uno por pista, en el mismo momento | Sirve para traer las pistas separadas de una canción de una vez | Si el toolkit agrega soltar archivos, o si se pide ponerlos uno tras otro |
| 48 | «Control de la IA» deja que el asistente aplique, grabe, masterice, importe y exporte sin preguntar. Lo enciende una persona en la ventana, empieza apagado en cada sesión y ninguna orden puede encenderlo | La persona decide cuándo soltar el control. Lo que cambia en la mezcla se deshace, queda en una lista, y el asistente solo deshace lo suyo | Si hace falta un permiso por canal o por tipo de cambio |
| 49 | La IA oye con medidas hechas dentro del programa, sobre la mezcla calculada aparte: volumen, espectro, picos, estéreo, ruido, daños y choques entre pistas | No hay que exportar ni detener la música, y el modelo recibe números cortos en vez de audio | Si un modelo puede oír audio directo a buen costo |

**Límite de la 20:** si el programa se cierra a la fuerza, la salida se queda con la frecuencia de la sesión.

**Límite de la 15:** los cambios del músico entran al mismo historial, así que Deshacer del ingeniero también los puede quitar.

**Límite de la 12:** un asistente que además puede correr comandos en tu terminal puede usar `openstudioctl do`, igual que cualquier programa tuyo.

**Límite de la 48:** con el control encendido, un nombre malicioso podría confundir al modelo. Los nombres viajan entre comillas y marcados como datos, pero eso reduce el riesgo, no lo quita. Con el control apagado no puede cambiar nada. La IA no maneja los parámetros internos de los plugins de otros fabricantes (decisión 39), los celulares, el Wi-Fi, los dispositivos de audio ni abre o cierra sesiones.

## Decisiones abiertas

- **Audio remoto en H2.** Blood no tiene WebRTC. Recomendado: aislar una biblioteca existente (libdatachannel y Opus) detrás de una interfaz de C, solo para transporte. La alternativa es escribirlo en Blood, con mucho más tiempo y riesgo de seguridad.
