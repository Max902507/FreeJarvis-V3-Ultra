# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Start:  python -m jarvis   (oder start.bat / start.sh)

Optionen:
  --port 5050        erster Port, der probiert wird (auch per Umgebungsvariable JARVIS_PORT)
  --daten ORDNER     anderer Datenordner (auch JARVIS_DATEN)
  --kein-browser     Browser nicht automatisch öffnen (auch JARVIS_KEIN_BROWSER=1)
  --uebernehmen ORDNER   Einstellungen und Gedächtnis aus FreeJarvis 2.1 übernehmen (danach beenden)
  --update PAKET.zip     Update einspielen (Daten und Plugins bleiben), danach normal starten

Neustart: Der Aufruf startet Jarvis als Unterprozess und startet ihn neu, wenn er mit Code 3 endet (nach einem Update
oder einer Plugin-Änderung, Knopf „Neu starten“). Das klappt mit start.bat, start.sh, Autostart, systemd und Docker.
"""
import sys

from . import MIN_PYTHON, VERSION

if sys.version_info < MIN_PYTHON:
    sys.exit("Project FreeJarvis braucht Python %d.%d oder neuer." % MIN_PYTHON)

import argparse
import os
import signal
import subprocess
import threading
import webbrowser

from .app import App


def _utf8_terminal():
    # Windows-Terminals nutzen oft eine alte Codepage. Umlaute und Fehlermeldungen sollen trotzdem lesbar sein.
    for strom in (sys.stdout, sys.stderr):
        try:
            strom.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


NEUSTART = 3                    # Rückgabecode „bitte neu starten“


def waechter(argv):
    """Startet den eigentlichen Server als Unterprozess und startet ihn bei Code 3 neu (frischer Python-Prozess,
    damit ein Update oder ein neues Plugin wirklich geladen wird)."""
    env = dict(os.environ, JARVIS_KIND="1")
    args = list(argv)
    kind = {"p": None}

    def weiterreichen(nr, rahmen):
        if kind["p"] and kind["p"].poll() is None:
            kind["p"].terminate()
    for sig in ("SIGTERM", "SIGHUP"):
        if hasattr(signal, sig):
            try:
                signal.signal(getattr(signal, sig), weiterreichen)
            except (ValueError, OSError):
                pass
    while True:
        kind["p"] = subprocess.Popen([sys.executable, "-m", "jarvis"] + args, env=env)
        try:
            rc = kind["p"].wait()
        except KeyboardInterrupt:
            try:
                rc = kind["p"].wait(10)
            except (subprocess.TimeoutExpired, KeyboardInterrupt):
                kind["p"].kill()
                rc = 0
        if rc != NEUSTART:
            return rc
        print("  Jarvis startet neu …")
        if "--kein-browser" not in args:
            args.append("--kein-browser")        # beim Neustart kein zweites Browserfenster


def main(argv=None):
    _utf8_terminal()
    p = argparse.ArgumentParser(prog="jarvis", description="Project FreeJarvis " + VERSION)
    p.add_argument("--port", type=int, default=int(os.environ.get("JARVIS_PORT", "5050")))
    p.add_argument("--daten", default=None)
    p.add_argument("--kein-browser", action="store_true", default=bool(os.environ.get("JARVIS_KEIN_BROWSER")))
    p.add_argument("--uebernehmen", metavar="ORDNER", default=None,
                   help="Einstellungen und Gedächtnis aus einem FreeJarvis-2.1-Ordner übernehmen")
    p.add_argument("--update", metavar="PAKET", default=None,
                   help="Update aus FreeJarvis-x.y.z.zip einspielen (daten/ und plugins/ bleiben erhalten)")
    p.add_argument("--ohne-waechter", action="store_true", help=argparse.SUPPRESS)
    roh = list(sys.argv[1:] if argv is None else argv)
    args = p.parse_args(roh)
    if args.update:
        from .kern import update
        try:
            with open(args.update, "rb") as f:
                b = update.installieren(f.read(), VERSION)
        except (OSError, update.UpdateFehler) as e:
            sys.exit("Update nicht möglich: %s" % e)
        print("Update auf %s installiert. SHA-256 des Pakets: %s" % (b["version"], b["sha256"]))
        print("Sicherung des alten Stands: %s" % b["sicherung"])
        print("Starte Jarvis jetzt neu (start.bat).")
        return
    if not args.uebernehmen and not args.ohne_waechter and os.environ.get("JARVIS_KIND") != "1":
        sys.exit(waechter([a for a in roh]))
    if not 1 <= args.port <= 65535:
        sys.exit("Port muss zwischen 1 und 65535 liegen.")

    app = App(args.daten)
    if args.uebernehmen:
        from .kern import umzug
        try:
            print(umzug.bericht_text(umzug.uebernehmen(app, args.uebernehmen)))
        except umzug.UmzugFehler as e:
            sys.exit("Umzug nicht möglich: %s" % e)
        print("Fertig. Starte Jarvis jetzt normal (start.bat).")
        return
    try:
        srv = app.server(args.port)
    except OSError as e:
        sys.exit(str(e))
    url = "http://localhost:%d/" % srv.port
    heim = None
    try:
        from .module.geraete import heimnetz_starten
        heim = heimnetz_starten(app)
    except OSError as e:
        print("  Heimnetz-Zugang konnte nicht starten: %s" % e)
    print("=" * 60)
    print("  Project FreeJarvis %s · © Max Kröner" % VERSION)
    print("  Oberfläche:   %s" % url)
    print("  Daten:        %s" % app.daten)
    if heim:
        print("  Erreichbar:   dieser PC und das Heimnetz (HTTPS, nur gekoppelte Geräte)")
        for adr in app.heimnetz["adressen"]:
            print("                https://%s:%d/" % (adr, heim.port))
        print("  Koppeln:      am PC unter Einstellungen → Geräte")
    else:
        print("  Erreichbar:   nur von diesem PC")
    print("  Module:       %s" % ", ".join(m["titel"] for m in app.module))
    print("  Beenden:      Strg + C oder Fenster schließen")
    print("=" * 60)
    def neustart():
        app.neustart_angefordert = True
        threading.Timer(0.5, srv.shutdown).start()     # erst die Antwort schicken, dann beenden
    app.neustart = neustart
    app.neustart_angefordert = False
    app.hintergrund_starten()
    if heim:
        threading.Thread(target=heim.serve_forever, daemon=True, name="jarvis-heimnetz").start()
    if not args.kein_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nJarvis beendet.")
    finally:
        srv.server_close()
    if app.neustart_angefordert:
        sys.exit(NEUSTART)
        if heim:
            heim.server_close()


if __name__ == "__main__":
    main()
