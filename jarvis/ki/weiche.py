# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Datenschutz-Weiche als eigene Funktion: Welche KI bekommt einen Text? (Strikt lokal, Privat-Weiche)
Wird von Missionen benutzt; der Chat hat dieselben Regeln in chat.py (mit Zwischenschritten für Befehle)."""
from jarvis.ki import anbieter, privat


def ziel(s, text, erzwingen=False):
    """Gibt (anbieter, modell, gruende, fehler) zurück. fehler != '' heißt: nichts senden."""
    a, modell = anbieter.modell_waehlen(s)
    if s.get("strikt_lokal") and anbieter.ist_cloud(s, a):
        a, modell = "ollama", anbieter.lokales_modell(s)
        if not modell:
            return a, "", [], "Strikt lokal ist an, aber keine lokale KI erreichbar. Es wurde nichts gesendet."
    gruende = []
    if anbieter.ist_cloud(s, a) and s.get("privat_weiche") and not erzwingen:
        gruende = privat.erkennen(text, s.get("privat_woerter"))
        if gruende:
            lm = anbieter.lokales_modell(s)
            if not lm:
                return a, "", gruende, ("Private Daten erkannt (%s). Die lokale KI ist nicht erreichbar, deshalb habe ich "
                                        "nichts an die Cloud geschickt." % ", ".join(gruende))
            a, modell = "ollama", lm
    if not modell:
        return a, "", gruende, "Kein KI-Modell verfügbar. Bitte unter KI & Modelle einrichten."
    return a, modell, gruende, ""
