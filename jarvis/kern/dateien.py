# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Sicheres Lesen und Schreiben von JSON-Dateien.

Schreiben: erst in eine Hilfsdatei im selben Ordner, dann austauschen. Stürzt der Rechner mitten im Schreiben
ab, bleibt die alte Datei heil. Die Hilfsdatei entsteht mit Rechten nur für den eigenen Benutzer (POSIX).

Lesen: Ist eine Datei kaputt, wird sie nicht überschrieben, sondern als *.defekt-ZEIT beiseitegelegt.
So geht nichts verloren, und Jarvis startet trotzdem mit Standardwerten.
"""
import json
import os
import tempfile
import threading
import time

SPERRE = threading.RLock()


def json_schreiben(pfad, daten):
    ordner = os.path.dirname(os.path.abspath(pfad))
    os.makedirs(ordner, exist_ok=True)
    with SPERRE:
        fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=ordner)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(daten, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            _ersetzen(tmp, pfad)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise


def text_schreiben(pfad, text):
    """Wie json_schreiben, für Textdateien (z. B. Zertifikate). Neue Dateien nur für den eigenen Benutzer (POSIX)."""
    ordner = os.path.dirname(os.path.abspath(pfad))
    os.makedirs(ordner, exist_ok=True)
    with SPERRE:
        fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".txt", dir=ordner)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
                f.flush()
                os.fsync(f.fileno())
            _ersetzen(tmp, pfad)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise


def _ersetzen(tmp, ziel):
    # Unter Windows schlägt os.replace kurz fehl, wenn ein Virenscanner oder Indexdienst die Datei gerade offen hat.
    for versuch in range(6):
        try:
            os.replace(tmp, ziel)
            return
        except PermissionError:
            if versuch == 5:
                raise
            time.sleep(0.05 * (versuch + 1))


def json_lesen(pfad, standard, melden=None):
    """Gibt den Inhalt zurück oder `standard`, wenn die Datei fehlt oder kaputt ist."""
    with SPERRE:
        try:
            with open(pfad, encoding="utf-8-sig") as f:
                return json.load(f)
        except FileNotFoundError:
            return standard
        except (OSError, ValueError, RecursionError) as e:
            ziel = pfad + ".defekt-" + time.strftime("%Y%m%d-%H%M%S")
            try:
                os.replace(pfad, ziel)
            except OSError:
                ziel = "(konnte nicht beiseitegelegt werden)"
            if melden:
                melden("Datei %s war nicht lesbar (%s). Gesichert als %s, Standardwerte werden genutzt."
                       % (os.path.basename(pfad), type(e).__name__, os.path.basename(ziel)))
            return standard
