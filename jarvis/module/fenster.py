# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Modul fenster: Werkzeuge, mit denen Jarvis Ergebnisse sichtbar macht – Faktenfenster und Diagramme.

Die Oberfläche zeichnet die Fenster selbst (nur Text und Zahlen, kein HTML von der KI). Diagramme nur mit echten Zahlen
und Quellenangabe – ohne Quelle lehnt das Werkzeug ab (so stand es schon im Max-Klon, jetzt wird es auch erzwungen).
Die Karte kommt mit dem neuen Design (Phase 4), zusammen mit den Live-Daten.
"""
import json
import math
import re

from jarvis.agenten.werkzeuge import Werkzeug, WerkzeugFehler, registrieren

NAME = "fenster"
TITEL = "Fenster"
OPTIONEN = []


def _sauber(t, n):
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f]", " ", str(t or ""))).strip()[:n]


def _liste(roh, n):
    """'["a","b"]' oder 'a; b; c' -> Liste von Texten."""
    roh = str(roh or "").strip()
    if roh.startswith("["):
        try:
            l = json.loads(roh)
            if isinstance(l, list):
                return [_sauber(x, 160) for x in l if str(x).strip()][:n]
        except ValueError:
            pass
    return [_sauber(x, 160) for x in re.split(r"[;\n]+", roh) if x.strip()][:n]


def zahlen(roh, n=24):
    roh = str(roh or "").strip()
    try:
        l = json.loads(roh) if roh.startswith("[") else [float(x.replace(",", ".")) for x in re.split(r"[;\s]+", roh) if x]
    except ValueError:
        raise WerkzeugFehler("werte: Zahlen mit Semikolon getrennt, z. B. 12; 15,5; 9")
    out = []
    for v in l[:n]:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise WerkzeugFehler("werte enthält etwas, das keine Zahl ist.")
        out.append(float(v))
    return out


def _fakten(ktx, a):
    punkte = _liste(a.get("punkte"), 6)
    if len(punkte) < 1:
        raise WerkzeugFehler("punkte fehlen (1 bis 6, mit Semikolon getrennt).")
    ktx.senden({"t": "aktion", "typ": "fakten", "titel": _sauber(a.get("titel"), 80) or "Fakten", "punkte": punkte,
                "quelle": _sauber(a.get("quelle"), 120)})
    return "ERFOLGREICH: Faktenfenster mit %d Punkten angezeigt." % len(punkte)


def _diagramm(ktx, a):
    quelle = _sauber(a.get("quelle"), 120)
    if not quelle:
        raise WerkzeugFehler("Diagramme nur mit echten Zahlen und Quelle. Parameter quelle fehlt.")
    werte = zahlen(a.get("werte"))
    namen = _liste(a.get("beschriftungen"), 24)
    if len(werte) < 2 or len(werte) != len(namen):
        raise WerkzeugFehler("Gleich viele werte und beschriftungen, mindestens 2.")
    art = "linie" if (a.get("art") or "").lower().startswith("lin") else "balken"
    ktx.senden({"t": "aktion", "typ": "diagramm", "titel": _sauber(a.get("titel"), 80) or "Diagramm", "art": art,
                "beschriftungen": [n[:30] for n in namen], "werte": werte, "einheit": _sauber(a.get("einheit"), 20),
                "quelle": quelle})
    return "ERFOLGREICH: Diagramm mit %d Werten angezeigt." % len(werte)


registrieren(Werkzeug("fakten_zeigen", "Zeigt dem Nutzer ein Fenster mit 1 bis 6 knappen Punkten.",
                      {"titel": "Überschrift", "punkte": "Punkte mit Semikolon getrennt", "quelle": "optional"},
                      _fakten, "lesen", pflicht=("punkte",)))
registrieren(Werkzeug("diagramm_zeigen", "Zeigt ein Balken- oder Liniendiagramm. Nur mit echten Zahlen und Quelle.",
                      {"titel": "Überschrift", "art": "balken oder linie", "beschriftungen": "mit Semikolon getrennt",
                       "werte": "Zahlen mit Semikolon getrennt", "einheit": "z. B. Euro, Grad", "quelle": "Pflicht: woher die Zahlen sind"},
                      _diagramm, "lesen", pflicht=("werte", "beschriftungen", "quelle")))


def einrichten(app):
    pass
