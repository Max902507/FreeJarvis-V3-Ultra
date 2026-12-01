# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Tempo mit lokalen Modellen: vorwärmen, Hardware erkennen, Geschwindigkeit messen.

Gemessen auf einem Test-PC mit llama3.2 (Phase 6): Ist das Modell nicht geladen, kommt das erste Wort nach 5,3 s,
geladen nach 0,08 s. Deshalb lädt Jarvis das Modell vorab: beim Start, wenn die Zentrale geöffnet wird und wenn du das
Modell wechselst. Wie lange es danach im Speicher bleibt, steuert „Modell geladen halten“ (keep_alive).

Der Hardware-Assistent liest Arbeitsspeicher und Grafikkarte (nvidia-smi, falls vorhanden) und fragt Ollama, ob das
geladene Modell wirklich auf der Grafikkarte liegt. Auf dem Test-PC lag es trotz RTX 4070 Ti komplett im
Arbeitsspeicher (17 statt weit über 100 Token pro Sekunde) – so etwas soll man sehen.
"""
import json
import shutil
import subprocess
import threading
import time
import urllib.error

from jarvis.kern import netz, systemwerte
from jarvis.ki import anbieter

# Empfehlungen nach Speicher (GB, Grafikkarte wenn vorhanden, sonst Arbeitsspeicher). Bewusst wenige, gängige Modelle.
EMPFEHLUNGEN = (
    (20, ["qwen2.5:32b", "gemma3:27b"], "groß: sehr gute Antworten, Werkzeuge zuverlässig"),
    (10, ["qwen2.5:14b", "gemma3:12b"], "mittel: gute Antworten und Werkzeuge"),
    (6, ["qwen2.5:7b", "llama3.1:8b"], "klein: flott, Werkzeuge meist zuverlässig"),
    (3, ["llama3.2:3b", "qwen2.5:3b"], "sehr klein: schnell, bei Werkzeugen manchmal ungenau"),
    (0, ["llama3.2:1b", "qwen2.5:1.5b"], "winzig: für schwache Rechner, einfache Fragen"),
)
TEST_FRAGE = "Erzähl in drei Sätzen etwas über Hamburg."


def _ollama_url(s):
    return (s.get("ollama_url") or "").rstrip("/")


def grafikkarte():
    """Name und Speicher der NVIDIA-Grafikkarte über nvidia-smi (falls installiert). Sonst None.
    Fester Befehl mit festen Argumenten, keine Shell, 3 s Zeitlimit."""
    pfad = shutil.which("nvidia-smi")
    if not pfad:
        return None
    try:
        aus = subprocess.run([pfad, "--query-gpu=name,memory.total,memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=3,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    zeile = (aus or "").strip().splitlines()[:1]
    teile = [t.strip() for t in zeile[0].split(",")] if zeile else []
    if len(teile) != 3:
        return None
    try:
        return {"name": teile[0][:80], "speicher_gb": round(int(teile[1]) / 1024, 1), "belegt_gb": round(int(teile[2]) / 1024, 1)}
    except ValueError:
        return None


def geladen(s):
    """Was Ollama gerade im Speicher hat (/api/ps): Name, Größe, Anteil auf der Grafikkarte."""
    try:
        _, _, roh = netz.anfrage(_ollama_url(s) + "/api/ps", anbieter.erlaubt(s), zeit=4, grenze=200_000)
        out = []
        for m in json.loads(roh.decode("utf-8")).get("models", [])[:10]:
            groesse = m.get("size") or 0
            vram = m.get("size_vram") or 0
            out.append({"name": str(m.get("name"))[:120], "groesse_gb": round(groesse / 1e9, 2),
                        "gpu_anteil": round(100 * vram / groesse) if groesse else 0})
        return out
    except (netz.NetzFehler, urllib.error.URLError, OSError, ValueError):
        return None


def empfehlen(speicher_gb):
    for grenze, modelle, text in EMPFEHLUNGEN:
        if speicher_gb >= grenze:
            return {"modelle": modelle, "text": text}
    return {"modelle": EMPFEHLUNGEN[-1][1], "text": EMPFEHLUNGEN[-1][2]}


def bericht(s, daten_ordner, installiert):
    """Alles für den Hardware-Assistenten in einem Bericht, mit Hinweisen in Klartext."""
    w = systemwerte.messen(daten_ordner)
    gpu = grafikkarte()
    im_speicher = geladen(s)
    hinweise = []
    if gpu:
        frei = max(0.0, gpu["speicher_gb"] - gpu["belegt_gb"])
        basis = gpu["speicher_gb"]
        quelle = "Grafikkarte %s (%.0f GB)" % (gpu["name"], gpu["speicher_gb"])
        for m in im_speicher or []:
            if m["gpu_anteil"] < 50:
                hinweise.append(
                    "Das Modell %s läuft zu %d %% auf dem Prozessor, obwohl eine Grafikkarte da ist (%.0f GB frei). "
                    "Das kostet viel Tempo. Prüfe: aktuellen NVIDIA-Treiber installieren, Ollama neu installieren oder "
                    "neu starten, und ob die Umgebungsvariable CUDA_VISIBLE_DEVICES gesetzt ist."
                    % (m["name"], 100 - m["gpu_anteil"], frei))
    else:
        basis = (w.get("ram_gesamt") or 0) * 0.6          # ohne Grafikkarte: Modell muss neben allem anderen in den RAM
        quelle = "Arbeitsspeicher (%s GB, keine NVIDIA-Grafikkarte erkannt)" % (w.get("ram_gesamt") or "?")
        hinweise.append("Ohne Grafikkarte rechnet der Prozessor. Kleine Modelle (3 Mrd. Parameter) sind dann die beste Wahl.")
    if im_speicher is None:
        hinweise.append("Ollama antwortet nicht. Läuft es? (Ollama starten, dann hier neu prüfen.)")
    e = empfehlen(basis)
    e["installiert"] = [m for m in e["modelle"] if any(i == m or i.split(":")[0] + ":latest" == m or i == m + ":latest"
                                                      for i in installiert)]
    return {"ram_gb": w.get("ram_gesamt"), "gpu": gpu, "quelle": quelle, "geladen": im_speicher,
            "empfehlung": e, "hinweise": hinweise}


def messen(s, modell):
    """Misst mit einer festen, kurzen Frage: Zeit bis zum ersten Wort, Token pro Sekunde, Ladezeit. Nur Ollama."""
    body = {"model": modell, "stream": True, "messages": [{"role": "user", "content": TEST_FRAGE}],
            "options": {"num_predict": 120}}
    if s.get("ollama_halten"):
        body["keep_alive"] = anbieter.halten(s["ollama_halten"])
    t0 = time.time()
    erstes, ende = None, {}
    with netz.oeffnen(_ollama_url(s) + "/api/chat", anbieter.erlaubt(s), body, zeit=300) as r:
        for zeile in r:
            if not zeile.strip():
                continue
            j = json.loads(zeile.decode("utf-8"))
            if j.get("error"):
                raise anbieter.KIFehler("Ollama: " + str(j["error"])[:200])
            if erstes is None and (j.get("message") or {}).get("content"):
                erstes = time.time() - t0
            if j.get("done"):
                ende = j
                break
    dauer = (ende.get("eval_duration") or 0) / 1e9
    return {"modell": modell, "erstes_wort_s": round(erstes or 0, 2), "gesamt_s": round(time.time() - t0, 2),
            "token_s": round((ende.get("eval_count") or 0) / dauer, 1) if dauer else None,
            "laden_s": round((ende.get("load_duration") or 0) / 1e9, 2)}


class Waermer(object):
    """Lädt das gewählte Ollama-Modell im Hintergrund vor. Nie zweimal gleichzeitig, höchstens einmal pro Minute."""

    def __init__(self, app):
        self.app = app
        self._sperre = threading.Lock()
        self._zuletzt = {}
        self.stand = {"zustand": "aus", "modell": "", "dauer_s": None, "zeit": 0}

    def ziel(self, s):
        if not s.get("vorwaermen") or s.get("anbieter") != "ollama":
            return ""
        try:
            return anbieter.modell_waehlen(s)[1]
        except Exception:
            return ""

    def anstossen(self, grund=""):
        """Startet das Vorwärmen im Hintergrund (kehrt sofort zurück). Gibt True, wenn es losgeht."""
        s = self.app.einstellungen.alle()
        modell = self.ziel(s)
        if not modell:
            return False
        jetzt = time.time()
        with self._sperre:
            if self.stand["zustand"] == "laedt" or jetzt - self._zuletzt.get(modell, 0) < 60:
                return False
            self._zuletzt[modell] = jetzt
            self.stand = {"zustand": "laedt", "modell": modell, "dauer_s": None, "zeit": jetzt, "grund": grund}
        threading.Thread(target=self._laden, args=(s, modell), daemon=True, name="jarvis-vorwaermen").start()
        return True

    def _laden(self, s, modell):
        t0 = time.time()
        halten = anbieter.halten(s.get("ollama_halten") or "30m")
        bauen = self.app.dienste.get("vorwaerm_prompt")
        try:
            system = str(bauen(s)) if bauen else ""
        except Exception:
            system = ""
        try:
            # 1. Modell laden. 2. Jarvis' Anweisungen einmal lesen lassen (1 Token Antwort): Ollama behält den Anfang
            #    im Zwischenspeicher, die erste echte Frage beginnt dann sofort.
            with netz.oeffnen(_ollama_url(s) + "/api/generate", anbieter.erlaubt(s),
                              {"model": modell, "prompt": "", "keep_alive": halten}, zeit=180) as r:
                netz.lesen(r, 100_000)
            if system:
                body = {"model": modell, "stream": False, "keep_alive": halten, "options": {"num_predict": 1},
                        "messages": [{"role": "system", "content": system}, {"role": "user", "content": "Hallo"}]}
                with netz.oeffnen(_ollama_url(s) + "/api/chat", anbieter.erlaubt(s), body, zeit=180) as r:
                    netz.lesen(r, 100_000)
            zustand = "bereit"
        except (netz.NetzFehler, urllib.error.URLError, OSError, ValueError):
            zustand = "fehler"
        self.stand = {"zustand": zustand, "modell": modell, "dauer_s": round(time.time() - t0, 2), "zeit": time.time()}
