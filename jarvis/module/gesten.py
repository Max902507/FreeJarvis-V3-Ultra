# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Modul gesten: Einstellungen der Gestensteuerung. Die Erkennung selbst läuft im Browser (web/kern/gesten.js,
MediaPipe Hands in web/vendor/mediapipe). Das Kamerabild verlässt den PC nicht. Standardmäßig AUS."""
from jarvis.kern.einstellungen import Option

NAME = "gesten"
TITEL = "Gesten"
OPTIONEN = [
    Option("gesten_an", "bool", False, "sehen", "Gestensteuerung",
           "Steuern mit einer Hand vor der Kamera: Faust = Stopp, Wischen = Blättern, Zeigefinger antippen = Klick. "
           "Läuft komplett im Browser."),
]


def einrichten(app):
    pass
