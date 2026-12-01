# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Tests für Update 3.0.1 (GitHub-Issues #1 bis #6). Jeder Test wird rot, wenn der jeweilige Fix fehlt."""
import email.message
import io
import os
import re
import types
import unittest
from unittest import mock

from jarvis.agenten import schleife, werkzeuge
from jarvis.kern import netz, webseite
from jarvis.ki import anbieter, prompt
from jarvis.module import bots, websuche

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def quelle(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as f:
        return f.read()


class KeepAlive(unittest.TestCase):
    """Issue #3: „Modell geladen halten: immer“ muss als Zahl -1 an Ollama gehen, nicht als Text."""

    def test_umwandlung(self):
        self.assertEqual(anbieter.halten("-1"), -1)
        self.assertIsInstance(anbieter.halten("-1"), int)
        for w in ("5m", "30m", "2h"):
            self.assertEqual(anbieter.halten(w), w)

    def test_chat_schickt_zahl(self):
        gesendet = {}

        def falsch_oeffnen(url, erlaubt, body, zeit=0):
            gesendet.update(body)
            raise netz.NetzFehler("Test: nicht wirklich senden")
        s = {"ollama_url": "http://127.0.0.1:11434", "ollama_halten": "-1"}
        with mock.patch.object(anbieter.netz, "oeffnen", falsch_oeffnen):
            try:
                list(anbieter._ollama(s, "llama3.2", "x", [], {}, lambda e: None))
            except Exception:
                pass
        self.assertEqual(gesendet.get("keep_alive"), -1)
        self.assertNotEqual(gesendet.get("keep_alive"), "-1")

    def test_alle_stellen_nutzen_umwandlung(self):
        for rel in ("jarvis/ki/anbieter.py", "jarvis/ki/werkzeugruf.py", "jarvis/module/sehen.py", "jarvis/ki/tempo.py"):
            roh = re.findall(r'keep_alive"\]\s*=\s*([^\n]+)', quelle(rel))
            for z in roh:
                self.assertIn("halten(", z, "%s schickt keep_alive ohne Umwandlung" % rel)


class Sprache(unittest.TestCase):
    """Issue #6: Die Einstellung „Sprache“ bestimmt die Antwortsprache überall."""

    def test_jarvis_englisch(self):
        p = str(prompt.system({"sprache": "en-US"}, None))
        self.assertIn("Englisch", p)
        self.assertNotIn("Du sprichst Deutsch", p)

    def test_jarvis_deutsch_standard(self):
        self.assertIn("Du sprichst Deutsch", str(prompt.system({}, None)))

    def test_mission_englisch(self):
        p = schleife.system_prompt({"sprache": "en-US"}, [], {"schritte": 5, "minuten": 2})
        self.assertIn("Englisch", p)
        self.assertNotIn("Du sprichst Deutsch", p)

    def test_bot_folgt_jarvis(self):
        p = str(bots.prompt_fuer({"sprache": "en-US"}, {"name": "Texter", "art": "text"}))
        self.assertIn("Antworte immer auf Englisch", p)
        self.assertNotIn("Du sprichst Deutsch", p)

    def test_sprach_bot_behaelt_eigene_sprache(self):
        p = str(bots.prompt_fuer({"sprache": "en-US"}, {"name": "Franz", "art": "sprache", "sprache": "fr-FR"}))
        self.assertIn("Französisch", p)
        self.assertNotIn("Antworte immer auf Englisch", p)

    def test_kein_festes_deutsch_mehr(self):
        for rel in ("jarvis/ki/prompt.py", "jarvis/agenten/schleife.py", "jarvis/module/bots.py",
                    "jarvis/module/sehen.py", "jarvis/module/twitch.py"):
            q = quelle(rel)
            self.assertNotRegex(q, r"[Aa]ntworte (?:immer )?auf Deutsch", rel)
            self.assertNotIn('Du sprichst "\n', q, rel)


class MausSchalter(unittest.TestCase):
    """Issue #4: „Oberfläche reagiert auf die Maus“ aus gilt für alle Oberflächen."""

    def test_buehne_sperrt_zeiger_und_wellen(self):
        js = quelle("web/app/buehne.js")
        self.assertIn('if (!mausAn) return;', js)
        self.assertIn('if (!mausAn || e.button', js)
        self.assertIn('mausAn && m.zuletzt', js)
        self.assertIn('Object.defineProperty(B, "mausAn"', js)

    def test_kern_kennt_schalter(self):
        self.assertIn('html.dataset.maus = w.maus_effekt === false ? "aus" : "an"', quelle("web/app/shell.js"))
        self.assertGreaterEqual(quelle("web/app/orb.js").count('dataset.maus'), 3)

    def test_jede_szene_mit_eigenem_lauscher_fragt_schalter(self):
        ordner = os.path.join(WURZEL, "web", "themen")
        geprueft = 0
        for n in sorted(os.listdir(ordner)):
            if not n.endswith(".js"):
                continue
            js = quelle("web/themen/" + n)
            if re.search(r'addEventListener\("(?:pointermove|mousemove)"', js):
                geprueft += 1
                self.assertIn("J.mausAn", js, "%s liest die Maus selbst, fragt aber den Schalter nicht" % n)
        self.assertGreaterEqual(geprueft, 3)


class TonWaechter(unittest.TestCase):
    """Issue #2 und #1: immer nur eine Stimme; Hinweis, wenn ElevenLabs eine lokale Antwort nicht liest."""

    def test_eine_stimme(self):
        js = quelle("web/kern/chat.js")
        self.assertIn("function verstummen()", js)
        self.assertIn("if (fuellBrowser) { fuellBrowser = false; if (\"speechSynthesis\" in window) speechSynthesis.cancel(); }", js)
        self.assertIn("verstummen();                                          // alte Antwort", js)
        self.assertIn("antwortAudio = audio;", js)
        self.assertIn("if (istAntwort) verstummen();", js)

    def test_elevenlabs_hinweis(self):
        js = quelle("web/kern/chat.js")
        self.assertIn('r.status === 403 && werte.stimme === "elevenlabs" && !elfHinweis', js)
        self.assertIn("Lokale Antworten an ElevenLabs", js)


class WebsucheHinweis(unittest.TestCase):
    """Issue #5: Websuche an, kann aber nicht gehen → Jarvis sagt warum (vorher still)."""

    def setUp(self):
        self.ws = websuche.Websuche(types.SimpleNamespace())

    def test_claude_suche_mit_ollama(self):
        g = self.ws.problem({"websuche": True, "suche_dienst": "claude"}, "ollama")
        self.assertIn("eigene SearXNG", g)

    def test_searxng_ohne_adresse(self):
        self.assertIn("SearXNG-Adresse", self.ws.problem({"websuche": True, "suche_dienst": "searxng"}, "ollama"))

    def test_kein_hinweis_wenn_alles_passt(self):
        self.assertEqual(self.ws.problem({"websuche": True, "suche_dienst": "claude"}, "claude"), "")
        self.assertEqual(self.ws.problem({"websuche": True, "suche_dienst": "searxng", "suche_url": "http://x:8080"}, "ollama"), "")
        self.assertEqual(self.ws.problem({"websuche": False}, "ollama"), "")
        self.assertEqual(self.ws.problem({"websuche": True, "strikt_lokal": True}, "ollama"), "")

    def test_prompt_verbietet_erfundene_seiten(self):
        self.assertIn("Behaupte nie, eine Seite geöffnet", str(prompt.system({}, None)))


class _Antwort(object):
    def __init__(self, daten, art="text/html; charset=utf-8"):
        self.headers = email.message.Message()
        self.headers["Content-Type"] = art
        self._f = io.BytesIO(daten)

    def read(self, n=-1):
        return self._f.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class WebseiteLesen(unittest.TestCase):
    """Issue #5: Webseite lesen – nur Internet, nie Heimnetz; Strikt lokal sperrt; nach fremdem Text nur mit Klick."""

    S = {"webseite_lesen": True}

    def test_erkennung(self):
        self.assertEqual(webseite.gemeint("Lies mir die Seite tagesschau.de vor"), "tagesschau.de")
        self.assertEqual(webseite.gemeint("Fasse https://example.org/a?b=1 zusammen"), "https://example.org/a?b=1")
        for t in ("Öffne YouTube", "Lies die Mail von anna@beispiel.de", "Fasse zusammen: Hallo.Welt", "lies bericht.pdf",
                  "Merk dir: meine Seite ist max.de"):
            self.assertEqual(webseite.gemeint(t), "", t)

    def test_text_aus_html(self):
        titel, text = webseite.text_aus_html("<html><head><title>T</title><script>geheim()</script></head><body>"
                                             "<h1>Hallo</h1><p>Welt &amp; mehr</p><style>p{}</style></body></html>")
        self.assertEqual(titel, "T")
        self.assertIn("Hallo", text)
        self.assertIn("Welt & mehr", text)
        self.assertNotIn("geheim", text)

    def test_heimnetz_und_pc_gesperrt(self):
        for a in ("http://127.0.0.1:5050/", "http://localhost/", "http://192.168.1.1/", "http://10.0.0.2/",
                  "http://169.254.169.254/latest/meta-data/", "http://[::1]/"):
            with self.assertRaisesRegex(webseite.SeitenFehler, "nicht erlaubt|gesperrt|keine gültige", msg=a):
                webseite.lesen(self.S, a)          # gesperrt, nicht bloß „nicht erreichbar“

    def test_nur_internet_erlaubt(self):
        gesehen = []

        def falsch(url, erlaubt, kopf=None, zeit=0):
            gesehen.append(erlaubt)
            return _Antwort("<title>X</title><p>Inhalt</p>".encode("utf-8"))
        with mock.patch.object(webseite.netz, "oeffnen", falsch):
            seite = webseite.lesen(self.S, "beispiel.de")
        self.assertEqual(gesehen, [(netz.INTERNET,)])        # Gegenprobe: Mit NETZ/PC würde dieser Test rot
        self.assertEqual(seite["titel"], "X")
        self.assertIn("Inhalt", seite["text"])
        self.assertIn("FREMDER TEXT", webseite.fuer_ki(seite))

    def test_weiterleitung_ins_heimnetz_gesperrt(self):
        echt = netz.oeffnen
        aufrufe = []

        def falsch(url, erlaubt, kopf=None, zeit=0):
            aufrufe.append(url)
            if len(aufrufe) == 1:
                raise netz.Umleitung(302, "http://192.168.178.1/admin")
            return echt(url, erlaubt, kopf=kopf, zeit=zeit)
        with mock.patch.object(webseite.netz, "oeffnen", falsch):
            with self.assertRaises(webseite.SeitenFehler):
                webseite.lesen(self.S, "https://boese.example/")
        self.assertEqual(aufrufe[-1], "http://192.168.178.1/admin")

    def test_keine_webseite(self):
        with mock.patch.object(webseite.netz, "oeffnen", lambda *a, **k: _Antwort(b"\x00", "application/zip")):
            with self.assertRaises(webseite.SeitenFehler):
                webseite.lesen(self.S, "beispiel.de/datei")

    def test_strikt_lokal_und_ausgeschaltet(self):
        with self.assertRaises(webseite.SeitenFehler):
            webseite.lesen({"strikt_lokal": True}, "beispiel.de")
        with self.assertRaises(webseite.SeitenFehler):
            webseite.lesen({"webseite_lesen": False}, "beispiel.de")

    def _ktx(self, fremd, erlaubt):
        frag = mock.Mock(return_value=erlaubt)
        app = types.SimpleNamespace(freigaben=types.SimpleNamespace(fragen=frag), dienste={})
        return types.SimpleNamespace(app=app, s=dict(self.S), senden=lambda e: None, fremd=fremd, privat=False,
                                     cloud=False), frag

    def test_mission_werkzeug(self):
        w = werkzeuge.REGISTER["webseite_lesen"]
        self.assertTrue(w.fremd)
        self.assertEqual(w.risiko, "aussen")
        ktx, frag = self._ktx(fremd=False, erlaubt=True)
        self.assertFalse(w.verfuegbar(types.SimpleNamespace(s={"strikt_lokal": True}, privat=False)))
        with mock.patch.object(webseite.netz, "oeffnen", lambda *a, **k: _Antwort(b"<p>Hallo Welt</p>")):
            self.assertIn("Hallo Welt", w.funktion(ktx, {"adresse": "beispiel.de"}))
        frag.assert_not_called()

    def test_nach_fremdem_text_nur_mit_klick(self):
        w = werkzeuge.REGISTER["webseite_lesen"]
        ktx, frag = self._ktx(fremd=True, erlaubt=False)
        with mock.patch.object(webseite.netz, "oeffnen", lambda *a, **k: self.fail("darf nicht abrufen")):
            self.assertTrue(w.funktion(ktx, {"adresse": "beispiel.de/?daten=geheim"}).startswith("NICHT AUSGEFÜHRT"))
        frag.assert_called_once()



from test_chat import ChatBasis      # noqa: E402  (Server mit Schein-KI; Start: unittest discover -s tests)


class ChatDurchlauf(ChatBasis):
    """Die Fixes im echten Chat-Ablauf mit Schein-KI (schneidet mit, was an die KI geht)."""

    def an_ki(self):
        return self.gesendete_texte("/api/chat")

    def test_keep_alive_immer_im_chat(self):
        self.einstellen(ollama_halten="-1")
        self.chat("Wie geht es dir?")
        self.assertEqual(self.ki.an("/api/chat")[-1]["body"]["keep_alive"], -1)

    def test_englisch_im_chat(self):
        self.einstellen(sprache="en-US")
        self.chat("Wie geht es dir?")
        self.assertIn("Antworte immer auf Englisch", self.an_ki())
        self.assertNotIn("Du sprichst Deutsch", self.an_ki())

    def test_webseite_lesen_im_chat(self):
        seite = {"url": "https://beispiel.de/", "titel": "Beispiel", "text": "Das Neueste: Testmeldung", "gekuerzt": False}
        with mock.patch.object(webseite, "lesen", lambda s, a: seite):
            ev = self.chat("Lies mir beispiel.de vor")
        self.assertTrue([e for e in self.typ(ev, "aktion") if e.get("typ") == "seite"])
        self.assertIn("Testmeldung", self.an_ki())
        self.assertIn("FREMDER TEXT", self.an_ki())

    def test_webseite_fehler_wird_ehrlich_gemeldet(self):
        def gesperrt(s, a):
            raise webseite.SeitenFehler("Die Adresse fritz.box zeigt auf das Heimnetz. Das ist hier nicht erlaubt.")
        with mock.patch.object(webseite, "lesen", gesperrt):
            ev = self.chat("Lies mir http://fritz.box/ vor")
        fehler = [e for e in self.typ(ev, "aktion") if e.get("typ") == "seite" and e.get("fehler")]
        self.assertTrue(fehler)
        self.assertIn("WEBSEITE nicht gelesen", self.an_ki())

    def test_private_adresse_wird_nicht_abgerufen(self):
        with mock.patch.object(webseite, "lesen", lambda s, a: self.fail("private Nachricht darf nichts abrufen")):
            ev = self.chat("Lies mir beispiel.de/?passwort=geheim123 vor")
        self.assertTrue([e for e in self.typ(ev, "aktion") if e.get("typ") == "seite" and e.get("fehler")])

    def test_websuche_hinweis_mit_lokaler_ki(self):
        self.einstellen(websuche=True, suche_dienst="claude")
        ev = self.chat("Such mal nach Neuigkeiten zu Linux")
        hinweise = [e for e in self.typ(ev, "aktion") if e.get("typ") == "hinweis"]
        self.assertTrue(hinweise)
        self.assertIn("eigene SearXNG", hinweise[0]["text"])
        self.assertIn("WEBSUCHE nicht möglich", self.an_ki())


if __name__ == "__main__":
    unittest.main()
