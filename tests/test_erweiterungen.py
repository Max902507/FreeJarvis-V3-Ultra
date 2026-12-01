# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Finale Ausbaustufe: Plugins, Updates (Daten bleiben), Datenschutz-Übersicht, Schieberegler."""
import base64
import hashlib
import io
import json
import os
import shutil
import tempfile
import unittest
import zipfile

import helfer
from helfer import ServerTest
from jarvis.app import App, STANDARD_MODULE
from jarvis.kern import geraete, plugins, update
from jarvis.kern.einstellungen import Option

BEISPIEL = os.path.join(helfer.WURZEL, "docs", "plugin-beispiel", "polarlicht")


def zip_aus(dateien):
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w") as z:
        for name, inhalt in dateien.items():
            z.writestr(name, inhalt if isinstance(inhalt, bytes) else inhalt.encode("utf-8"))
    return puffer.getvalue()


def beispiel_zip(praefix="polarlicht/"):
    d = {}
    for root, _, files in os.walk(BEISPIEL):
        for f in files:
            voll = os.path.join(root, f)
            with open(voll, "rb") as h:
                d[praefix + os.path.relpath(voll, BEISPIEL).replace("\\", "/")] = h.read()
    return zip_aus(d)


def b64(b):
    return base64.b64encode(b).decode("ascii")


class PluginTest(ServerTest):
    module = STANDARD_MODULE

    @classmethod
    def vorbereiten(cls, app):
        cls.plugin_ordner = tempfile.mkdtemp(prefix="jarvis-plugins-")
        os.environ["JARVIS_PLUGINS"] = cls.plugin_ordner

    @classmethod
    def tearDownClass(cls):
        super(PluginTest, cls).tearDownClass()
        os.environ.pop("JARVIS_PLUGINS", None)
        shutil.rmtree(cls.plugin_ordner, True)

    def setUp(self):
        for n in os.listdir(self.plugin_ordner):
            p = os.path.join(self.plugin_ordner, n)
            if os.path.isdir(p):
                shutil.rmtree(p)
        open(self.app.plugins.pfad_status, "w").close()

    def neu_gestartet(self):
        """Wie ein Neustart: neue App mit demselben Datenordner."""
        return App(self.daten, module=STANDARD_MODULE)

    def test_installieren_ist_erst_aus_und_braucht_bestaetigung(self):
        s, _, j = self.post("/api/plugins/installieren", {"datei": b64(beispiel_zip())})
        self.assertEqual((s, j["plugin"]["id"], j["plugin"]["python"]), (200, "polarlicht", True))
        p = self.app.plugins.liste()[0]
        self.assertFalse(p["aktiv"])
        s, _, j = self.post("/api/plugins/schalten", {"id": "polarlicht", "an": True})
        self.assertEqual(s, 400)
        s, _, j = self.post("/api/plugins/schalten", {"id": "polarlicht", "an": True, "bestaetigt": True})
        self.assertEqual(s, 200)
        self.assertTrue(self.app.plugins.liste()[0]["aktiv"])

    def test_aktives_plugin_wird_beim_start_geladen(self):
        self.app.plugins.installieren(beispiel_zip(""))          # plugin.json oben in der .zip geht auch
        self.app.plugins.schalten("polarlicht", True, True)
        app2 = self.neu_gestartet()
        self.assertIn(("GET", "/api/plugin/polarlicht/gruss"), app2.routen)
        self.assertIn("polarlicht_gruss", app2.einstellungen.optionen)
        self.assertIn("p_polarlicht", app2.einstellungen.optionen["oberflaeche"].wahl)
        self.assertEqual(app2.plugins.oberflaechen()[0]["skript"], "/plugins/polarlicht/oberflaeche.js")
        self.assertTrue(any(m["name"] == "plugin:polarlicht" for m in app2.module))

    def test_dateien_nur_von_aktiven_plugins_und_nur_erlaubte(self):
        self.app.plugins.installieren(beispiel_zip())
        s, _, _ = self.roh("GET", "/plugins/polarlicht/oberflaeche.js")
        self.assertEqual(s, 404, "aus = nicht erreichbar")
        self.app.plugins.schalten("polarlicht", True, True)
        for pfad, soll in (("/plugins/polarlicht/oberflaeche.js", 200), ("/plugins/polarlicht/web/index.html", 200),
                           ("/plugins/polarlicht/modul.py", 404), ("/plugins/polarlicht/plugin.json", 404),
                           ("/plugins/polarlicht/web/../modul.py", 404), ("/plugins/../daten/schluessel.json", 404),
                           ("/plugins/fremd/oberflaeche.js", 404)):
            s, _, _ = self.roh("GET", pfad)
            self.assertEqual(s, soll, pfad)

    def test_veraenderte_dateien_schalten_aus(self):
        self.app.plugins.installieren(beispiel_zip())
        self.app.plugins.schalten("polarlicht", True, True)
        with open(os.path.join(self.plugin_ordner, "polarlicht", "modul.py"), "a", encoding="utf-8") as f:
            f.write("\n# nachträglich verändert\n")
        p = self.app.plugins.liste()[0]
        self.assertEqual((p["aktiv"], p["geaendert"]), (False, True))
        app2 = self.neu_gestartet()
        self.assertNotIn(("GET", "/api/plugin/polarlicht/gruss"), app2.routen)

    def test_boese_zips_abgelehnt(self):
        gut = json.dumps({"id": "test", "name": "Test"})
        faelle = {
            "Pfad": {"test/plugin.json": gut, "test/../../boese.py": "x"},
            "exe": {"test/plugin.json": gut, "test/tool.exe": "MZ"},
            "bat": {"test/plugin.json": gut, "test/start.bat": "del"},
            "ohne": {"test/readme.txt": "x"},
            "Kennung": {"plugin.json": json.dumps({"id": "../x"})},
            "Version": {"plugin.json": json.dumps({"id": "neu", "mindest_version": "9.0.0"})},
            "versteckt": {"test/plugin.json": gut, "test/.hidden.js": "x"},
        }
        for name, dateien in faelle.items():
            with self.assertRaises(plugins.PluginFehler, msg=name):
                self.app.plugins.installieren(zip_aus(dateien))
        with self.assertRaises(plugins.PluginFehler):
            self.app.plugins.installieren(b"keine zip")
        self.assertEqual([n for n in os.listdir(self.plugin_ordner) if not n.endswith(".txt")], [], "nichts entpackt")

    def test_kaputtes_plugin_legt_jarvis_nicht_lahm(self):
        z = zip_aus({"kaputt/plugin.json": json.dumps({"id": "kaputt", "name": "Kaputt"}),
                     "kaputt/modul.py": "def einrichten(app):\n    raise RuntimeError('absichtlich')\n"})
        self.app.plugins.installieren(z)
        self.app.plugins.schalten("kaputt", True, True)
        app2 = self.neu_gestartet()
        self.assertIn(("GET", "/api/status"), app2.routen)
        self.assertTrue(any("kaputt" in b for b in app2.plugins.bericht))

    def test_entfernen(self):
        self.app.plugins.installieren(beispiel_zip())
        s, _, _ = self.post("/api/plugins/entfernen", {"id": "polarlicht"})
        self.assertEqual(s, 200)
        self.assertFalse(os.path.isdir(os.path.join(self.plugin_ordner, "polarlicht")))
        s, _, _ = self.post("/api/plugins/entfernen", {"id": "../daten"})
        self.assertEqual(s, 400)

    def test_nur_am_pc(self):
        for m, pfad in (("POST", "/api/plugins/installieren"), ("POST", "/api/plugins/schalten"), ("GET", "/api/plugins"),
                        ("POST", "/api/update/installieren"), ("POST", "/api/update/pruefen"), ("POST", "/api/system/neustart")):
            ok, _ = geraete.darf(m, pfad, ["pc", "haus", "einstellungen"])
            self.assertFalse(ok, pfad)
        self.assertTrue(geraete.darf("GET", "/api/plugins/oberflaechen", [])[0])

    def test_neustart_nur_wenn_moeglich(self):
        s, _, j = self.post("/api/system/neustart", {})
        self.assertEqual(s, 409, "in Tests gibt es keinen Wächter")


class Update(unittest.TestCase):
    def setUp(self):
        self.w = tempfile.mkdtemp(prefix="jarvis-wurzel-")
        self.addCleanup(shutil.rmtree, self.w, True)
        for rel, inhalt in {"jarvis/__init__.py": 'VERSION = "3.0.0"\n', "web/alt.js": "alt", "web/bleibt.js": "v1",
                            "README.md": "alt", "daten/schluessel.json": '{"claude_key": "GEHEIM"}',
                            "plugins/meins/plugin.json": '{"id": "meins"}'}.items():
            p = os.path.join(self.w, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(inhalt)

    def paket(self, version="3.0.1", dateien=None, falsch=None, extra=None):
        dateien = dateien or {"jarvis/__init__.py": 'VERSION = "%s"\n' % version, "web/bleibt.js": "v2", "README.md": "neu"}
        kopf = "FreeJarvis-%s/" % version
        inhalt = "".join("%s  %s\n" % (hashlib.sha256(v.encode()).hexdigest() if rel != falsch else "0" * 64, rel)
                         for rel, v in dateien.items())
        alles = {kopf + k: v for k, v in dateien.items()}
        alles[kopf + "INHALT.sha256"] = inhalt
        alles.update(extra or {})
        return zip_aus(alles)

    def lesen(self, rel):
        with open(os.path.join(self.w, *rel.split("/")), encoding="utf-8") as f:
            return f.read()

    def test_update_ersetzt_programm_und_laesst_daten_und_plugins(self):
        b = update.installieren(self.paket(), "3.0.0", wurzel=self.w)
        self.assertEqual(b["version"], "3.0.1")
        self.assertEqual(self.lesen("web/bleibt.js"), "v2")
        self.assertEqual(self.lesen("README.md"), "neu")
        self.assertFalse(os.path.exists(os.path.join(self.w, "web", "alt.js")), "entfallene Programmdatei weg")
        self.assertEqual(self.lesen("daten/schluessel.json"), '{"claude_key": "GEHEIM"}')
        self.assertEqual(self.lesen("plugins/meins/plugin.json"), '{"id": "meins"}')
        with zipfile.ZipFile(os.path.join(self.w, b["sicherung"])) as z:
            self.assertIn("web/alt.js", z.namelist())
            self.assertNotIn("daten/schluessel.json", z.namelist(), "Sicherung enthält nur das Programm")

    def test_unsichere_pakete_abgelehnt(self):
        faelle = {
            "Prüfsumme": self.paket(falsch="web/bleibt.js"),
            "älter": self.paket(version="2.9.0"),
            "daten": self.paket(dateien={"jarvis/__init__.py": 'VERSION = "3.0.1"\n', "daten/schluessel.json": "{}"}),
            "plugins": self.paket(dateien={"jarvis/__init__.py": 'VERSION = "3.0.1"\n', "plugins/x/modul.py": "x"}),
            "Pfad": self.paket(dateien={"jarvis/__init__.py": 'VERSION = "3.0.1"\n', "web/../../boese.py": "x"}),
            "fremd": self.paket(dateien={"jarvis/__init__.py": 'VERSION = "3.0.1"\n', "boese.exe": "x"}),
            "ohne Prüfsumme": self.paket(extra={"FreeJarvis-3.0.1/web/unterschoben.js": "x"}),
            "Version passt nicht": self.paket(dateien={"jarvis/__init__.py": 'VERSION = "9.9.9"\n'}),
            "kein Paket": zip_aus({"irgendwas/datei.txt": "x"}),
        }
        for name, z in faelle.items():
            with self.assertRaises(update.UpdateFehler, msg=name):
                update.installieren(z, "3.0.0", wurzel=self.w)
        self.assertEqual(self.lesen("web/alt.js"), "alt", "nichts verändert")
        self.assertFalse(os.path.isdir(os.path.join(self.w, "sicherung")), "abgelehnt wird vor dem Sichern")

    def test_echtes_release_paket_ist_gueltig(self):
        from jarvis import VERSION
        z = os.path.join(helfer.WURZEL, "release", "FreeJarvis-%s.zip" % VERSION)
        if not os.path.isfile(z):
            self.skipTest("Kein Release-Paket gebaut.")
        with open(z, "rb") as f:
            p = update.pruefen(f.read(), VERSION)
        self.assertTrue(p["gleich"])
        self.assertGreater(p["dateien"], 100)


class DatenschutzUndRegler(ServerTest):
    module = STANDARD_MODULE

    def einstellen(self, **w):
        fehler, _ = self.app.einstellungen.aendern(w)
        self.assertEqual(fehler, {})

    def test_strikt_lokal_alles_bleibt(self):
        self.einstellen(strikt_lokal=True, anbieter="claude")
        s, _, j = self.get("/api/datenschutz/uebersicht")
        self.assertEqual((s, j["raus"], j["strikt"]), (200, 0, True))

    def test_cloud_wird_angezeigt(self):
        self.einstellen(strikt_lokal=False, anbieter="claude", gedaechtnis_cloud=True, privat_weiche=False)
        _, _, j = self.get("/api/datenschutz/uebersicht")
        z = {x["bereich"]: x["raus"] for x in j["zeilen"]}
        self.assertTrue(z["KI-Anfragen"])
        self.assertTrue(z["Gedächtnis"])
        self.assertTrue(z["Private Nachrichten"])
        self.einstellen(anbieter="ollama", ollama_url="http://127.0.0.1:11434", gedaechtnis_cloud=False)
        _, _, j = self.get("/api/datenschutz/uebersicht")
        z = {x["bereich"]: x["raus"] for x in j["zeilen"]}
        self.assertFalse(z["KI-Anfragen"])
        self.assertNotIn("Private Nachrichten", z)

    def test_regler_im_schema(self):
        _, _, j = self.get("/api/einstellungen/schema")
        o = {x["schluessel"]: x for x in j["optionen"]}
        self.assertEqual(o["lautstaerke"]["regler"], {"schritt": 0.05, "einheit": "%"})
        self.assertIn("regler", o["agent_max_schritte"])
        self.assertNotIn("regler", o["netz_port"])
        with self.assertRaises(ValueError):
            Option("x_test", "int", 1, regler=(1, ""))


if __name__ == "__main__":
    unittest.main()
