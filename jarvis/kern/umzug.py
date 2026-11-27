# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Umzug von FreeJarvis 2.1 nach 3.0:  python -m jarvis --uebernehmen "C:\\...\\FreeJarvis_2.1"

Übernommen wird, was 3.0 kennt:
- Einstellungen aus einstellungen.json, jede einzeln durch dieselbe Prüfung wie in den Einstellungen. Ungültiges wird
  übersprungen und im Bericht genannt; der Rest kommt trotzdem an. Schlüssel landen in daten/schluessel.json.
- Gedächtnis aus gedaechtnis.json, mit dem ursprünglichen Datum, ohne doppelte Einträge.

Nicht übernommen: Kostenstand und Bot-Statistik (neu gerechnet), Gesprächsverläufe (die lagen in 2.1 im Browser).
Der 2.1-Ordner wird nur gelesen, nie verändert.
"""
import datetime
import json
import os
import re
import uuid

from . import dateien

MAX_DATEI = 5_000_000
NICHT = {"netz_modus"}
KURS_UMZUG = 0.86               # US-Dollar → Euro, wie der Standard von euro_kurs          # Erreichbarkeit stellt man in 3.0 bewusst selbst ein (Heimnetz mit Kopplung)


class UmzugFehler(Exception):
    pass


def _lesen(pfad):
    if not os.path.isfile(pfad):
        return None
    if os.path.getsize(pfad) > MAX_DATEI:
        raise UmzugFehler("%s ist zu groß (mehr als 5 MB)." % os.path.basename(pfad))
    try:
        with open(pfad, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        raise UmzugFehler("%s ist nicht lesbar: %s" % (os.path.basename(pfad), e))


def bericht_bots(app, bots, bericht):
    """Bots aus 2.1 dazunehmen (gleiche Felder wie in 3.0). Vorhandene bleiben, gleiche Namen werden übersprungen.
    Schlüssel der Bots landen wie in 3.0 getrennt in daten/. Alles geht durch die normale Prüfung von bots.speichern."""
    team = app.dienste.get("bots")
    if team is None:
        return
    from jarvis.module import bots as bm
    erlaubt = {f.schluessel for f in bm.FELDER} | {"api_key"}
    vorhanden = team.alle()
    namen = {b["name"].lower() for b in vorhanden}
    neu = []
    for b in bots[:bm.MAX_BOTS]:
        if not isinstance(b, dict) or not str(b.get("name") or "").strip() or str(b["name"]).lower() in namen:
            continue
        neu.append({k: v for k, v in b.items() if k in erlaubt})
        namen.add(str(b["name"]).lower())
    if not neu:
        return
    try:
        team.speichern(vorhanden + neu)
        bericht["uebernommen"].append("bots (%d)" % len(neu))
    except Exception as e:                       # JarvisFehler mit Begründung
        bericht["abgelehnt"]["bots"] = str(getattr(e, "text", e))[:200]


def uebernehmen(app, ordner):
    ordner = os.path.abspath(ordner)
    if not os.path.isfile(os.path.join(ordner, "server.py")) or not os.path.isdir(os.path.join(ordner, "oberflaechen")):
        raise UmzugFehler("Das sieht nicht nach einem FreeJarvis-2.1-Ordner aus (server.py und oberflaechen/ fehlen).")
    bericht = {"uebernommen": [], "abgelehnt": {}, "unbekannt": [], "gedaechtnis": 0}

    werte = _lesen(os.path.join(ordner, "einstellungen.json"))
    if werte is not None and not isinstance(werte, dict):
        raise UmzugFehler("einstellungen.json hat ein unbekanntes Format.")
    werte = dict(werte or {})
    bots = werte.pop("bots", None)
    # Widgets hießen in 2.1 einzeln widget_uhr … und waren alle aus. Nur wenn welche an waren, gilt deren Auswahl.
    alt_an = {("gedaechtnis" if k[7:] == "notizen" else k[7:]) for k in werte if k.startswith("widget_") and werte[k] is True}
    an = [w for w in ("uhr", "wetter", "system", "kosten", "gedaechtnis") if w in alt_an]   # Reihenfolge wie in 3.0
    for k in [k for k in werte if k.startswith("widget_")]:
        werte.pop(k)
    if an:
        werte["widgets"] = an
    # 2.1 rechnete in US-Dollar, 3.0 zeigt Euro: Beträge einmal umrechnen.
    kurs = KURS_UMZUG
    for k in ("kosten_limit", "kosten_guthaben"):
        if isinstance(werte.get(k), (int, float)) and not isinstance(werte.get(k), bool):
            werte[k] = round(werte[k] * kurs, 2)
    if isinstance(werte.get("kosten_preise"), str):
        def euro(m):
            return ("%.4f" % (float(m.group(0).replace(",", ".")) * kurs)).rstrip("0").rstrip(".")

        def zeile(z):            # nur die Preise hinter „=“ umrechnen, nie Zahlen im Modellnamen (gpt-5)
            if "=" not in z:
                return z
            name, preise = z.split("=", 1)
            return name + "=" + re.sub(r"\d+(?:[.,]\d+)?", euro, preise)
        werte["kosten_preise"] = "\n".join(zeile(z) for z in werte["kosten_preise"].replace("\r", "").split("\n"))
    if "agent_max_usd" in werte:
        v = werte.pop("agent_max_usd")
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            werte["agent_max_eur"] = min(20.0, round(v * kurs, 2))
    if isinstance(bots, list):
        for b in bots:
            if isinstance(b, dict):
                if isinstance(b.get("max_usd"), (int, float)):
                    b["max_eur"] = min(20.0, round(b.pop("max_usd") * kurs, 2))
                if isinstance(b.get("bild_preis"), (int, float)) and not isinstance(b.get("bild_preis"), bool):
                    b["bild_preis"] = min(1.0, round(b["bild_preis"] * kurs, 3))
    if isinstance(bots, list) and bots:
        bericht_bots(app, bots, bericht)
    for k, v in sorted(werte.items()):
        if k not in app.einstellungen.optionen:
            bericht["unbekannt"].append(k)
            continue
        if k in NICHT:
            bericht["abgelehnt"][k] = "in 3.0 bewusst selbst einstellen"
            continue
        fehler, geaendert = app.einstellungen.aendern({k: v})
        if fehler:
            bericht["abgelehnt"][k] = "; ".join(str(x) for x in fehler.values())[:200]
        elif geaendert:
            bericht["uebernommen"].append(k)

    alt = _lesen(os.path.join(ordner, "gedaechtnis.json"))
    if isinstance(alt, list):
        from jarvis.module import gedaechtnis as gm
        g = app.dienste.get("gedaechtnis")
        if g is not None:
            with g.sperre:
                items = g.alle()
                bekannt = {gm._norm(i["text"]) for i in items}
                for it in alt:
                    text = re.sub(r"\s+", " ", str((it or {}).get("text") or "")).strip()[:300] if isinstance(it, dict) else ""
                    if len(text) < 3 or gm._norm(text) in bekannt:
                        continue
                    datum = str(it.get("datum") or "")
                    if not re.match(r"^\d{4}-\d{2}-\d{2}$", datum):
                        datum = datetime.date.today().isoformat()
                    items.append({"id": uuid.uuid4().hex[:8], "text": text, "datum": datum, "quelle": "nutzer", "thema": ""})
                    bekannt.add(gm._norm(text))
                    bericht["gedaechtnis"] += 1
                dateien.json_schreiben(g.pfad, items[-gm.MAX:])
    for fn in getattr(app, "bei_aenderung", []):
        try:
            fn(bericht["uebernommen"])
        except Exception:
            pass
    return bericht


def bericht_text(b):
    z = ["Übernommen: %d Einstellungen, %d Notizen im Gedächtnis." % (len(b["uebernommen"]), b["gedaechtnis"])]
    if b["uebernommen"]:
        z.append("  " + ", ".join(b["uebernommen"]))
    if b["abgelehnt"]:
        z.append("Nicht übernommen (ungültig für 3.0):")
        z += ["  %s: %s" % (k, v) for k, v in sorted(b["abgelehnt"].items())]
    if b["unbekannt"]:
        z.append("Gibt es in 3.0 nicht mehr oder anders: " + ", ".join(b["unbekannt"]))
    return "\n".join(z)
