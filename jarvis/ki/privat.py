# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Privat-Weiche: Sieht eine Nachricht privat aus, geht sie an die lokale KI statt in die Cloud.

Erkannt werden: E-Mail, IBAN, Anschrift, Postleitzahl+Ort, API-Schlüssel, Telefonnummer, Kartennummer (mit
Prüfziffer), Wörter zu Zugangsdaten, Gesundheit, Ausweis/Steuer, Finanzen, „privat:“ am Anfang und eigene Stichwörter.
Das ist eine Hilfe, keine Garantie. Wer sicher gehen will, schaltet „Strikt lokal“ an.
"""
import re


def _luhn(ziffern):
    d = [int(x) for x in ziffern][::-1]
    return sum(x if i % 2 == 0 else (x * 2 - 9 if x * 2 > 9 else x * 2) for i, x in enumerate(d)) % 10 == 0


MUSTER = [
    ("E-Mail-Adresse", re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", re.I)),
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b")),
    ("Adresse", re.compile(r"\b[A-ZÄÖÜa-zäöü][\wäöüß-]*(?:straße|strasse|str\.|weg|gasse|platz|allee|ring|damm|chaussee)"
                           r"\s+\d{1,4}\s?[a-z]?\b", re.I)),
    ("Postleitzahl", re.compile(r"\b\d{5}\s+[A-ZÄÖÜ][a-zäöüß]{2,}")),
    ("API-Schlüssel", re.compile(r"\b(?:sk|pk|gsk|xai)[-_][A-Za-z0-9_-]{12,}")),
]
TELEFON = re.compile(r"(?<![\w.,])(?:\+|00)\d[\d\s/()-]{6,}\d|(?<![\w.,])0\d{2,5}[\s/-]?\d[\d\s/-]{3,}\d")
KARTE = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")
WOERTER = {
    "Zugangsdaten": r"passwort|kennwort|password|\bpin\b|\btan\b|zugangsdaten|logindaten|login-daten|geheimzahl|"
                    r"api[- ]?key|api[- ]?schlüssel",
    "Gesundheit": r"diagnose|befund|\bkrank|arzt\b|ärztin|klinik|medikament|therapie|depression|arztbrief|blutwerte|"
                  r"krankschreibung|psychiat|schwanger",
    "Ausweis oder Steuer": r"ausweisnummer|personalausweis|reisepass|steuer-?id|steuernummer|steueridentifikation|"
                           r"sozialversicherungsnummer|versichertennummer",
    "Finanzen": r"kontonummer|kontostand|\bgehalt|kreditkarte|bankverbindung|schulden|kredit über",
}


def erkennen(text, eigene_woerter=""):
    """Liste von Gründen, warum die Nachricht privat aussieht (leer = nichts erkannt)."""
    t = text or ""
    gefunden = []
    if re.match(r"^\s*(privat|vertraulich|geheim)\b", t, re.I):
        gefunden.append("als privat markiert")
    for name, rx in MUSTER:
        if rx.search(t):
            gefunden.append(name)
    if "IBAN" not in gefunden:
        for m in TELEFON.finditer(t):
            if len(re.sub(r"\D", "", m.group(0))) >= 7:
                gefunden.append("Telefonnummer")
                break
    for m in KARTE.finditer(t):
        d = re.sub(r"\D", "", m.group(0))
        if 13 <= len(d) <= 19 and _luhn(d):
            gefunden.append("Kartennummer")
            break
    klein = t.lower()
    for name, rx in WOERTER.items():
        if re.search(rx, klein):
            gefunden.append(name)
    for w in re.split(r"[,;\n]+", eigene_woerter or ""):
        w = w.strip().lower()
        if len(w) >= 2 and re.search(r"(?<![\wäöüß])" + re.escape(w) + r"(?![\wäöüß])", klein):
            gefunden.append("eigenes Stichwort")
            break
    out = []
    for g in gefunden:
        if g not in out:
            out.append(g)
    return out
