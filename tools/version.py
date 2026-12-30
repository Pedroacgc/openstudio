#!/usr/bin/env python3
"""Versions of OpenStudio. The rules for people are in cambios/LEEME.md.

  version.py revisar [BASE]   checks the notes and that every place shows the same number. With BASE (a
                              commit), also asks for a note when the program or the page changed since it.
  version.py preparar         turns the notes into the next version
  version.py notas NUMERO     prints what a version brings
"""
import datetime, pathlib, re, subprocess, sys

KINDS = {"nuevo": "Nuevo", "mejora": "Mejoras", "arreglo": "Arreglos", "interno": ""}
MARK = "<!-- versiones -->\n"
MONTHS = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
# The program cannot read a file while it is built, so its number is written in the code.
CTL = (r'(\\"name\\":\\"openstudio\\",\\"version\\":\\")([0-9.]+)', "app/ctl.blood")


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
    text = f"\n## {number} · {today.day} de {MONTHS[today.month - 1]} de {today.year}\n"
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
    elif a[:1] == ["notas"] and len(a) == 2:
        text = section(root, a[1])
        if not text:
            raise SystemExit(f"CHANGELOG.md no tiene la versión {a[1]}")
        print(text)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
