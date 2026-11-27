# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Angriffe von außen auf den Server. Jeder Test beschreibt einen echten Angriffsweg."""
import json
import os
import unittest

from helfer import ServerTest
from jarvis.kern.einstellungen import Option
from jarvis.kern import protokoll

GEHEIM = "sk-test-GEHEIM-0123456789abcdef"


class Herkunft(ServerTest):
    """CSRF, DNS-Rebinding, fremde Dienste auf localhost."""

    def test_normale_anfrage_geht(self):
        s, r, j = self.get("/api/status")
        self.assertEqual(s, 200)
        self.assertTrue(j["ok"])

    def test_alle_lokalen_namen(self):
        for host in ("localhost", "127.0.0.1", "[::1]", "LOCALHOST"):
            s, _, _ = self.get("/api/status", host="%s:%d" % (host, self.port))
            self.assertEqual(s, 200, host)

    def test_dns_rebinding_fremder_host(self):
        for host in ("evil.example:%d" % self.port, "localhost.evil.example:%d" % self.port,
                     "localhost", "localhost:%d.evil" % self.port, "127.0.0.2:%d" % self.port, ""):
            s, _, _ = self.get("/api/status", host=host)
            self.assertEqual(s, 403, host)
            s, _, _ = self.get("/index.html", host=host)
            self.assertEqual(s, 403, "Dateien ebenso: " + host)

    def test_falscher_port_im_host(self):
        s, _, _ = self.get("/api/status", host="localhost:%d" % (self.port + 1))
        self.assertEqual(s, 403)

    def test_fremder_origin_lesend_und_schreibend(self):
        for origin in ("http://evil.example", "http://localhost:3000", "https://localhost:%d" % self.port,
                       "null", "http://localhost:%d.evil.example" % self.port, ""):
            s, _, _ = self.get("/api/einstellungen", kopf={"Origin": origin})
            self.assertEqual(s, 403, origin)
            s, _, _ = self.post("/api/einstellungen", {"werte": {"name": "Pwned"}}, kopf={"Origin": origin})
            self.assertEqual(s, 403, origin)
        self.assertNotEqual(self.app.einstellungen.wert("name"), "Pwned")

    def test_eigener_origin_geht(self):
        s, _, j = self.post("/api/einstellungen", {"werte": {"nutzer": "Test"}},
                            kopf={"Origin": "http://localhost:%d" % self.port})
        self.assertEqual(s, 200, j)

    def test_sec_fetch_site(self):
        for wert in ("cross-site", "same-site"):
            s, _, _ = self.get("/api/status", kopf={"Sec-Fetch-Site": wert})
            self.assertEqual(s, 403, wert)
        for wert in ("same-origin", "none"):
            s, _, _ = self.get("/api/status", kopf={"Sec-Fetch-Site": wert})
            self.assertEqual(s, 200, wert)

    def test_ohne_x_jarvis_kein_schreiben(self):
        s, _, _ = self.post("/api/einstellungen", {"werte": {"name": "X"}}, kopf={"X-Jarvis": None})
        self.assertEqual(s, 403)
        s, _, _ = self.post("/api/einstellungen", {"werte": {"name": "X"}}, kopf={"X-Jarvis": "true"})
        self.assertEqual(s, 403)

    def test_formular_einer_fremden_seite(self):
        # Ein HTML-Formular kann nur text/plain, urlencoded oder multipart senden – ohne Vorabfrage
        for art in ("text/plain", "application/x-www-form-urlencoded", "multipart/form-data; boundary=x",
                    "application/jsonx", "text/plain; application/json"):
            s, _, _ = self.roh("POST", "/api/einstellungen", kopf={"Content-Type": art, "X-Jarvis": "1"},
                               koerper=b'{"werte":{"name":"X"}}')
            self.assertEqual(s, 415, art)

    def test_cors_vorabfrage_immer_abgelehnt(self):
        s, r, _ = self.roh("OPTIONS", "/api/einstellungen", kopf={
            "Origin": "http://evil.example", "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "x-jarvis,content-type"})
        self.assertEqual(s, 403)
        self.assertIsNone(r.getheader("Access-Control-Allow-Origin"))

    def test_nie_cors_freigabe(self):
        for pfad in ("/api/status", "/api/einstellungen", "/index.html", "/gibtsnicht"):
            _, r, _ = self.roh("GET", pfad, kopf={"Origin": "http://localhost:%d" % self.port})
            self.assertIsNone(r.getheader("Access-Control-Allow-Origin"), pfad)

    def test_andere_methoden(self):
        for m in ("PUT", "DELETE", "PATCH", "TRACE", "HEAD"):
            s, _, _ = self.roh(m, "/api/einstellungen")
            self.assertEqual(s, 405, m)


class Koerper(ServerTest):
    """Kaputte, riesige oder trickreiche Anfragen."""

    def senden(self, koerper, kopf=None):
        h = {"Content-Type": "application/json", "X-Jarvis": "1"}
        h.update(kopf or {})
        return self.roh("POST", "/api/einstellungen", kopf=h, koerper=koerper)[0]

    def test_zu_gross(self):
        # Der Server muss schon an der Längenangabe ablehnen, ohne 1 MB zu lesen
        self.assertEqual(self.senden(b"{}", kopf={"Content-Length": "1000001"}), 413)
        self.assertEqual(self.senden(b"{}", kopf={"Content-Length": "-1"}), 411)

    def test_ungueltiges_json(self):
        for k in (b"{kaputt", b"[1,2]", b'"text"', b"\xff\xfe"):
            self.assertEqual(self.senden(k), 400, k)

    def test_zu_tief(self):
        tief = b'{"a":' * 40 + b"1" + b"}" * 40
        self.assertEqual(self.senden(tief), 400)
        sehr_tief = b"[" * 100000 + b"]" * 100000
        self.assertIn(self.senden(sehr_tief), (400,))

    def test_chunked_abgelehnt(self):
        self.assertEqual(self.senden(b"{}", kopf={"Transfer-Encoding": "chunked"}), 411)

    def test_unbekannte_schnittstelle(self):
        s, _, j = self.get("/api/gibtsnicht")
        self.assertEqual(s, 404)
        self.assertFalse(j["ok"])

    def test_falsche_methode(self):
        s, _, _ = self.post("/api/status", {})
        self.assertEqual(s, 405)


class Dateien(ServerTest):
    """Pfad-Tricks: Es darf nur aus web/ ausgeliefert werden."""

    def test_startseite(self):
        s, r, t = self.roh("GET", "/")
        self.assertEqual(s, 200)
        self.assertIn("FreeJarvis", t)

    def test_pfad_tricks(self):
        for p in ("/../jarvis/app.py", "/%2e%2e/jarvis/app.py", "/..%2fjarvis%2fapp.py", "/..%5cjarvis%5capp.py",
                  "/kern/..%2f..%2fjarvis/app.py", "/..\\jarvis\\app.py", "/%2e%2e%2f%2e%2e%2fdaten/schluessel.json",
                  "/../daten/schluessel.json", "/../PLAN_V3.md", "/../.gitignore", "/C:/Windows/win.ini",
                  "/index.html::$DATA", "/index.html%00.png", "/.versteckt.js", "/kern//jarvis.js",
                  "//etc/passwd", "/kern/jarvis.js.bak", "/../start.bat"):
            s, _, t = self.roh("GET", p)
            self.assertIn(s, (400, 404), p)
            self.assertNotIn("import", t, p)

    def test_unbekannte_endung(self):
        s, _, _ = self.roh("GET", "/index.htmlx")
        self.assertEqual(s, 404)

    def test_audio_bereich(self):
        s, _, _ = self.roh("GET", "/index.html", kopf={"Range": "bytes=5-1"})
        self.assertEqual(s, 200)        # Bereiche nur für Audio, sonst ganze Datei


class Kopfzeilen(ServerTest):
    def test_schutz_kopf_ueberall(self):
        for methode, pfad, host in (("GET", "/api/status", None), ("GET", "/", None), ("GET", "/nix.html", None),
                                    ("GET", "/api/status", "evil.example"), ("OPTIONS", "/api/status", None)):
            _, r, _ = self.roh(methode, pfad, host=host)
            csp = r.getheader("Content-Security-Policy") or ""
            self.assertIn("frame-ancestors 'none'", csp, pfad)
            self.assertNotIn("unsafe-inline", csp.split("script-src", 1)[1].split(";", 1)[0], "keine Inline-Skripte")
            self.assertEqual(r.getheader("X-Frame-Options"), "DENY")
            self.assertEqual(r.getheader("X-Content-Type-Options"), "nosniff")
            self.assertEqual(r.getheader("Cross-Origin-Resource-Policy"), "same-origin")

    def test_server_verraet_keine_version(self):
        _, r, _ = self.roh("GET", "/api/status")
        self.assertNotIn("Python", r.getheader("Server") or "")

    def test_api_nicht_zwischenspeichern(self):
        _, r, _ = self.roh("GET", "/api/einstellungen")
        self.assertEqual(r.getheader("Cache-Control"), "no-store")


class Geheimnisse(ServerTest):
    """Schlüssel dürfen nie den Browser oder ein Log erreichen."""

    @classmethod
    def vorbereiten(cls, app):
        app.einstellungen.optionen["test_key"] = Option("test_key", "text", "", "test", geheim=True)
        app.einstellungen._werte = None

        def kaputt(a):
            raise RuntimeError("Absturz mit Schlüssel " + app.einstellungen.wert("test_key"))
        app.route("GET", "/api/test/kaputt", kaputt)

    def setUp(self):
        self.app.einstellungen.aendern({"test_key": GEHEIM})

    def test_schluessel_nie_im_browser(self):
        for pfad in ("/api/einstellungen", "/api/einstellungen/schema", "/api/status"):
            _, _, t = self.roh("GET", pfad)
            self.assertNotIn(GEHEIM, t, pfad)
            self.assertNotIn("0123456789abcdef", t, pfad)

    def test_maske_zurueck_behaelt_schluessel(self):
        _, _, j = self.get("/api/einstellungen")
        maske = j["werte"]["test_key"]
        self.assertTrue(maske.startswith("••••"))
        s, _, _ = self.post("/api/einstellungen", {"werte": {"test_key": maske, "nutzer": "A"}})
        self.assertEqual(s, 200)
        self.assertEqual(self.app.einstellungen.wert("test_key"), GEHEIM)

    def test_schluessel_getrennt_gespeichert(self):
        with open(os.path.join(self.daten, "einstellungen.json"), encoding="utf-8") as f:
            self.assertNotIn(GEHEIM, f.read())
        with open(os.path.join(self.daten, "schluessel.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["test_key"], GEHEIM)

    def test_absturz_ohne_stacktrace_und_geschwaerzt(self):
        s, _, t = self.roh("GET", "/api/test/kaputt")
        self.assertEqual(s, 500)
        self.assertNotIn("Traceback", t)
        self.assertNotIn(GEHEIM, t)
        with open(os.path.join(self.daten, "fehler.log"), encoding="utf-8") as f:
            log = f.read()
        self.assertIn("RuntimeError", log)
        self.assertNotIn(GEHEIM, log)
        self.assertIn("[GESCHWÄRZT]", log)


class Einstellungen(ServerTest):
    def test_ganz_oder_gar_nicht(self):
        alt = self.app.einstellungen.wert("name")
        s, _, j = self.post("/api/einstellungen", {"werte": {"name": "Neu", "akzentfarbe": "rot"}})
        self.assertEqual(s, 400)
        self.assertIn("akzentfarbe", j["felder"])
        self.assertEqual(self.app.einstellungen.wert("name"), alt)

    def test_unbekannte_und_typen(self):
        for werte in ({"admin": True}, {"strikt_lokal": "ja"}, {"strikt_lokal": 1}, {"netz_modus": "offen"},
                      {"name": 5}, {"name": "x" * 41}, {"__proto__": 1}):
            s, _, _ = self.post("/api/einstellungen", {"werte": werte})
            self.assertEqual(s, 400, werte)

    def test_netz_nur_pc_oder_heimnetz(self):
        # Seit Phase 5: „heimnetz“ ist wählbar (mit Kopplung und HTTPS), etwas wie „internet“ gibt es nicht.
        self.assertEqual(self.app.einstellungen.wert("netz_modus"), "pc", "Standard bleibt: nur dieser PC")
        for falsch in ("internet", "offen", "0.0.0.0", ""):
            s, _, _ = self.post("/api/einstellungen", {"werte": {"netz_modus": falsch}})
            self.assertEqual(s, 400, falsch)
        for falsch in (80, 70000, "5443"):
            s, _, _ = self.post("/api/einstellungen", {"werte": {"netz_port": falsch}})
            self.assertEqual(s, 400, falsch)

    def test_steuerzeichen_entfernt(self):
        s, _, j = self.post("/api/einstellungen", {"werte": {"nutzer": "Max\x00\x1b[31m"}})
        self.assertEqual(s, 200)
        self.assertEqual(self.app.einstellungen.wert("nutzer"), "Max[31m")


if __name__ == "__main__":
    unittest.main()
