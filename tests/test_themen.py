# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Phase 4c: die übernommenen Oberflächen aus 2.1. Prüft, dass Liste, Einstellung und Dateien zusammenpassen,
dass die Szenen nichts Gefährliches tun und nur über den Adapter (window.JarvisBuehne) arbeiten."""
import json
import os
import re
import unittest

import helfer
from helfer import ServerTest
from jarvis.app import STANDARD_MODULE
from jarvis.kern import optionen

WEB = os.path.join(helfer.WURZEL, "web")


def lesen(*teile):
    with open(os.path.join(WEB, *teile), encoding="utf-8") as f:
        return f.read()


def themen_liste():
    js = lesen("app", "themen-liste.js")
    return json.loads(re.search(r"window\.JarvisThemen = (\[.*\]);", js, re.S).group(1))


class Dateien(unittest.TestCase):
    def test_liste_einstellung_und_dateien_passen(self):
        ids = [t["id"] for t in themen_liste()]
        self.assertEqual(ids, list(optionen.OBERFLAECHEN))
        self.assertEqual(ids[0], "kern", "der schnelle Kern bleibt Standard und steht vorn")
        dateien = sorted(f[:-3] for f in os.listdir(os.path.join(WEB, "themen")) if f.endswith(".js"))
        self.assertEqual(dateien, sorted(ids[1:]))
        self.assertEqual(len(dateien), 31, "24 aus 2.1, das Gehirn aus dem Max-Klon und 6 neue Stile")
        for t in themen_liste():
            self.assertRegex(t["id"], r"^[a-z]{2,20}$")
            self.assertTrue(t["name"] and t["beschreibung"])
            for f in t["farben"]:
                self.assertRegex(f, r"^#[0-9a-f]{6}$")

    def test_szenen_ohne_gefaehrliche_aufrufe(self):
        verboten = ("innerHTML", "outerHTML", "insertAdjacentHTML", "eval(", "new Function", "fetch(", "XMLHttpRequest",
                    "WebSocket", "document.write", "import(", "localStorage", "sessionStorage", "document.cookie",
                    "postMessage", "window.open", "location", "setTimeout(\"", "setInterval(\"")
        for datei in sorted(f for f in os.listdir(os.path.join(WEB, "themen")) if f.endswith(".js")):
            js = lesen("themen", datei)
            for v in verboten:
                self.assertNotIn(v, js, "%s enthält %s" % (datei, v))
            self.assertIsNone(re.search(r"window\.Jarvis\b(?!Buehne)", js), datei + ": nur über den Adapter")
            self.assertNotIn("document.getElementById", js, datei)
            self.assertIn("registerTheme(", js, datei)

    def test_adapter_laedt_nur_bekannte_szenen_und_liest_wenig(self):
        js = lesen("app", "buehne.js")
        self.assertIn('/^(p_)?[a-z][a-z0-9_]{1,30}$/.test(t.id)', js, "Kennung wird vor dem Laden geprüft")
        self.assertIn('/^\/plugins\/[a-z][a-z0-9_]{1,30}\/oberflaeche\.js$/.test(t.skript', js, "Plugin-Oberflächen nur aus ihrem Ordner")
        self.assertIn('window.JarvisThemen.find((x) => x.id === w.oberflaeche)', js, "nur Einträge aus der Liste")
        self.assertIn('const LESBAR = new Set(["/api/system"]);', js, "Szenen dürfen nur /api/system lesen")
        for v in ("innerHTML", "insertAdjacentHTML", "eval(", "new Function"):
            self.assertNotIn(v, js)

    def test_seiten_binden_die_liste_ein(self):
        self.assertIn('<script src="/app/buehne.js" defer></script>', lesen("index.html"))
        self.assertIn('<script src="/app/themen-liste.js" defer></script>', lesen("index.html"))
        self.assertIn('<script src="/app/themen-liste.js" defer></script>', lesen("einstellungen.html"))


class Server(ServerTest):
    module = STANDARD_MODULE

    def test_szenen_werden_ausgeliefert(self):
        for pfad in ("/themen/nova.js", "/themen/kosmos.js", "/app/buehne.js", "/app/themen-liste.js"):
            s, r, _ = self.roh("GET", pfad)
            self.assertEqual(s, 200, pfad)
            self.assertTrue(r.getheader("Content-Type").startswith("text/javascript"), pfad)
        s, _, _ = self.roh("GET", "/themen/../jarvis/app.py")
        self.assertNotEqual(s, 200)

    def test_einstellung_oberflaeche(self):
        self.assertEqual(self.app.einstellungen.wert("oberflaeche"), "kern")
        self.assertEqual(self.app.einstellungen.wert("oberflaeche_farbe"), "grundfarbe")
        s, _, _ = self.post("/api/einstellungen", {"werte": {"oberflaeche": "galaxie", "oberflaeche_farbe": "original"}})
        self.assertEqual(s, 200)
        for falsch in ("../themen/x", "retro", "start", "<b>"):
            s, _, _ = self.post("/api/einstellungen", {"werte": {"oberflaeche": falsch}})
            self.assertEqual(s, 400, falsch)
        self.assertEqual(self.app.einstellungen.wert("oberflaeche"), "galaxie")


if __name__ == "__main__":
    unittest.main()
