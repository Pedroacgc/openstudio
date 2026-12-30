# Cómo se registra una mejora

Cada pull request que cambia el programa o la página trae aquí un archivo chico. Uno por cambio, para que dos personas nunca editen el mismo.

**Nombre:** `tema.tipo.md`, por ejemplo `caja-de-ritmos.nuevo.md`.

| Tipo | Para qué | Sube |
|---|---|---|
| `nuevo` | Algo que antes no se podía hacer | 0.1.0 a 0.2.0 |
| `mejora` | Algo que ya existía y ahora es mejor | 0.1.0 a 0.1.1 |
| `arreglo` | Una falla corregida | 0.1.0 a 0.1.1 |
| `interno` | Nada que note quien usa el programa. No sale en la lista | Nada |

**Contenido:** una mejora por renglón, cada renglón empieza con `- `. Escribe lo que la persona nota, no cómo está hecho:

```markdown
- Caja de ritmos con 16 pasos, para armar un patrón sin salir del estudio.
```

## La página y el README también se actualizan

Cada subida con algo nuevo se tiene que ver en [openstudio.fronios.dev](https://openstudio.fronios.dev) y en la portada del repositorio:

- **La lista sale sola.** Al preparar una versión, «Lo nuevo» se escribe en `site/index.html` y en `README.md`, con el conteo de líneas de la página, a partir de estos archivos. Si alguno no coincide con la versión, la prueba `mejoras` falla.
- **Lo que se ve lo pones tú.** Si tu cambio es `nuevo` y tiene cara, como un instrumento o una vista, el mismo pull request agrega su imagen y su texto a la sección «Qué hace» de la página y al README. Si cambia algo que ahí ya se cuenta, como un número o una captura, corrígelo también.

Revisa tu cambio con:

```bash
python3 tools/version.py revisar
```

## Cómo sale una versión

1. En una rama nueva desde `main`, con los cambios ya fusionados:

   ```bash
   python3 tools/version.py preparar
   ```

   Escoge el número según los tipos, pasa los renglones a [CHANGELOG.md](../CHANGELOG.md), vacía esta carpeta, actualiza el número dentro del programa y pone lo nuevo en la página y el README.
2. Lee la lista, corrige la redacción, corre `python3 tools/version.py pagina` y abre un pull request que se llame como la versión, por ejemplo «Versión 0.2.0».
3. Al fusionarlo, y si las pruebas de `main` pasan, GitHub crea la etiqueta `v0.2.0`, publica la versión con su lista y la página se actualiza.

El número nunca se cambia a mano ni se repite. Una versión publicada no se edita: lo que falte sale en la siguiente.
