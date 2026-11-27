# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Phase 2b: Bild-Bot, Rechte pro Bot, Zeitpläne ohne Mensch, Fähigkeiten."""
import datetime
import json
import os
import shutil
import tempfile
import unittest

import helfer  # noqa: F401
from test_chat import ChatBasis
from jarvis.ki import anbieter
from jarvis.kern import freigaben
from jarvis.module import pc as pcmodul
from jarvis.module import zeitplaene


def wz(name, args=None):
    return "[werkzeug: %s | %s]" % (name, json.dumps(args or {}, ensure_ascii=False))


class ZeitLogik(unittest.TestCase):
    def test_tage(self):
        self.assertEqual(zeitplaene.tage_von("täglich"), set(range(7)))
        self.assertEqual(zeitplaene.tage_von("werktags"), set(range(5)))
        self.assertEqual(zeitplaene.tage_von("mo, mi,fr"), {0, 2, 4})
        self.assertEqual(zeitplaene.tage_von("quatsch"), set())

    def test_faellig_einmal_pro_tag_und_im_fenster(self):
        e = {"name": "Morgen", "zeit": "07:00", "tage": "täglich", "aktiv": True}
        tag = datetime.datetime(2026, 11, 23, 7, 3)
        self.assertTrue(zeitplaene.faellig(e, tag, {}))
        self.assertFalse(zeitplaene.faellig(e, tag, {"Morgen|07:00": "2026-11-23"}), "heute schon gelaufen")
        self.assertFalse(zeitplaene.faellig(e, tag.replace(hour=6, minute=59), {}), "zu früh")
        self.assertFalse(zeitplaene.faellig(e, tag.replace(minute=15), {}), "Fenster von 10 Minuten vorbei")
        self.assertFalse(zeitplaene.faellig(dict(e, aktiv=False), tag, {}))
        self.assertFalse(zeitplaene.faellig(dict(e, zeit="7 Uhr"), tag, {}))
        self.assertFalse(zeitplaene.faellig(dict(e, tage="sa,so"), tag, {}), "Montag")


class Phase2b(ChatBasis):
    @classmethod
    def vorbereiten(cls, app):
        ChatBasis.vorbereiten.__func__(cls, app)
        cls.alt = (pcmodul.WARTEZEIT, freigaben.WARTEZEIT)
        pcmodul.WARTEZEIT = freigaben.WARTEZEIT = 1

    @classmethod
    def tearDownClass(cls):
        pcmodul.WARTEZEIT, freigaben.WARTEZEIT = cls.alt
        super(Phase2b, cls).tearDownClass()

    def setUp(self):
        ChatBasis.setUp(self)
        self.einstellen(agent_modus="steuerzeilen", agent_max_schritte=6, pc_an=False, zeitplan_an=False, zeitplaene=[])
        self.alt_cloud = anbieter.ist_cloud

    def tearDown(self):
        anbieter.ist_cloud = self.alt_cloud

    def als_cloud(self):
        """Den Schein-Bilddienst wie einen Cloud-Dienst behandeln (er läuft ja auf 127.0.0.1)."""
        alt = self.alt_cloud
        anbieter.ist_cloud = lambda s, a: True if a == "openai" else alt(s, a)

    def grafik(self, **extra):
        b = dict({"name": "Grafik", "art": "bild", "anbieter": "openai", "modell": "gpt-image-1",
                  "api_url": self.ki.url + "/v1", "api_key": "sk-bild-GEHEIM-0123456789"}, **extra)
        self.app.dienste["bots"].speichern([b])

    def bild_events(self, ev):
        return [e for e in ev if e.get("t") == "aktion" and e.get("typ") == "bild"]

    # ------------------------------------------------------------------ Bild-Bot
    def test_bild_erzeugen_und_ausliefern(self):
        self.grafik()
        ev = self.chat("@Grafik ein Fuchs im Herbstwald")
        b = self.bild_events(ev)[0]
        self.assertTrue(b["url"].startswith("/api/bilder/datei?name="))
        s, r, _ = self.roh("GET", b["url"])
        self.assertEqual((s, r.getheader("Content-Type")), (200, "image/png"))
        self.assertTrue(os.path.isfile(os.path.join(self.daten, "bilder", b["name"])))
        anfrage = self.ki.an("/v1/images/generations")[0]
        self.assertEqual(anfrage["body"]["prompt"], "ein Fuchs im Herbstwald")
        kopf = {k.lower(): v for k, v in anfrage["kopf"].items()}
        self.assertEqual(kopf["authorization"], "Bearer sk-bild-GEHEIM-0123456789")

    def test_bildnamen_sind_streng(self):
        for name in ("../schluessel.json", "..%2Fschluessel.json", "a.png", "20261122_120000_abcdefgh.exe",
                     "20261122_120000_abcdefgh.png/../../x", ""):
            s, _, _ = self.get("/api/bilder/datei?name=" + name)
            self.assertIn(s, (400, 404), name)

    def test_kein_bild_kein_speichern(self):
        self.grafik()
        alt = self.ki.bild
        self.ki.bild = b"<html>boese</html>"
        try:
            ev = self.chat("@Grafik ein Haus")
        finally:
            self.ki.bild = alt
        self.assertFalse(self.bild_events(ev))
        self.assertTrue(self.typ(ev, "fehler"))
        self.assertFalse(os.path.isdir(os.path.join(self.daten, "bilder")) and
                         [n for n in os.listdir(os.path.join(self.daten, "bilder")) if "html" in n])

    def test_bild_datenschutz_und_limit(self):
        self.grafik()
        self.als_cloud()
        ev = self.chat("@Grafik ein Bild mit meiner IBAN DE89 3704 0044 0532 0130 00")
        self.assertIn("Private Daten", self.typ(ev, "fehler")[0]["text"])
        self.einstellen(strikt_lokal=True)
        ev = self.chat("@Grafik ein Baum")
        self.assertIn("Strikt lokal", self.typ(ev, "fehler")[0]["text"])
        self.einstellen(strikt_lokal=False, kosten_limit=0.01)
        ev = self.chat("@Grafik ein Baum")
        self.assertIn("Monatslimit", self.typ(ev, "fehler")[0]["text"])
        self.assertEqual(self.ki.an("/v1/images/generations"), [])

    def test_bild_bot_braucht_openai(self):
        self.grafik(anbieter="ollama")
        ev = self.chat("@Grafik ein Baum")
        self.assertIn("OpenAI-kompatiblen", self.typ(ev, "fehler")[0]["text"])

    def test_bild_kosten_gebucht(self):
        self.grafik(bild_preis=0.25)
        self.als_cloud()
        vorher = self.app.dienste["kosten"].monat_usd()
        self.chat("@Grafik ein Baum")
        k = self.app.dienste["kosten"]
        self.assertAlmostEqual(k.monat_usd() - vorher, 0.25 / k.kurs(), places=5)      # Preis steht in Euro
        self.assertAlmostEqual(k.eur(k.monat_usd() - vorher), 0.25, places=5)

    # ------------------------------------------------------------------ Rechte pro Bot
    def test_bot_mission_nur_mit_eigenen_werkzeugen(self):
        self.app.dienste["bots"].speichern([{"name": "Koch", "werkzeuge": ""}])
        self.ki.folge = {"/api/chat": [wz("systemwerte"), "[fertig: x]"]}
        ev = self.chat("@Koch Mission: Prüf den Rechner")
        start = [e for e in ev if e.get("phase") == "start"][0]
        self.assertEqual(set(start["werkzeuge"]), {"arbeit_schreiben", "arbeit_lesen", "arbeit_liste"})
        self.assertEqual(start["bot"], "Koch")
        erg = [e for e in ev if e.get("phase") == "ergebnis"]
        self.assertFalse(erg[0]["ok"], "systemwerte ist für diesen Bot nicht freigegeben")

    def test_bot_rechte_filtern(self):
        self.app.dienste["bots"].speichern([{"name": "Admin", "werkzeuge": "systemwerte, bot_fragen, gibtsnicht, pc"}])
        bot = self.app.dienste["bots"].nach_name("Admin")
        rechte = self.app.dienste["bots"].werkzeuge_fuer(bot)
        self.assertIn("systemwerte", rechte)
        self.assertIn("pc", rechte)
        self.assertNotIn("bot_fragen", rechte, "kein Bot ruft Bots")
        self.assertNotIn("gibtsnicht", rechte)

    def test_bot_mission_mit_eigener_ki(self):
        self.app.dienste["bots"].speichern([{"name": "Coder", "anbieter": "openai", "modell": "gpt-test", "werkzeuge": ""}])
        self.ki.folge = {"/v1/chat/completions": ["[fertig: erledigt]"]}
        ev = self.chat("@Coder Mission: Schreib was")
        self.assertEqual([e for e in ev if e.get("phase") == "ende"][0]["status"], "fertig")
        self.assertEqual(self.ki.an("/api/chat"), [], "Jarvis' eigene KI wurde nicht benutzt")
        self.assertIn("Coder", json.dumps(self.ki.an("/v1/chat/completions")[0]["body"], ensure_ascii=False))

    # ------------------------------------------------------------------ Zeitpläne
    def test_zeitplan_ohne_mensch_lehnt_freigaben_ab(self):
        ordner = tempfile.mkdtemp(prefix="jarvis-z-")
        try:
            self.einstellen(pc_an=True, pc_schreiben=True, pc_nachfragen=True, pc_ordner=[{"name": "Arbeit", "pfad": ordner}],
                            zeitplaene=[{"name": "Nacht", "zeit": "03:00", "art": "mission", "text": "Schreib eine Notiz"}])
            self.ki.folge = {"/api/chat": [wz("pc", {"aktion": "schreiben", "ziel": "Arbeit/n.txt", "inhalt": "x"}), "[fertig: ok]"]}
            s, _, j = self.post("/api/zeitplaene/jetzt", {"name": "Nacht"})
            self.assertEqual(s, 200, j)
            self.assertGreaterEqual(j["abgelehnt"], 1)
            self.assertFalse(os.path.exists(os.path.join(ordner, "n.txt")), "ohne Mensch keine PC-Aktion")
            titel = [g["titel"] for g in self.app.dienste["gespraeche"].liste()]
            self.assertIn("Zeitplan: Nacht", titel)
        finally:
            shutil.rmtree(ordner, ignore_errors=True)

    def test_zeitplan_nachricht(self):
        self.einstellen(zeitplaene=[{"name": "Gruss", "zeit": "08:00", "art": "nachricht", "text": "Erzähl einen Witz"}])
        self.ki.antwort = "Hier ein Witz."
        self.post("/api/zeitplaene/jetzt", {"name": "Gruss"})
        gs = self.app.dienste["gespraeche"]
        g = gs.laden([x for x in gs.liste() if x["titel"] == "Zeitplan: Gruss"][0]["id"])
        self.assertEqual(g["nachrichten"][-1]["text"], "Hier ein Witz.")

    def test_zeitplaene_aus_und_unbekannt(self):
        self.einstellen(zeitplaene=[{"name": "X", "zeit": "00:00", "tage": "täglich", "text": "hallo"}])
        self.assertEqual(self.app.dienste["zeitplaene"].pruefen(), [], "Zeitpläne aus")
        s, _, _ = self.post("/api/zeitplaene/jetzt", {"name": "gibtsnicht"})
        self.assertEqual(s, 404)
        for z in ([{"name": "a", "art": "loeschen"}], [{"name": "a", "befehl": "x"}]):
            s, _, _ = self.post("/api/einstellungen", {"werte": {"zeitplaene": z}})
            self.assertEqual(s, 400)

    # ------------------------------------------------------------------ Fähigkeiten
    def test_faehigkeit_aus_mission_und_starten(self):
        self.ki.folge = {"/api/chat": ["[fertig: Bericht fertig]"]}
        ev = self.chat("Mission: Schreib den Wochenbericht")
        mid = [e for e in ev if e.get("phase") == "start"][0]["id"]
        s, _, j = self.post("/api/faehigkeiten", {"mission": mid, "name": "Wochenbericht"})
        self.assertEqual(s, 200, j)
        self.ki.leeren()
        self.ki.folge = {"/api/chat": ["[fertig: wieder fertig]"]}
        ev = self.chat("Fähigkeit: Wochenbericht für Projekt Garten")
        self.assertEqual(self.typ(ev, "fertig")[0]["text"], "wieder fertig")
        gesendet = self.gesendete_texte("/api/chat")
        self.assertIn("Schreib den Wochenbericht", gesendet)
        self.assertIn("für Projekt Garten", gesendet)

    def test_unbekannte_faehigkeit_und_eingaben(self):
        ev = self.chat("Fähigkeit: Zaubern")
        self.assertIn("kenne ich nicht", self.typ(ev, "fertig")[0]["text"])
        self.assertEqual(self.ki.anfragen, [])
        for d in ({"name": "x", "auftrag": "y"}, {"name": "Gut", "auftrag": ""}, {"mission": "../x", "name": "a"},
                  {"mission": 5, "name": "abc"}):
            s, _, _ = self.post("/api/faehigkeiten", d)
            self.assertIn(s, (400, 404), d)


if __name__ == "__main__":
    unittest.main()
