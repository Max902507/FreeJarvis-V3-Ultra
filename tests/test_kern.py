# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Einstellungen, Dateien, Protokoll – ohne Server."""
import json
import os
import shutil
import tempfile
import unittest

import helfer  # noqa: F401
from jarvis.kern import dateien, protokoll
from jarvis.kern.einstellungen import MASKE, Option, Speicher, UngueltigerWert


def optionen():
    return [
        Option("name", "text", "Jarvis", max_laenge=10),
        Option("an", "bool", False),
        Option("zahl", "int", 5, minimum=1, maximum=10),
        Option("faktor", "float", 1.0, minimum=0.0, maximum=2.0),
        Option("farbe", "farbe", "#112233"),
        Option("wahl", "wahl", "a", wahl=["a", "b"]),
        Option("adresse", "url", "http://localhost:11434"),
        Option("schluessel", "text", "", geheim=True),
    ]


class Optionen(unittest.TestCase):
    def test_typen_streng(self):
        o = {x.schluessel: x for x in optionen()}
        schlecht = [("an", 1), ("an", "true"), ("zahl", True), ("zahl", 11), ("zahl", 2.5), ("zahl", "3"),
                    ("faktor", float("nan")), ("faktor", float("inf")), ("farbe", "red"), ("farbe", "#12345g"),
                    ("wahl", "c"), ("name", "x" * 11), ("name", None), ("adresse", "file:///x"),
                    ("adresse", "http://a:b@host"), ("adresse", "ftp://x"), ("adresse", "http://")]
        for k, v in schlecht:
            with self.assertRaises(UngueltigerWert, msg="%s=%r" % (k, v)):
                o[k].pruefen(v)
        self.assertEqual(o["zahl"].pruefen(3.0), 3)
        self.assertEqual(o["farbe"].pruefen("#AABBCC"), "#aabbcc")

    def test_schema_fehler_beim_start(self):
        with self.assertRaises(UngueltigerWert):
            Option("x_y", "int", 50, maximum=10)
        with self.assertRaises(ValueError):
            Option("Böse Taste", "text", "")

    def test_schema_ohne_geheime_standardwerte(self):
        o = Option("kk", "text", "", geheim=True)
        self.assertNotIn("standard", o.beschreibung())


class SpeicherTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="jarvis-kern-")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_kaputte_datei_wird_gesichert(self):
        with open(os.path.join(self.d, "einstellungen.json"), "w") as f:
            f.write("{kaputt")
        meldungen = []
        sp = Speicher(optionen(), self.d, melden=meldungen.append)
        self.assertEqual(sp.wert("name"), "Jarvis")
        self.assertTrue(any(n.startswith("einstellungen.json.defekt-") for n in os.listdir(self.d)))
        self.assertTrue(meldungen)

    def test_ungueltiger_wert_in_datei(self):
        with open(os.path.join(self.d, "einstellungen.json"), "w") as f:
            json.dump({"zahl": 999, "name": "Fred", "fremd": {"bleibt": True}}, f)
        sp = Speicher(optionen(), self.d)
        self.assertEqual(sp.wert("zahl"), 5)
        self.assertEqual(sp.wert("name"), "Fred")
        sp.aendern({"an": True})
        with open(os.path.join(self.d, "einstellungen.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["fremd"], {"bleibt": True}, "Werte abgeschalteter Module bleiben erhalten")

    def test_geheimnis_wandert_aus_alter_datei(self):
        with open(os.path.join(self.d, "einstellungen.json"), "w") as f:
            json.dump({"schluessel": "aus-alter-version-123"}, f)
        sp = Speicher(optionen(), self.d)
        self.assertEqual(sp.wert("schluessel"), "")       # aus der falschen Datei wird nichts gelesen
        sp.aendern({"schluessel": "neu-1234567890abcdef"})
        with open(os.path.join(self.d, "einstellungen.json"), encoding="utf-8") as f:
            self.assertNotIn("schluessel", json.load(f))

    def test_maske_und_loeschen(self):
        sp = Speicher(optionen(), self.d)
        sp.aendern({"schluessel": "abcdefghijklmnop1234"})
        self.assertEqual(sp.oeffentlich()["schluessel"], MASKE + "1234")
        sp.aendern({"schluessel": MASKE + "1234"})
        self.assertEqual(sp.wert("schluessel"), "abcdefghijklmnop1234")
        sp.aendern({"schluessel": ""})
        self.assertEqual(sp.wert("schluessel"), "")

    def test_kurzer_schluessel_zeigt_keine_ziffern(self):
        sp = Speicher(optionen(), self.d)
        sp.aendern({"schluessel": "kurz123"})
        self.assertEqual(sp.oeffentlich()["schluessel"], MASKE)

    @unittest.skipIf(os.name == "nt", "Dateirechte nur unter POSIX")
    def test_dateirechte(self):
        sp = Speicher(optionen(), self.d)
        sp.aendern({"schluessel": "x" * 20})
        self.assertEqual(os.stat(os.path.join(self.d, "schluessel.json")).st_mode & 0o777, 0o600)

    def test_keine_hilfsdateien_bleiben(self):
        sp = Speicher(optionen(), self.d)
        for i in range(5):
            sp.aendern({"zahl": i + 1})
        self.assertFalse([n for n in os.listdir(self.d) if n.startswith(".tmp-")])


class Protokoll(unittest.TestCase):
    def test_schwaerzen(self):
        protokoll.einrichten(tempfile.gettempdir(), lambda: ("mein-eigener-geheimwert",))
        for text in ("sk-ant-api03-abcdefghijklmnopqrstuvwxyz", "Authorization: Bearer abcdefghijklmnop123",
                     "token=abcdef1234567890", '"api_key": "abcdef123456"', "mein-eigener-geheimwert",
                     "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"):
            s = protokoll.schwaerzen("vorher " + text + " nachher")
            self.assertIn("[GESCHWÄRZT]", s, text)
            self.assertTrue(s.startswith("vorher ") and s.endswith(" nachher"), s)
        self.assertEqual(protokoll.schwaerzen("ganz normaler Text"), "ganz normaler Text")

    def test_rotation(self):
        d = tempfile.mkdtemp()
        try:
            protokoll.einrichten(d, lambda: ())
            alt, protokoll.GRENZE = protokoll.GRENZE, 200
            for i in range(20):
                protokoll.fehler("Zeile %d mit etwas Text" % i, terminal=False)
            protokoll.GRENZE = alt
            self.assertTrue(os.path.exists(os.path.join(d, "fehler.log.1")))
            self.assertLess(os.path.getsize(os.path.join(d, "fehler.log")), 400)
        finally:
            shutil.rmtree(d, ignore_errors=True)


class Dateien(unittest.TestCase):
    def test_bom_und_fehlend(self):
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "a.json")
            self.assertEqual(dateien.json_lesen(p, {"x": 1}), {"x": 1})
            with open(p, "wb") as f:
                f.write(b'\xef\xbb\xbf{"a": 1}')            # mit Windows-Editor gespeichert
            self.assertEqual(dateien.json_lesen(p, {}), {"a": 1})
        finally:
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
