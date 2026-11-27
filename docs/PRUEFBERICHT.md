# Prüfbericht Project FreeJarvis 3.0.0

Eigene Sicherheitsprüfung vor der Veröffentlichung. Sie ersetzt keine unabhängige Prüfung durch Dritte. Gern
gegenprüfen: Alle Tests liegen im Paket (`python -m unittest discover -s tests`).

**Stand:** 23.11.2026 (nach Testphase 1) · **Umfang:** der ganze Kern (`jarvis/`), alle Oberflächen (`web/`), Dienst-Dateien, das
Release-Skript. **Ergebnis:** keine offene Lücke der Schwere „hoch“ oder „mittel“. 5 Befunde aus dieser Prüfung sind
behoben, 8 Restrisiken sind bekannt und dokumentiert.

## 1. Vorgehen

| Prüfung | Wie | Ergebnis |
| --- | --- | --- |
| Automatische Angriffstests | 308 Tests, die meisten greifen den eigenen Server an: fremde Webseiten (CSRF), DNS-Rebinding, Pfad-Tricks, SSRF, Umleitungen, Proxys, Prompt-Injection über Suchtreffer, Dateien und Webseiten, Schlüssel-Lecks in Antworten und Logs, Heimnetz (ohne Kopplung, gefälschte Schlüssel, Codes raten, fehlende Rechte) | alle grün |
| Gegenproben | Schutzfunktionen einzeln abgeschaltet (Rechte, Geräteprüfung, Heimnetz-IP, Piper-Name, Vorwärm-Sperre, Skript-Zugriff der Oberflächen): Die zugehörigen Tests müssen dann rot werden | alle angeschlagen |
| Muster-Suche im Code | Prozesse (`subprocess`, `os.system`, Shell), `eval`/`exec`, `pickle`, unsicherer Zufall, abgeschaltete TLS-Prüfung, schwache Hashes; im Browser `innerHTML`, `eval`, `document.write`, fremde Fenster ohne `noopener` | siehe 2. |
| Langsame Muster (ReDoS) | alle Erkenner mit 6000 Zeichen böswilliger Eingabe (lange Leerzeichen, verschachtelte Klammern, Punkte) | keiner über 0,2 s |
| Pfade aus Eingaben | jede Stelle, an der eine Kennung zu einem Dateinamen wird (Gespräche, Workflows, Bilder, Fotos, Missionen) | überall streng geprüft (feste Muster), Tests mit `../` |
| Zertifikate | eigene CA und Server-Zertifikat mit `openssl verify -purpose sslserver` und echtem TLS-Handschlag geprüft | gültig |
| Release-Paket | Release-Skript mit absichtlich eingeschmuggeltem Schlüssel, E-Mail-Adresse und Gesichtsdaten | bricht ab bzw. lässt weg |
| Live | Im Browser: Zentrale, Einstellungen, Gehirn, Studio (Workflow mit llama3.2), Weltkarte, 24 Oberflächen, satzweises Vorlesen. Per Skript mit Zertifikatsprüfung: Kopplung über die echte Heimnetz-Adresse. **Nicht geprüft:** QR-Scan und App-Installation mit einem echten Handy | ohne Fehler |

## 2. Befunde dieser Prüfung

| Nr. | Befund | Schwere | Wahrscheinlichkeit | Behebung |
| --- | --- | --- | --- | --- |
| F-01 | Ein Handy mit PC-Recht konnte den Datei-Auswahldialog auf dem PC-Bildschirm öffnen (`/api/pc/waehlen`). Harmlos, aber sinnlos, und ein Thread blieb bis zu 5 Minuten belegt. | niedrig | gering | behoben: nur noch am PC selbst. Test in `test_heimnetz.py` |
| F-02 | Der private Schlüssel der eigenen CA lag doppelt vor (PEM und JSON), die PEM-Datei wurde nie gebraucht. | niedrig | gering | behoben: nur noch eine Kopie, alte Datei wird entfernt. Test in `test_heimnetz.py` |
| F-03 | Testphase 1: Beim Umzug von 2.1 wären Zahlen in Modellnamen der eigenen Preise mit in Euro umgerechnet worden („gpt-5“ → „gpt-4.3“). Kein Sicherheitsproblem, aber falsche Preise. | niedrig | mittel | behoben: nur Beträge hinter „=“ werden umgerechnet. Test in `test_testphase1.py` |
| F-04 | Gemeldet von ElronMacBong (Issue #5 zu 2.1), in 3.0 nachgestellt: Beim Ändern einer Datei entstand die Sicherung mit `copy2(p, p + ".bak")`. Lag dort ein Symlink nach außen, wurde die Datei außerhalb des freigegebenen Ordners überschrieben (z. B. `authorized_keys`). | hoch | gering (braucht eine untergeschobene Verknüpfung, z. B. aus einem geladenen Repository) | behoben: neue Fassung und Sicherung entstehen als frische Dateien und ersetzen das Ziel per Umbenennen, nie durch einen Link hindurch (`kern/sicher_datei.py`). Test in `test_dateischutz.py` |
| F-05 | Eigener Befund dazu: Ein **Hardlink** im freigegebenen Ordner auf eine Datei außerhalb erlaubte Lesen und Überschreiben. `realpath` erkennt Hardlinks nicht. | hoch | gering | behoben: Dateien mit mehreren Verweisen werden weder gelesen noch beschrieben. Test in `test_dateischutz.py` |

Die Muster-Suche fand sonst nur Stellen, die so gewollt und abgesichert sind:
- **Prozesse:**
  - `pc.py` öffnet Dateien und Programme nur aus freigegebenen Ordnern bzw. der Programmliste, nach Klick.
  - Der Auswahldialog nutzt festen Code.
  - Piper startet nur ein Programm `piper`/`piper.exe`, ohne Shell.
  - `nvidia-smi` läuft mit festen Argumenten.
- **SHA-1** nur als Kennung im Zertifikat (so schreibt es RFC 5280 vor), nicht zur Sicherheit.
- **Links im Browser:** nur `http(s)`, immer mit `noopener noreferrer`.

## 3. Frühere Befunde (Verschmelzung)

Die Befunde S-01 bis S-14 aus der Planung sind in [SICHERHEIT.md](SICHERHEIT.md) beschrieben. Der wichtigste:
**S-01**. Der Max-Klon prüfte weder Host noch Origin, jede Webseite hätte ihn steuern können. In 3.0 ist das neu
gebaut und getestet. Kandidaten für ein 2.1.1: S-04 (Proxy), S-06 (localhost-Verzögerung), S-07 (Skript-Erkennung),
S-09 (lokale Antworten an ElevenLabs).

## 4. Restrisiken (bekannt, bewusst)

| Nr. | Restrisiko | Schwere | Warum es bleibt / was hilft |
| --- | --- | --- | --- |
| R-1 | **Prompt-Injection** lässt sich nicht vollständig verhindern. Eine KI kann fremden Text immer falsch verstehen. | mittel | Die Sicherheit hängt an harten Regeln, nicht an der KI: Nach fremdem Text braucht jede PC-Aktion einen Klick, es gibt keine Lösch- oder Shell-Befehle, Home Assistant nur über deinen eigenen Satz. |
| R-2 | **Recht „Einstellungen ändern“** ist fast Vollzugriff (Zeitpläne, Workflows, Piper-Pfad). | mittel | So in der Oberfläche beschriftet. Nur dem eigenen Gerät geben. |
| R-3 | **Eigene CA:** Wer `daten/tls/ca.key.json` stiehlt, kann Zertifikate fälschen, denen dein Handy vertraut. | mittel | Datei liegt bei den anderen privaten Daten. Wer das nicht möchte, installiert die CA nicht (dann aber keine App). |
| R-4 | **Sperre je IP** im Heimnetz: Wer im WLAN falsche Schlüssel schickt, sperrt Geräte hinter derselben Adresse 10 Minuten aus. | niedrig | Nur im eigenen Heimnetz möglich. Schützt gegen Raten. |
| R-5 | **Programme unter deinem Benutzerkonto** können den lokalen Zugang nutzen und `daten/` lesen. | niedrig | Gegen Schadsoftware auf dem eigenen PC hilft nur ein sauberer PC. |
| R-6 | **Dritte sehen etwas:** Kartenkacheln (OpenStreetMap sieht IP und Kartenausschnitt). Spracheingabe in Chrome/Edge geht über Server des Browsers. | niedrig | „Strikt lokal“ sperrt beides. Steht in der Oberfläche. |
| R-7 | **Plugins** sind Programme. Ein Plugin mit `modul.py` hat dieselben Rechte wie Jarvis, eine Plugin-Oberfläche kann im Browser mit Jarvis sprechen. | mittel | Neue Plugins sind aus. Einschalten geht nur am PC, nur mit Bestätigung, mit Warnhinweis. Eine Prüfsumme schaltet nachträglich veränderte Plugins aus. Beim Installieren werden Pfade, Größen und Dateiarten geprüft (keine .exe/.bat/.ps1 …). Nur aus vertrauenswürdiger Quelle installieren. |
| R-8 | **Wettlauf beim Dateizugriff (TOCTOU) unter Windows:** Prüfungen laufen am geöffneten Handle, unter Linux/macOS zusätzlich relativ zum geprüften Ordner-Handle (dir_fd, O_NOFOLLOW), damit ist der Wettlauf dort geschlossen. Windows kennt kein dir_fd: Zwischen dem Anlegen der geprüften Zwischendatei und dem Umbenennen bleibt ein sehr kurzer Moment, in dem ein Ordner gegen einen Junction getauscht werden könnte. | niedrig | Ein Austausch wird danach an der Datei-Kennung erkannt und gemeldet, Inhalte außerhalb werden nie überschrieben (Umbenennen schreibt nicht durch Links). Ausnutzen setzt ein zweites, gleichzeitig laufendes Programm mit Schreibrecht im freigegebenen Ordner voraus. Freigegebene Ordner sollten nicht für andere Benutzer beschreibbar sein. |

## 5. Was du selbst tun kannst

1. „Nur dieser PC“ lassen, wenn du kein Handy brauchst.
2. Im Heimnetz: Rechte sparsam vergeben, verlorene Geräte sofort entfernen, nie eine Portfreigabe im Router.
3. „Strikt lokal“ einschalten, wenn nichts ins Internet soll.
4. Ein Kostenlimit setzen, wenn du Cloud-KI nutzt.
5. `daten/` sichern und nie weitergeben. Darin liegen Gedächtnis, Schlüssel und Zertifikate.

## 6. Ergänzungen aus Testphase 1

- **Seh-Bot:** Ein Foto entsteht nur nach einem Klick auf „Foto freigeben“. Der Server nimmt die Kennung nur von
  aktiven Seh-Bots an (sonst 404). Das Bild geht an die KI des Bots, „Bilder an Cloud-KI“ und „Strikt lokal“ gelten weiter.
- **Such-Bot:** Suchtreffer sind als fremder Text gekennzeichnet. Danach braucht jede PC-Aktion in derselben Runde oder
  Mission einen Klick, wie bei der normalen Websuche.
- **Gemini:** feste Adresse, eigener Schlüssel (geheim, nur in `daten/schluessel.json`), zählt immer als Cloud und ist
  bei „Strikt lokal“ gesperrt. Test in `test_testphase1.py`.
- **Oberfläche:** Die neuen Skripte (Kern, kreisende Bots, Formen, Bot-Editor) setzen Text nur per textContent.
  Symbole kommen aus einer eigenen SVG-Datei vom eigenen Server (CSP unverändert).

## 7. Finale Ausbaustufe: Updates und Plugins

- **Update:** Jede Datei des Pakets wird gegen `INHALT.sha256` geprüft. Dateien ohne Prüfsumme, fremde Pfade, `daten/`
  oder `plugins/` im Paket sowie ältere Versionen werden abgelehnt, bevor etwas verändert wird. Vorher wird gesichert,
  bei einem Fehler zurückgespielt. Die SHA-256 des ganzen Pakets wird angezeigt, damit sie mit der veröffentlichten
  verglichen werden kann. Eine Signatur gibt es nicht. Die Echtheit hängt am Vergleich der Prüfsumme mit der Quelle.
- **Plugins:** Prüfungen siehe R-7. Plugin-Dateien liefert der Server nur aus, wenn das Plugin aktiv ist, und nur
  `oberflaeche.js`, `vorschau.jpg` und `web/` (nie `modul.py` oder `plugin.json`).
- **Nur am PC:** Plugins, Updates und Neustart sind über das Heimnetz gesperrt, auch für Geräte mit allen Rechten.
- **Gegenproben:** Prüfsummen-Vergleich des Updates, Dateiarten-Prüfung und Veränderungs-Erkennung der Plugins einzeln
  abgeschaltet: Die Tests in `test_erweiterungen.py` wurden rot.

## 8. Externe Meldung: Ordner-Isolation (Issue #5, ElronMacBong)

Die Meldung betraf 2.1. Für 3.0 wurde sie vollständig nachgestellt. Alle Punkte sind zutreffend:
1. **Backup über Symlink:** in 3.0 ebenso vorhanden, behoben (F-04).
2. **TOCTOU zwischen Prüfung und Öffnen:** zutreffend. Behoben durch Prüfung der tatsächlich geöffneten Datei
   (Windows: `GetFinalPathNameByHandle`, Linux: `/proc/self/fd`, macOS: `F_GETPATH`) und Schreiben über frische,
   geprüfte Dateien mit Umbenennen; unter Linux/macOS relativ zum Ordner-Handle. Rest unter Windows: R-8.
3. **Confused Deputy:** zutreffend. Der Angreifer braucht nicht die Rechte von Jarvis, nur Schreibrecht im
   freigegebenen Ordner. Realistische Wege: synchronisierte Ordner (Cloud, Netzlaufwerk), heruntergeladene
   Repositories mit Symlinks, für andere Benutzer beschreibbare Ordner. Deshalb wird nicht mehr dem Pfad vertraut,
   sondern dem geöffneten Handle.
4. **„O_NOFOLLOW ist keine vollständige Lösung“:** zutreffend. Es schützt nur den letzten Pfadteil. Deshalb wird in
   3.0 zusätzlich am Handle geprüft und relativ zum geprüften Ordner gearbeitet.
Auch die Arbeitsordner der Missionen nutzen denselben Schutz. Gegenprobe: Prüfungen am Handle abgeschaltet, vier
Tests wurden rot.

## 9. Abschließender Sicherheits-Check vor dem Release (25.11.2026)

| Angriffsart | Stand in 3.0 |
| --- | --- |
| SQL-Injection | nicht möglich: Project FreeJarvis nutzt keine Datenbank, alles liegt in JSON-Dateien und wird geprüft gelesen |
| Befehls-Einschleusung | alle Programmaufrufe ohne Shell, mit festen Argumentlisten (Programme nur aus der Freigabe, Piper nur unter festem Namen) |
| Code-Ausführung aus Daten | kein `eval`, kein `exec`, kein `pickle`; Plugins nur nach Bestätigung (R-7) |
| Prompt-Injection | fremder Text (Web, Mail, Dateien, Such-Bot) macht die Runde „fremd“, danach jede PC-Aktion nur mit Klick; Tests mit präparierten Inhalten (R-1) |
| HTML-/Skript-Einschleusung (XSS) | strenge CSP ohne Inline-Skripte, Texte nur per textContent, Mustersuche ohne Fund |
| Fremde Webseiten (CSRF, DNS-Rebinding) | Host-, Origin- und Kopfzeilen-Prüfung, Tests |
| Pfad-Tricks, Symlinks, Hardlinks, TOCTOU | Prüfung am geöffneten Handle, Schreiben per Umbenennen (F-04, F-05, R-8) |
| SSRF und Umleitungen | eigenes Netzmodul ohne Proxys und Weiterleitungen, Ziel bei jeder Verbindung geprüft |
| Zip-Tricks bei Plugins und Updates | Pfade, Größen, Anzahl, Dateiarten und Prüfsummen geprüft, bevor etwas verändert wird |
| Server ausbremsen (Plugins) | neu gefunden und behoben: Die Plugin-Liste mit Prüfsummen wird 5 Sekunden gepuffert. Eine nachträgliche Veränderung erkennt Jarvis spätestens nach 5 Sekunden, beim Start sofort |
| Schlüssel-Lecks | Schlüssel in `daten/schluessel.json`, in Antworten maskiert, in Logs geschwärzt, Release-Skript prüft das Paket |

Ergebnis: keine offene Lücke der Schwere „hoch“ oder „mittel“. Restrisiken R-1 bis R-8 wie oben beschrieben.
