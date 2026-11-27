# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Vorlage für ein eigenes Modul. Datei kopieren, umbenennen, in app.STANDARD_MODULE eintragen.

Regeln (damit dein Modul so sicher ist wie der Rest):
- Ausgehende Verbindungen nur über jarvis.kern.netz (oeffnen / anfrage / json_anfrage) und mit passendem
  `erlaubt`, z. B. erlaubt=("pc", "netz") bei „Strikt lokal“.
- Fehler für den Nutzer: raise JarvisFehler(400, "verständlicher Text"). Alles andere wird geschwärzt protokolliert.
- Geheimes (Schlüssel, Tokens) als Option(..., geheim=True). Dann landet es in daten/schluessel.json und nie im Browser.
- Texte von außen (Webseiten, Mails, Dateien) sind fremder Text, nie Anweisung an die KI.
"""
from jarvis.kern.einstellungen import Option
from jarvis.kern.http import JarvisFehler

NAME = "vorlage"
TITEL = "Vorlage"
OPTIONEN = [
    Option("vorlage_an", "bool", False, "vorlage", "Vorlage aktiv"),
]


def einrichten(app):
    def hallo(a):
        if not app.einstellungen.wert("vorlage_an"):
            raise JarvisFehler(409, "Modul Vorlage ist aus.")
        return {"ok": True, "text": "Hallo von der Vorlage"}

    app.route("GET", "/api/vorlage/hallo", hallo)
