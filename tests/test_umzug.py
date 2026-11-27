# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Phase 7: Umzug von 2.1. Mit der echten Beispiel-Datei aus 2.1 und ein paar absichtlich kaputten Werten."""
import json
import os
import shutil
import tempfile

import helfer
from helfer import ServerTest
from jarvis.app import STANDARD_MODULE
from jarvis.kern import umzug

BEISPIEL_21 = os.path.join(os.path.dirname(helfer.WURZEL), "FreeJarvis_2.1", "einstellungen.beispiel.json")


class Umzug(ServerTest):
    module = STANDARD_MODULE

    def setUp(self):
        self.app.einstellungen.aendern({"name": "Jarvis", "widgets": ["uhr", "wetter", "system", "kosten", "gedaechtnis"]})
        open(self.app.dienste["gedaechtnis"].pfad, "w").close()
        self.app.dienste["bots"].speichern([{"name": "Koch", "auftrag": "Kocht."}])
        self.alt = tempfile.mkdtemp(prefix="jarvis-21-")
        self.addCleanup(shutil.rmtree, self.alt, True)
        os.makedirs(os.path.join(self.alt, "oberflaechen"))
        with open(os.path.join(self.alt, "server.py"), "w") as f:
            f.write("# 2.1")
        if os.path.isfile(BEISPIEL_21):
            with open(BEISPIEL_21, encoding="utf-8") as f:
                werte = json.load(f)
        else:                                            # Release-Paket ohne 2.1-Ordner daneben
            werte = {"name": "Jarvis", "anbieter": "ollama", "sparmodus": True}
        werte.update({"name": "Friday", "claude_key": "sk-ant-umzug-geheim-123", "oberflaeche": "retro",
                      "tempo": 9.0, "maus_spur": True, "netz_modus": "heimnetz", "widget_uhr": True, "widget_notizen": True,
                      "bots": [{"id": "rech", "name": "Rechercheur", "auftrag": "Sucht.", "api_key": "sk-bot-geheim-9",
                                "websuche": True, "farbe": "#ff0000"}, {"name": "Koch", "auftrag": "doppelt"}, "kaputt"]})
        self.schreiben("einstellungen.json", werte)
        self.schreiben("gedaechtnis.json", [{"id": "a1", "text": "Ich trinke Kaffee schwarz", "datum": "2026-03-01"},
                                            {"id": "a2", "text": "x"}, "kaputt",
                                            {"id": "a3", "text": "Mein Hund heißt Bello", "datum": "kein-datum"}])

    def schreiben(self, name, daten):
        with open(os.path.join(self.alt, name), "w", encoding="utf-8") as f:
            json.dump(daten, f)

    def test_uebernehmen(self):
        b = umzug.uebernehmen(self.app, self.alt)
        s = self.app.einstellungen
        self.assertEqual(s.wert("name"), "Friday")
        self.assertEqual(s.wert("claude_key"), "sk-ant-umzug-geheim-123")
        with open(os.path.join(self.daten, "einstellungen.json"), encoding="utf-8") as f:
            self.assertNotIn("sk-ant-umzug", f.read(), "Schlüssel nicht in einstellungen.json")
        with open(os.path.join(self.daten, "schluessel.json"), encoding="utf-8") as f:
            self.assertIn("sk-ant-umzug", f.read())
        self.assertIn("oberflaeche", b["abgelehnt"], "Retro gibt es in 3.0 nicht")
        self.assertIn("tempo", b["abgelehnt"], "9.0 liegt außerhalb der Grenzen")
        self.assertIn("netz_modus", b["abgelehnt"], "Heimnetz stellt man in 3.0 selbst ein")
        self.assertEqual(s.wert("netz_modus"), "pc")
        self.assertIn("maus_spur", b["unbekannt"])
        self.assertEqual(s.wert("widgets"), ["uhr", "gedaechtnis"], "nur die in 2.1 eingeschalteten Widgets")
        namen = [x["name"] for x in self.app.dienste["bots"].alle()]
        self.assertEqual(namen, ["Koch", "Rechercheur"], "vorhandene bleiben, gleiche Namen nicht doppelt")
        for datei in os.listdir(self.daten):
            if datei.endswith(".json") and datei not in ("schluessel.json", "bot_schluessel.json"):   # nur dort Schlüssel
                with open(os.path.join(self.daten, datei), encoding="utf-8") as f:
                    self.assertNotIn("sk-bot-geheim", f.read(), datei)
        notizen = {n["text"]: n for n in self.app.dienste["gedaechtnis"].alle()}
        self.assertEqual(notizen["Ich trinke Kaffee schwarz"]["datum"], "2026-03-01", "Datum bleibt")
        self.assertIn("Mein Hund heißt Bello", notizen)
        self.assertNotIn("x", notizen)
        self.assertEqual(b["gedaechtnis"], 2)
        b2 = umzug.uebernehmen(self.app, self.alt)
        self.assertEqual(b2["gedaechtnis"], 0, "zweimal übernehmen gibt keine doppelten Notizen")
        self.assertIn("Übernommen:", umzug.bericht_text(b))

    def test_nur_echter_21_ordner_und_nur_lesen(self):
        leer = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, leer, True)
        with self.assertRaises(umzug.UmzugFehler):
            umzug.uebernehmen(self.app, leer)
        vorher = {n: os.path.getmtime(os.path.join(self.alt, n)) for n in os.listdir(self.alt)}
        umzug.uebernehmen(self.app, self.alt)
        self.assertEqual({n: os.path.getmtime(os.path.join(self.alt, n)) for n in os.listdir(self.alt)}, vorher,
                         "der 2.1-Ordner wird nicht verändert")

    def test_kaputte_dateien(self):
        with open(os.path.join(self.alt, "einstellungen.json"), "w") as f:
            f.write("{kaputt")
        with self.assertRaises(umzug.UmzugFehler):
            umzug.uebernehmen(self.app, self.alt)
        self.schreiben("einstellungen.json", ["keine", "Einstellungen"])
        with self.assertRaises(umzug.UmzugFehler):
            umzug.uebernehmen(self.app, self.alt)
        with open(os.path.join(self.alt, "einstellungen.json"), "w") as f:
            f.write(" " * (umzug.MAX_DATEI + 1))
        with self.assertRaises(umzug.UmzugFehler):
            umzug.uebernehmen(self.app, self.alt)
