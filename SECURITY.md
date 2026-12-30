# Seguridad

No abras un issue público para una falla de seguridad. Usa el [formulario privado de GitHub](https://github.com/Pedroacgc/openstudio/security/advisories/new). *Please report vulnerabilities privately through that form.*

Cuenta qué versión usas (el commit), cómo se repite y qué permite hacer. OpenStudio es un prototipo y solo se corrige la última versión de `main`.

## Límites que ya conocemos

- `--lan` abre la página de control a tu red **sin cifrar**. Úsalo solo en una red tuya.
- El TLS y la criptografía de Blood no están auditados.
- Un programa que corre con tu usuario puede controlar una sesión abierta.
