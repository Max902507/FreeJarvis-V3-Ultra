# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Wo liegt was?

- WURZEL: der entpackte Jarvis-Ordner
- WEB:    alles, was der Browser bekommen darf (und nur das)
- daten:  alles Persönliche (Einstellungen, Schlüssel, Gedächtnis, Logs). Entsteht beim ersten Start.
          Bei einem Update wird nur dieser Ordner übernommen.
          Mit der Umgebungsvariable JARVIS_DATEN lässt sich ein anderer Ort wählen (z. B. für Tests).
"""
import os

WURZEL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
WEB = os.path.join(WURZEL, "web")


def daten_ordner(pfad=None):
    """Legt den Datenordner an und gibt ihn zurück. Unter Linux und macOS nur für den eigenen Benutzer lesbar."""
    p = os.path.realpath(pfad or os.environ.get("JARVIS_DATEN") or os.path.join(WURZEL, "daten"))
    os.makedirs(p, exist_ok=True)
    if os.name != "nt":
        try:
            os.chmod(p, 0o700)
        except OSError:
            pass
    return p


def innerhalb(basis, pfad):
    """True, wenn pfad nach dem Auflösen (.., Verknüpfungen) wirklich in basis liegt.
    Vergleich ohne Rücksicht auf Groß- und Kleinschreibung unter Windows."""
    b = os.path.normcase(os.path.realpath(basis))
    p = os.path.normcase(os.path.realpath(pfad))
    return p == b or p.startswith(b.rstrip(os.sep) + os.sep)
