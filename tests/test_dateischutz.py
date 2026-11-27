# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Sicherheitsmeldung zu 2.1 (Issue #5, Ordner-Isolation), für 3.0 geprüft:
Backup über Symlink, Hardlinks, Austausch zwischen Prüfung und Öffnen (TOCTOU / Confused Deputy)."""
import os
import shutil
import tempfile
import unittest

import helfer  # noqa: F401  (setzt den Suchpfad)
from jarvis.agenten import werkzeuge
from jarvis.kern import sicher_datei
from jarvis.module import pc


def link_moeglich():
    d = tempfile.mkdtemp()
    try:
        open(os.path.join(d, "a"), "w").close()
        os.symlink(os.path.join(d, "a"), os.path.join(d, "s"))
        return True
    except (OSError, NotImplementedError):
        return False
    finally:
        shutil.rmtree(d, True)


@unittest.skipUnless(link_moeglich(), "Symlinks sind auf diesem System nicht erlaubt")
class Dateischutz(unittest.TestCase):
    def setUp(self):
        self.w = tempfile.mkdtemp(prefix="jarvis-dateischutz-")
        self.addCleanup(shutil.rmtree, self.w, True)
        self.frei = os.path.join(self.w, "frei")
        self.aussen = os.path.join(self.w, "aussen")
        os.makedirs(self.frei)
        os.makedirs(self.aussen)
        self.geheim = os.path.join(self.aussen, "authorized_keys")
        self.schreib(self.geheim, "ECHTER SCHLUESSEL")
        self.s = {"pc_ordner": [{"name": "Frei", "pfad": self.frei}], "pc_schreiben": True}

    @staticmethod
    def schreib(p, t):
        with open(p, "w", encoding="utf-8") as f:
            f.write(t)

    @staticmethod
    def lies(p):
        with open(p, encoding="utf-8") as f:
            return f.read()

    def test_backup_symlink_schreibt_nicht_nach_aussen(self):
        # Der gemeldete Fall: config.json.bak -> Datei außerhalb
        self.schreib(os.path.join(self.frei, "config.json"), '{"alt": 1}')
        os.symlink(self.geheim, os.path.join(self.frei, "config.json.bak"))
        pc.ausfuehren(self.s, "schreiben", "Frei/config.json", '{"neu": 2}')
        self.assertEqual(self.lies(self.geheim), "ECHTER SCHLUESSEL")
        bak = os.path.join(self.frei, "config.json.bak")
        self.assertFalse(os.path.islink(bak), "der Symlink wird ersetzt, nicht beschrieben")
        self.assertEqual(self.lies(bak), '{"alt": 1}')
        self.assertEqual(self.lies(os.path.join(self.frei, "config.json")), '{"neu": 2}\n'.rstrip("\n") or "")

    def test_hardlink_weder_lesen_noch_schreiben(self):
        os.link(self.geheim, os.path.join(self.frei, "notiz.txt"))
        for aktion in ("lesen", "schreiben"):
            with self.assertRaises(pc.PCFehler, msg=aktion):
                pc.ausfuehren(self.s, aktion, "Frei/notiz.txt", "ueberschrieben")
        self.assertEqual(self.lies(self.geheim), "ECHTER SCHLUESSEL")

    def test_austausch_zwischen_pruefung_und_lesen(self):
        # Wettlauf nachgestellt: Die Pfadprüfung sah eine harmlose Datei, beim Öffnen ist es eine Verknüpfung nach außen.
        harmlos = os.path.join(self.frei, "liste.txt")
        self.schreib(harmlos, "harmlos")
        echt = pc.pfad_aufloesen
        def tauschen(s, ziel, muss_existieren=True):
            p = echt(s, ziel, muss_existieren)
            os.remove(p)
            os.symlink(self.geheim, p)
            return p
        pc.pfad_aufloesen = tauschen
        try:
            with self.assertRaises(pc.PCFehler):
                pc.ausfuehren(self.s, "lesen", "Frei/liste.txt")
        finally:
            pc.pfad_aufloesen = echt

    def test_austausch_des_ordners_waehrend_des_schreibens(self):
        # Wettlauf beim Schreiben: Der geprüfte Ordner wird gegen eine Verknüpfung nach außen getauscht.
        sub = os.path.join(self.frei, "sub")
        os.makedirs(sub)
        o = sicher_datei._Ordner(sub, [self.frei])
        try:
            os.rename(sub, os.path.join(self.frei, "sub-weg"))
            os.symlink(self.aussen, sub, target_is_directory=True)
            with self.assertRaises((sicher_datei.DateiFehler, OSError)):
                o.neu_schreiben("neu.txt", b"boese", None)
        finally:
            o.schliessen()
        self.assertEqual(sorted(os.listdir(self.aussen)), ["authorized_keys"], "nichts außerhalb angelegt")

    def test_neue_datei_im_ordner_mit_verknuepfung_nach_aussen(self):
        os.symlink(self.aussen, os.path.join(self.frei, "link"), target_is_directory=True)
        with self.assertRaises(pc.PCFehler):
            pc.ausfuehren(self.s, "schreiben", "Frei/link/neu.txt", "boese")
        self.assertEqual(sorted(os.listdir(self.aussen)), ["authorized_keys"])

    def test_normales_schreiben_und_lesen_geht(self):
        pc.ausfuehren(self.s, "schreiben", "Frei/neu.txt", "erste Fassung")
        kurz, _ = pc.ausfuehren(self.s, "schreiben", "Frei/neu.txt", "zweite Fassung")
        self.assertIn(".bak", kurz)
        self.assertEqual(self.lies(os.path.join(self.frei, "neu.txt.bak")), "erste Fassung")
        self.assertIn("zweite Fassung", pc.ausfuehren(self.s, "lesen", "Frei/neu.txt")[1])
        self.assertEqual(sorted(os.listdir(self.frei)), ["neu.txt", "neu.txt.bak"], "keine Reste von Zwischendateien")

    def test_arbeitsordner_der_mission(self):
        class Ktx(object):
            ordner = self.frei
            dateien = set()
        os.symlink(self.geheim, os.path.join(self.frei, "bericht.md"))
        with self.assertRaises(werkzeuge.WerkzeugFehler):
            werkzeuge._arbeit_lesen(Ktx, {"datei": "bericht.md"})
        with self.assertRaises(werkzeuge.WerkzeugFehler):
            werkzeuge._arbeit_schreiben(Ktx, {"datei": "bericht.md", "inhalt": "neu"})
        self.assertEqual(self.lies(self.geheim), "ECHTER SCHLUESSEL")


if __name__ == "__main__":
    unittest.main()
