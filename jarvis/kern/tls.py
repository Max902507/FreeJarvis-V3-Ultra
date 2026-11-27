# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""HTTPS für den Heimnetz-Modus – ohne zusätzliche Pakete.

Browser erlauben Mikrofon, Kamera und installierbare Apps (PWA) nur über HTTPS. Jarvis erzeugt deshalb beim ersten
Start im Heimnetz-Modus zwei Zertifikate, nur mit der Python-Standardbibliothek:

1. eine eigene, kleine Zertifizierungsstelle (CA, 10 Jahre). Ihr öffentliches Zertifikat kannst du auf dem Handy
   installieren, dann vertraut das Handy Jarvis dauerhaft (ohne Warnung, und die App lässt sich installieren).
2. ein Server-Zertifikat für die Adressen dieses PCs (800 Tage, wie es Apple für eigene CAs verlangt). Ändert sich die
   Adresse im Heimnetz oder läuft es bald ab, stellt Jarvis ein neues aus. Die CA bleibt, das Handy vertraut weiter.

Die privaten Schlüssel bleiben in daten/tls/ und verlassen den PC nie. RSA 2048, SHA-256, Zufall aus `secrets`.
Ehrlich: Wer die Datei daten/tls/ca.key hat, kann Zertifikate fälschen, denen dein Handy vertraut. Sie liegt deshalb
neben deinen anderen privaten Daten und ist (unter Linux/macOS) nur für dich lesbar.
"""
import base64
import datetime
import hashlib
import ipaddress
import json
import os
import secrets

from . import dateien

BITS = 2048
E = 65537
CA_TAGE = 3650
SERVER_TAGE = 800
NEU_AB_TAGEN = 30            # Server-Zertifikat erneuern, wenn es in weniger als 30 Tagen abläuft

# ---------------------------------------------------------------------- DER (ASN.1) – nur was ein Zertifikat braucht


def _laenge(n):
    if n < 0x80:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(b)]) + b


def _tlv(tag, inhalt):
    return bytes([tag]) + _laenge(len(inhalt)) + inhalt


def _int(n):
    b = n.to_bytes(max(1, (n.bit_length() + 7) // 8), "big")
    if b[0] & 0x80:
        b = b"\x00" + b
    return _tlv(0x02, b)


def _seq(*teile):
    return _tlv(0x30, b"".join(teile))


def _set(*teile):
    return _tlv(0x31, b"".join(teile))


def _oid(text):
    z = [int(x) for x in text.split(".")]
    out = bytearray([40 * z[0] + z[1]])
    for n in z[2:]:
        stuecke = [n & 0x7F]
        n >>= 7
        while n:
            stuecke.append(0x80 | (n & 0x7F))
            n >>= 7
        out.extend(reversed(stuecke))
    return _tlv(0x06, bytes(out))


def _bits(daten, ungenutzt=0):
    return _tlv(0x03, bytes([ungenutzt]) + daten)


def _oktetts(daten):
    return _tlv(0x04, daten)


def _utf8(text):
    return _tlv(0x0C, text.encode("utf-8"))


def _zeit(dt):
    if dt.year < 2050:
        return _tlv(0x17, dt.strftime("%y%m%d%H%M%SZ").encode("ascii"))
    return _tlv(0x18, dt.strftime("%Y%m%d%H%M%SZ").encode("ascii"))


NULL = b"\x05\x00"
WAHR = b"\x01\x01\xff"
OID_RSA = "1.2.840.113549.1.1.1"
OID_SHA256_RSA = "1.2.840.113549.1.1.11"
SHA256_PRAEFIX = bytes.fromhex("3031300d060960864801650304020105000420")

# ---------------------------------------------------------------------- RSA

_KLEINE = [p for p in range(3, 3000) if all(p % q for q in range(2, int(p ** 0.5) + 1))]


def _wahrscheinlich_prim(n, runden=48):
    if n < 2:
        return False
    for p in _KLEINE:
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for _ in range(runden):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _primzahl(bits):
    while True:
        n = secrets.randbits(bits) | (1 << (bits - 1)) | (1 << (bits - 2)) | 1   # obere zwei Bits: n = p*q hat volle Länge
        if (n - 1) % E and _wahrscheinlich_prim(n):
            return n


def schluessel_erzeugen(bits=BITS):
    while True:
        p, q = _primzahl(bits // 2), _primzahl(bits // 2)
        if p == q or abs(p - q).bit_length() < bits // 2 - 100:
            continue
        n = p * q
        if n.bit_length() != bits:
            continue
        phi = (p - 1) * (q - 1)
        d = pow(E, -1, phi)
        return {"n": n, "e": E, "d": d, "p": p, "q": q}


def _schluessel_der(k):
    p, q, d = k["p"], k["q"], k["d"]
    return _seq(_int(0), _int(k["n"]), _int(k["e"]), _int(d), _int(p), _int(q),
                _int(d % (p - 1)), _int(d % (q - 1)), _int(pow(q, -1, p)))


def _signieren(k, daten):
    laenge = (k["n"].bit_length() + 7) // 8
    t = SHA256_PRAEFIX + hashlib.sha256(daten).digest()
    em = b"\x00\x01" + b"\xff" * (laenge - len(t) - 3) + b"\x00" + t
    return pow(int.from_bytes(em, "big"), k["d"], k["n"]).to_bytes(laenge, "big")


def _oeffentlich_der(k):
    return _seq(_seq(_oid(OID_RSA), NULL), _bits(_seq(_int(k["n"]), _int(k["e"]))))


def _schluessel_id(k):
    return hashlib.sha1(_seq(_int(k["n"]), _int(k["e"]))).digest()


# ---------------------------------------------------------------------- Zertifikate

def _name(cn):
    return _seq(_set(_seq(_oid("2.5.4.10"), _utf8("FreeJarvis"))), _set(_seq(_oid("2.5.4.3"), _utf8(cn))))


def _erweiterung(oid, wert, kritisch=False):
    return _seq(_oid(oid), WAHR if kritisch else b"", _oktetts(wert))


def _zertifikat(betreff, aussteller, schluessel, aussteller_schluessel, tage, erweiterungen):
    jetzt = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    alg = _seq(_oid(OID_SHA256_RSA), NULL)
    tbs = _seq(
        _tlv(0xA0, _int(2)),                                          # Version 3
        _int(int.from_bytes(secrets.token_bytes(16), "big") >> 1),   # Seriennummer, positiv
        alg, _name(aussteller),
        _seq(_zeit(jetzt - datetime.timedelta(hours=1)), _zeit(jetzt + datetime.timedelta(days=tage))),
        _name(betreff), _oeffentlich_der(schluessel),
        _tlv(0xA3, _seq(*erweiterungen)))
    return _seq(tbs, alg, _bits(_signieren(aussteller_schluessel, tbs)))


def ca_erstellen(k):
    return _zertifikat("FreeJarvis Heimnetz-CA", "FreeJarvis Heimnetz-CA", k, k, CA_TAGE, [
        _erweiterung("2.5.29.19", _seq(WAHR, _int(0)), True),           # CA, keine Zwischenstellen
        _erweiterung("2.5.29.15", _bits(b"\x06", 1), True),             # keyCertSign, cRLSign
        _erweiterung("2.5.29.14", _oktetts(_schluessel_id(k))),
    ])


def server_erstellen(k, ca_k, namen, ips):
    san = b"".join([_tlv(0x82, n.encode("ascii")) for n in namen] +
                   [_tlv(0x87, ipaddress.ip_address(i).packed) for i in ips])
    return _zertifikat("FreeJarvis", "FreeJarvis Heimnetz-CA", k, ca_k, SERVER_TAGE, [
        _erweiterung("2.5.29.19", _seq(), True),                        # kein CA
        _erweiterung("2.5.29.15", _bits(b"\xa0", 5), True),             # digitalSignature, keyEncipherment
        _erweiterung("2.5.29.37", _seq(_oid("1.3.6.1.5.5.7.3.1"))),     # nur Server-Authentifizierung
        _erweiterung("2.5.29.17", _seq(san)),                           # Adressen, für die es gilt
        _erweiterung("2.5.29.14", _oktetts(_schluessel_id(k))),
        _erweiterung("2.5.29.35", _seq(_tlv(0x80, _schluessel_id(ca_k)))),
    ])


def pem(art, der):
    b = base64.b64encode(der).decode("ascii")
    return "-----BEGIN %s-----\n%s\n-----END %s-----\n" % (art, "\n".join(b[i:i + 64] for i in range(0, len(b), 64)), art)


def _schreiben(pfad, text, geheim=False):
    dateien.text_schreiben(pfad, text)
    if geheim:
        try:
            os.chmod(pfad, 0o600)
        except OSError:
            pass


def _schluessel_speichern(pfad, k):
    # Nur eine Kopie des CA-Schlüssels (zum Signieren). Eine PEM-Datei daneben bräuchte niemand (Prüfbericht F-02).
    _schreiben(pfad + ".json", json.dumps({x: hex(v) for x, v in k.items()}), geheim=True)
    if os.path.exists(pfad):
        os.remove(pfad)                  # Altlast aus der ersten Fassung entfernen


def _schluessel_laden(pfad):
    with open(pfad + ".json", encoding="utf-8") as f:
        return {x: int(v, 16) for x, v in json.load(f).items()}


def bereitstellen(ordner, namen, ips):
    """Sorgt dafür, dass CA und ein passendes Server-Zertifikat da sind. Gibt die Pfade zurück.
    namen: DNS-Namen (localhost, jarvis.fritz.box …), ips: IP-Adressen dieses PCs."""
    os.makedirs(ordner, exist_ok=True)
    ca_crt, ca_key = os.path.join(ordner, "ca.crt"), os.path.join(ordner, "ca.key")
    srv_crt, srv_key = os.path.join(ordner, "server.crt"), os.path.join(ordner, "server.key")
    info_pfad = os.path.join(ordner, "server.json")
    if not (os.path.isfile(ca_crt) and os.path.isfile(ca_key + ".json")):
        ca_k = schluessel_erzeugen()
        _schluessel_speichern(ca_key, ca_k)
        _schreiben(ca_crt, pem("CERTIFICATE", ca_erstellen(ca_k)))
        for p in (srv_crt, info_pfad):
            if os.path.exists(p):
                os.remove(p)
    ca_k = _schluessel_laden(ca_key)
    wunsch = {"namen": sorted(set(namen)), "ips": sorted(set(ips))}
    info = dateien.json_lesen(info_pfad, {})
    ablauf = info.get("ablauf", 0) if isinstance(info, dict) else 0
    jetzt = datetime.datetime.now(datetime.timezone.utc).timestamp()
    if (not os.path.isfile(srv_crt) or not isinstance(info, dict) or info.get("namen") != wunsch["namen"]
            or info.get("ips") != wunsch["ips"] or ablauf - jetzt < NEU_AB_TAGEN * 86400):
        k = schluessel_erzeugen()
        _schreiben(srv_key, pem("RSA PRIVATE KEY", _schluessel_der(k)), geheim=True)
        _schreiben(srv_crt, pem("CERTIFICATE", server_erstellen(k, ca_k, wunsch["namen"], wunsch["ips"])))
        dateien.json_schreiben(info_pfad, dict(wunsch, ablauf=jetzt + SERVER_TAGE * 86400))
    return {"zertifikat": srv_crt, "schluessel": srv_key, "ca": ca_crt}


def fingerabdruck(pem_text):
    """SHA-256 des Zertifikats, zum Vergleichen auf dem Handy (wie es Browser anzeigen)."""
    der = base64.b64decode("".join(z for z in pem_text.splitlines() if z and not z.startswith("-----")))
    h = hashlib.sha256(der).hexdigest().upper()
    return ":".join(h[i:i + 2] for i in range(0, len(h), 2))
