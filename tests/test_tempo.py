# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Phase 6: Tempo. Vorwärmen, Hardware-Assistent, Messung, satzweises Vorlesen, lokale Stimme Piper."""
import os
import re
import time
import unittest

import helfer  # noqa: F401
from test_chat import ChatBasis
from jarvis.ki import tempo
from jarvis.module import stimme as stimme_mod
from jarvis.module.stimme import saetze


class Saetze(unittest.TestCase):
    def test_teilen(self):
        t = "Hallo! Hamburg liegt im Norden. Die Stadt hat z. B. viele Brücken, etwa 2.500 Stück. Am 1. Mai ist dort viel los."
        teile = saetze(t)
        self.assertEqual(teile[0], "Hallo!", "erster Teil allein: die Stimme startet sofort")
        self.assertEqual(" ".join(teile), t, "nichts geht verloren")
        self.assertFalse(any(x.endswith(("z.", "1.")) for x in teile), "Abkürzungen und Zahlen trennen nicht")
        self.assertEqual(saetze(t), teile, "gleiche Eingabe, gleiche Teile")

    def test_lang_und_leer(self):
        self.assertEqual(saetze(""), [])
        lang = saetze("wort " * 300)
        self.assertTrue(all(len(x) <= stimme_mod.TEIL_MAX for x in lang))
        self.assertEqual(" ".join(lang), ("wort " * 300).strip())

    def test_browser_nutzt_gleiche_abkuerzungen(self):
        with open(os.path.join(helfer.WURZEL, "web", "kern", "chat.js"), encoding="utf-8") as f:
            js = f.read()
        menge = set(re.findall(r'"([a-z]+)"', re.search(r"const ABK = new Set\(\[(.*?)\]\)", js).group(1)))
        self.assertEqual(menge, stimme_mod.ABKUERZUNGEN, "Server und Browser trennen Sätze gleich")


class Tempo(ChatBasis):
    def setUp(self):
        ChatBasis.setUp(self)
        self.einstellen(vorwaermen=True, stimme="browser", piper_pfad="", piper_stimme="")
        w = self.app.dienste["waermer"]
        w._zuletzt.clear()
        w.stand = {"zustand": "aus", "modell": "", "dauer_s": None, "zeit": 0}

    def warten(self):
        w = self.app.dienste["waermer"]
        for _ in range(100):
            if w.stand["zustand"] != "laedt":
                return w.stand
            time.sleep(0.05)
        self.fail("Vorwärmen hängt")

    # ------------------------------------------------------------------ Vorwärmen
    def test_vorwaermen_laedt_modell_einmal(self):
        _, _, j = self.post("/api/ki/vorwaermen", {})
        self.assertTrue(j["gestartet"])
        self.assertEqual(self.warten()["zustand"], "bereit")
        a = self.ki.an("/api/generate")
        self.assertEqual(len(a), 1)
        self.assertEqual((a[0]["body"]["model"], a[0]["body"]["keep_alive"], a[0]["body"]["prompt"]), ("lokal:1b", "30m", ""))
        c = self.ki.an("/api/chat")
        self.assertEqual(len(c), 1, "danach einmal die echten Anweisungen lesen lassen (füllt Ollamas Zwischenspeicher)")
        self.assertEqual(c[0]["body"]["options"], {"num_predict": 1})
        self.assertEqual(c[0]["body"]["messages"][0]["role"], "system")
        self.assertIn("persönlicher KI-Assistent", c[0]["body"]["messages"][0]["content"])
        _, _, j = self.post("/api/ki/vorwaermen", {})
        self.assertFalse(j["gestartet"], "höchstens einmal pro Minute je Modell")
        self.assertEqual(len(self.ki.an("/api/generate")), 1)

    def test_kein_vorwaermen_wenn_aus_oder_cloud(self):
        self.einstellen(vorwaermen=False)
        self.assertFalse(self.post("/api/ki/vorwaermen", {})[2]["gestartet"])
        self.einstellen(vorwaermen=True, anbieter="claude", modell="claude-sonnet-5-5")
        self.assertFalse(self.post("/api/ki/vorwaermen", {})[2]["gestartet"], "Cloud-Modelle muss man nicht laden")
        self.assertEqual(self.ki.an("/api/generate"), [])

    def test_modellwechsel_waermt_vor(self):
        s, _, _ = self.post("/api/einstellungen", {"werte": {"modell": "nomic-embed"}})
        self.assertEqual(s, 200)
        self.warten()
        self.assertEqual([a["body"]["model"] for a in self.ki.an("/api/generate")], ["nomic-embed"])

    def test_strikt_lokal_blockiert_internet_ollama(self):
        self.einstellen(strikt_lokal=True, ollama_url="http://8.8.8.8:11434", modell="x:1b")
        self.post("/api/ki/vorwaermen", {})
        self.assertEqual(self.warten()["zustand"], "fehler", "keine Verbindung ins Internet bei Strikt lokal")

    # ------------------------------------------------------------------ Hardware und Messung
    def test_hardware_erkennt_modell_auf_dem_prozessor(self):
        alt = tempo.grafikkarte
        try:
            tempo.grafikkarte = lambda: {"name": "Testkarte", "speicher_gb": 12.0, "belegt_gb": 1.0}
            _, _, r = self.get("/api/ki/hardware")
            self.assertEqual(r["geladen"][0]["gpu_anteil"], 0)
            self.assertTrue(any("auf dem Prozessor" in h for h in r["hinweise"]), r["hinweise"])
            self.assertEqual(r["empfehlung"]["modelle"][0], "qwen2.5:14b", "12 GB Grafikspeicher: mittlere Modelle")
            tempo.grafikkarte = lambda: None
            _, _, r = self.get("/api/ki/hardware")
            self.assertTrue(any("Ohne Grafikkarte" in h for h in r["hinweise"]))
        finally:
            tempo.grafikkarte = alt

    def test_empfehlung_nach_speicher(self):
        self.assertEqual(tempo.empfehlen(24)["modelle"][0], "qwen2.5:32b")
        self.assertEqual(tempo.empfehlen(8)["modelle"][0], "qwen2.5:7b")
        self.assertEqual(tempo.empfehlen(1)["modelle"][0], "llama3.2:1b")

    def test_messen(self):
        s, _, r = self.post("/api/ki/tempo", {"modell": "lokal:1b"})
        self.assertEqual(s, 200, r)
        self.assertEqual(r["token_s"], 10.0, "7 Token in 0,7 s")
        for falsch in ("x; rm -rf /", "nicht:installiert", 5, "../lokal:1b"):
            self.assertEqual(self.post("/api/ki/tempo", {"modell": falsch})[0], 400, falsch)

    # ------------------------------------------------------------------ Piper (lokale Stimme)
    def piper_einrichten(self):
        ordner = os.path.join(self.daten, "piper")
        os.makedirs(ordner, exist_ok=True)
        prog, modell = os.path.join(ordner, "piper.exe"), os.path.join(ordner, "de_DE-test.onnx")
        for p in (prog, modell, modell + ".json"):
            with open(p, "wb") as f:
                f.write(b"x")
        self.einstellen(stimme="piper", piper_pfad=prog, piper_stimme=modell)
        aufrufe = []

        def schein_piper(befehl, eingabe):
            aufrufe.append((befehl, eingabe))
            with open(befehl[befehl.index("--output_file") + 1], "wb") as f:
                f.write(b"RIFF-SCHEIN-WAV")
            return 0
        self.alt_piper = stimme_mod.piper_ausfuehren
        stimme_mod.piper_ausfuehren = schein_piper
        self.addCleanup(lambda: setattr(stimme_mod, "piper_ausfuehren", self.alt_piper))
        return aufrufe, prog, modell

    def test_piper_spricht_lokal(self):
        aufrufe, prog, modell = self.piper_einrichten()
        s, r, t = self.roh("POST", "/api/stimme", kopf={"Content-Type": "application/json", "X-Jarvis": "1"},
                           koerper=b'{"text": "Hallo Welt"}')
        self.assertEqual((s, r.getheader("Content-Type")), (200, "audio/wav"), t)
        befehl, eingabe = aufrufe[0]
        self.assertEqual(befehl[:3], [prog, "--model", modell], "feste Argumente, keine Shell")
        self.assertEqual(eingabe, "Hallo Welt".encode("utf-8"))
        self.assertTrue(befehl[befehl.index("--output_file") + 1].startswith(os.path.join(self.daten, "stimme_tmp")))
        self.assertEqual(os.listdir(os.path.join(self.daten, "stimme_tmp")), [], "Zwischendatei wird gelöscht")
        self.assertEqual(self.ki.an("/v1/text-to-speech/x"), [], "nichts geht in die Cloud")

    def test_piper_nur_echtes_programm(self):
        self.piper_einrichten()
        for pfad in (os.path.join(os.environ.get("SystemRoot", "C:/Windows"), "System32", "cmd.exe"), "piper.exe", ""):
            self.einstellen(piper_pfad=pfad)
            self.assertEqual(self.post("/api/stimme", {"text": "x"})[0], 409, pfad)

    def test_satzweise_teile_einer_antwort(self):
        self.piper_einrichten()
        self.einstellen(stimme="browser")
        self.ki.antwort = "Erster Satz hier. Zweiter Satz ist etwas länger als der erste. Dritter."
        ev = self.chat("Erzähl was")
        gid, idx = self.gid(ev), self.typ(ev, "fertig")[0]["index"]
        self.einstellen(stimme="piper")
        s, r, _ = self.roh("POST", "/api/stimme", kopf={"Content-Type": "application/json", "X-Jarvis": "1"},
                           koerper=('{"gespraech": "%s", "nachricht": %d, "teil": 0}' % (gid, idx)).encode())
        self.assertEqual((s, r.getheader("X-Jarvis-Teile")), (200, "2"))
        self.assertEqual(self.post("/api/stimme", {"gespraech": gid, "nachricht": idx, "teil": 2})[0], 404)
        for teil in (-1, True, "1", 500):
            self.assertEqual(self.post("/api/stimme", {"gespraech": gid, "nachricht": idx, "teil": teil})[0], 400, teil)


if __name__ == "__main__":
    unittest.main()
