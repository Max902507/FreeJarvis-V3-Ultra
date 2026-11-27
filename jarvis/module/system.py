# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Modul system: Status, Einstellungen lesen und ändern, Schema für das Einstellungsfenster."""
NAME = "system"
TITEL = "System"
OPTIONEN = []


def einrichten(app):
    def status(a):
        g = a.geraet
        return {"ok": True, "version": app.version, "module": app.module,
                "modus": app.einstellungen.wert("netz_modus"),
                "geraet": {"name": g["name"], "rechte": g["rechte"]} if g else None}

    def einstellungen_lesen(a):
        return {"ok": True, "werte": app.einstellungen.oeffentlich()}

    def schema(a):
        return {"ok": True, "optionen": app.einstellungen.schema()}

    def einstellungen_aendern(a):
        fehler, geaendert = app.einstellungen.aendern(a.daten.get("werte"))
        if fehler:
            return 400, {"ok": False, "fehler": "Ungültige Einstellungen, nichts gespeichert.", "felder": fehler}
        for fn in getattr(app, "bei_aenderung", []):
            try:
                fn(geaendert)
            except Exception:
                pass                    # ein Beobachter darf das Speichern nicht scheitern lassen
        return {"ok": True, "geaendert": geaendert, "werte": app.einstellungen.oeffentlich()}

    def werte(a):
        from jarvis.kern import systemwerte
        return dict(systemwerte.messen(app.daten), ok=True)

    def freigabe(a):
        import re
        fid = a.daten.get("id")
        if not isinstance(fid, str) or not re.match(r"^[0-9a-f]{32}$", fid):
            return 400, {"ok": False, "fehler": "Ungültige Kennung."}
        return {"ok": app.freigaben.antworten(fid, a.daten.get("ok") is True)}

    app.route("POST", "/api/freigabe", freigabe)
    app.route("GET", "/api/status", status)
    app.route("GET", "/api/system", werte)
    app.route("GET", "/api/einstellungen", einstellungen_lesen)
    app.route("GET", "/api/einstellungen/schema", schema)
    app.route("POST", "/api/einstellungen", einstellungen_aendern)
