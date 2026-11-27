# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Freigaben durch den Menschen: Die KI fragt, der Mensch klickt. Die KI kann eine Freigabe nie selbst erteilen.

Ablauf: fragen(...) schickt ein Ereignis {"t": "aktion", "typ": "freigabe", "id": ...} an den Browser und wartet,
bis POST /api/freigabe mit dieser id kommt (oder die Wartezeit abläuft = abgelehnt).
Die id ist zufällig (128 Bit) und nur so lange gültig, wie gewartet wird.
"""
import threading
import uuid

WARTEZEIT = 120


class Freigaben(object):
    def __init__(self):
        self._warten = {}
        self.sperre = threading.Lock()

    def offen(self):
        with self.sperre:
            return list(self._warten)

    def antworten(self, fid, ok):
        with self.sperre:
            w = self._warten.get(fid)
            if w:
                w[1] = bool(ok)
                w[0].set()
            return bool(w)

    def fragen(self, senden, art, text, grund="", vorschau="", wartezeit=None, **extra):
        """Gibt True zurück, wenn der Mensch zustimmt.
        Läuft etwas ohne Mensch (Zeitplan: senden.ohne_mensch = True), wird sofort abgelehnt. Niemand kann klicken,
        also darf auch nichts passieren, das einen Klick bräuchte."""
        if getattr(senden, "ohne_mensch", False):
            senden(dict({"t": "aktion", "typ": "freigabe_abgelehnt", "art": art, "text": text,
                         "grund": "Ohne Mensch (Zeitplan): Freigaben werden automatisch abgelehnt."}, **extra))
            return False
        fid = uuid.uuid4().hex
        ev = threading.Event()
        with self.sperre:
            self._warten[fid] = [ev, False]
        try:
            senden(dict({"t": "aktion", "typ": "freigabe", "id": fid, "art": art, "text": text, "grund": grund,
                         "vorschau": vorschau}, **extra))
            ev.wait(WARTEZEIT if wartezeit is None else wartezeit)
            with self.sperre:
                return self._warten[fid][1]
        finally:
            with self.sperre:
                self._warten.pop(fid, None)
