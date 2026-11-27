# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Ausgehende Verbindungen: SSRF, Umleitungen, Proxys, Größenlimit, Einstufung lokal/cloud."""
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import helfer  # noqa: F401  (setzt den Suchpfad)
from jarvis.kern import netz


class Ziel(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/umleitung":
            self.send_response(302)
            self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
            self.end_headers()
            return
        body = b"x" * (2000 if self.path == "/gross" else 10)
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Einstufung(unittest.TestCase):
    def test_anzeige(self):
        faelle = {
            "http://localhost:11434": "pc", "http://127.0.0.1": "pc", "http://[::1]:8080": "pc",
            "http://192.168.1.50:11434": "netz", "http://10.0.0.2": "netz", "http://homeassistant.local:8123": "netz",
            "http://fritz.box": "netz", "http://nas": "netz", "http://100.101.102.103": "netz",
            "https://api.anthropic.com": "internet", "http://localhost.beispiel.com": "internet",
            "http://192.168.1.50.nip.io": "internet", "https://8.8.8.8": "internet", "": "internet",
        }
        for url, art in faelle.items():
            self.assertEqual(netz.adresse_art(url), art, url)

    def test_ip_art(self):
        self.assertEqual(netz.ip_art("::ffff:127.0.0.1"), "pc")
        self.assertEqual(netz.ip_art("0.0.0.0"), "gesperrt")
        self.assertEqual(netz.ip_art("224.0.0.1"), "gesperrt")
        self.assertEqual(netz.ip_art("169.254.169.254"), "netz")
        self.assertEqual(netz.ip_art("fe80::1"), "netz")
        self.assertEqual(netz.ip_art("1.1.1.1"), "internet")


class Ziele(unittest.TestCase):
    NUR_INTERNET = ("internet",)

    def test_schema_und_zugangsdaten(self):
        for url in ("file:///etc/passwd", "ftp://x.example", "gopher://x", "http://user:pw@example.com",
                    "http://@127.0.0.1", "javascript:alert(1)", "http://", "http://x:99999"):
            with self.assertRaises(netz.ZielGesperrt, msg=url):
                netz.ziel_pruefen(url)

    def test_ssrf_verkleidete_lokale_adressen(self):
        # Alles zeigt in Wahrheit auf diesen PC. Wer nur Internet erlaubt, muss es ablehnen.
        for url in ("http://127.0.0.1", "http://localhost", "http://127.1", "http://2130706433", "http://0x7f000001",
                    "http://[::1]", "http://[::ffff:127.0.0.1]", "http://0.0.0.0", "http://169.254.169.254",
                    "http://192.168.0.1", "http://LOCALHOST.", "http://localhost:5050"):
            with self.assertRaises(netz.ZielGesperrt, msg=url):
                netz.ziel_pruefen(url, self.NUR_INTERNET)

    def test_strikt_lokal_sperrt_internet(self):
        with self.assertRaises(netz.ZielGesperrt):
            netz.ziel_pruefen("http://1.1.1.1", ("pc", "netz"))
        self.assertEqual(netz.ziel_pruefen("http://127.0.0.1:9", ("pc", "netz")), "pc")


class Verbindungen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Ziel)
        cls.url = "http://127.0.0.1:%d" % cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def test_normal(self):
        status, _, daten = netz.anfrage(self.url + "/", erlaubt=("pc",))
        self.assertEqual((status, daten), (200, b"x" * 10))

    def test_umleitung_wird_nicht_verfolgt(self):
        with self.assertRaises(netz.Umleitung) as ctx:
            netz.anfrage(self.url + "/umleitung", erlaubt=("pc",), kopf={"Authorization": "Bearer geheim"})
        self.assertIn("169.254.169.254", ctx.exception.ziel)

    def test_groessenlimit(self):
        with self.assertRaises(netz.ZuGross):
            netz.anfrage(self.url + "/gross", erlaubt=("pc",), grenze=1000)

    def test_lokales_ziel_gesperrt_wenn_nicht_erlaubt(self):
        with self.assertRaises(netz.ZielGesperrt):
            netz.anfrage(self.url + "/", erlaubt=("internet",))

    def test_localhost_ohne_ipv6_verzoegerung(self):
        # Testserver lauscht nur auf IPv4. localhost zeigt unter Windows zuerst auf ::1 (2 s Wartezeit pro Versuch).
        import time
        t = time.time()
        netz.anfrage(self.url.replace("127.0.0.1", "localhost") + "/", erlaubt=("pc",))
        self.assertLess(time.time() - t, 1.0)

    def test_dns_umschalten_nach_pruefung_wirkt_nicht(self):
        # Angreifer-DNS: erste Antwort harmlos (geprüft), jede weitere zeigt woanders hin. Verbunden werden darf
        # nur mit der geprüften Adresse.
        import socket as s
        echt = s.getaddrinfo
        port = self.srv.server_address[1]
        aufrufe = []

        def falsch(host, *a, **kw):
            if host == "jarvis-test.example":
                aufrufe.append(host)
                ip = "127.0.0.1" if len(aufrufe) == 1 else "10.255.255.1"
                return [(s.AF_INET, s.SOCK_STREAM, 6, "", (ip, port))]
            return echt(host, *a, **kw)
        s.getaddrinfo = falsch
        try:
            status, _, _ = netz.anfrage("http://jarvis-test.example:%d/" % port, erlaubt=("pc",), zeit=3)
            self.assertEqual(status, 200)
            self.assertEqual(len(aufrufe), 1, "Name darf nur einmal aufgelöst werden")
        finally:
            s.getaddrinfo = echt

    def test_proxy_aus_umgebung_wird_ignoriert(self):
        alt = {k: os.environ.get(k) for k in ("HTTP_PROXY", "http_proxy", "NO_PROXY", "no_proxy")}
        try:
            os.environ["HTTP_PROXY"] = os.environ["http_proxy"] = "http://127.0.0.1:9"   # Port 9: nichts da
            os.environ.pop("NO_PROXY", None)
            os.environ.pop("no_proxy", None)
            status, _, _ = netz.anfrage(self.url + "/", erlaubt=("pc",))
            self.assertEqual(status, 200)
        finally:
            for k, v in alt.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


if __name__ == "__main__":
    unittest.main()
