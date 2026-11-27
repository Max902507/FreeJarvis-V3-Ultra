# Project FreeJarvis · Beispiel-Plugin · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0
"""Server-Teil eines Plugins. Aufbau wie die Module in jarvis/module/ (siehe jarvis/module/_vorlage.py).

Regeln für eigene Plugins:
- Routen beginnen mit /api/plugin/<id>/ .
- Einstellungen bekommen einen eigenen Namensanfang (hier polarlicht_) und erscheinen automatisch in den Einstellungen.
- Netzwerkzugriffe nur über jarvis.kern.netz (Schutz vor Umleitungen, Strikt lokal wird beachtet).
"""
import datetime

from jarvis.kern.einstellungen import Option

NAME = "polarlicht"
TITEL = "Polarlicht"
OPTIONEN = [
    Option("polarlicht_gruss", "text", "Hallo aus dem Plugin!", "polarlicht", "Gruß",
           "Diesen Text liefert die Beispiel-Funktion zurück.", max_laenge=120),
]


def einrichten(app):
    def gruss(a):
        return {"ok": True, "gruss": app.einstellungen.wert("polarlicht_gruss"),
                "zeit": datetime.datetime.now().strftime("%H:%M")}

    app.route("GET", "/api/plugin/polarlicht/gruss", gruss)
