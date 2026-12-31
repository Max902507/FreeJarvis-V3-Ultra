"""Startet FreeJarvis eingebettet in der Android-App und prüft den lokalen Webserver."""
import os
import threading
import time
import traceback
from urllib.request import urlopen

_app = None
_server = None


def _protokollieren(data_dir, text):
    try:
        os.makedirs(data_dir, exist_ok=True)
        with open(os.path.join(data_dir, "android-start.log"), "a", encoding="utf-8") as f:
            f.write(text.rstrip() + "\n")
    except Exception:
        pass


def start(project_root, data_dir):
    global _app, _server
    os.environ["JARVIS_DATEN"] = data_dir
    os.makedirs(data_dir, exist_ok=True)
    _protokollieren(data_dir, "JARVIS Android-Start")
    try:
        # Vor App-Import umbiegen, da jarvis.kern.http WEB beim Import übernimmt.
        from jarvis.kern import pfade
        pfade.WEB = os.path.join(project_root, "web")
        if not os.path.isfile(os.path.join(pfade.WEB, "index.html")):
            raise FileNotFoundError("Weboberfläche fehlt: " + os.path.join(pfade.WEB, "index.html"))

        from jarvis.app import App
        _app = App(data_dir, plugins=[])
        _server = _app.server(5050, host="127.0.0.1")
        threading.Thread(target=_server.serve_forever, daemon=True, name="freejarvis-http").start()

        # Nicht nur den Port öffnen: Prüfen, ob die Startseite wirklich ausgeliefert wird.
        url = "http://127.0.0.1:%d/" % _server.port
        letzter_fehler = None
        for _ in range(20):
            try:
                with urlopen(url, timeout=3) as antwort:
                    if antwort.status != 200:
                        raise RuntimeError("Webserver antwortet mit HTTP %s" % antwort.status)
                    if not antwort.read(64):
                        raise RuntimeError("Webserver liefert eine leere Startseite")
                _protokollieren(data_dir, "Webserver bereit: " + url)
                break
            except Exception as e:
                letzter_fehler = e
                time.sleep(0.25)
        else:
            raise RuntimeError("Webserver-Prüfung fehlgeschlagen: %s" % letzter_fehler)

        _app.hintergrund_starten()
        return _server.port
    except Exception:
        _protokollieren(data_dir, traceback.format_exc())
        if _server is not None:
            try:
                _server.server_close()
            except Exception:
                pass
        raise
