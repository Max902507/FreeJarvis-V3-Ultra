# Architektur

## Ablauf einer Anfrage

```
Browser ──HTTP──▶ kern/http.py Handler
                    │ 1. sicherheit.pruefen()  (Absender, Host, Origin, Sec-Fetch-Site, X-Jarvis, JSON)
                    │ 2. /api/... → Route eines Moduls     sonst → Datei aus web/
                    ▼
                 Modul-Funktion(anfrage) → dict oder (code, dict)  → JSON-Antwort
                    │
                    └─ ausgehend nur über kern/netz.py (Zielprüfung, keine Umleitungen, kein Proxy, Limits)
```

## Bausteine

| Datei | Aufgabe |
| --- | --- |
| `kern/pfade.py` | Orte (Wurzel, web, daten) und `innerhalb()` für Pfadprüfungen |
| `kern/dateien.py` | JSON atomar schreiben, kaputte Dateien sichern statt überschreiben |
| `kern/einstellungen.py` | `Option` (Schema) und `Speicher` (lesen, prüfen, maskieren, speichern) |
| `kern/optionen.py` | Einstellungen des Kerns |
| `kern/netz.py` | ausgehende Anfragen, Einstufung pc/netz/internet |
| `kern/sicherheit.py` | Prüfung eingehender Anfragen, Schutz-Kopfzeilen, CSP |
| `kern/http.py` | Server, Routing, Dateiauslieferung, Fehlerbehandlung |
| `kern/protokoll.py` | `fehler.log` mit Schwärzung und Rotation |
| `app.py` | lädt Module, sammelt Optionen und Routen, `app.dienste` für Dienste zwischen Modulen |
| `ki/anbieter.py` | Ollama, Claude, OpenAI-kompatibel: Modelllisten, Strom, Fehlertexte, `ist_cloud()` |
| `ki/privat.py` | Privat-Weiche (Mustererkennung) |
| `ki/prompt.py` | Systemprompt (fester + wechselnder Teil für Prompt-Caching), Verlauf aufbereiten |
| `ki/filter.py` | entfernt `<think>` und Steuerzeilen wie `[merken: …]` aus dem Antwort-Strom |
| `module/system.py` | Status, Einstellungen |
| `module/ki.py` | Einstellungen der KI, `/api/ki/modelle`, `/api/ki/testen` |
| `module/kosten.py` | Verbrauch, Limit, Guthaben (`dienste["kosten"]`) |
| `module/gedaechtnis.py` | Gedächtnis (`dienste["gedaechtnis"]`) |
| `module/wetter.py` | Open-Meteo (`dienste["wetter"]`) |
| `module/homeassistant.py` | Geräte schalten, Routinen, Webhooks (`dienste["homeassistant"]`) |
| `module/befehle.py` | Befehle ohne KI: Timer, Webseiten, Routinen, Briefing (`dienste["befehle"]`) |
| `module/websuche.py` | Claude-Suche, SearXNG (`dienste["websuche"]`) |
| `module/pc.py` | Ordner, Dateien, Programme, Freigaben (`dienste["pc"]`) |
| `module/stimme.py` | ElevenLabs, `/api/stimme` liefert Audio |
| `module/bots.py` | Bot-Team (`dienste["bots"]`) |
| `module/chat.py` | Gespräche, `/api/chat` als Strom (eine JSON-Zeile je Ereignis) |

## Chat-Strom

`POST /api/chat` mit `{"text": "...", "gespraech": "<id>"}` antwortet mit `application/x-ndjson`, eine Zeile je
Ereignis:

| `t` | Bedeutung |
| --- | --- |
| `gespraech` | Kennung und Titel des Gesprächs (neu oder bestehend) |
| `modell` | gewählter Anbieter, Modell, `cloud: true/false` |
| `privat` | Privat-Weiche hat umgeleitet (`gruende`) |
| `delta` | Stück der Antwort |
| `aktion` | etwas ist passiert: `typ` = gedaechtnis, timer, webseite, wetter, system, briefing, routine, ha, suche, pc, freigabe |
| `bot` | ein Bot beginnt (`phase: start`) oder ist fertig (`phase: ende`) |
| `fehler` | Fehlermeldung für den Nutzer |
| `fertig` | ganze Antwort, `index` = Nummer der Nachricht im Gespräch (für `/api/stimme`) |

`aktion` mit `typ: freigabe` wartet auf den Klick des Menschen: `POST /api/freigabe` mit `{"id": "...", "ok": true}`.
| `mission` | Schritt einer Mission: `phase` = start, denken, text, gedanke, werkzeug, ergebnis, ende |

## Agenten und Missionen

```
jarvis/agenten/werkzeuge.py   Werkzeug-Register: Name, Parameter, Risikostufe, fremd, nur_lokal, verfügbar()
jarvis/agenten/schleife.py    Schleife: KI denkt -> genau eine Steuerzeile -> Werkzeug -> Ergebnis -> weiter
jarvis/module/missionen.py    Start im Chat ("Mission: …") oder POST /api/missionen, Arbeitsordner, Ablage, Not-Aus
jarvis/kern/freigaben.py      Klick-Freigaben für PC, kritische Werkzeuge und alles Weitere (ohne Mensch: abgelehnt)
jarvis/ki/werkzeugruf.py      natives Tool-Calling: Claude tool_use, OpenAI tools, Ollama tools
jarvis/module/faehigkeiten.py gespeicherte Aufträge („Fähigkeit: Name“)
jarvis/module/zeitplaene.py   Zeitpläne, Hintergrund-Läufer (app.hintergrund, nur beim echten Start)
jarvis/module/bilder.py       Bild-Bots, Bildablage daten/bilder/
```

Ablauf einer Mission: `Lauf.nativ()` oder `Lauf.steuerzeilen()` holt von der KI genau einen Aufruf und gibt ihn an
`Lauf.werkzeug()`. Nur dort wird geprüft und ausgeführt (Parameter, Wiederholung, Freigabe, fremder Text, Protokoll).

Ein eigenes Werkzeug:

```python
from jarvis.agenten.werkzeuge import Werkzeug, registrieren

def wuerfeln(ktx, args):
    import random
    return "Gewürfelt: %d" % random.randint(1, int(args.get("seiten") or 6))

registrieren(Werkzeug("wuerfeln", "Würfelt eine Zahl.", {"seiten": "Anzahl Seiten, Standard 6"}, wuerfeln, "lesen"))
```

Risikostufen: `lesen` und `arbeit` (nur eigener Arbeitsordner) ohne Klick, `aussen` mit Datenschutz-Regeln, `pc` mit
den Regeln der PC-Steuerung, `kritisch` immer mit Klick. `fremd=True` heißt: Das Ergebnis ist fremder Text, danach
braucht jede PC-Aktion einen Klick.

Die Schleife ist absichtlich nachsichtig mit kleinen Modellen: Sie erkennt auch `[name: {...}]` statt
`[werkzeug: name | {...}]`, nimmt nur den ERSTEN Aufruf einer Antwort und verwirft den Rest (kleine Modelle erfinden
sonst Ergebnisse und weitere Schritte). Die Sicherheit hängt nicht am Format: dieselben Werkzeuge, Prüfungen, Freigaben.

## Tempo (Phase 6)

- `ki/tempo.py` → `Waermer.anstossen()` arbeitet im Hintergrund:
  1. `/api/generate` lädt das Modell.
  2. Ein `/api/chat` mit den echten Anweisungen (`chat.lokaler_prompt`, `num_predict: 1`) lässt Ollama sie lesen.
     Danach liegt der Anfang im KV-Zwischenspeicher. Deshalb steht im Prompt oben nur das Datum, die Uhrzeit ganz
     unten (`prompt.system`).
- Anlässe:
  - Start (`app.hintergrund`)
  - Zentrale geöffnet (`POST /api/ki/vorwaermen`)
  - Modellwechsel (`app.bei_aenderung`: Beobachter nach jeder gespeicherten Einstellungsänderung)
- `ki/tempo.bericht()` liefert Hardware und Empfehlung; `tempo.messen()` misst ein Modell mit fester Frage.
- **Satzweise vorlesen:** `web/kern/chat.js` → `Sprecher` übergibt jeden fertigen Satz an `speechSynthesis`.
  Server-Stimmen kommen über `POST /api/stimme {gespraech, nachricht, teil}`. `stimme.saetze()` teilt
  deterministisch, Server und Browser kennen dieselben Abkürzungen (ein Test vergleicht sie).

## Heimnetz (Phase 5a)

```
Handy ──HTTPS:5443──► Server(heimnetz=Zugang, tls=…)  ┐
PC    ──HTTP:5050───► Server()  (nur 127.0.0.1)        ┴─► dieselbe App, dieselben Routen
```

- `kern/tls.py` erzeugt CA und Server-Zertifikat (reines Python). `module/geraete.heimnetz_starten()` startet den
  zweiten Server, wenn `netz_modus` = „heimnetz“.
- `kern/sicherheit.pruefen(..., heimnetz)` prüft im HTTPS-Zugang Heimnetz-IP, Host (`geraete.Zugang`) und Origin.
- Danach prüft `kern/http.py` das Gerät (`geraete.cookie_lesen`, `Geraete.pruefen`). Ohne Gerät gehen nur die Pfade in
  `geraete.OEFFENTLICH`. Mit Gerät entscheidet `geraete.darf()` über die Route.
- Während der Anfrage eines Geräts gelten `geraete.einschraenkung()`: `app.einstellungen.alle()` liefert dann z. B.
  `pc_an = False`. Das gilt im selben Thread, also für Chat, Missionen und Workflows dieser Anfrage.
- `anfrage.geraet` ist das Gerät (oder None am PC), `anfrage.heimnetz` sagt, über welchen Zugang die Anfrage kam.

## Oberflächen (Phase 4c)

Die Zentrale hat eine Leinwand `#kern`. Darauf zeichnet entweder der Kern (`app/orb.js`, Standard) oder eine Szene
aus 2.1:

1. `app/buehne.js` liest die Einstellung `oberflaeche`. Ist sie nicht „kern“, lädt es `themen/<id>.js`, aber nur,
   wenn die Kennung in `app/themen-liste.js` steht.
2. Die Szene meldet sich mit `JarvisBuehne.registerTheme({init, resize, draw})` an. Sie bekommt pro Bild den
   Zustand `S` (level, mic, speak, think, listen, pulse, t, dt), wie in 2.1.
3. Damit die Mitte der Szene über der freien Fläche zwischen Widgets und Chat liegt, gibt die Bühne der Szene ein
   etwas breiteres Fenster vor und verschiebt es.
4. Die Grundfarbe kommt per Farbton-Drehung (`filter: hue-rotate`) ins Bild.

Neue Szene: eine Datei in `web/themen/`, einen Eintrag in `app/themen-liste.js` und in `OBERFLAECHEN`
(`jarvis/kern/optionen.py`). Der Test meldet, wenn eines davon fehlt.

## Workflows (Phase 4b)

`jarvis/module/workflows.py` speichert Abläufe als JSON in `daten/workflows/`. Ablauf eines Starts:

1. `pruefen()` bereinigt und prüft alles, was gespeichert oder gestartet wird. Erlaubte Knotenarten:
   start, jarvis, bot, werkzeug, bedingung, ende.
2. `reihenfolge()` sortiert die Knoten (Kahn). Bei einem Kreis bricht sie mit einem Fehler ab.
3. `ausfuehren()` geht die Knoten durch und sendet `workflow`-Ereignisse (start, knoten, ende) in den Strom:
   - **Jarvis- und Bot-Knoten** laufen als Mission. `{vorher}` wird durch das vorige Ergebnis ersetzt.
   - **Bedingungen** suchen einen Text im vorigen Ergebnis und nehmen den Zweig „ja“ oder „nein“.
   - **Werkzeug-Knoten** gehen über `schleife.Lauf.werkzeug`, also über dieselben Prüfungen und Freigaben wie im Chat.

Nach dem ersten Nicht-Start-Knoten gilt der Lauf als fremd. Zeitpläne starten Workflows ohne Menschen. Freigaben
werden dabei abgelehnt.

## Ein Modul schreiben

Siehe `jarvis/module/_vorlage.py`. Kurz:

```python
NAME = "wetter"
OPTIONEN = [Option("wetter_ort", "text", "Berlin", "wetter", "Ort")]

def einrichten(app):
    def jetzt(a):
        ort = app.einstellungen.wert("wetter_ort")
        daten = netz.json_anfrage("https://...", erlaubt=("internet",))
        return {"ok": True, "wetter": daten}
    app.route("GET", "/api/wetter", jetzt)
```

Dann in `app.STANDARD_MODULE` eintragen. Die Einstellung erscheint automatisch im Einstellungsfenster.

## Regeln für Beiträge

- Nur Python-Standardbibliothek im Kern. Optionale Pakete nur in Modulen, mit sauberem Hinweis, wenn sie fehlen.
- Im Browser Text nur per `textContent`, nie `innerHTML` mit fremden Daten. Keine Inline-Skripte.
- Jede neue Schnittstelle bekommt Tests, sicherheitsrelevante auch einen Angriffstest.
- Python 3.8 muss laufen (keine `match`-Anweisungen, keine `X | Y`-Typangaben).

## Plugins und Updates (finale Ausbaustufe)

- `jarvis/kern/plugins.py`: Plugins im Ordner `plugins/` (Umgebungsvariable `JARVIS_PLUGINS`). Zustand in
  `daten/plugins.json` (aktiv, Prüfsumme). Aktive `modul.py` lädt `App` nach den eingebauten Modulen; Oberflächen
  erscheinen als `p_<id>` in der Galerie; Dateien unter `/plugins/<id>/…`.
- `jarvis/kern/update.py`: Update aus dem Release-Paket, ersetzt nur Programmdateien, Sicherung in `sicherung/`.
- `jarvis/module/erweiterungen.py`: Routen `/api/plugins…`, `/api/update/…`, `/api/system/neustart` (nur am PC).
- `jarvis/module/datenschutz.py`: `/api/datenschutz/uebersicht` für die Grafik.
- `jarvis/__main__.py`: Wächter-Prozess. Beendet sich Jarvis mit Code 3, startet er ihn neu.
