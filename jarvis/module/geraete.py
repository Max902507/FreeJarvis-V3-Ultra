# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Modul geraete: Handy und andere PCs koppeln (Heimnetz-Modus). Verwaltung nur am PC selbst.

Routen am PC (http://localhost):  GET /api/geraete, POST /api/geraete/neu | verwerfen | entfernen
Routen im Heimnetz (HTTPS, ohne Gerät erreichbar):  POST /api/geraete/koppeln, GET /api/geraete/ca
"""
import re

from jarvis.kern import geraete, qr, tls
from jarvis.kern.http import JarvisFehler

NAME = "geraete"
TITEL = "Geräte"
OPTIONEN = []


def einrichten(app):
    def nur_am_pc(a):
        if a.heimnetz or a.geraet is not None:
            raise JarvisFehler(403, "Geräte lassen sich nur am PC verwalten.")

    def info(a):
        nur_am_pc(a)
        h = getattr(app, "heimnetz", None)
        return {"ok": True, "an": bool(h), "port": h["port"] if h else None, "adressen": h["adressen"] if h else [],
                "fingerabdruck": h["fingerabdruck"] if h else "", "modus": app.einstellungen.wert("netz_modus"),
                "geraete": app.geraete.liste(), "rechte": geraete.RECHTE}

    def neu(a):
        nur_am_pc(a)
        h = getattr(app, "heimnetz", None)
        if not h:
            return 400, {"ok": False, "fehler": "Der Heimnetz-Modus ist aus. Schalte ihn in den Einstellungen (Netz) ein "
                                                "und starte Jarvis neu."}
        adresse = a.daten.get("adresse") or (h["adressen"][0] if h["adressen"] else "")
        if adresse not in h["adressen"]:
            return 400, {"ok": False, "fehler": "Unbekannte Adresse."}
        try:
            code, gueltig = app.geraete.code_erstellen(a.daten.get("name"), a.daten.get("rechte") or [])
        except ValueError as e:
            return 400, {"ok": False, "fehler": str(e)}
        host = "[%s]" % adresse if ":" in adresse else adresse
        url = "https://%s:%d/koppeln.html#c=%s" % (host, h["port"], code)
        return {"ok": True, "code": code[:5] + "-" + code[5:], "gueltig": gueltig, "url": url, "qr": qr.kodieren(url),
                "fingerabdruck": h["fingerabdruck"]}

    def verwerfen(a):
        nur_am_pc(a)
        app.geraete.code_verwerfen()
        return {"ok": True}

    def entfernen(a):
        nur_am_pc(a)
        gid = a.daten.get("id")
        if not isinstance(gid, str) or not re.match(r"^[0-9a-f]{16}$", gid):
            return 400, {"ok": False, "fehler": "Ungültige Kennung."}
        return {"ok": app.geraete.entfernen(gid)}

    def koppeln(a):
        if not a.heimnetz:
            return 400, {"ok": False, "fehler": "Koppeln geht nur über die Heimnetz-Adresse (HTTPS)."}
        try:
            wert, g = app.geraete.koppeln(a.daten.get("code"))
        except ValueError as e:
            return 400, {"ok": False, "fehler": str(e)}
        a.antwort_kopf.append(("Set-Cookie", geraete.cookie_setzen(wert)))
        return {"ok": True, "geraet": g}

    def ca(a):
        h = getattr(app, "heimnetz", None)
        if not h:
            return 404, {"ok": False, "fehler": "Heimnetz-Modus ist aus."}
        with open(h["ca"], "rb") as f:
            daten = f.read()
        a.binaer(daten, "application/x-x509-ca-cert", [("Content-Disposition", 'attachment; filename="FreeJarvis-CA.crt"')])
        return None

    app.route("GET", "/api/geraete", info)
    app.route("POST", "/api/geraete/neu", neu)
    app.route("POST", "/api/geraete/verwerfen", verwerfen)
    app.route("POST", "/api/geraete/entfernen", entfernen)
    app.route("POST", "/api/geraete/koppeln", koppeln)
    app.route("GET", "/api/geraete/ca", ca)


DNS_NAME = re.compile(r"^(?=.{1,200}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)*[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")


def namen_aufteilen(liste):
    """Eigene Namen aus den Einstellungen: DNS-Namen und IPv4-Adressen im Heimnetz (z. B. Tailscale 100.x).
    Internet-Adressen und Unsinn werden still verworfen. Gibt (namen, ips) zurück."""
    import ipaddress
    namen, ips = [], []
    for n in (str(x).strip().lower() for x in liste):
        try:
            a = ipaddress.ip_address(n)
            if a.version == 4 and geraete.heimnetz_ip(n) and not n.startswith("127."):
                ips.append(n)
            continue
        except ValueError:
            pass
        if DNS_NAME.match(n) and n != "localhost":
            namen.append(n)
    return namen, ips


def heimnetz_starten(app):
    """Erzeugt bei Bedarf die Zertifikate und den HTTPS-Zugang. Gibt den Server zurück (oder None im Modus „pc“)."""
    import os
    from jarvis.kern.http import Server, tls_kontext
    s = app.einstellungen
    if s.wert("netz_modus") != "heimnetz":
        return None
    namen, ips = namen_aufteilen(s.wert("netz_namen"))
    zugang = geraete.Zugang(s.wert("netz_port"), namen + ips)
    pfade = tls.bereitstellen(os.path.join(app.daten, "tls"), ["localhost"] + namen,
                              sorted(set(["127.0.0.1"] + zugang._ips + ips)))
    srv = Server(("0.0.0.0", s.wert("netz_port")), app, heimnetz=zugang, tls=tls_kontext(pfade["zertifikat"], pfade["schluessel"]))
    with open(pfade["ca"], encoding="ascii") as f:
        abdruck = tls.fingerabdruck(f.read())
    app.heimnetz = {"port": srv.port, "adressen": list(dict.fromkeys(zugang._ips + ips + namen)), "ca": pfade["ca"], "fingerabdruck": abdruck}
    return srv
