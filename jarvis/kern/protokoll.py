# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Fehlerprotokoll (daten/fehler.log).

Alles, was ins Protokoll oder ins Terminal geht, wird vorher geschwärzt: bekannte Schlüssel aus den Einstellungen
und alles, was wie ein API-Schlüssel oder Token aussieht. So kann man fehler.log gefahrlos in einem Issue posten.
Die Datei wird bei 1 MB rotiert (fehler.log.1), damit sie nicht endlos wächst.
"""
import os
import re
import sys
import threading
import time

GRENZE = 1_000_000
_SPERRE = threading.Lock()
_ZUSTAND = {"datei": None, "quellen": []}

# Typische Formen von Schlüsseln: OpenAI/Anthropic (sk-...), Bearer-Token, JWT (Home Assistant), Google (AIza...),
# lange Hex-/Base64-Folgen hinter key=, token=, password= usw.
MUSTER = [
    re.compile(r"sk-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-~+/]{12,}=*"),
    re.compile(r"eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"),
    re.compile(r"AIza[0-9A-Za-z_\-]{30,}"),
    re.compile(r"(?i)((?:api[_-]?key|token|passwor[dt]|secret|schluessel|xi-api-key)[\"']?\s*[:=]\s*[\"']?)[^\s\"'&,;]{6,}"),
]


def einrichten(daten_ordner, geheime_werte):
    """geheime_werte: Funktion, die die aktuell gesetzten Schlüssel liefert (zum Schwärzen)."""
    _ZUSTAND["datei"] = os.path.join(daten_ordner, "fehler.log")
    _ZUSTAND["quellen"] = [geheime_werte]


def geheim_quelle(funktion):
    """Weitere Quelle für Geheimnisse anmelden (z. B. Schlüssel der Bots)."""
    _ZUSTAND["quellen"].append(funktion)


def schwaerzen(text):
    text = str(text)
    werte = []
    for q in list(_ZUSTAND["quellen"]):
        try:
            werte.extend(w for w in q() if w and len(w) >= 6)
        except Exception:
            pass
    werte.sort(key=len, reverse=True)
    for w in werte:
        text = text.replace(w, "[GESCHWÄRZT]")
    for m in MUSTER:
        text = m.sub(lambda t: (t.group(1) if t.lastindex else "") + "[GESCHWÄRZT]", text)
    return text


def fehler(text, terminal=True):
    zeile = "%s  %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), schwaerzen(text).rstrip())
    if terminal:
        try:
            print("! " + zeile, file=sys.stderr)
        except (OSError, UnicodeError):
            pass
    datei = _ZUSTAND["datei"]
    if not datei:
        return
    with _SPERRE:
        try:
            if os.path.exists(datei) and os.path.getsize(datei) > GRENZE:
                os.replace(datei, datei + ".1")
            with open(datei, "a", encoding="utf-8") as f:
                f.write(zeile + "\n")
        except OSError:
            pass
