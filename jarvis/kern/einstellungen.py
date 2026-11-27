# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Einstellungen mit Schema.

Jede Einstellung ist eine `Option`: Schlüssel, Typ, Standardwert, Grenzen, Gruppe, Titel, Hilfe.
Daraus entstehen automatisch die Prüfung, das Einstellungsfenster und die Doku. Module bringen ihre eigenen
Optionen mit (Liste OPTIONEN im Modul).

Ablage:
- daten/einstellungen.json   alles Normale (darf man zur Fehlersuche herzeigen)
- daten/schluessel.json      nur Geheimes (API-Schlüssel, Tokens). Wird nie an den Browser geschickt.

Regeln:
- Unbekannte Schlüssel werden beim Ändern abgelehnt, aber in der Datei erhalten (z. B. von einem gerade
  abgeschalteten Modul).
- Eine Änderung gilt ganz oder gar nicht: Ist ein Wert ungültig, wird nichts gespeichert.
- Geheime Werte sieht der Browser nur maskiert. Schickt er den maskierten Wert zurück, bleibt der alte erhalten.
  Ein leerer Text löscht den Schlüssel.
"""
import os
import re
import threading
import urllib.parse

from . import dateien

MASKE = "••••"
_STEUERZEICHEN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
TYPEN = ("bool", "int", "float", "text", "wahl", "url", "farbe", "liste", "objekte")


class UngueltigerWert(ValueError):
    pass


class Option(object):
    __slots__ = ("schluessel", "typ", "standard", "gruppe", "titel", "hilfe", "minimum", "maximum",
                 "wahl", "geheim", "max_laenge", "max_eintraege", "neustart", "felder", "namen", "regler")

    def __init__(self, schluessel, typ, standard, gruppe="allgemein", titel="", hilfe="", minimum=None,
                 maximum=None, wahl=None, geheim=False, max_laenge=500, max_eintraege=200, neustart=False,
                 felder=None, namen=None, regler=None):
        if typ not in TYPEN:
            raise ValueError("Unbekannter Typ %r für %s" % (typ, schluessel))
        if not re.match(r"^[a-z][a-z0-9_]{1,48}$", schluessel):
            raise ValueError("Ungültiger Schlüsselname %r" % schluessel)
        self.schluessel, self.typ, self.gruppe = schluessel, typ, gruppe
        self.titel, self.hilfe = titel or schluessel, hilfe
        self.minimum, self.maximum, self.wahl = minimum, maximum, list(wahl) if wahl else None
        self.geheim, self.max_laenge, self.max_eintraege, self.neustart = geheim, max_laenge, max_eintraege, neustart
        self.namen = dict(namen) if namen else None      # Anzeigenamen für eine Auswahl (Wert bleibt die Kennung)
        # Schieberegler in der Oberfläche: (Schrittweite, Einheit), z. B. (0.05, "×"). Nur mit minimum und maximum.
        self.regler = {"schritt": regler[0], "einheit": regler[1]} if regler else None
        if regler and (minimum is None or maximum is None):
            raise ValueError("Option %s: Schieberegler braucht minimum und maximum" % schluessel)
        if typ == "wahl" and not self.wahl:
            raise ValueError("Option %s vom Typ wahl braucht eine Auswahl" % schluessel)
        # objekte: Liste von Einträgen mit festen Feldern, jedes Feld ist selbst eine Option (z. B. Routinen)
        self.felder = {f.schluessel: f for f in (felder or [])}
        if typ == "objekte" and not self.felder:
            raise ValueError("Option %s vom Typ objekte braucht Felder" % schluessel)
        self.standard = standard
        self.pruefen(standard)          # Fehler im Schema fallen sofort beim Start auf, nicht erst beim Nutzer

    def pruefen(self, wert):
        """Gibt den bereinigten Wert zurück oder wirft UngueltigerWert."""
        t = self.typ
        if t == "bool":
            if not isinstance(wert, bool):
                raise UngueltigerWert("muss an oder aus sein")
            return wert
        if t in ("int", "float"):
            if isinstance(wert, bool) or not isinstance(wert, (int, float)):
                raise UngueltigerWert("muss eine Zahl sein")
            if t == "int":
                if isinstance(wert, float):
                    if not wert.is_integer():
                        raise UngueltigerWert("muss eine ganze Zahl sein")
                    wert = int(wert)
            else:
                wert = float(wert)
                if wert != wert or wert in (float("inf"), float("-inf")):
                    raise UngueltigerWert("muss eine endliche Zahl sein")
            if self.minimum is not None and wert < self.minimum:
                raise UngueltigerWert("mindestens %s" % self.minimum)
            if self.maximum is not None and wert > self.maximum:
                raise UngueltigerWert("höchstens %s" % self.maximum)
            return wert
        if t == "objekte":
            if not isinstance(wert, list):
                raise UngueltigerWert("muss eine Liste sein")
            if len(wert) > self.max_eintraege:
                raise UngueltigerWert("höchstens %d Einträge" % self.max_eintraege)
            out = []
            for i, eintrag in enumerate(wert):
                if not isinstance(eintrag, dict):
                    raise UngueltigerWert("Eintrag %d ist kein Objekt" % (i + 1))
                fremd = [k for k in eintrag if k not in self.felder]
                if fremd:
                    raise UngueltigerWert("Eintrag %d: unbekanntes Feld %s" % (i + 1, str(fremd[0])[:30]))
                sauber = {}
                for k, f in self.felder.items():
                    try:
                        sauber[k] = f.pruefen(eintrag[k]) if k in eintrag else f.standard
                    except UngueltigerWert as e:
                        raise UngueltigerWert("Eintrag %d, %s: %s" % (i + 1, f.titel, e))
                out.append(sauber)
            return out
        if t == "liste":
            if not isinstance(wert, list):
                raise UngueltigerWert("muss eine Liste sein")
            if len(wert) > self.max_eintraege:
                raise UngueltigerWert("höchstens %d Einträge" % self.max_eintraege)
            return [self._text(v) for v in wert]
        wert = self._text(wert)
        if t == "wahl":
            if wert not in self.wahl:
                raise UngueltigerWert("erlaubt: " + ", ".join(self.wahl))
        elif t == "farbe":
            if not re.match(r"^#[0-9a-fA-F]{6}$", wert):
                raise UngueltigerWert("Farbe im Format #RRGGBB")
            wert = wert.lower()
        elif t == "url" and wert:
            url_pruefen(wert)
        return wert

    def _text(self, wert):
        if not isinstance(wert, str):
            raise UngueltigerWert("muss Text sein")
        wert = _STEUERZEICHEN.sub("", wert).strip()
        if len(wert) > self.max_laenge:
            raise UngueltigerWert("höchstens %d Zeichen" % self.max_laenge)
        return wert

    def beschreibung(self):
        d = {"schluessel": self.schluessel, "typ": self.typ, "gruppe": self.gruppe, "titel": self.titel,
             "hilfe": self.hilfe, "geheim": self.geheim, "neustart": self.neustart}
        if not self.geheim:
            d["standard"] = self.standard
        for k in ("minimum", "maximum", "wahl", "namen", "regler"):
            if getattr(self, k) is not None:
                d[k] = getattr(self, k)
        if self.typ in ("text", "url", "liste"):
            d["max_laenge"] = self.max_laenge
        if self.typ == "objekte":
            d["felder"] = [f.beschreibung() for f in self.felder.values()]
            d["max_eintraege"] = self.max_eintraege
        return d


def url_pruefen(wert):
    """Nur http(s), ein Rechnername muss da sein, keine Zugangsdaten in der Adresse (die landen sonst in Logs)."""
    try:
        u = urllib.parse.urlsplit(wert)
        port = u.port          # wirft ValueError bei Unsinn wie :99999
    except ValueError:
        raise UngueltigerWert("keine gültige Adresse")
    if u.scheme not in ("http", "https"):
        raise UngueltigerWert("Adresse muss mit http:// oder https:// beginnen")
    if not u.hostname:
        raise UngueltigerWert("Adresse ohne Rechnername")
    if u.username is not None or u.password is not None or "@" in u.netloc:
        raise UngueltigerWert("keine Zugangsdaten in der Adresse, dafür gibt es eigene Felder")
    if port == 0:
        raise UngueltigerWert("Port 0 ist nicht erlaubt")
    return wert


def maskieren(wert):
    if not wert:
        return ""
    return MASKE + (wert[-4:] if len(wert) >= 16 else "")


class Speicher(object):
    """Liest und schreibt die Einstellungen eines Datenordners. Thread-sicher."""

    def __init__(self, optionen, daten_ordner, melden=None):
        self.optionen = {}
        for o in optionen:
            if o.schluessel in self.optionen:
                raise ValueError("Option doppelt definiert: " + o.schluessel)
            self.optionen[o.schluessel] = o
        self.pfad = os.path.join(daten_ordner, "einstellungen.json")
        self.pfad_geheim = os.path.join(daten_ordner, "schluessel.json")
        self.melden = melden
        self._sperre = threading.RLock()
        self._lokal = threading.local()      # Einschränkung für die laufende Anfrage (Gerät ohne Rechte)
        self._werte = None
        self._roh = {}
        self._roh_geheim = {}

    # ------------------------------------------------------------------ lesen
    def _laden(self):
        if self._werte is not None:
            return
        roh = dateien.json_lesen(self.pfad, {}, self.melden)
        roh_g = dateien.json_lesen(self.pfad_geheim, {}, self.melden)
        self._roh = roh if isinstance(roh, dict) else {}
        self._roh_geheim = roh_g if isinstance(roh_g, dict) else {}
        werte = {}
        for k, o in self.optionen.items():
            quelle = self._roh_geheim if o.geheim else self._roh
            if k in quelle:
                try:
                    werte[k] = o.pruefen(quelle[k])
                    continue
                except UngueltigerWert as e:
                    if self.melden:
                        self.melden("Einstellung %s ungültig (%s), Standardwert wird genutzt." % (k, e))
            werte[k] = o.standard
        self._werte = werte
        if not os.path.exists(self.pfad):
            self._speichern(werte)

    def alle(self):
        """Alle Werte inklusive Geheimnisse. Nur für den Server, nie für den Browser."""
        with self._sperre:
            self._laden()
            w = dict(self._werte)
        w.update(getattr(self._lokal, "einschraenkung", None) or {})
        return w

    def wert(self, schluessel):
        e = getattr(self._lokal, "einschraenkung", None) or {}
        if schluessel in e:
            return e[schluessel]
        with self._sperre:
            self._laden()
            return self._werte[schluessel]

    def einschraenken(self, werte):
        """Für die Dauer einer Anfrage (im selben Thread) gelten diese Werte, z. B. pc_an=False für ein Handy ohne
        PC-Recht. Alles, was in dieser Anfrage Einstellungen liest – Chat, Missionen, Workflows –, sieht sie."""
        speicher = self

        class _Rahmen(object):
            def __enter__(self):
                speicher._lokal.einschraenkung = dict(werte)

            def __exit__(self, *a):
                speicher._lokal.einschraenkung = None
        return _Rahmen()

    def oeffentlich(self):
        """Was der Browser sehen darf: Geheimes nur maskiert."""
        w = self.alle()
        return {k: (maskieren(v) if self.optionen[k].geheim else v) for k, v in w.items()}

    def geheime_werte(self):
        with self._sperre:
            if self._werte is None:
                return ()
            return tuple(v for k, v in self._werte.items() if self.optionen[k].geheim and v)

    def schema(self):
        return [o.beschreibung() for o in self.optionen.values()]

    # ------------------------------------------------------------------ ändern
    def aendern(self, neu):
        """neu: dict mit Änderungen. Gibt (fehler, geaendert) zurück. Bei Fehlern wird nichts gespeichert."""
        if not isinstance(neu, dict):
            return {"_": "Änderungen müssen ein Objekt sein"}, []
        with self._sperre:
            self._laden()
            fehler, kandidat, geaendert = {}, dict(self._werte), []
            for k, v in neu.items():
                o = self.optionen.get(k) if isinstance(k, str) else None
                if o is None:
                    fehler[str(k)[:60]] = "unbekannte Einstellung"
                    continue
                if o.geheim and isinstance(v, str) and v.startswith(MASKE):
                    continue                    # maskierter Wert zurück: alten Schlüssel behalten
                try:
                    sauber = o.pruefen(v)
                except UngueltigerWert as e:
                    fehler[k] = str(e)
                    continue
                if kandidat[k] != sauber:
                    kandidat[k] = sauber
                    geaendert.append(k)
            if fehler:
                return fehler, []
            if geaendert:
                self._speichern(kandidat)
                self._werte = kandidat
            return {}, geaendert

    def _speichern(self, werte):
        normal, geheim = dict(self._roh), dict(self._roh_geheim)
        for k, o in self.optionen.items():
            (geheim if o.geheim else normal)[k] = werte[k]
            # Falls ein Schlüssel früher in der falschen Datei stand: dort entfernen
            (normal if o.geheim else geheim).pop(k, None)
        dateien.json_schreiben(self.pfad, normal)
        dateien.json_schreiben(self.pfad_geheim, geheim)
        self._roh, self._roh_geheim = normal, geheim
