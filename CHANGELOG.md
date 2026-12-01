# Änderungen

## 3.0.1 · Erstes Update (01.12.2026)

Behebt die Meldungen aus den GitHub-Issues #1 bis #6. Einspielen über Einstellungen → Updates & Plugins;
Einstellungen, Gedächtnis, Bots und Plugins bleiben erhalten.

**Fehler behoben**
- **„Modell geladen halten: immer“** (Issue #3): Jarvis schickte den Wert als Text "-1" an Ollama, Ollama meldete
  „missing unit in duration“ und es kam keine Antwort. Jetzt geht die Zahl -1 raus (Chat, Missionen, Kamera, Vorwärmen,
  Tempo-Test). Gespeicherte Einstellungen funktionieren ohne Zutun.
- **Sprache Englisch** (Issue #6): Die KI bekam fest „Du sprichst Deutsch“. Jetzt antworten Jarvis, Missionen, Bots,
  Kamera-Antworten und der Twitch-Bot in der eingestellten Sprache. Sprach-Bots behalten ihre eigene Sprache.
  Die Oberfläche bleibt Deutsch (Hinweis bei der Einstellung).
- **Maus-Effekte aus** (Issue #4): Der Schalter gilt jetzt für alle Oberflächen. Vorher reagierten Kern, Kosmos,
  Phantom, Avatar, Torus, Orbis, Gehirn, Hexa, Genom und Begleiter trotzdem auf die Maus (Kippen, Teilchen, Augen).
- **Stimmen überlagern sich** (Issue #2): Ton-Wächter, es spricht immer nur eine Stimme. Ein Füllsatz, der ersatzweise
  über die Browser-Stimme lief, wird jetzt ebenfalls beendet, und eine neue Antwort stoppt die alte sofort.

**Verbessert**
- **Hinweis zur ElevenLabs-Stimme** (Issue #1): Bei lokalen Antworten liest aus Datenschutzgründen die Browser-Stimme.
  Das sagt Jarvis jetzt einmal im Chat, mit dem Weg zum Schalter „Lokale Antworten an ElevenLabs“. Verhalten unverändert.
- **Websuche mit lokaler KI** (Issue #5): Steht die Websuche auf „Claude-Websuche“, nutzt aber Ollama, ChatGPT oder
  Gemini, war die Suche bisher still aus. Jetzt erklärt Jarvis, was fehlt (eigene SearXNG). Außerdem darf die KI nicht
  mehr behaupten, eine Webseite geöffnet zu haben, wenn sie das nicht hat.

**Neu**
- **Webseiten lesen** (Issue #5): „Lies mir tagesschau.de vor“ oder „Fasse https://… zusammen“ im Chat, und das
  Werkzeug `webseite_lesen` in Missionen und im Studio.
  - Nur Seiten im Internet. Adressen auf diesen PC oder ins Heimnetz (Router, Home Assistant, NAS) sind gesperrt,
    auch über Weiterleitungen.
  - Der Inhalt gilt als fremder Text: danach braucht jede PC-Aktion einen Klick. In Missionen braucht das Abrufen
    nach fremdem Text selbst einen Klick (damit keine Daten über eine Adresse abfließen).
  - „Strikt lokal“ sperrt es, abschaltbar unter Einstellungen → Websuche → „Webseiten lesen“.
  - Datenschutz-Übersicht und Handbuch ergänzt.

**Tests:** 27 neue Tests mit Gegenproben (`tests/test_update301.py`).

## 3.0.0 · Veröffentlichung (23.11.2026)

FreeJarvis 2.1 und der Max-Klon sind jetzt ein Produkt. Zusammenfassung aller Phasen in den Abschnitten darunter.

**Handbuch (25.11.2026)**
- **`Project-FreeJarvis-Handbuch.pdf`** im Hauptordner: 28 Seiten, 23 Kapitel mit Bildschirmfotos und Beispielen zum Nachmachen. Schwerpunkt Agenten: Überblick Bot/Mission/Fähigkeit/Workflow/Zeitplan, sechs Bot-Arten, Missionen mit Werkzeugen und Grenzen, Fähigkeiten speichern, Workflow-Studio Schritt für Schritt, Zeitpläne. Dazu Spickzettel mit allen Befehlen und Hilfe bei Problemen. Quelle: `docs/handbuch/handbuch.html`.
- Das Handbuch gehört zu den Programmdateien und wird bei Updates mit ersetzt.
- Einstellungen lassen sich direkt verlinken (`einstellungen.html#bots`), Workflows ebenfalls (`studio.html#<kennung>`).
- Studio: Ein geladener Workflow wird automatisch so verschoben und gezoomt, dass er zwischen die Seitenleisten passt.
- Zeitpläne: Die Spalte „Art“ zeigt Klartext (Nachricht, Mission, Fähigkeit, Workflow) und ist nicht mehr abgeschnitten.

**Design-Überarbeitung (25.11.2026, entworfen im Claude-Chat, in Claude Code geprüft und eingebaut)**
- **Kern** (Standard-Oberfläche) neu:
  - Plasmakern mit verästelten Energieblitzen in einer Glashülle (Fresnel-Rand, Glanzlicht)
  - Datenkugel aus 1100 Lichtpunkten nach Tiefe gestaffelt, Orbitalbahnen mit Lichtperlen, HUD-Ringe mit Lauflichtern
  - Spektrum-Kranz beim Sprechen, Pegelring beim Zuhören, weicher Leuchteffekt (Bloom)
- **Sechs Oberflächen aus 2.1 neu gestaltet:**
  - **Geodät:** Glaskuppel aus 320 beleuchteten Facetten
  - **Gitter:** Lichtgitter bis zum Horizont mit schwebendem Kristall
  - **Saga:** glühender Stern im roten Nebel mit Schockwellen
  - **Strata:** holografische Klangskulptur aus Lichtringen
  - **Synapse:** räumliches Nervennetz mit Tiefenschärfe
  - **Tesserakt:** gläserne Flächen mit Nachleuchten
  - Neue Vorschaubilder.
- Genom: Grundfarbe in der Liste passend zur neuen Gestaltung (Cyan), damit das Umfärben auf die Grundfarbe stimmt.
- Geprüft:
  - keine Bibliotheken aus dem Internet, kein HTML-Einsetzen, Copyright in allen Dateien
  - Oberflächen-Tests grün
  - gemessen in der Zentrale (1600 × 900): Kern mit voller Bildrate; die sechs Oberflächen 0,7 bis 2,4 ms Rechenzeit pro
    Bild; Saga beim Sprechen im Schnitt 164 Bilder/s

**Release-Abschluss (25.11.2026)**
- **Genom** von Grund auf neu gestaltet:
  - leuchtende Doppelhelix aus Lichtfasern in Cyan und Violett, über weichem Volumen-Leuchten
  - Basenpaare mit Lichtknoten, ein Abtaststrahl liest die Helix aus
  - gläserne Moleküle mit Tiefenschärfe, Staub und Funken, schlankes HUD-Etikett
- **Füllsätze mit der eigenen Stimme:** Mit ElevenLabs oder Piper klingen die Füllsätze jetzt wie die Antworten,
  nicht mehr nach Windows-Stimme. Der Browser nennt nur Art und Nummer des Satzes; den Text nimmt der Server aus der
  eigenen Füllsatz-Liste, so gelangt darüber nie Gesprächsinhalt zu ElevenLabs. Jeder Satz wird einmal erzeugt und
  gespeichert (kostet nur einmal, danach sofort da). Strikt lokal sperrt ElevenLabs auch hier. Test mit Gegenprobe.
- **Dateiauswahl** (Updates & Plugins): Der Knopf hat jetzt den Jarvis-Stil und ist in Hell und Dunkel gut lesbar.
- **Server:** Antwortet Jarvis mit „falsche Methode“ oder „unbekannte Schnittstelle“, liest er jetzt vorher den
  mitgeschickten Inhalt. Sonst trennte Windows die Verbindung gelegentlich, bevor die Antwort ankam (seltener
  Testfehler, jetzt 25 Läufe ohne Fehlschlag).
- **Abschließender Sicherheits-Check:**
  - Mustersuche über den ganzen Code, alles in Ordnung.
  - Gefunden: Die Plugin-Liste berechnete bei jeder Plugin-Datei alle Prüfsummen neu und hätte den Server bremsen
    können. Jetzt kurz gepuffert.
  - Details in docs/PRUEFBERICHT.md, Abschnitt 9.

**Sechs neue Oberflächen (25.11.2026)**
- Eigene Umsetzungen von Jarvis-Stilen aus Beispielvideos:
  - **Plasma:** klassischer blauer HUD-Kern mit Plasmakugel, vielen Ringen und Wellenform
  - **Orbis:** Drahtgitter-Kugel in Sternenwolke, grüne Aura beim Sprechen
  - **Filament:** Säule aus Lichtfäden mit wandernden Funken
  - **Torus:** Ring aus tausenden Punkten mit goldenen Stacheln und Signallinien
  - **Hexa:** Sechseck-Kugel in gekippten, segmentierten Ringen
  - **Genom:** räumliche Doppelhelix aus Fasern mit glänzenden Molekülen und Infofeld
- Alle reagieren auf Zustand (Zuhören, Denken, Sprechen), Maus und Grundfarbe, mit Vorschaubild in der Galerie.
- Gemessen in der Zentrale (1600 × 900): 0,8 bis 2,6 ms Zeichenzeit pro Bild. Torus wurde dafür von 14,7 auf 1,4 ms
  beschleunigt (gebündeltes Zeichnen).
- 32 Oberflächen insgesamt.

**Sicherheit: Ordner-Isolation (25.11.2026, Meldung von ElronMacBong zu 2.1)**
- Sicherung (.bak) über einen untergeschobenen Symlink konnte Dateien außerhalb des freigegebenen Ordners
  überschreiben. In 3.0 nachgestellt und behoben (F-04).
- Eigener Befund dazu: Hardlinks im freigegebenen Ordner erlaubten Lesen und Überschreiben von Dateien außerhalb (F-05).
  Behoben.
- Neu `jarvis/kern/sicher_datei.py`:
  - Jarvis prüft die tatsächlich geöffnete Datei, nicht nur den Pfad.
  - Geschrieben wird über frische Dateien mit Umbenennen, nie durch einen Link hindurch.
  - Unter Linux und macOS arbeitet Jarvis zusätzlich relativ zum geprüften Ordner.
  - Das gilt für die PC-Steuerung und die Arbeitsordner der Missionen.
- 7 neue Tests (307 insgesamt), Gegenprobe angeschlagen.

**Finale Ausbaustufe (23.11.2026)**
- **Plugins** (`plugins/`, `jarvis/kern/plugins.py`):
  - Ein Plugin kann Server-Funktionen, Oberflächen und eigene Seiten mitbringen.
  - Installieren per .zip oder durch Hineinkopieren des Ordners.
  - Neue Plugins sind aus; Einschalten nur am PC und mit Bestätigung.
  - Eine Prüfsumme schaltet nachträglich veränderte Plugins wieder aus.
  - Fehlerhafte Plugins werden übersprungen, Jarvis startet trotzdem.
  - Beispiel: `docs/plugin-beispiel/polarlicht/`, Anleitung: `docs/PLUGINS.md`.
- **Updates** (`jarvis/kern/update.py`):
  - Ein Paket mit einem Klick oder per `--update` einspielen.
  - Jede Datei wird gegen INHALT.sha256 geprüft, der alte Stand nach `sicherung/` gesichert.
  - Es werden nur Programmdateien ersetzt; `daten/` und `plugins/` bleiben unberührt.
  - Bei einem Fehler wird automatisch zurückgespielt.
- **Neustart per Knopf:** Ein Wächter startet Jarvis nach einem Update oder einer Plugin-Änderung neu (start.bat,
  start.sh, Autostart, systemd, Docker).
- **Datenschutz auf einen Blick** (wie in 2.1, jetzt mit Grafik): was bleibt lokal, was verlässt den PC. Berechnet mit
  derselben Prüfung wie beim Senden.
- **Bedienung:**
  - Schieberegler für Stimme, Missionsgrenzen, Twitch-Pausen und Bot-Preise.
  - Umschalt-Knöpfe statt Aufklapplisten bei wenigen Möglichkeiten.
  - Lesbare Namen statt interner Kennungen.
- **Docker:** eigenes Volume für Plugins.
- Retro-Oberfläche bleibt bewusst weg (ersetzt durch Studio und Gehirn).
- 15 neue Tests (300 insgesamt), mit Gegenproben für Plugin- und Update-Schutz.

**Testphase 1 (Rückmeldungen des Entwicklers, 23.11.2026)**
- **Marke:** Der Produktname ist jetzt überall „Project FreeJarvis“, der Name des Assistenten bleibt frei wählbar.
  Copyright-Vermerk „© Max Kröner“ in allen eigenen Code-Dateien und in der Oberfläche.
- **Lizenzseite** (`web/lizenz.html`, dezenter Link unten auf der Hauptseite): Ersteller, PolyForm Noncommercial,
  was erlaubt und was verboten ist, in einfachen Worten. Bereich **Über & Lizenz** in den Einstellungen mit
  Platzhalter für den PayPal-Spendenlink (auch im README).
- **Design:**
  - neuer Kern: Datenkugel aus 520 Lichtpunkten, Präzisionsringe, Teilchenstrom; reagiert auf Maus und Klick
  - eigenes Symbolset (`web/symbole/icons.svg`) statt Emojis
  - echte Vorschaubilder in der Galerie
  - Gehirn aus dem Max-Klon als 25. Oberfläche
- **Maus wie in 2.1:** Jede Oberfläche reagiert auf den Zeiger (ausweichen, anziehen oder wirbeln je nach
  Oberfläche), ein Klick schickt eine Welle, die Ansicht kippt leicht. Abschaltbar.
- **Bots kreisen um Jarvis** (wie in 2.1): Karte beim Darüberfahren, Klick öffnet „Bearbeiten“, Ziehen verlegt die
  Bahn. Die Bahnen bleiben in der freien Bühne. Abschaltbar.
- **Bot-Editor:**
  - Vorlagen
  - Form als Bildauswahl mit lebender Vorschau
  - Felder je Bot-Art, KI und Rechte aufklappbar
- **Neue Bot-Arten:**
  - Sprache: feste Sprache, eigene Stimme
  - Sehen: Foto nur nach Klick
  - Suche: SearXNG, danach gilt die Runde als „fremd“
  - Code: führt nichts aus
- **Gemini** als vierter Anbieter (Google, OpenAI-kompatible Schnittstelle, eigener Schlüssel). Im Auswahlfeld stehen
  Ollama, ChatGPT, Gemini und Claude mit klaren Namen.
- **Euro:**
  - Alle Kostenangaben sind in Euro: Limit, Guthaben, eigene Preise, Grenze je Mission, Bildpreis.
  - Intern wird weiter in US-Dollar gerechnet; der Kurs ist einstellbar (Standard 0,86).
  - Der Umzug von 2.1 rechnet die Beträge um.
- **Missionen verständlich:** Bereich heißt „Missionen“, mit kurzer Erklärung und Beispiel (ebenso Bots, Befehle,
  Zeitpläne).
- **Handy:**
  - Gehirn-Seite deutlich leichter: Leucht-Sprites, Physik schläft im Ruhezustand, weniger Pixel, zwei Finger zoomen.
  - Die Kopplungsseite zeigt nach dem Koppeln deutlich Schritt 2 (Zertifikat), weil der Browser die Kopplung ohne
    Zertifikat beim Schließen vergessen kann.
- 21 neue Tests (285 insgesamt). Gefunden und behoben: Der Umzug hätte Zahlen in Modellnamen mit umgerechnet
  („gpt-5“).

**Neu in diesem Schritt**
- **Umzug von 2.1:** `python -m jarvis --uebernehmen ORDNER` übernimmt Einstellungen, Schlüssel, Routinen, Bots,
  Widgets und das Gedächtnis (mit Datum, ohne Doppelte). Jeder Wert geht durch die normale Prüfung; Ungültiges wird
  einzeln genannt. Der 2.1-Ordner wird nur gelesen.
- **Anleitung als PDF** (`docs/FreeJarvis-Anleitung.pdf`, 9 Seiten) für Einsteiger.
- **Prüfbericht** (`docs/PRUEFBERICHT.md`): Vorgehen, Befunde mit Schwere und Behebung, Restrisiken.
- **Release-Skript** (`werkzeuge/release.py`): Es bricht ab bei persönlichen Dateien, API-Schlüsseln, privaten
  Schlüsseln, E-Mail-Adressen, veränderten Bibliotheken oder roten Tests. Im Paket liegt eine Prüfsumme jeder Datei,
  daneben die Prüfsumme des Pakets.

**Sicherheit (eigene Prüfung)**
- F-01: Der Datei-Auswahldialog geht nur noch am PC selbst, nicht vom Handy aus.
- F-02: Der private CA-Schlüssel liegt nur noch einmal vor.
- Release-Skript mit eingeschmuggeltem Schlüssel und E-Mail-Adresse gegengeprüft: bricht ab.
- 3 neue Tests, 264 insgesamt

## 3.0.0-dev · Phase 6: Tempo (23.11.2026)

Gemessen auf dem Test-PC mit llama3.2. Ollama lief dort auf dem Prozessor (siehe unten), bei jeweils erster Frage
nach dem Start:

| | erstes Wort | Stimme beginnt | ganze Antwort |
| --- | --- | --- | --- |
| vorher | 5,1 s | 9,7 s (nach der ganzen Antwort) | 9,7 s |
| jetzt | **0,24 s** | **1,1 s** | 4,6 s |

**Neu**
- **Vorwärmen:** Jarvis lädt das Ollama-Modell beim Start, beim Öffnen der Zentrale und nach einem Modellwechsel.
  Dabei liest das Modell einmal Jarvis' Anweisungen. Ollama behält diesen Anfang im Zwischenspeicher, und die erste
  echte Frage beginnt sofort. Einstellung „Modell vorwärmen“ (Standard an).
- **Satzweise vorlesen:**
  - Die Browser-Stimme beginnt mit dem ersten fertigen Satz, während die Antwort noch entsteht.
  - Piper und ElevenLabs holen die Antwort in Teilen und laden den nächsten Teil, während einer spielt.
  - Abkürzungen („z. B.“) und Zahlen („1. Mai“) trennen keinen Satz.
- **Tempo & Hardware** (neuer Bereich in den Einstellungen):
  - erkennt Arbeitsspeicher und Grafikkarte, empfiehlt passende Modelle
  - misst Zeit bis zum ersten Wort und Token pro Sekunde je Modell
  - warnt, wenn ein Modell auf dem Prozessor läuft, obwohl eine Grafikkarte da ist
- **Lokale Stimme Piper:** gute Sprachqualität ohne Cloud, auch bei „Strikt lokal“. Piper ist ein Zusatzprogramm,
  Pfad und Stimme trägst du in den Einstellungen ein.

**Befund auf dem Test-PC:** llama3.2 lief trotz RTX 4070 Ti zu 100 % auf dem Prozessor (17 Token/s). Der
Hardware-Assistent zeigt das jetzt an. Ursache liegt bei Ollama oder dem Treiber, nicht bei Jarvis.

**Bewusst nicht gebaut**
- **Zwei-Modell-Router** (kleines Modell für Gespräch, großes für Aufgaben): Nach den Messungen bringt er weniger als
  Vorwärmen und Grafikkarte. Kleine Modelle (3 Mrd.) machen bei Werkzeugen mehr Fehler. Das Risiko für die Qualität
  steht in keinem Verhältnis zum Gewinn.
- **whisper.cpp** (Spracherkennung lokal): braucht Audio-Aufnahme, Umwandlung und ein Zusatzprogramm. Kommt, wenn
  es gewünscht wird. Bis dahin: Mikrofon über den Browser, bei „Strikt lokal“ gesperrt.

**Sicherheit**
- **Piper** startet nur ein Programm namens `piper`/`piper.exe` mit einer `*.onnx`-Stimme. Es läuft mit festen
  Argumenten, ohne Shell und mit 30 s Zeitlimit. Text geht über die Eingabe, die Zwischendatei wird gelöscht.
- **Messen:** nur installierte Ollama-Modelle (Name streng geprüft), nur eine Messung gleichzeitig.
- **Vorwärmen:** höchstens einmal pro Minute je Modell, nie doppelt. Es läuft über dieselbe Netzprüfung wie der
  Chat; bei „Strikt lokal“ ist ein Ollama im Internet gesperrt.
- **nvidia-smi:** fester Befehl, keine Shell, 3 s Zeitlimit.
- **Gegenproben:** Piper-Namensprüfung und Doppel-Sperre abgeschaltet → die Tests schlagen an.
- 13 neue Tests, 261 insgesamt

## 3.0.0-dev · Phase 5: Handy und Heimnetz (23.11.2026)

**Neu**
- **Heimnetz-Modus** (Einstellungen → Netz → Erreichbarkeit „heimnetz“): ein zweiter Zugang mit HTTPS (Port 5443) für
  Handy und andere PCs im Heimnetz. Der PC selbst bleibt auf `http://localhost` und braucht keine Kopplung.
- **Eigene Zertifikate ohne Zusatzpakete:** Jarvis legt eine kleine Zertifizierungsstelle (CA) und ein
  Server-Zertifikat an, in reinem Python (RSA 2048, SHA-256). `openssl verify` bestätigt sie. Ändert sich die
  Adresse, stellt Jarvis ein neues Server-Zertifikat aus; die CA bleibt, das Handy vertraut weiter.
- **Kopplung per QR-Code oder Code** unter Einstellungen → Geräte (Handy). Name und Rechte wählst du am PC.
- **Rechte je Gerät:** PC-Steuerung, Home Assistant, Einstellungen ändern. Alle standardmäßig aus.
- **Als App installierbar (PWA):** Manifest, Symbole und Service Worker. Der Service Worker speichert nur eine
  Offline-Hinweisseite, nie Gespräche oder API-Antworten.
- **Dauerbetrieb:**
  - Windows-Autostart (`dienst/windows-autostart.ps1`, ohne Admin-Rechte)
  - systemd-Benutzerdienst (`dienst/freejarvis.service`)
  - Docker (`docker compose up -d`, Linux, Host-Netz, ohne root, read-only)
- **Unterwegs:** Unter „Eigene Namen“ lassen sich auch Heimnetz-IPs eintragen, z. B. die Tailscale-Adresse.
- **Anleitung** `docs/HANDY.md`: koppeln, Zertifikat installieren, App installieren, Tailscale, Dauerbetrieb.

**Sicherheit**
- **Wer hereinkommt:**
  - Nur Heimnetz-Adressen. Internet-Adressen werden abgewiesen, auch bei einer Portfreigabe.
  - Host muss eine eigene Adresse oder ein eingetragener Name sein, Origin genau `https://<host>`.
  - Ohne Kopplung gibt es nur die Kopplungsseite, das Manifest und die Symbole.
- **Einmal-Code:** 10 Zeichen, 5 Minuten gültig, nur einmal nutzbar. Nach 5 Fehlversuchen ist er ungültig und die
  Kopplung 5 Minuten gesperrt.
- **Geräteschlüssel** als Cookie `__Host-jarvis` (Secure, HttpOnly, SameSite=Strict). Gespeichert wird nur der Hash.
  Nach 10 falschen Schlüsseln wird die IP 10 Minuten gesperrt.
- **Rechte wirken bis in die Werkzeuge:** Ohne Recht sind PC und Home Assistant für Anfragen dieses Geräts aus, auch
  in Missionen und Workflows. Geräte verwalten geht nur am PC (doppelt geprüft).
- **Verbindung:** Der TLS-Handschlag läuft im eigenen Thread, ein schweigendes Gerät blockiert den Server nicht.
- **Gegenproben:** Rechte-, Geräte- und Heimnetz-Prüfung einzeln abgeschaltet → die Tests schlagen an.
- **Behoben:**
  - Abgelehnte Anfragen mit `Transfer-Encoding: chunked` wurden unter Windows manchmal zurückgesetzt, bevor die
    Antwort ankam (seltener Testfehler).
  - Die virtuelle WSL-Netzkarte stand vor der echten Heimnetz-Adresse.
- 29 neue Tests, 248 insgesamt

**Noch nicht mit echtem Handy geprüft:** QR-Code scannen und App-Installation. Geprüft wurde die komplette Kopplung
über die echte Heimnetz-Adresse mit Zertifikatsprüfung (Skript wie ein Handy mit installierter CA).

## 3.0.0-dev · Phase 4c: die Oberflächen aus 2.1 (22.11.2026)

**Neu**
- **24 Oberflächen aus 2.1** laufen als Hintergrund der Zentrale, darunter Vortex, Nova, Galaxie, Avatar (3D) und
  Kosmos (3D). Sie reagieren wie früher auf Zuhören, Denken, Sprechen und die Lautstärke des Mikrofons. Bei
  Werkzeugen gibt es einen kurzen Lichtimpuls.
- **Auswahl als Galerie** in Einstellungen → Aussehen, mit Farbvorschau und Beschreibung.
- **Farbe der Oberfläche:** Standard ist „grundfarbe“, dann übernimmt jede Oberfläche deine Grundfarbe. Mit
  „original“ siehst du die Farben aus 2.1.
- Die Szenen stehen mittig über der freien Fläche zwischen Widgets und Chat. Bei „Bewegung: wenig“ laufen sie
  langsam.
- Standard bleibt der schnelle Kern von 3.0.

**Bewusst nicht übernommen**
- **Retro:** Die UML-Übersicht der Bots ersetzen jetzt Workflow-Studio und Gehirn.
- **Beschriftungen und HUD-Kästen der alten Seiten:** Name, Zustand, Uhr, CPU und Modell zeigt jetzt die Zentrale.
- **Mauseffekte von 2.1** (Teilchen um den Zeiger): Klickwellen gibt es nur noch in Kosmos 3D.

**Sicherheit**
- Die Oberflächen sind jetzt CSP-tauglich: keine Inline-Skripte mehr, jede Szene ist eine eigene Datei
  (`web/themen/<id>.js`).
- Die Szenen kommen nur über einen kleinen Adapter (`app/buehne.js`) an Daten. Sie können nur `/api/system` lesen,
  nichts schreiben und keine anderen Seiten aufrufen.
- Der Server nimmt als Oberfläche nur Kennungen aus einer festen Liste an.
- Tests prüfen, dass keine Szene `innerHTML`, `eval`, `fetch`, Speicher, Cookies, `location` oder
  `window.Jarvis` direkt nutzt. Eine Gegenprobe mit eingeschleustem Zugriff schlägt an.
- Behoben: Breite Zeilen in den Einstellungen (Listen-Editoren) bekamen eine unnötige zweite Spalte.
- 6 neue Tests, 219 insgesamt

## 3.0.0-dev · Phase 4b: Gehirn, Workflow-Studio, Weltkarte (22.11.2026)

**Neu**
- **Workflow-Studio** (`studio.html`): Abläufe zum Zusammenklicken. Bausteine sind Start, Jarvis-Auftrag, Bot,
  Werkzeug, Bedingung (ja/nein) und Ende. Neue Bausteine werden gleich mit dem gewählten verbunden. Die Knoten
  leuchten live, während sie laufen. Freigaben erscheinen als Karte im Protokoll. Workflows lassen sich speichern
  und als Zeitplan (Art „workflow“) starten.
- **Gehirn** (`gehirn.html`): Gedächtnis, Themen, Bots und Missionen als lebendiges Netz. Mit Zoom, Suche und
  Ziehen; Notizen lassen sich direkt bearbeiten.
- **Weltkarte** (`welt.html`): OpenStreetMap mit Erdbeben, Bränden und Flugzeugen. Dazu Nachrichten und Videos
  (youtube-nocookie).
- Die Zentrale verlinkt alle drei Seiten.

**Sicherheit**
- Workflows werden streng geprüft: höchstens 40 Knoten, keine Kreise, nur bekannte Werkzeuge und Parameter, ein
  Start. Nach dem ersten KI-Schritt gilt der Ablauf als „fremd“, jede PC-Aktion braucht dann einen Klick. Ohne
  Menschen (Zeitplan) wird sie abgelehnt.
- Werkzeug-Knoten arbeiten in einem eigenen Ordner `daten/arbeit/<datum>_workflow_<name>`.
- Kartenkacheln sind die einzige neue Quelle im CSP (`img-src https://tile.openstreetmap.org`). Kartenpopups
  bestehen nur aus DOM-Elementen, nie aus HTML-Text. Bei „Strikt lokal“ werden keine Kacheln geladen.
- Leaflet 1.9.4 liegt unverändert bei, mit Prüfsumme und Lizenz.
- Live-Befunde behoben:
  - Ein Netzfehler (Server kurz weg) warf in der Oberfläche unbehandelte Fehler.
  - Die Zentralen-Navigation brach auf Unterseiten ab.
  - Die Arbeitsfläche des Studios war nur 300×150 Pixel groß.
- 13 neue Tests, 213 insgesamt

## 3.0.0-dev · Phase 4a: Design-System und Zentrale (22.11.2026)

**Neu**
- Design-System (`web/kern/design.css`): Tokens, alle Farben aus der Grundfarbe abgeleitet, Hell/Dunkel/Auto,
  „Bewegung: wenig“, Schalter, Glasflächen
- Zentrale als neue Hauptoberfläche: lebendiger Kern (zeigt bereit, hören, denken, sprechen), Navigation,
  Widgets (Zeit, Wetter, System, Kosten, Gedächtnis), Chat als Glasfenster, Untertitel, Modellwahl, LOKAL/CLOUD
- Mikrofon und Weckwort (aus 2.1 übernommen und aufgeräumt): auf Klick, nach jeder Antwort oder dauernd;
  hört nicht zu, während Jarvis denkt oder spricht; bei „Strikt lokal“ gesperrt
- Einstellungen neu: Reiter mit Symbolen, Schalter, Farbwahl mit Vorschau, Listen-Editoren statt JSON
  (Routinen, Links, Zeitpläne, Ordner, Programme, Profile), Bot-Editor, Notizen und Gesichter verwalten,
  Testknöpfe für KI und Mail
- Handytaugliche Anordnung (schmale Bildschirme)

**Sicherheit**
- Weiterhin keine Inline-Skripte, kein innerHTML/eval in den Oberflächen-Skripten (Test prüft das)
- Mikrofon standardmäßig aus
- 8 neue Tests, 200 insgesamt

## 3.0.0-dev · Phase 3b: Max-Funktionen, Teil 2 (22.11.2026)

**Neu**
- Sehen: Kamera- oder Bildschirmfoto auf Klick, Frage dazu, Objekte markieren (Kästen im Bild). Lokale Bild-KI
  (Ollama mit Bildmodell) als Standard, Claude/OpenAI nur mit eigener Freigabe
- Gesichtserkennung als Komfort (Begrüßung), Erkennung im Browser mit face-api.js, gespeichert nur Merkmalswerte
- Fakten- und Diagramm-Fenster als Werkzeuge für Missionen (Diagramme nur mit Quelle)
- Twitch: Chat anonym mitlesen, Stream-Bot antwortet (eingeblendet und vorgelesen)
- Gestensteuerung als eigenständiges Modul (MediaPipe Hands): Faust = Stopp, Wischen = Blättern, Antippen = Klick
- Mitgelieferte Bibliotheken unverändert in `web/vendor/` mit Lizenzen und SHA-256-Prüfsummen (Test prüft sie)
- Eigene Größengrenze je Schnittstelle (Fotos bis 6 MB, alles andere weiter 1 MB)

**Sicherheit und Datenschutz**
- Ein Foto nur auf Klick, Kamera danach sofort aus; keine Dauerüberwachung, Fotos werden nicht gespeichert
- Bilder lassen sich nicht auf private Daten prüfen: eigene Freigabe „Bilder an Cloud-KI“, Strikt lokal = nur lokal
- Objekt-Kästen streng geprüft (0 bis 1, höchstens 8), Namen bleiben Text
- Gesicht: schaltet NICHTS frei (ein Foto könnte es täuschen); Merkmalswerte gehen nie zurück an den Browser,
  nie an eine KI, nie ins Internet; löschbar
- Twitch: Stream-Bot ohne Gedächtnis, Werkzeuge und Befehle, ohne deine Daten im Prompt; strenger Kanalname
  (keine IRC-Einschleusung), Pausen gesamt und je Zuschauer, Sperrwörter, bei Strikt lokal aus
- CSP: nur 'wasm-unsafe-eval' für die Handerkennung, weiterhin kein eval und keine Inline-Skripte
- 14 neue Tests, 192 insgesamt

## 3.0.0-dev · Phase 3a: Max-Funktionen, Teil 1 (22.11.2026)

**Neu (aus dem Max-Klon übernommen und neu gebaut)**
- Gedächtnis mit Themen (`Merk dir Autokauf | …`), Bearbeiten, Themen-Übersicht für das spätere „Gehirn“
- Lernen mit drei Stufen: vorschlag (Standard, erst nach Zustimmung), automatisch, aus
- Persönlichkeits-Profile zum Umschalten (`Persönlichkeit: Locker`), auch mit eigenem Assistenten-Namen
- Eigene Links (`Öffne die Livedaten`)
- Mail: lesen und Entwürfe (IMAP), als Werkzeuge für Missionen. Senden gibt es nicht
- Welt: Nachrichten (RSS/Atom, Google News zu Themen), YouTube-Suche, Live-Daten zu Erdbeben, Flugverkehr,
  Bränden und Vulkanen – als Befehle ohne KI und als Werkzeuge
- Füllsätze: Jarvis sagt kurz, was gerade wirklich passiert (Suche, Werkzeug, Bot), höchstens 4 je Antwort

**Sicherheit**
- Lernvorschläge statt heimlichem Speichern: Fremder Text (Webseite, Mail) kann nichts unbemerkt ins Gedächtnis
  schreiben. Passwörter, Schlüssel, Kontodaten werden nie vorgeschlagen
- Mail: nur lesend (BODY.PEEK, readonly), jeder Entwurf mit Klick, ins Internet nur verschlüsselt, Mail-Inhalte
  nicht an Cloud-KI (außer freigegeben), IMAP-Suche und Empfänger geprüft (keine Kopfzeilen-Einschleusung)
- Welt: alle Abrufe über kern.netz (vorher urllib direkt mit Umleitungen und Proxys), Feeds mit DOCTYPE/ENTITY
  werden abgelehnt, Schlagzeilen sind fremder Text
- „Such mal nach …“ hat Vorrang vor Nachrichten-Befehlen
- 18 neue Tests (mit Schein-IMAP-Server), 178 insgesamt

## 3.0.0-dev · Phase 2b: natives Tool-Calling, Bild-Bot, Zeitpläne, Fähigkeiten, Bot-Rechte (22.11.2026)

**Neu**
- Natives Tool-Calling für Claude, OpenAI-kompatible Dienste und Ollama (`jarvis/ki/werkzeugruf.py`). Einstellung
  „Werkzeug-Aufrufe“: auto (nativ, bei Modellen ohne Unterstützung automatisch Steuerzeilen), nativ, steuerzeilen
- Agenten-Schleife umgebaut: Werkzeug-Ausführung mit allen Prüfungen steht nur noch an einer Stelle, beide Wege
  gehen dort durch
- Rechte pro Bot: erlaubte Werkzeuge und Kostengrenze je Mission. „@Bot Mission: …“ arbeitet mit der KI des Bots und
  nur seinen Werkzeugen (immer: eigener Arbeitsordner; nie: andere Bots fragen)
- Bild-Bot (Art „bild“): Bilder über OpenAI-kompatible Bilddienste, Ablage in `daten/bilder/`, Anzeige im Chat,
  fester Preis je Bild im Kostenzähler
- Zeitpläne: täglich/werktags/bestimmte Tage zu einer Uhrzeit eine Nachricht, Mission oder Fähigkeit. Ergebnis als
  Gespräch „Zeitplan: Name“
- Fähigkeiten: gelungene Mission per Knopf als Vorlage speichern, im Chat mit „Fähigkeit: Name“ starten

**Sicherheit**
- Ohne Mensch (Zeitplan) wird jede Freigabe sofort abgelehnt: keine PC-Aktion, kein kritisches Werkzeug
- Bild-Bot: Strikt lokal, Privat-Weiche (ohne lokales Ausweichziel: nichts senden) und Monatslimit gelten; Bilder
  werden an den ersten Bytes geprüft und nur mit strengem Dateinamen ausgeliefert
- Abgelehnte Anfragen werden bis 64 KB zu Ende gelesen (unter Windows kam die Ablehnung sonst manchmal nicht an)
- 24 neue Tests, 160 insgesamt

## 3.0.0-dev · Phase 2a: Agenten und Missionen (21.11.2026)

**Neu**
- Werkzeug-Register (`jarvis/agenten/werkzeuge.py`) mit Risikostufen lesen, arbeit, aussen, pc, kritisch und den
  Merkmalen fremd und nur_lokal. Eingebaut: arbeit_schreiben/-lesen/-liste, wetter, systemwerte, gedaechtnis_lesen,
  websuche, bot_fragen, pc
- Agenten-Schleife mit Grenzen (Schritte, Minuten, Kosten je Mission), keine doppelten Aufrufe, Not-Aus
- Missionen: „Mission: …“ im Chat oder `POST /api/missionen`, eigener Arbeitsordner je Mission, Ablage jedes Schritts
- Freigaben als gemeinsamer Dienst (`/api/freigabe`) für PC und kritische Werkzeuge
- Chat-Seite: Missionskarte mit Live-Schritten und Stopp-Knopf

**Aus dem Live-Test mit llama3.2**
- Kleine Modelle halten das Steuerformat nicht genau ein: Die Schleife erkennt auch `[name: {...}]`
- Kleine Modelle spielen die ganze Mission in einer Antwort durch und erfinden Ergebnisse: Nur der erste Aufruf zählt,
  der Strom wird dort abgebrochen, der erfundene Rest verworfen
- Erfundene Abschluss-Werkzeuge (`arbeit_fertig`) gelten als Fertig-Meldung
- 19 neue Tests, 136 insgesamt

## 3.0.0-dev · Phase 1c: PC, Home Assistant, Websuche, Stimme (21.11.2026)

Damit ist alles aus 2.1 als Modul umgezogen (außer den Oberflächen, die kommen mit dem neuen Design in Phase 4).

**Neu**
- Modul `pc`: Ordner, Dateien, Programme mit Freigabe-Karte im Chat (Vorschau zeigt genau den Inhalt), Protokoll
- Modul `homeassistant`: Geräte per Sprache ohne KI, Routinen mit Dienst und Gerät, Webhooks
- Modul `websuche`: Claude-Suche oder SearXNG für alle KIs, Treffer als Links im Chat
- Modul `stimme`: Browser-Stimme oder ElevenLabs, optionaler Zwischenspeicher
- Chat-Seite: Freigabe-Karten, Suchtreffer, Home-Assistant-Meldungen, Vorlesen

**Sicherheit (Befunde S-07 bis S-11, siehe docs/SICHERHEIT.md)**
- Nach fremdem Inhalt (Suchtreffer, Datei) braucht jede PC-Aktion eine Freigabe, fremder Text wird markiert
- Skripte werden am endgültigen Pfad erkannt (in 2.1 per Leerzeichen am Ende umgehbar)
- Keine NTFS-Datenströme, reservierten Windows-Namen, Office-Dateien mit möglichen Makros
- Antworten aus lokalen oder privaten Gesprächen gehen nicht an ElevenLabs (außer ausdrücklich erlaubt)
- 24 neue Tests, darunter zwei Prompt-Injection-Angriffe mit Gegenprobe; 117 Tests insgesamt

## 3.0.0-dev · Phase 1b: Befehle, Wetter, System, Bots (21.11.2026)

- Module `befehle` (Timer, Webseiten, Routinen, Briefing; Verneinung/Fragen lösen nichts aus), `wetter` (Open-Meteo,
  nur Internet-Ziele, bei Strikt lokal aus), Systemwerte (`/api/system`), `bots` (Team, @Name, Delegieren)
- Neuer Einstellungstyp „objekte“ (z. B. Routinen) mit Feldprüfung
- Bots: Schlüssel getrennt in `daten/bot_schluessel.json`, im Protokoll geschwärzt; Jarvis' Schlüssel nie an fremde
  Bot-Adresse; lokal nie Abgabe an Cloud-Bots; Privates an Cloud-Bots bleibt lokal und nicht in der Statistik
- Sparmodus: reine Befehle beantwortet Jarvis auch lokal selbst (schneller, verlässlicher als kleine Modelle)
- Chat-Seite: Timer mit Countdown, Webseiten-Links, Wetter- und Bot-Anzeige
- 93 Tests (16 neue für Befehle und Bots), live mit llama3.2 geprüft

## 3.0.0-dev · Phase 1a: Chat, Datenschutz, Kosten, Gedächtnis (21.11.2026)

**Neu**
- KI-Anbieter Ollama, Claude, OpenAI-kompatibel (`jarvis/ki/anbieter.py`), Antwort als Strom
- Chat mit Verlauf auf dem Server (`daten/gespraeche/`), mehrere Gespräche, abschaltbar („Gespräche speichern“)
- Schlichte Chat-Seite mit Anzeige LOKAL/CLOUD; Einstellungen auf eigener Seite
- Privat-Weiche, Strikt lokal, Kostenlimit, Prompt-Caching: wie 2.1, jetzt als Module mit Tests
- Gedächtnis: „Merk dir …“, „Vergiss …“ ohne KI, Selbst-Lernen mit Anzeige, Quelle (Nutzer/KI) wird gespeichert
- Einstellung „Modell geladen halten“ für Ollama (Standard 30 Minuten)

**Schneller**
- Verbindungen zu `localhost` nehmen IPv4 zuerst. Unter Windows kostete der IPv6-Versuch 2 s je Verbindung:
  erstes Wort nach 0,18 statt 4,3 Sekunden (llama3.2, gemessen)

**Sicherheit**
- Cloud-KI bekommt nur Nachrichten, die schon in der Cloud waren. Das entscheidet der Server anhand des gespeicherten
  Verlaufs, nicht der Browser
- Ausgehende Verbindungen gehen nur an die geprüften IPs (Schutz gegen DNS-Umschalten)
- Jede aufgelöste Adresse muss erlaubt sein (vorher reichte die innerste)
- Cloud-KI kann ohne Gedächtnis-Freigabe nichts ins Gedächtnis schreiben
- 19 neue Datenschutz-Tests gegen einen Schein-KI-Server

## 3.0.0-dev · Phase 0: Fundament (21.11.2026)

**Neu**
- Neuer Aufbau als Python-Paket `jarvis/` mit Kern und Modulen, Start mit `python -m jarvis`
- Alles Persönliche in `daten/`, Schlüssel getrennt in `daten/schluessel.json`
- Einstellungen mit Schema (Typ, Grenzen, Hilfe), Änderungen ganz oder gar nicht, Einstellungsfenster entsteht automatisch
- Grundfarbe (Akzent) als erste Design-Einstellung
- Test-Gerüst mit 56 Tests, die meisten davon Angriffstests

**Sicherheit (gegenüber 2.1)**
- Keine Inline-Skripte mehr erlaubt (CSP), zusätzliche Kopfzeilen (COOP, CORP, Permissions-Policy)
- Origin wird mit Schema geprüft, Sec-Fetch-Site same-site/cross-site wird abgewiesen
- Ausgehend: SSRF-Prüfung nach DNS-Auflösung, Proxys aus Umgebungsvariablen werden ignoriert
- Fehlerprotokoll schwärzt Schlüssel und Tokens, rotiert bei 1 MB; der Browser bekommt nie einen Stacktrace
- Kaputte Einstellungsdateien werden gesichert statt überschrieben
- Befund S-01: Der Max-Klon-Server hat keinen Schutz gegen fremde Webseiten. Sein Code wird nicht übernommen.
