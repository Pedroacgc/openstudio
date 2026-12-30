#!/usr/bin/env python3
"""Versions of OpenStudio. The rules for people are in cambios/LEEME.md.

  version.py revisar [BASE]   checks the notes and that every place shows the same number. With BASE (a
                              commit), also asks for a note when the program or the page changed since it.
  version.py preparar         turns the notes into the next version, and puts what it brings on the page and the README
  version.py pagina           writes both again after correcting the list by hand
  version.py notas NUMERO     prints what a version brings
"""
import datetime, html, pathlib, re, subprocess, sys

KINDS = {"nuevo": "Nuevo", "mejora": "Mejoras", "arreglo": "Arreglos", "interno": ""}
MARK = "<!-- versiones -->\n"
MONTHS = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
# The program cannot read a file while it is built, so its number is written in the code.
CTL = (r'(\\"name\\":\\"openstudio\\",\\"version\\":\\")([0-9.]+)', "app/ctl.blood")

PAGE = "site/index.html"
LANGS = [("Blood", ("blood",), "motor, efectos, ventana y pruebas", "var(--orange)"), ("C y Objective-C", ("c", "h", "m"), "Core Audio, Audio Units y Metal", "var(--blue)"),
         ("Python", ("py",), "herramientas y prueba completa", "#2f7f88"), ("HTML", ("html",), "la página del celular", "var(--ink)")]


def notes(root):
    """Every note as (kind, lines), and what is wrong with them."""
    found, wrong = [], []
    for f in sorted((root / "cambios").iterdir()):
        if f.name == "LEEME.md" or f.name.startswith("."):
            continue
        m = re.fullmatch(r"[a-z0-9-]+\.(\w+)\.md", f.name)
        if not m or m[1] not in KINDS:
            wrong.append(f"cambios/{f.name}: el nombre debe ser tema.tipo.md, con tipo {', '.join(KINDS)}")
            continue
        lines = [l.rstrip() for l in f.read_text().splitlines() if l.strip()]
        if not lines or any(not re.match(r"- \S", l) for l in lines):
            wrong.append(f"cambios/{f.name}: cada renglón debe empezar con «- »")
        found.append((m[1], lines))
    return found, wrong


def section(root, number):
    m = re.search(rf"^## {re.escape(number)} · [^\n]*\n(.*?)(?=^## |\Z)", (root / "CHANGELOG.md").read_text(), re.M | re.S)
    return m[1].strip() if m else ""


def day(d):
    return f"{d.day} de {MONTHS[d.month - 1]} de {d.year}"


def put(text, name, body):
    """Replaces what is between the marks of a part of the page."""
    new, n = re.subn(rf"(<!-- {name} -->\n).*?( *<!-- /{name} -->)", lambda m: m[1] + body + m[2], text, flags=re.S)
    if n != 1:
        raise SystemExit(f"Faltan las marcas de {name} en la página o el README")
    return new


def news(root):
    """What the current version brings, as the page shows it."""
    number = (root / "VERSION").read_text().strip()
    date = re.search(rf"^## {re.escape(number)} · (.*)$", (root / "CHANGELOG.md").read_text(), re.M)
    out = [f"<h2>Lo nuevo en la {number}</h2>", f'<p class="lead soft">Salió el {html.escape(date[1] if date else "")}.</p>']
    opened = False
    for line in section(root, number).splitlines():
        text = re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(re.sub(r"^(- |### )", "", line), quote=False))
        if line.startswith("- "):
            out += [] if opened else ["<ul>"]
            out.append(f"  <li>{text}</li>")
            opened = True
        elif line:
            out += ["</ul>"] if opened else []
            opened = False
            out.append(f"<h3>{text}</h3>" if line.startswith("### ") else f"<p>{text}</p>")
    return "".join(f"  {l}\n" for l in out + (["</ul>"] if opened else []))


def lines(root, today):
    """How much of each language there is, without the page itself."""
    count = [sum(len(f.read_text().splitlines()) for d in ("app", "engine", "plugins", "tools", "web") for f in (root / d).rglob("*") if f.suffix[1:] in ext)
             for _, ext, _, _ in LANGS]
    out = ['<div class="bar" aria-hidden="true">' + "".join(f'<i style="flex:{n}"></i>' for n in count) + "</div>", '<dl class="langs">']
    out += [f'  <div style="--c:{c}"><dt>{name}</dt><dd><b>{n:,}</b>líneas: {what}</dd></div>' for n, (name, _, what, c) in zip(count, LANGS)]
    out += ["</dl>", f'<p style="margin-top:28px">Conteo del {day(today)}. Blood está en una etapa muy temprana, así que el proyecto fija su versión, la 0.0.27.</p>']
    return "".join(f"  {l}\n" for l in out)


def told(root):
    """What the current version brings, as the README shows it."""
    number = (root / "VERSION").read_text().strip()
    link = f"https://github.com/Pedroacgc/openstudio/releases/tag/v{number}"
    return f"## Lo nuevo en la {number}\n\n{section(root, number)}\n\n[Ver la {number}]({link}) · [Todas las versiones](CHANGELOG.md)\n\n"


SHOWN = [(PAGE, news), ("README.md", told)]


def page(root, today):
    for name, what in SHOWN:
        f = root / name
        f.write_text(put(f.read_text(), "novedades", what(root)))
    f = root / PAGE
    f.write_text(put(f.read_text(), "lineas", lines(root, today)))


def check(root, base=""):
    number = (root / "VERSION").read_text().strip()
    _, wrong = notes(root)
    if not re.fullmatch(r"\d+\.\d+\.\d+", number):
        wrong.append("VERSION: debe ser como 0.1.0")
    if not section(root, number):
        wrong.append(f"CHANGELOG.md: falta la versión {number}")
    m = re.search(CTL[0], (root / CTL[1]).read_text())
    if not m or m[2] != number:
        wrong.append(f"{CTL[1]}: no dice {number}")
    for name, what in SHOWN:
        text = (root / name).read_text()
        if put(text, "novedades", what(root)) != text:
            wrong.append(f"{name}: no muestra lo nuevo de la {number}. Corre python3 tools/version.py pagina")
    if base:
        git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True).stdout.splitlines()
        changed = git("diff", "--name-only", f"{base}...HEAD")
        noted = [f for f in git("diff", "--name-only", "--diff-filter=AM", f"{base}...HEAD", "--", "cambios") if f != "cambios/LEEME.md"]
        if any(f.startswith(("app/", "engine/", "plugins/", "web/", "site/")) for f in changed) and not noted and "VERSION" not in changed:
            wrong.append("Falta contar la mejora en cambios/. Mira cambios/LEEME.md")
    return wrong


def prepare(root, today):
    wrong = check(root)
    found, _ = notes(root)
    told = [n for n in found if n[0] != "interno"]
    if wrong or not told:
        raise SystemExit("\n".join(wrong) or "No hay mejoras que publicar en cambios/")
    a, b, c = map(int, (root / "VERSION").read_text().strip().split("."))
    number = f"{a}.{b + 1}.0" if any(k == "nuevo" for k, _ in told) else f"{a}.{b}.{c + 1}"
    text = f"\n## {number} · {day(today)}\n"
    for kind, title in KINDS.items():
        lines = [l for k, ls in told if k == kind for l in ls]
        if lines:
            text += f"\n### {title}\n\n" + "\n".join(lines) + "\n"
    log = (root / "CHANGELOG.md").read_text()
    if log.count(MARK) != 1:
        raise SystemExit("CHANGELOG.md: falta la marca de versiones")
    (root / "CHANGELOG.md").write_text(log.replace(MARK, MARK + text))
    code = root / CTL[1]
    code.write_text(re.sub(CTL[0], lambda m: m[1] + number, code.read_text()))
    (root / "VERSION").write_text(number + "\n")
    for f in (root / "cambios").glob("*.*.md"):
        f.unlink()
    page(root, today)
    return number


def main():
    root, a = pathlib.Path(__file__).resolve().parent.parent, sys.argv[1:]
    if a[:1] == ["revisar"] and len(a) <= 2:
        wrong = check(root, *a[1:])
        if wrong:
            raise SystemExit("\n".join(wrong))
        print("Todo en orden")
    elif a == ["preparar"]:
        print("Versión", prepare(root, datetime.date.today()))
    elif a == ["pagina"]:
        page(root, datetime.date.today())
    elif a[:1] == ["notas"] and len(a) == 2:
        text = section(root, a[1])
        if not text:
            raise SystemExit(f"CHANGELOG.md no tiene la versión {a[1]}")
        print(text)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
