# Seguridad

No abras un issue público para una falla de seguridad. Usa el [formulario privado de GitHub](https://github.com/Pedroacgc/openstudio/security/advisories/new). *Please report vulnerabilities privately through that form.*

Cuenta qué versión usas (el commit), cómo se repite y qué permite hacer. OpenStudio es un prototipo y solo se corrige la última versión de `main`.

## Límites que ya conocemos

- «Acceso por Wi-Fi» y `--lan` abren la página de control a tu red **sin cifrar**. Úsalos solo en una red tuya. Empieza apagado en cada sesión, y desde la ventana solo se abre en direcciones privadas de Wi-Fi o cable.
- El TLS y la criptografía de Blood no están auditados.
- Un programa que corre con tu usuario puede controlar una sesión abierta.
- «Control de la IA» deja que un asistente conectado por MCP cambie la sesión sin preguntar. Empieza apagado en cada sesión y solo se enciende en la ventana. Encendido, un texto malicioso en el nombre de una pista o archivo podría confundir al asistente: apágalo si abres sesiones o audios que no conoces.
