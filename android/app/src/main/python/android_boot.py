"""Startet FreeJarvis eingebettet in der Android-App."""
import os
import threading

_app = None
_server = None

def start(project_root, data_dir):
    global _app, _server
    os.environ["JARVIS_DATEN"] = data_dir
    os.makedirs(data_dir, exist_ok=True)
    # Vor App-Import umbiegen, da jarvis.kern.http WEB beim Import übernimmt.
    from jarvis.kern import pfade
    pfade.WEB = os.path.join(project_root, "web")
    from jarvis.app import App
    _app = App(data_dir)
    _server = _app.server(5050, host="127.0.0.1")
    _app.hintergrund_starten()
    threading.Thread(target=_server.serve_forever, daemon=True, name="freejarvis-http").start()
    return _server.port
