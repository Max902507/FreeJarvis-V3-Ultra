# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Modul gedaechtnis: „Merk dir …“, „Vergiss …“ und was die KI selbst lernt. Bleibt standardmäßig auf dem PC.

Jede Notiz hat ein Thema (1–2 Wörter, z. B. Autokauf, Familie, Technik). Daraus entsteht später das „Gehirn“.

Selbst-Lernen (Einstellung „Lernen“):
  vorschlag    (Standard) Erzählst du etwas Dauerhaftes über dich, schlägt Jarvis eine Notiz vor. Gespeichert wird
               erst, wenn du zustimmst. Schützt auch davor, dass fremder Text (Webseite, Mail) heimlich etwas
               ins Gedächtnis schreibt.
  automatisch  Jarvis speichert sofort und zeigt es an (wie in 2.1).
  aus          Jarvis lernt nichts selbst, nur „Merk dir …“.

Ablage: daten/gedaechtnis.json, höchstens 300 Einträge.
"""
import datetime
import os
import re
import threading
import time
import uuid

from jarvis.kern import dateien
from jarvis.kern.einstellungen import Option
from jarvis.kern.http import JarvisFehler

NAME = "gedaechtnis"
TITEL = "Gedächtnis"
G = "gedaechtnis"
OPTIONEN = [
    Option("auto_merken", "bool", True, G, "Selbst dazulernen",
           "Erzählst du etwas Dauerhaftes über dich, schlägt Jarvis eine Notiz vor (siehe „Lernen“)."),
    Option("lern_modus", "wahl", "vorschlag", G, "Lernen",
           "vorschlag: erst nach deiner Zustimmung speichern. automatisch: sofort speichern. aus: nur „Merk dir …“.",
           wahl=["vorschlag", "automatisch", "aus"], namen={"vorschlag": "mit Rückfrage", "automatisch": "automatisch", "aus": "aus"}),
    Option("gedaechtnis_cloud", "bool", False, "datenschutz", "Gedächtnis auch an Cloud-KI",
           "Aus: Das Gedächtnis bekommt nur die lokale KI."),
]
MAX = 300
VORSCHLAG_ZEIT = 3600
MERK_RE = re.compile(r"^\s*(?:bitte\s+)?(?:merk(?:e)?\s+dir|speicher(?:e)?|notier(?:e)?)\s*(?:bitte\s+)?[:,]?\s*(.+)$", re.I)
VERGISS_RE = re.compile(r"^\s*(?:bitte\s+)?(?:vergiss|lösch(?:e)?\s+(?:die\s+)?notiz(?:\s+über)?)\s+(?:bitte\s+)?(.+)$", re.I)
ID_RE = re.compile(r"^[0-9a-f]{8}$")
# Was nie ins Gedächtnis darf, auch nicht auf Vorschlag (die KI soll es gar nicht erst anbieten)
VERBOTEN_RE = re.compile(r"passwort|kennwort|password|\bpin\b|\btan\b|api[- ]?key|schlüssel|sk-[a-z0-9]|iban|kreditkarte",
                         re.I)


def _norm(t):
    return re.sub(r"[^a-z0-9äöüß ]", "", t.lower()).strip()


def merk_text(t):
    """'dass ich am Freitag Zahnarzt habe' -> 'ich habe am Freitag Zahnarzt'."""
    t = t.strip(" .!?")
    m = re.match(r"(?i)(?:dass|das)\s+(.*)", t)
    if m:
        w = m.group(1).split()
        if len(w) >= 3:
            n = 2 if w[0].lower() in ("mein", "meine", "meinem", "meinen", "meiner", "dein", "deine", "unser", "unsere") else 1
            w = w[:n] + [w[-1]] + w[n:-1]
        t = " ".join(w)
    return t


def thema_trennen(roh):
    """'Autokauf | Er sucht einen Kombi' -> ('Autokauf', 'Er sucht einen Kombi'). Ohne Thema: ('', roh)."""
    links, trenner, rechts = str(roh or "").partition("|")
    if trenner and 1 <= len(links.strip()) <= 28 and rechts.strip():
        return re.sub(r"[^\wäöüÄÖÜß \-]", "", links).strip()[:28], rechts.strip()
    return "", str(roh or "").strip()


class Gedaechtnis(object):
    def __init__(self, daten):
        self.pfad = os.path.join(daten, "gedaechtnis.json")
        self.sperre = threading.Lock()
        self.vorschlaege = {}

    def alle(self):
        d = dateien.json_lesen(self.pfad, [])
        return [i for i in d if isinstance(i, dict) and isinstance(i.get("text"), str)] if isinstance(d, list) else []

    def merken(self, text, quelle="nutzer", thema=""):
        text = re.sub(r"\s+", " ", str(text or "")).strip(" .,:;-")[:300]
        if len(text) < 3:
            return None
        with self.sperre:
            items = self.alle()
            n = _norm(text)
            for it in items:
                if _norm(it["text"]) == n:
                    return it
            it = {"id": uuid.uuid4().hex[:8], "text": text[0].upper() + text[1:],
                  "datum": datetime.date.today().isoformat(), "quelle": quelle, "thema": (thema or "")[:28]}
            items.append(it)
            dateien.json_schreiben(self.pfad, items[-MAX:])
            return it

    def bearbeiten(self, mid, text=None, thema=None):
        with self.sperre:
            items = self.alle()
            for it in items:
                if it.get("id") == mid:
                    if text is not None:
                        t = re.sub(r"\s+", " ", str(text)).strip()[:300]
                        if len(t) < 3:
                            raise JarvisFehler(400, "Text zu kurz.")
                        it["text"] = t
                    if thema is not None:
                        it["thema"] = re.sub(r"[^\wäöüÄÖÜß \-]", "", str(thema)).strip()[:28]
                    dateien.json_schreiben(self.pfad, items)
                    return it
        raise JarvisFehler(404, "Notiz nicht gefunden.")

    def loeschen(self, mid=None, stichwort=None):
        with self.sperre:
            items = self.alle()
            if mid:
                bleibt = [i for i in items if i.get("id") != mid]
            else:
                woerter = [w for w in _norm(stichwort or "").split() if len(w) > 2]
                if not woerter:
                    return 0
                bleibt = [i for i in items if not all(w in _norm(i["text"]) for w in woerter)]
            dateien.json_schreiben(self.pfad, bleibt)
            return len(items) - len(bleibt)

    def themen(self):
        out = {}
        for it in self.alle():
            out.setdefault(it.get("thema") or "ohne Thema", []).append(it)
        return out

    def text(self, grenze=4000):
        zeilen, groesse = [], 0
        for it in reversed(self.alle()):
            z = "- %s%s (%s)" % ("[%s] " % it["thema"] if it.get("thema") else "", it["text"], it.get("datum", ""))
            groesse += len(z)
            if groesse > grenze:
                break
            zeilen.append(z)
        return "\n".join(reversed(zeilen))

    # ------------------------------------------------------------------ Lernen aus dem Gespräch
    def lernen(self, roh, modus, senden):
        """Eine Steuerzeile [merken: Thema | Satz] der KI verarbeiten, je nach Lern-Modus."""
        thema, text = thema_trennen(roh)
        if modus == "aus" or len(text) < 3 or VERBOTEN_RE.search(text):
            return None
        if modus == "automatisch":
            it = self.merken(text, quelle="ki", thema=thema)
            if it:
                senden({"t": "aktion", "typ": "gedaechtnis", "aktion": "gelernt", "text": it["text"], "thema": it["thema"]})
            return it
        vid = uuid.uuid4().hex[:8]
        with self.sperre:
            jetzt = time.time()
            for k in [k for k, v in self.vorschlaege.items() if jetzt - v["zeit"] > VORSCHLAG_ZEIT]:
                del self.vorschlaege[k]
            if len(self.vorschlaege) >= 50:
                return None
            self.vorschlaege[vid] = {"text": text[:300], "thema": thema, "zeit": jetzt}
        senden({"t": "aktion", "typ": "lernvorschlag", "id": vid, "text": text[:300], "thema": thema})
        return vid

    def vorschlag_beantworten(self, vid, ok):
        with self.sperre:
            v = self.vorschlaege.pop(vid, None)
        if not v:
            raise JarvisFehler(404, "Vorschlag nicht gefunden oder abgelaufen.")
        return self.merken(v["text"], quelle="ki", thema=v["thema"]) if ok else None

    def befehl(self, text):
        """Erkennt 'Merk dir …' und 'Vergiss …'. Gibt (antwort, ereignis) zurück oder None."""
        m = MERK_RE.match(text)
        if m:
            thema, rest = thema_trennen(m.group(1))
            it = self.merken(merk_text(rest), thema=thema)
            if it:
                return "Gemerkt: " + it["text"] + ".", {"t": "aktion", "typ": "gedaechtnis", "aktion": "gemerkt",
                                                         "text": it["text"]}
        m = VERGISS_RE.match(text)
        if m:
            n = self.loeschen(stichwort=m.group(1))
            return ("Erledigt, %d Notiz%s gelöscht." % (n, "" if n == 1 else "en")) if n else \
                "Dazu habe ich nichts gespeichert.", {"t": "aktion", "typ": "gedaechtnis", "aktion": "vergessen", "anzahl": n}
        return None


def einrichten(app):
    g = Gedaechtnis(app.daten)
    app.dienste["gedaechtnis"] = g

    def kennung(a, feld="id"):
        mid = a.daten.get(feld)
        if not isinstance(mid, str) or not ID_RE.match(mid):
            raise JarvisFehler(400, "Ungültige Kennung.")
        return mid

    def merken(a):
        it = g.merken(a.daten.get("text"), thema=str(a.daten.get("thema") or ""))
        if not it:
            raise JarvisFehler(400, "Text zu kurz.")
        return {"ok": True, "eintrag": it}

    def bearbeiten(a):
        text, thema = a.daten.get("text"), a.daten.get("thema")
        if text is not None and not isinstance(text, str) or thema is not None and not isinstance(thema, str):
            raise JarvisFehler(400, "Text und Thema müssen Text sein.")
        return {"ok": True, "eintrag": g.bearbeiten(kennung(a), text, thema)}

    def vorschlag(a):
        it = g.vorschlag_beantworten(kennung(a), a.daten.get("ok") is True)
        return {"ok": True, "eintrag": it}

    app.route("GET", "/api/gedaechtnis", lambda a: {"ok": True, "eintraege": g.alle()})
    app.route("GET", "/api/gedaechtnis/themen", lambda a: {"ok": True, "themen": g.themen()})
    app.route("POST", "/api/gedaechtnis/merken", merken)
    app.route("POST", "/api/gedaechtnis/bearbeiten", bearbeiten)
    app.route("POST", "/api/gedaechtnis/vorschlag", vorschlag)
    app.route("POST", "/api/gedaechtnis/loeschen", lambda a: {"ok": True, "geloescht": g.loeschen(mid=kennung(a))})
