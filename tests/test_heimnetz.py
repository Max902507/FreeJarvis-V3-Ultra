# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Phase 5a: Heimnetz-Modus. Angriffe auf den HTTPS-Zugang: ohne Kopplung, fremde Adressen, Codes raten,
gefälschte Schlüssel, fehlende Rechte, Widerruf, stille Verbindungen. Dazu Zertifikate und QR-Code."""
import http.client
import json
import os
import socket
import ssl
import threading
import time
import unittest

import helfer
from helfer import ServerTest
from jarvis.kern import geraete, qr, sicherheit, tls
from jarvis.kern.http import Server, tls_kontext


class HeimnetzBasis(ServerTest):
    """Jarvis mit HTTPS-Zugang (wie im Heimnetz-Modus) und Hilfen. Ohne eigene Tests."""
    module = ("system", "geraete", "homeassistant", "pc")

    @classmethod
    def setUpClass(cls):
        super(HeimnetzBasis, cls).setUpClass()
        pfade = tls.bereitstellen(os.path.join(cls.daten, "tls"), ["localhost"], ["127.0.0.1"])
        cls.zugang = geraete.Zugang(0)
        cls.heim = Server(("127.0.0.1", 0), cls.app, heimnetz=cls.zugang, tls=tls_kontext(pfade["zertifikat"], pfade["schluessel"]))
        cls.zugang.port = cls.heim.port
        cls.app.heimnetz = {"port": cls.heim.port, "adressen": ["127.0.0.1"], "ca": pfade["ca"], "fingerabdruck": "AB"}
        cls.ca = pfade["ca"]
        threading.Thread(target=cls.heim.serve_forever, daemon=True).start()

        def werte(a):
            w = a.app.einstellungen.alle()
            return {"ok": True, "pc_an": w["pc_an"], "ha_an": w["ha_an"]}
        cls.app.route("GET", "/api/test/werte", werte)

    @classmethod
    def tearDownClass(cls):
        cls.heim.shutdown()
        cls.heim.server_close()
        super(HeimnetzBasis, cls).tearDownClass()

    def setUp(self):
        self.app.geraete._fehl_ip.clear()
        self.app.geraete._koppeln_gesperrt_bis = 0

    # ------------------------------------------------------------------ Hilfen
    def https(self, methode, pfad, kopf=None, daten=None, cookie=None, host=None):
        ctx = ssl.create_default_context(cafile=self.ca)
        c = http.client.HTTPSConnection("127.0.0.1", self.heim.port, timeout=10, context=ctx)
        h = {"Host": host or "127.0.0.1:%d" % self.heim.port}
        koerper = None
        if daten is not None:
            koerper = json.dumps(daten).encode()
            h.update({"Content-Type": "application/json", "X-Jarvis": "1"})
        if cookie:
            h["Cookie"] = cookie
        h.update(kopf or {})
        c.request(methode, pfad, body=koerper, headers=h)
        r = c.getresponse()
        text = r.read().decode("utf-8", "replace")
        c.close()
        try:
            j = json.loads(text)
        except ValueError:
            j = {"_text": text}
        return r.status, r, j

    def koppeln(self, rechte=(), name="Handy"):
        s, _, j = self.post("/api/geraete/neu", {"name": name, "rechte": list(rechte)})
        self.assertEqual(s, 200, j)
        s, r, k = self.https("POST", "/api/geraete/koppeln", daten={"code": j["code"]})
        self.assertEqual(s, 200, k)
        cookie = r.getheader("Set-Cookie")
        return cookie.split(";", 1)[0], cookie, k["geraet"]



class HeimnetzTest(HeimnetzBasis):
    # ------------------------------------------------------------------ ohne Kopplung
    def test_ohne_geraet_nur_kopplungsseite(self):
        s, r, _ = self.https("GET", "/")
        self.assertEqual((s, r.getheader("Location")), (303, "/koppeln.html"))
        for pfad in ("/koppeln.html", "/app/koppeln.js", "/kern/design.css", "/kern/jarvis.js"):
            self.assertEqual(self.https("GET", pfad)[0], 200, pfad)
        for pfad in ("/api/status", "/api/einstellungen", "/app/zentrale.css", "/kern/chat.js", "/einstellungen.html"):
            s, _, j = self.https("GET", pfad)
            self.assertIn(s, (401, 303), pfad)
        s, _, j = self.https("POST", "/api/einstellungen", daten={"werte": {"pc_an": True}})
        self.assertEqual(s, 401)
        self.assertTrue(j.get("koppeln"))

    def test_ca_zertifikat_ohne_geraet(self):
        s, r, _ = self.https("GET", "/api/geraete/ca")
        self.assertEqual(s, 200)
        self.assertEqual(r.getheader("Content-Type"), "application/x-x509-ca-cert")

    def test_fremde_adressen_und_seiten(self):
        self.assertEqual(self.https("GET", "/koppeln.html", host="evil.example:%d" % self.heim.port)[0], 403)
        self.assertEqual(self.https("GET", "/koppeln.html", host="127.0.0.1:1")[0], 403)
        for origin in ("http://127.0.0.1:%d" % self.heim.port, "https://evil.example", "null"):
            s, _, _ = self.https("POST", "/api/geraete/koppeln", daten={"code": "x"}, kopf={"Origin": origin})
            self.assertEqual(s, 403, origin)
        s, _, _ = self.https("POST", "/api/geraete/koppeln", daten={"code": "x"}, kopf={"Sec-Fetch-Site": "cross-site"})
        self.assertEqual(s, 403)

    def test_internet_adressen_abgewiesen(self):
        kopf = {"Host": "192.168.1.5:5443"}
        erlaubt = lambda h: h == "192.168.1.5:5443"   # noqa: E731
        for ip in ("8.8.8.8", "1.1.1.1", "2001:4860:4860::8888", "::ffff:8.8.8.8", "0.0.0.0", "224.0.0.1"):
            with self.assertRaises(sicherheit.Abgewiesen, msg=ip):
                sicherheit.pruefen(ip, kopf, 5443, True, False, erlaubt)
        for ip in ("192.168.1.20", "10.0.0.3", "172.16.4.4", "100.100.1.1", "fe80::1", "fd00::5", "127.0.0.1"):
            sicherheit.pruefen(ip, kopf, 5443, True, False, erlaubt)

    # ------------------------------------------------------------------ Kopplung
    def test_kopplung_einmal_und_cookie_sicher(self):
        s, _, j = self.post("/api/geraete/neu", {"name": "Tablet", "rechte": []})
        code = j["code"]
        self.assertRegex(code, r"^[A-Z2-9]{5}-[A-Z2-9]{5}$")
        self.assertTrue(j["url"].startswith("https://127.0.0.1:%d/koppeln.html#c=" % self.heim.port))
        self.assertTrue(j["qr"] and all(set(z) <= {"0", "1"} for z in j["qr"]))
        s, r, k = self.https("POST", "/api/geraete/koppeln", daten={"code": code.lower()})
        self.assertEqual(s, 200, k)
        cookie = r.getheader("Set-Cookie")
        for teil in ("__Host-jarvis=", "Secure", "HttpOnly", "SameSite=Strict", "Path=/"):
            self.assertIn(teil, cookie)
        self.assertNotIn("Domain", cookie)
        self.assertEqual(self.https("POST", "/api/geraete/koppeln", daten={"code": code})[0], 400, "nur einmal")
        s, _, st = self.https("GET", "/api/status", cookie=cookie.split(";", 1)[0])
        self.assertEqual((s, st["geraet"]["name"]), (200, "Tablet"))
        self.assertEqual(self.https("GET", "/", cookie=cookie.split(";", 1)[0])[0], 200)
        gespeichert = lesen(os.path.join(self.daten, "geraete.json"))
        self.assertNotIn(cookie.split(";", 1)[0].split(".", 1)[1], gespeichert, "nur der Hash wird gespeichert")

    def test_codes_raten_sperrt(self):
        _, _, j = self.post("/api/geraete/neu", {"name": "x", "rechte": []})
        for _ in range(5):
            self.assertEqual(self.https("POST", "/api/geraete/koppeln", daten={"code": "AAAAA-AAAAA"})[0], 400)
        s, _, k = self.https("POST", "/api/geraete/koppeln", daten={"code": j["code"]})
        self.assertEqual(s, 400, "nach 5 Fehlversuchen gilt auch der richtige Code nicht mehr")
        self.assertIn("Zu viele", k["fehler"])

    def test_code_laeuft_ab(self):
        g = geraete.Geraete(os.path.join(self.daten, "g2.json"))
        code, gueltig = g.code_erstellen("x", [])
        with self.assertRaises(ValueError):
            g.koppeln(code, jetzt=time.time() + gueltig + 1)

    def test_koppeln_nur_ueber_https_und_verwaltung_nur_am_pc(self):
        self.assertEqual(self.post("/api/geraete/koppeln", {"code": "x"})[0], 400)
        cookie, _, _ = self.koppeln(rechte=["pc", "haus", "einstellungen"])
        for methode, pfad, daten in (("GET", "/api/geraete", None), ("POST", "/api/geraete/neu", {"name": "x", "rechte": ["pc"]}),
                                     ("POST", "/api/geraete/entfernen", {"id": "0" * 16}), ("POST", "/api/geraete/verwerfen", {})):
            self.assertEqual(self.https(methode, pfad, daten=daten, cookie=cookie)[0], 403, pfad)
        self.assertEqual(self.get("/api/geraete")[0], 200)

    def test_ungueltige_rechte_und_namen(self):
        for daten in ({"name": "x", "rechte": ["root"]}, {"name": "<b>", "rechte": []}, {"name": "x", "rechte": "pc"}):
            self.assertEqual(self.post("/api/geraete/neu", daten)[0], 400, daten)

    # ------------------------------------------------------------------ Rechte
    def test_rechte_und_einschraenkung(self):
        fehler, _ = self.app.einstellungen.aendern({"pc_an": True, "ha_an": True})
        self.assertFalse(fehler)
        ohne, _, _ = self.koppeln()
        for methode, pfad, daten in (("POST", "/api/einstellungen", {"werte": {"strikt_lokal": False}}),
                                     ("POST", "/api/freigabe", {"id": "0" * 32, "ok": True}), ("GET", "/api/pc/log", None)):
            s, _, j = self.https(methode, pfad, daten=daten, cookie=ohne)
            self.assertEqual(s, 403, pfad)
        mit_pc, _, _ = self.koppeln(rechte=["pc"])
        s, _, j = self.https("POST", "/api/pc/waehlen", daten={"art": "ordner"}, cookie=mit_pc)
        self.assertEqual(s, 403, "Prüfbericht F-01: Datei-Dialog nie vom Handy aus")
        _, _, w = self.https("GET", "/api/test/werte", cookie=ohne)
        self.assertEqual((w["pc_an"], w["ha_an"]), (False, False), "ohne Rechte: kein PC, kein Home Assistant")
        mit, _, _ = self.koppeln(rechte=["pc", "haus"])
        _, _, w = self.https("GET", "/api/test/werte", cookie=mit)
        self.assertEqual((w["pc_an"], w["ha_an"]), (True, True))
        _, _, w = self.get("/api/test/werte")
        self.assertEqual((w["pc_an"], w["ha_an"]), (True, True), "der PC selbst ist nicht eingeschränkt")
        self.assertTrue(self.app.einstellungen.wert("pc_an"), "Einschränkung gilt nur während der Anfrage")

    # ------------------------------------------------------------------ Schlüssel
    def test_widerruf(self):
        cookie, _, g = self.koppeln()
        self.assertEqual(self.https("GET", "/api/status", cookie=cookie)[0], 200)
        self.assertEqual(self.post("/api/geraete/entfernen", {"id": g["id"]})[0], 200)
        self.assertEqual(self.https("GET", "/api/status", cookie=cookie)[0], 401)

    def test_gefaelschte_schluessel(self):
        cookie, _, _ = self.koppeln()
        name, wert = cookie.split("=", 1)
        gid, geheim = wert.split(".", 1)
        falsch = geheim[:-1] + ("A" if geheim[-1] != "A" else "B")
        for c in (name + "=" + gid + "." + falsch, name + "=" + "0" * 16 + "." + geheim, name + "=" + gid,
                  cookie + "; " + cookie, "jarvis=" + wert):
            self.assertEqual(self.https("GET", "/api/status", cookie=c)[0], 401, c[:40])

    def test_viele_falsche_schluessel_sperren(self):
        for i in range(10):
            self.https("GET", "/api/status", cookie="__Host-jarvis=%016x.%s" % (i, "A" * 43))
        self.assertEqual(self.https("GET", "/api/status", cookie="__Host-jarvis=%016x.%s" % (99, "A" * 43))[0], 429)

    # ------------------------------------------------------------------ Verbindung
    def test_stille_verbindung_blockiert_nicht(self):
        still = socket.create_connection(("127.0.0.1", self.heim.port))
        try:
            t = time.time()
            self.assertEqual(self.https("GET", "/koppeln.html")[0], 200)
            self.assertLess(time.time() - t, 3)
        finally:
            still.close()

    def test_kein_klartext(self):
        c = http.client.HTTPConnection("127.0.0.1", self.heim.port, timeout=5)
        try:
            c.request("GET", "/koppeln.html", headers={"Host": "127.0.0.1:%d" % self.heim.port})
            status = c.getresponse().status
        except (OSError, http.client.HTTPException):
            status = None
        finally:
            c.close()
        self.assertNotEqual(status, 200)


def lesen(pfad):
    with open(pfad, encoding="ascii") as f:
        return f.read()


class Zertifikate(unittest.TestCase):
    def test_kette_und_inhalt(self):
        import tempfile
        d = tempfile.mkdtemp()
        p = tls.bereitstellen(d, ["localhost", "jarvis.fritz.box"], ["127.0.0.1", "192.168.178.20"])
        ctx = ssl.create_default_context(cafile=p["ca"])
        srv = tls_kontext(p["zertifikat"], p["schluessel"])
        a, b = socket.socketpair()
        ergebnis = {}

        def server():
            s = srv.wrap_socket(a, server_side=True)
            s.sendall(b"ok")
            s.close()
        threading.Thread(target=server, daemon=True).start()
        c = ctx.wrap_socket(b, server_hostname="192.168.178.20")
        ergebnis["san"] = c.getpeercert()["subjectAltName"]
        self.assertEqual(c.recv(2), b"ok")
        c.close()
        self.assertIn(("IP Address", "192.168.178.20"), ergebnis["san"])
        self.assertIn(("DNS", "jarvis.fritz.box"), ergebnis["san"])
        alt = lesen(p["zertifikat"])
        tls.bereitstellen(d, ["localhost", "jarvis.fritz.box"], ["127.0.0.1", "192.168.178.20"])
        self.assertEqual(lesen(p["zertifikat"]), alt, "unverändert, wenn die Adressen gleich bleiben")
        ca_alt = lesen(p["ca"])
        tls.bereitstellen(d, ["localhost"], ["127.0.0.1", "192.168.178.99"])
        self.assertNotEqual(lesen(p["zertifikat"]), alt, "neue Adresse: neues Server-Zertifikat")
        self.assertEqual(lesen(p["ca"]), ca_alt, "die CA bleibt (das Handy vertraut weiter)")
        self.assertFalse(os.path.abspath(d).startswith(os.path.join(helfer.WURZEL, "web")))
        self.assertEqual(sorted(n for n in os.listdir(d) if "key" in n), ["ca.key.json", "server.key"],
                         "Prüfbericht F-02: CA-Schlüssel nur einmal")

    def test_schluessel(self):
        k = tls.schluessel_erzeugen()
        self.assertEqual(k["n"].bit_length(), 2048)
        self.assertEqual(k["p"] * k["q"], k["n"])
        self.assertEqual(pow(pow(12345, k["e"], k["n"]), k["d"], k["n"]), 12345)


class QR(unittest.TestCase):
    def test_reed_solomon_normbeispiel(self):
        # ISO/IEC 18004, Anhang I: „01234567“, Version 1-M
        self.assertEqual(qr.reed_solomon([16, 32, 12, 86, 97, 128, 236, 17, 236, 17, 236, 17, 236, 17, 236, 17], 10),
                         [165, 36, 212, 193, 237, 54, 199, 135, 44, 85])

    def test_formatbits(self):
        self.assertEqual(format(qr._format_bits(0), "015b"), "101010000010010")
        self.assertEqual(format(qr._format_bits(5), "015b"), "100000011001110")

    def test_aufbau(self):
        for text, groesse in (("x", 21), ("a" * 30, 29), ("https://192.168.178.20:5443/koppeln.html#c=ABCDE23456", 33)):
            z = qr.kodieren(text)
            self.assertEqual((len(z), len(z[0])), (groesse, groesse), text)
            for y0, x0 in ((0, 0), (0, groesse - 7), (groesse - 7, 0)):        # Positionsmuster in drei Ecken
                self.assertEqual(z[y0][x0:x0 + 7], "1111111")
                self.assertEqual(z[y0 + 2][x0:x0 + 7], "1011101")
            self.assertEqual(z[groesse - 8][8], "1", "dunkles Modul")
        with self.assertRaises(ValueError):
            qr.kodieren("x" * 200)


if __name__ == "__main__":
    unittest.main()
