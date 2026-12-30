#!/usr/bin/env python3
"""Tests of tools/version.py on a made-up copy of the project."""
import datetime, pathlib, shutil, subprocess, tempfile, unittest
import version

ROOT = pathlib.Path(__file__).resolve().parent.parent
DAY = datetime.date(2027, 1, 5)


class Versions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.r = pathlib.Path(self.tmp.name)
        (self.r / "app").mkdir(); (self.r / "cambios").mkdir(); (self.r / "site").mkdir()
        (self.r / "VERSION").write_text("0.1.0\n")
        (self.r / "app/ctl.blood").write_text('const INFO: str = "{\\"name\\":\\"openstudio\\",\\"version\\":\\"0.1.0\\"}"\n')
        (self.r / "CHANGELOG.md").write_text("# Versiones\n\n" + version.MARK + "\n## 0.1.0 · hoy\n\n- Primera\n")
        (self.r / version.PAGE).write_text("<main>\n<!-- novedades -->\n<!-- /novedades -->\n<!-- lineas -->\n<!-- /lineas -->\n</main>\n")
        (self.r / "README.md").write_text("# OpenStudio\n<!-- novedades -->\n<!-- /novedades -->\n")
        version.page(self.r, DAY)
        shutil.copy(ROOT / "cambios/LEEME.md", self.r / "cambios")

    def tearDown(self): self.tmp.cleanup()
    def note(self, name, text): (self.r / "cambios" / name).write_text(text)

    def test_new_things_raise_the_middle_number(self):
        self.note("ritmo.nuevo.md", "- Caja de ritmos\n"); self.note("fader.arreglo.md", "- El fader ya no salta\n"); self.note("orden.interno.md", "- Archivos movidos\n")
        self.assertEqual(version.prepare(self.r, DAY), "0.2.0")
        self.assertEqual(version.section(self.r, "0.2.0"), "### Nuevo\n\n- Caja de ritmos\n\n### Arreglos\n\n- El fader ya no salta")
        self.assertEqual(version.section(self.r, "0.1.0"), "- Primera")
        self.assertIn("## 0.2.0 · 5 de enero de 2027", (self.r / "CHANGELOG.md").read_text())
        self.assertEqual([f.name for f in (self.r / "cambios").iterdir()], ["LEEME.md"])
        self.assertEqual(version.check(self.r), [])

    def test_fixes_raise_the_last_number(self):
        self.note("fader.arreglo.md", "- El fader ya no salta\n")
        self.assertEqual(version.prepare(self.r, DAY), "0.1.1")

    def test_nothing_to_tell_changes_nothing(self):
        self.note("orden.interno.md", "- Archivos movidos\n")
        with self.assertRaises(SystemExit): version.prepare(self.r, DAY)
        self.assertEqual((self.r / "VERSION").read_text(), "0.1.0\n")

    def test_the_page_shows_what_the_version_brings(self):
        self.note("ritmo.nuevo.md", "- Caja <de> `ritmos`\n")
        version.prepare(self.r, DAY)
        text = (self.r / version.PAGE).read_text()
        self.assertIn("Lo nuevo en la 0.2.0", text)
        self.assertIn("<li>Caja &lt;de&gt; <code>ritmos</code></li>", text)
        self.assertNotIn("Primera", text)
        self.assertIn("<b>1</b>líneas: motor", text)
        self.assertEqual(version.check(self.r), [])
        readme = (self.r / "README.md").read_text()
        self.assertIn("## Lo nuevo en la 0.2.0\n\n### Nuevo\n\n- Caja <de> `ritmos`\n", readme)
        (self.r / version.PAGE).write_text(text.replace("Caja", "Otra"))
        (self.r / "README.md").write_text(readme.replace("Caja", "Otra"))
        self.assertEqual(len(version.check(self.r)), 2)

    def test_bad_notes_are_named(self):
        self.note("ritmo.md", "- x\n"); self.note("a.nuevo.md", "sin guion\n")
        self.assertEqual(len(version.check(self.r)), 2)

    def test_a_program_change_needs_its_note(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.r), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True, text=True).stdout.strip()
        git("init", "-q"); git("add", "-A"); git("commit", "-qm", "a"); base = git("rev-parse", "HEAD")
        (self.r / "app/x.blood").write_text("x"); git("add", "-A"); git("commit", "-qm", "b")
        self.assertEqual(len(version.check(self.r, base)), 1)
        self.note("x.mejora.md", "- Mejor\n"); git("add", "-A"); git("commit", "-qm", "c")
        self.assertEqual(version.check(self.r, base), [])


unittest.main()
