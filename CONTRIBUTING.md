# Colaborar en OpenStudio

Cualquier persona puede proponer cambios, en español o en inglés. No hace falta permiso para empezar. *English speakers: open issues and pull requests in English, that's fine.*

## Cómo entra un cambio

1. Para algo grande, abre primero un issue y cuenta qué quieres hacer. Para algo chico, ve directo al pull request.
2. Haz un fork, crea una rama y trabaja ahí.
3. Cuenta la mejora en un archivo dentro de `cambios/`. [Así se hace](cambios/LEEME.md).
4. Corre las pruebas y abre el pull request contra `main`.
5. GitHub compila el programa y corre `blood test`.
6. Quien mantiene el proyecto lee el cambio completo. Puede pedir ajustes.
7. Solo se fusiona con las pruebas en verde y la revisión aprobada. Nadie de fuera puede escribir directo en `main`.

## Preparar tu equipo

El [README](README.md#abrirlo) explica cómo instalar Blood y compilar. Antes de abrir el pull request:

```bash
blood test
```

```bash
blood build bdaw_app.main -o build/openstudio && blood build bdaw_app.ctl.main -o build/openstudioctl && python3 tools/make_app.py && python3 tools/e2e.py
```

La segunda prueba usa el programa completo con entrada simulada y tarda cerca de medio minuto. Si cambias `web/remote.html`, corre antes `python3 tools/embed_page.py`.

## Versiones

Cada versión lleva su número y su lista de mejoras en [CHANGELOG.md](CHANGELOG.md) y en [GitHub](https://github.com/Pedroacgc/openstudio/releases). La lista sale de `cambios/`; [ahí está explicado](cambios/LEEME.md) cómo se publica una.

## Lo que cuidamos

- **La grabación es primero.** El hilo de audio no reserva memoria, no espera candados y no toca el disco.
- **Un solo registro de órdenes.** La ventana, el celular, la terminal y los asistentes usan `engine/commands.blood`. Una función nueva entra por ahí.
- **`engine/` no toca el sistema.** Lo propio de cada plataforma vive en `app/native/`.
- **Con prueba.** Un arreglo trae la prueba que fallaba. Si algo solo se probó de forma simulada, dilo.
- **Trabajo propio.** No aceptamos código, presets, gráficos ni nombres copiados de otros programas, ni código con licencia incompatible con MIT.
- **Sin datos personales.** Revisa que no vayan grabaciones, sesiones, rutas de tu equipo ni claves.

Puedes usar herramientas de IA. Tú respondes por el cambio: entiéndelo y pruébalo antes de mandarlo.

## Por dónde empezar

| Falta | Dónde |
|---|---|
| Probar con una interfaz, micrófono y bocinas reales | `docs/viabilidad.md`, «Ensayos físicos pendientes» |
| Audio en Windows (WASAPI, ASIO) | Un adaptador como `app/native/host.c` |
| Audio en Linux (PipeWire, JACK, ALSA) | Un adaptador como `app/native/host.c` |
| Comparar los efectos de oído | `docs/efectos.md` |
| Grupos y VCA, afinación, marcadores, MIDI | `docs/contra-logic.md` |
| Interfaz en otros idiomas y con VoiceOver | `app/` |

## Licencia

Al mandar un cambio aceptas que se publique con la [licencia MIT](LICENSE) del proyecto.
