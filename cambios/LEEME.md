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

Revísalo con:

```bash
python3 tools/version.py revisar
```

## Cómo sale una versión

1. En una rama nueva desde `main`, con los cambios ya fusionados:

   ```bash
   python3 tools/version.py preparar
   ```

   Escoge el número según los tipos, pasa los renglones a [CHANGELOG.md](../CHANGELOG.md), vacía esta carpeta y actualiza el número dentro del programa.
2. Lee la lista, corrige la redacción y abre un pull request que se llame como la versión, por ejemplo «Versión 0.2.0».
3. Al fusionarlo, y si las pruebas de `main` pasan, GitHub crea la etiqueta `v0.2.0` y publica la versión con su lista.

El número nunca se cambia a mano ni se repite. Una versión publicada no se edita: lo que falte sale en la siguiente.
