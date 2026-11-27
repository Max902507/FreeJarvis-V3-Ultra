# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Dateien in freigegebenen Ordnern sicher lesen und schreiben.

Schutz gegen Symlink-, Hardlink- und Wettlauf-Tricks (TOCTOU, „Confused Deputy“). Grundsatz: Die Prüfung ist Teil
der Operation. Jarvis prüft nicht nur einen Pfad und öffnet ihn danach, sondern prüft die TATSÄCHLICH GEÖFFNETE Datei:
- Lesen: öffnen, dann am Handle prüfen: echter Ort (Windows: GetFinalPathNameByHandle, Linux: /proc/self/fd,
  macOS: F_GETPATH) liegt im freigegebenen Ordner, normale Datei, genau ein Verweis (kein Hardlink). Erst dann lesen.
- Schreiben: Nie in eine bestehende Datei hineinschreiben. Die neue Fassung entsteht als frische Datei (O_EXCL,
  geprüft am Handle) im selben Ordner und ersetzt das Ziel per Umbenennen. Umbenennen ersetzt den Verzeichniseintrag,
  es schreibt nie durch einen Symlink oder Hardlink hindurch. Die Sicherung (.bak) entsteht genauso.
- Unter Linux und macOS laufen alle Schritte relativ zu einem einmal geöffneten und geprüften Ordner-Handle
  (dir_fd, O_NOFOLLOW): Ein nachträglich ausgetauschter Ordner kann nicht mehr untergeschoben werden.
- Unter Windows gibt es dir_fd nicht. Dort wird nach dem Umbenennen geprüft, dass am Ziel wirklich die eben
  geschriebene Datei liegt (Datei-Kennung). Ein Austausch in diesem kurzen Moment wird erkannt und gemeldet, nicht
  verhindert. Das ist das verbleibende Restrisiko (siehe docs/PRUEFBERICHT.md).
"""
import os
import stat
import sys
import uuid

NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
BINAER = getattr(os, "O_BINARY", 0)
CLOEXEC = getattr(os, "O_CLOEXEC", 0)
VERZEICHNIS = getattr(os, "O_DIRECTORY", 0)
MIT_DIRFD = os.open in os.supports_dir_fd and os.rename in os.supports_dir_fd and os.unlink in os.supports_dir_fd
MAX_SICHERUNG = 20_000_000


class DateiFehler(Exception):
    pass


def _norm(p):
    if p.startswith("\\\\?\\UNC\\"):
        p = "\\\\" + p[8:]
    elif p.startswith("\\\\?\\"):
        p = p[4:]
    return os.path.normcase(os.path.realpath(p))


def handle_pfad(fd):
    """Echter Ort einer geöffneten Datei bzw. eines Ordners. None, wenn das System es nicht verrät."""
    try:
        if os.name == "nt":
            import ctypes
            import msvcrt
            h = msvcrt.get_osfhandle(fd)
            puffer = ctypes.create_unicode_buffer(32768)
            n = ctypes.windll.kernel32.GetFinalPathNameByHandleW(ctypes.c_void_p(h), puffer, 32768, 0)
            return puffer.value if 0 < n < 32768 else None
        if sys.platform.startswith("linux"):
            return os.readlink("/proc/self/fd/%d" % fd)
        if sys.platform == "darwin":
            import fcntl
            roh = fcntl.fcntl(fd, 50, b"\0" * 1024)          # F_GETPATH
            return roh.split(b"\0", 1)[0].decode("utf-8", "surrogateescape")
    except (OSError, ValueError, AttributeError):
        return None
    return None


def innerhalb(pfad, wurzeln):
    p = _norm(pfad)
    for w in wurzeln:
        w = _norm(w)
        if p == w or p.startswith(w.rstrip(os.sep) + os.sep):
            return True
    return False


def _handle_pruefen(fd, wurzeln, datei=True):
    """Prüft die geöffnete Datei selbst. Wirft DateiFehler, wenn sie nicht dorthin gehört."""
    st = os.fstat(fd)
    if datei and not stat.S_ISREG(st.st_mode):
        raise DateiFehler("Das ist keine normale Datei. Abgebrochen.")
    if datei and st.st_nlink > 1:
        raise DateiFehler("Die Datei hat mehrere Verweise (Hardlink). Aus Sicherheitsgründen abgebrochen: Sie könnte "
                          "auf eine Datei außerhalb des freigegebenen Ordners zeigen.")
    echt = handle_pfad(fd)
    if echt is not None and not innerhalb(echt, wurzeln):
        raise DateiFehler("Die Datei liegt in Wahrheit außerhalb des freigegebenen Ordners (Verknüpfung). Abgebrochen.")
    return st


def lesen(pfad, wurzeln, grenze):
    """Liest eine Datei im freigegebenen Ordner. Gibt Bytes zurück."""
    try:
        fd = os.open(pfad, os.O_RDONLY | BINAER | NOFOLLOW | CLOEXEC)
    except OSError as e:
        raise DateiFehler("Datei nicht lesbar (%s)." % (e.strerror or e))
    try:
        st = _handle_pruefen(fd, wurzeln)
        if st.st_size > grenze:
            raise DateiFehler("Die Datei ist zu groß.")
        teile, rest = [], grenze + 1
        while rest > 0:
            b = os.read(fd, min(65536, rest))
            if not b:
                break
            teile.append(b)
            rest -= len(b)
        daten = b"".join(teile)
        if len(daten) > grenze:
            raise DateiFehler("Die Datei ist zu groß.")
        return daten
    finally:
        os.close(fd)


class _Ordner(object):
    """Der Zielordner, einmal geöffnet und geprüft (Linux/macOS: Handle für alle weiteren Schritte)."""

    def __init__(self, ordner, wurzeln):
        self.ordner, self.wurzeln, self.fd = ordner, wurzeln, None
        if not innerhalb(ordner, wurzeln):
            raise DateiFehler("Der Ordner liegt außerhalb der Freigabe.")
        if MIT_DIRFD:
            try:
                self.fd = os.open(ordner, os.O_RDONLY | VERZEICHNIS | NOFOLLOW | CLOEXEC)
            except OSError as e:
                raise DateiFehler("Ordner nicht zugänglich (%s)." % (e.strerror or e))
            st = os.fstat(self.fd)
            echt = handle_pfad(self.fd)
            if not stat.S_ISDIR(st.st_mode) or (echt is not None and not innerhalb(echt, wurzeln)):
                os.close(self.fd)
                raise DateiFehler("Der Ordner wurde ausgetauscht. Abgebrochen.")

    def schliessen(self):
        if self.fd is not None:
            os.close(self.fd)

    def pfad(self, name):
        return name if self.fd is not None else os.path.join(self.ordner, name)

    def kw(self):
        return {"dir_fd": self.fd} if self.fd is not None else {}

    def oeffnen(self, name, flags, modus=0o600):
        return os.open(self.pfad(name), flags | BINAER | NOFOLLOW | CLOEXEC, modus, **self.kw())

    def loeschen(self, name):
        try:
            os.unlink(self.pfad(name), **self.kw())
        except OSError:
            pass

    def ersetzen(self, alt, neu):
        if self.fd is not None:
            os.replace(alt, neu, src_dir_fd=self.fd, dst_dir_fd=self.fd)
        else:
            os.replace(self.pfad(alt), self.pfad(neu))

    def neu_schreiben(self, zielname, daten, modus):
        """Frische Datei schreiben, prüfen, dann per Umbenennen an den Zielnamen setzen."""
        tmp = ".jarvis-%s.tmp" % uuid.uuid4().hex[:12]
        fd = self.oeffnen(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            st = _handle_pruefen(fd, self.wurzeln)
            kennung = (st.st_dev, st.st_ino)
            ansicht = memoryview(daten)
            while ansicht:
                n = os.write(fd, ansicht)
                ansicht = ansicht[n:]
            os.fsync(fd)
            if modus is not None and hasattr(os, "fchmod"):
                os.fchmod(fd, stat.S_IMODE(modus) or 0o644)
        except BaseException:
            os.close(fd)
            self.loeschen(tmp)
            raise
        os.close(fd)
        try:
            self.ersetzen(tmp, zielname)
        except OSError as e:
            self.loeschen(tmp)
            raise DateiFehler("Konnte die Datei nicht ersetzen (%s). Ist sie in einem anderen Programm geöffnet?" % (e.strerror or e))
        if self.fd is None:
            # Windows: kein Ordner-Handle. Prüfen, dass am Ziel wirklich die eben geschriebene Datei liegt.
            try:
                nach = os.stat(self.pfad(zielname), follow_symlinks=False)
            except OSError:
                nach = None
            if nach is None or (nach.st_dev, nach.st_ino) != kennung or not innerhalb(self.pfad(zielname), self.wurzeln):
                raise DateiFehler("Der Ordner wurde während des Schreibens verändert. Bitte prüfe den freigegebenen Ordner.")


def schreiben(pfad, daten, wurzeln, sicherung=True):
    """Schreibt daten (Bytes) nach pfad. Gibt True zurück, wenn es die Datei vorher gab (dann liegt die alte Fassung
    als <name>.bak daneben, sofern sicherung=True)."""
    ordner, name = os.path.split(pfad)
    o = _Ordner(ordner, wurzeln)
    try:
        alt, modus = None, None
        try:
            fd = o.oeffnen(name, os.O_RDONLY)
        except FileNotFoundError:
            fd = None
        except OSError as e:
            raise DateiFehler("Datei nicht zugänglich (%s). Ist es eine Verknüpfung?" % (e.strerror or e))
        if fd is not None:
            try:
                st = _handle_pruefen(fd, wurzeln)
                modus = st.st_mode
                if sicherung:
                    if st.st_size > MAX_SICHERUNG:
                        raise DateiFehler("Die Datei ist zu groß für eine Sicherung.")
                    teile = []
                    while True:
                        b = os.read(fd, 65536)
                        if not b:
                            break
                        teile.append(b)
                    alt = b"".join(teile)
            finally:
                os.close(fd)
        if alt is not None:
            o.neu_schreiben(name + ".bak", alt, modus)        # ersetzt auch einen untergeschobenen .bak-Symlink, statt hineinzuschreiben
        o.neu_schreiben(name, daten, modus)
        return modus is not None
    finally:
        o.schliessen()
