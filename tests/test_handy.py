# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Phase 5b: Handy-App (PWA) und Dienst-Betrieb. Prüft, dass die App nichts Privates speichert, ohne Kopplung nur
Manifest und Symbole herausgibt, und dass die Dienst-Dateien Jarvis nicht unnötig öffnen."""
import json
import os
import re
import struct
import unittest

import helfer
from jarvis.module.geraete import namen_aufteilen
from test_heimnetz import HeimnetzBasis

W = helfer.WURZEL


def lesen(*teile):
    with open(os.path.join(W, *teile), encoding="utf-8-sig") as f:
        return f.read()


class App(unittest.TestCase):
    def test_manifest_und_symbole(self):
        m = json.loads(lesen("web", "manifest.webmanifest"))
        self.assertEqual((m["start_url"], m["scope"], m["display"]), ("/", "/", "standalone"))
        zwecke = set()
        for s in m["icons"]:
            pfad = os.path.join(W, "web", *s["src"].strip("/").split("/"))
            with open(pfad, "rb") as f:
                kopf = f.read(24)
            self.assertEqual(kopf[:8], b"\x89PNG\r\n\x1a\n", s["src"])
            breite, hoehe = struct.unpack(">II", kopf[16:24])
            self.assertEqual("%dx%d" % (breite, hoehe), s["sizes"], s["src"])
            zwecke.add(s["purpose"])
        self.assertEqual(zwecke, {"any", "maskable"})

    def test_service_worker_speichert_nichts_privates(self):
        sw = lesen("web", "sw.js")
        liste = json.loads(re.search(r"const OFFLINE = (\[[^\]]*\]);", sw).group(1).replace("'", '"'))
        self.assertEqual(liste, ["/offline.html", "/kern/design.css", "/symbole/jarvis-192.png"])
        self.assertNotIn("cache.put", sw)
        self.assertNotIn(".put(", sw, "nichts nachträglich speichern (keine Antworten der API)")
        self.assertIn('r.method !== "GET"', sw)
        self.assertIn("origin !== self.location.origin", sw)
        self.assertNotRegex(lesen("web", "offline.html"), r"<script", "Offline-Seite ohne Skripte")

    def test_registrierung_nur_ueber_https(self):
        self.assertIn('location.protocol === "https:") navigator.serviceWorker.register("/sw.js")', lesen("web", "app", "shell.js"))
        for seite in ("index.html", "koppeln.html"):
            self.assertIn('<link rel="manifest" href="/manifest.webmanifest">', lesen("web", seite))

    def test_eigene_namen(self):
        namen, ips = namen_aufteilen(["jarvis.fritz.box", "100.101.5.6", "192.168.0.9", "8.8.8.8", "127.0.0.1",
                                      "localhost", "evil..de", "a b", "<x>", "2001:db8::1", "JARVIS.local"])
        self.assertEqual(namen, ["jarvis.fritz.box", "jarvis.local"])
        self.assertEqual(ips, ["100.101.5.6", "192.168.0.9"], "keine Internet-Adresse, kein localhost, kein IPv6")


class OhneKopplung(HeimnetzBasis):
    """Browser holen das Manifest ohne Cookie: Manifest und Symbole sind öffentlich, sonst nichts Neues."""

    def test_manifest_und_symbole_oeffentlich(self):
        for pfad in ("/manifest.webmanifest", "/symbole/jarvis-192.png", "/symbole/jarvis-maskierbar-512.png",
                     "/symbole/apple-touch-icon.png"):
            self.assertEqual(self.https("GET", pfad)[0], 200, pfad)
        self.assertEqual(self.https("GET", "/sw.js")[0], 401, "Service Worker nur mit Gerät")
        self.assertEqual(self.https("GET", "/offline.html")[0], 303, "Seiten ohne Gerät: weiter zur Kopplung")

    def test_manifest_typ(self):
        s, r, _ = self.https("GET", "/manifest.webmanifest")
        self.assertTrue(r.getheader("Content-Type").startswith("application/manifest+json"))


class Dienst(unittest.TestCase):
    def test_docker_ohne_root_und_ohne_offene_ports(self):
        d = lesen("Dockerfile")
        self.assertIn("USER jarvis", d)
        self.assertNotIn("EXPOSE", d)
        self.assertNotRegex(d, r"COPY \.\s", "nicht alles kopieren (daten/ bliebe sonst im Bild)")
        c = lesen("docker-compose.yml")
        self.assertIn("network_mode: host", c)
        self.assertNotRegex(c, r"(?m)^\s*ports:", "keine Portfreigabe nach außen")
        for zeile in ("read_only: true", "no-new-privileges:true", "- ALL"):
            self.assertIn(zeile, c)
        self.assertIn("daten/", lesen(".dockerignore"))

    def test_systemd_als_benutzer(self):
        s = lesen("dienst", "freejarvis.service")
        self.assertIn("NoNewPrivileges=true", s)
        self.assertIn("ExecStart=/usr/bin/env python3 -m jarvis --kein-browser", s)
        self.assertNotIn("User=root", s)

    def test_windows_autostart_ohne_admin(self):
        s = lesen("dienst", "windows-autostart.ps1")
        self.assertIn('GetFolderPath("Startup")', s)
        for verboten in ("HKLM", "New-Service", "RunAs", "Set-ExecutionPolicy"):
            self.assertNotIn(verboten, s)
        with open(os.path.join(W, "dienst", "windows-autostart.ps1"), "rb") as f:
            self.assertEqual(f.read(3), b"\xef\xbb\xbf", "mit BOM, sonst zeigt PowerShell 5.1 Umlaute falsch")


if __name__ == "__main__":
    unittest.main()
