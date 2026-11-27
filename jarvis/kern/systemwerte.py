# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Echte Werte des Rechners: CPU, Arbeitsspeicher, Festplatte, Laufzeit. Ohne Zusatzpakete
(Windows über ctypes, Linux über /proc, macOS soweit möglich)."""
import os
import shutil
import sys
import threading
import time

_CPU = {"vorher": None, "zeit": 0.0, "wert": None}
_SPERRE = threading.Lock()


def _cpu_probe():
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class FT(ctypes.Structure):
                _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]
            i, k, u = FT(), FT(), FT()
            if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u)):
                return None

            def f(x):
                return (x.hi << 32) | x.lo
            return f(i), f(k) + f(u)
        if sys.platform == "darwin":
            return None
        with open("/proc/stat") as fh:
            v = [int(x) for x in fh.readline().split()[1:]]
        return v[3] + (v[4] if len(v) > 4 else 0), sum(v[:8])
    except Exception:
        return None


def cpu_prozent():
    with _SPERRE:
        jetzt = time.time()
        if _CPU["vorher"] and jetzt - _CPU["zeit"] < 0.6 and _CPU["wert"] is not None:
            return _CPU["wert"]
        a = _CPU["vorher"] if (_CPU["vorher"] and jetzt - _CPU["zeit"] < 20) else None
        if a is None:
            a = _cpu_probe()
            if a is None:
                return None
            time.sleep(0.3)
        b = _cpu_probe()
        if b is None:
            return None
        di, dt = b[0] - a[0], b[1] - a[1]
        _CPU["vorher"], _CPU["zeit"] = b, time.time()
        if dt > 0:
            _CPU["wert"] = max(0.0, min(100.0, 100.0 * (1 - di / dt)))
        return _CPU["wert"]


def ram_gb():
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return m.ullTotalPhys / 2 ** 30, m.ullAvailPhys / 2 ** 30
            return None
        mi = {}
        with open("/proc/meminfo") as f:
            for zeile in f:
                k, v = zeile.split(":", 1)
                mi[k] = int(v.split()[0])
        return mi["MemTotal"] / 1048576, mi.get("MemAvailable", mi.get("MemFree", 0)) / 1048576
    except Exception:
        return None


def laufzeit_s():
    try:
        if os.name == "nt":
            import ctypes
            k = ctypes.windll.kernel32
            k.GetTickCount64.restype = ctypes.c_ulonglong
            return k.GetTickCount64() / 1000.0
        with open("/proc/uptime") as f:
            return float(f.read().split()[0])
    except Exception:
        return None


def dauer(sek):
    sek = int(sek)
    d, h, m = sek // 86400, sek % 86400 // 3600, sek % 3600 // 60
    if d:
        return "%d Tag%s %d Std" % (d, "e" if d > 1 else "", h)
    if h:
        return "%d Std %d Min" % (h, m)
    return "%d Min" % m


def messen(pfad="."):
    w = {"kerne": os.cpu_count()}
    c = cpu_prozent()
    w["cpu"] = None if c is None else round(c)
    r = ram_gb()
    if r and r[0]:
        w["ram"] = round(100 * (r[0] - r[1]) / r[0])
        w["ram_belegt"], w["ram_gesamt"] = round(r[0] - r[1], 1), round(r[0], 1)
    else:
        w["ram"] = w["ram_belegt"] = w["ram_gesamt"] = None
    try:
        du = shutil.disk_usage(pfad)
        w["platte"] = round(100 * (du.total - du.free) / du.total)
        w["platte_frei"] = round(du.free / 1e9)
    except OSError:
        w["platte"] = w["platte_frei"] = None
    up = laufzeit_s()
    w["laufzeit"] = None if up is None else dauer(up)
    warn = []
    if w["cpu"] is not None and w["cpu"] >= 85:
        warn.append("CPU %d Prozent" % w["cpu"])
    if w["ram"] is not None and w["ram"] >= 90:
        warn.append("Arbeitsspeicher %d Prozent" % w["ram"])
    if w["platte"] is not None and w["platte"] >= 95:
        warn.append("Festplatte %d Prozent" % w["platte"])
    w["auffaellig"] = warn
    return w


def satz(w):
    def p(v, einheit):
        return "nicht messbar" if v is None else "%s%s" % (v, einheit)
    return ("System jetzt: CPU %s, Arbeitsspeicher %s, Festplatte %s, Rechner läuft seit %s. Auffällig: %s."
            % (p(w["cpu"], " Prozent"), p(w["ram"], " Prozent"), p(w["platte"], " Prozent belegt"),
               p(w["laufzeit"], ""), ", ".join(w["auffaellig"]) if w["auffaellig"] else "nichts"))
