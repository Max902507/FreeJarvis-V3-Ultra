# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Ausgehende Verbindungen: Wohin darf Jarvis eine Anfrage schicken?

Jede ausgehende Anfrage (KI-Dienst, Home Assistant, Feeds, Vorschau, Webhooks …) läuft über `anfrage()` bzw.
`oeffnen()`. Dort gilt:

1. Nur http und https, keine Zugangsdaten in der Adresse.
2. Das Ziel wird nach der DNS-Auflösung eingestuft: 'pc' (dieser Rechner), 'netz' (Heimnetz, auch Tailscale),
   'internet'. Gesperrt sind 0.0.0.0, Multicast und reservierte Bereiche.
   Wer nur 'internet' erlaubt, kann so nicht über einen Namen wie evil.example -> 127.0.0.1 an Dienste auf dem
   eigenen Rechner oder im Heimnetz kommen (SSRF). „Strikt lokal“ erlaubt nur 'pc' und 'netz'.
3. Weiterleitungen werden nicht verfolgt. Python würde sonst Kopfzeilen samt API-Schlüssel an das neue Ziel
   schicken, und das neue Ziel wäre ungeprüft.
4. Proxy-Einstellungen aus Umgebungsvariablen werden ignoriert. Sonst ginge „strikt lokal“ unbemerkt über einen
   fremden Rechner.
5. Antwortgröße und Zeit sind begrenzt.

6. Verbunden wird nur mit den geprüften IP-Adressen (festgenagelt). Ein Angreifer mit eigenem DNS-Server kann den
   Namen also nicht zwischen Prüfung und Verbindung auf eine andere Adresse umbiegen.
"""
import http.client
import ipaddress
import json
import socket
import urllib.error
import urllib.parse
import urllib.request

from .. import VERSION

PC, NETZ, INTERNET, GESPERRT = "pc", "netz", "internet", "gesperrt"
_RANG = {PC: 0, NETZ: 1, INTERNET: 2}
TAILSCALE = ipaddress.ip_network("100.64.0.0/10")
NETZ_ENDUNGEN = (".local", ".lan", ".home", ".home.arpa", ".fritz.box", ".internal", ".localdomain")


class NetzFehler(Exception):
    pass


class ZielGesperrt(NetzFehler):
    pass


class Umleitung(NetzFehler):
    def __init__(self, code, ziel):
        NetzFehler.__init__(self, "Der Dienst wollte nach %s umleiten (HTTP %s). Jarvis folgt Umleitungen nicht."
                            % (ziel, code))
        self.code, self.ziel = code, ziel


class ZuGross(NetzFehler):
    pass


def ip_art(ip):
    """Einstufung einer IP-Adresse."""
    if isinstance(ip, str):
        ip = ipaddress.ip_address(ip.split("%", 1)[0])
    if getattr(ip, "ipv4_mapped", None):
        ip = ip.ipv4_mapped
    if ip.is_unspecified or ip.is_multicast:
        return GESPERRT
    if ip.is_loopback:
        return PC
    if ip.is_private or ip.is_link_local or (ip.version == 4 and ip in TAILSCALE):
        return NETZ
    if ip.is_reserved or not ip.is_global:
        return GESPERRT
    return INTERNET


def rechnername(url):
    try:
        return (urllib.parse.urlsplit(url if "//" in url else "//" + url).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def adresse_art(url):
    """Schnelle Einstufung ohne DNS, nur für die Anzeige (LOKAL / CLOUD).
    'localhost.beispiel.com' ist Internet, nicht lokal. Für echte Verbindungen zählt ziel_pruefen()."""
    host = rechnername(url)
    if not host:
        return INTERNET
    if host == "localhost" or host.endswith(".localhost"):
        return PC
    try:
        art = ip_art(host)
        return INTERNET if art == GESPERRT else art
    except ValueError:
        pass
    if host.endswith(NETZ_ENDUNGEN) or ("." + host) in NETZ_ENDUNGEN or "." not in host:
        return NETZ
    return INTERNET


def einstufen(url):
    """Alle Einstufungen, auf die der Name auflöst (Menge). Nicht auflösbar oder ungültig -> {'internet'}:
    im Zweifel gilt ein Ziel als Cloud."""
    try:
        u = urllib.parse.urlsplit(url)
        host = (u.hostname or "").rstrip(".")
        if not host:
            return {INTERNET}
        infos = socket.getaddrinfo(host, u.port or 80, 0, socket.SOCK_STREAM)
        arten = set()
        for info in infos:
            try:
                arten.add(ip_art(info[4][0]))
            except ValueError:
                arten.add(GESPERRT)
        return arten or {INTERNET}
    except (ValueError, OSError, UnicodeError):
        return {INTERNET}


def ist_internet(url):
    """True, wenn eine Anfrage an url den Rechner bzw. das Heimnetz verlassen könnte."""
    arten = einstufen(url)
    return INTERNET in arten or GESPERRT in arten


def _pruefen(url, erlaubt):
    """Löst auf und prüft. Gibt (einstufung, [ip, ...]) zurück, IPv4 zuerst."""
    try:
        u = urllib.parse.urlsplit(url)
        port = u.port or (443 if u.scheme == "https" else 80)
    except ValueError:
        raise ZielGesperrt("Ungültige Adresse.")
    if u.scheme not in ("http", "https"):
        raise ZielGesperrt("Nur http- und https-Adressen sind erlaubt.")
    if "@" in u.netloc:
        raise ZielGesperrt("Zugangsdaten in der Adresse sind nicht erlaubt.")
    host = (u.hostname or "").rstrip(".")
    if not host:
        raise ZielGesperrt("Adresse ohne Rechnername.")
    try:
        infos = socket.getaddrinfo(host, port, 0, socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError, OSError):
        raise ZielGesperrt("Rechner %s nicht gefunden." % host)
    arten, ips = set(), []
    for info in infos:
        ip = info[4][0]
        try:
            arten.add(ip_art(ip))
        except ValueError:
            arten.add(GESPERRT)
        if ip not in ips:
            ips.append(ip)
    if not arten or GESPERRT in arten:
        raise ZielGesperrt("Die Adresse %s zeigt auf einen gesperrten Bereich." % host)
    namen = {PC: "diesen PC", NETZ: "das Heimnetz", INTERNET: "das Internet"}
    for a in sorted(arten, key=lambda a: _RANG[a]):
        if a not in erlaubt:
            raise ZielGesperrt("Die Adresse %s zeigt auf %s. Das ist hier nicht erlaubt." % (host, namen[a]))
    # IPv4 zuerst: Unter Windows zeigt localhost zuerst auf ::1. Lauscht der Dienst (z. B. Ollama) nur auf IPv4,
    # kostet jeder Versuch über ::1 rund 2 Sekunden.
    ips.sort(key=lambda ip: ":" in ip)
    return min(arten, key=lambda a: _RANG[a]), ips


def ziel_pruefen(url, erlaubt=(PC, NETZ, INTERNET)):
    """Prüft eine Adresse vor dem Verbinden. Gibt die Einstufung zurück oder wirft ZielGesperrt.
    Löst der Name auf mehrere Adressen auf, muss JEDE davon erlaubt sein. Zurückgegeben wird die innerste
    (pc vor netz vor internet)."""
    return _pruefen(url, erlaubt)[0]


class _KeineUmleitung(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Umleitung(code, newurl)


def _verbinden(ips, port, zeit):
    letzter = None
    for ip in ips:
        try:
            return socket.create_connection((ip, port), zeit)
        except OSError as e:
            letzter = e
    raise letzter or OSError("keine Adresse")


def _festgenagelt(basis, ips):
    """Verbindungsklasse, die nur zu den geprüften IPs verbindet. Der Rechnername bleibt für Host-Kopfzeile,
    TLS (SNI) und Zertifikatsprüfung erhalten. So kann ein zweites DNS-Ergebnis nichts mehr umleiten."""
    class Verbindung(basis):
        def connect(self):
            self._create_connection = lambda adr, zeit=None, quelle=None: _verbinden(ips, adr[1], zeit)
            basis.connect(self)
    return Verbindung


class _HTTP(urllib.request.HTTPHandler):
    def __init__(self, ips):
        urllib.request.HTTPHandler.__init__(self)
        self.ips = ips

    def http_open(self, req):
        return self.do_open(_festgenagelt(http.client.HTTPConnection, self.ips), req)


class _HTTPS(urllib.request.HTTPSHandler):
    def __init__(self, ips):
        urllib.request.HTTPSHandler.__init__(self)
        self.ips = ips

    def https_open(self, req):
        kw = {"context": self._context}
        if hasattr(self, "_check_hostname"):          # Python < 3.12
            kw["check_hostname"] = self._check_hostname
        return self.do_open(_festgenagelt(http.client.HTTPSConnection, self.ips), req, **kw)


def oeffnen(url, erlaubt=(PC, NETZ, INTERNET), daten=None, kopf=None, zeit=20, methode=None):
    """Prüft das Ziel und öffnet die Verbindung. Gibt die Antwort zurück (zum Streamen), Aufrufer schließt sie.
    daten: dict/list -> JSON, bytes -> unverändert. HTTP-Fehler kommen als urllib.error.HTTPError.
    Kein Proxy (ProxyHandler({})), keine Umleitungen, Verbindung nur zu den geprüften IPs."""
    _, ips = _pruefen(url, erlaubt)
    h = {"User-Agent": "FreeJarvis/" + VERSION}
    body = None
    if daten is not None:
        if isinstance(daten, (bytes, bytearray)):
            body = bytes(daten)
        else:
            body = json.dumps(daten).encode("utf-8")
            h["Content-Type"] = "application/json"
    h.update(kopf or {})
    req = urllib.request.Request(url, data=body, headers=h, method=methode)
    oeffner = urllib.request.build_opener(urllib.request.ProxyHandler({}), _KeineUmleitung(), _HTTP(ips), _HTTPS(ips))
    return oeffner.open(req, timeout=zeit)


def lesen(antwort, grenze):
    daten = antwort.read(grenze + 1)
    if len(daten) > grenze:
        raise ZuGross("Antwort größer als %d Bytes, abgebrochen." % grenze)
    return daten


def anfrage(url, erlaubt=(PC, NETZ, INTERNET), daten=None, kopf=None, zeit=20, methode=None, grenze=5_000_000):
    """Ganze Anfrage: gibt (status, kopfzeilen, bytes) zurück."""
    with oeffnen(url, erlaubt, daten, kopf, zeit, methode) as r:
        return r.status, dict(r.headers), lesen(r, grenze)


def json_anfrage(url, **kw):
    status, kopf, daten = anfrage(url, **kw)
    return json.loads(daten.decode("utf-8"))
