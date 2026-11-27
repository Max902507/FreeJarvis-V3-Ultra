# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""QR-Code für die Kopplung (Byte-Modus, Fehlerkorrektur M, Version 1–6, also bis 106 Zeichen). Ohne Pakete.

Nach ISO/IEC 18004, aufgebaut wie die bekannte Referenz von Project Nayuki: Daten + Reed-Solomon-Korrektur,
Muster (Ecken, Takt, Ausrichtung), Datenbits im Zickzack, beste von 8 Masken, Formatinformation.
Ergebnis: Liste von Zeilen aus "0"/"1" (1 = dunkel). Gezeichnet wird im Browser (Canvas), mit Ruhezone.
"""

# Version: (Korrekturwörter je Block, [Datenwörter je Block …]) für Stufe M
BLOECKE = {1: (10, [16]), 2: (16, [28]), 3: (26, [44]), 4: (18, [32, 32]), 5: (24, [43, 43]), 6: (16, [27, 27, 27, 27])}
AUSRICHTUNG = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34]}
REST_BITS = {1: 0, 2: 7, 3: 7, 4: 7, 5: 7, 6: 7}
STUFE_M = 0          # Formatbits der Stufe M

# ---------------------------------------------------------------------- Reed-Solomon über GF(256)
_EXP, _LOG = [0] * 512, [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _mal(a, b):
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def _generator(n):
    g = [1]
    for i in range(n):
        neu = [0] * (len(g) + 1)
        for j, k in enumerate(g):
            neu[j] ^= k
            neu[j + 1] ^= _mal(k, _EXP[i])
        g = neu
    return g


def reed_solomon(daten, n):
    g = _generator(n)
    rest = list(daten) + [0] * n
    for i in range(len(daten)):
        f = rest[i]
        if f:
            for j in range(1, len(g)):
                rest[i + j] ^= _mal(g[j], f)
    return rest[len(daten):]


# ---------------------------------------------------------------------- Kodieren

def _bits_zu_woertern(text, version):
    ec, bloecke = BLOECKE[version]
    kapazitaet = sum(bloecke)
    roh = text.encode("utf-8")
    bits = [0, 1, 0, 0] + [(len(roh) >> i) & 1 for i in range(7, -1, -1)]
    for b in roh:
        bits += [(b >> i) & 1 for i in range(7, -1, -1)]
    bits += [0] * min(4, kapazitaet * 8 - len(bits))
    bits += [0] * (-len(bits) % 8)
    woerter = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    fuell = (0xEC, 0x11)
    while len(woerter) < kapazitaet:
        woerter.append(fuell[(len(woerter) - len(bits) // 8) % 2])
    # Blöcke bilden, Korrektur je Block, verschränken
    teile, pos = [], 0
    for n in bloecke:
        teile.append(woerter[pos:pos + n])
        pos += n
    korr = [reed_solomon(t, ec) for t in teile]
    out = []
    for i in range(max(bloecke)):
        out += [t[i] for t in teile if i < len(t)]
    for i in range(ec):
        out += [k[i] for k in korr]
    return out


def _version_fuer(text):
    n = len(text.encode("utf-8"))
    for v in range(1, 7):
        if n <= sum(BLOECKE[v][1]) - 2:
            return v
    raise ValueError("Text zu lang für den QR-Code (höchstens 106 Bytes).")


def _format_bits(maske):
    daten = STUFE_M << 3 | maske
    rest = daten
    for _ in range(10):
        rest = (rest << 1) ^ ((rest >> 9) * 0x537)
    return (daten << 10 | rest) ^ 0x5412


MASKEN = (
    lambda x, y: (x + y) % 2 == 0, lambda x, y: y % 2 == 0, lambda x, y: x % 3 == 0, lambda x, y: (x + y) % 3 == 0,
    lambda x, y: (x // 3 + y // 2) % 2 == 0, lambda x, y: x * y % 2 + x * y % 3 == 0,
    lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0, lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0,
)


class _Feld(object):
    def __init__(self, version):
        self.v, self.n = version, 4 * version + 17
        self.m = [[False] * self.n for _ in range(self.n)]
        self.fest = [[False] * self.n for _ in range(self.n)]

    def setzen(self, x, y, dunkel):
        self.m[y][x] = dunkel
        self.fest[y][x] = True

    def muster(self):
        n = self.n
        for i in range(n):
            self.setzen(6, i, i % 2 == 0)
            self.setzen(i, 6, i % 2 == 0)
        for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    x, y = cx + dx, cy + dy
                    if 0 <= x < n and 0 <= y < n:
                        self.setzen(x, y, max(abs(dx), abs(dy)) not in (2, 4))
        pos = AUSRICHTUNG[self.v]
        for i, a in enumerate(pos):
            for j, b in enumerate(pos):
                if (i == 0 and j == 0) or (i == 0 and j == len(pos) - 1) or (i == len(pos) - 1 and j == 0):
                    continue
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        self.setzen(a + dx, b + dy, max(abs(dx), abs(dy)) != 1)
        self.format(0)

    def format(self, maske):
        n, bits = self.n, _format_bits(maske)
        b = lambda i: (bits >> i) & 1 == 1   # noqa: E731
        for i in range(6):
            self.setzen(8, i, b(i))
        self.setzen(8, 7, b(6))
        self.setzen(8, 8, b(7))
        self.setzen(7, 8, b(8))
        for i in range(9, 15):
            self.setzen(14 - i, 8, b(i))
        for i in range(8):
            self.setzen(n - 1 - i, 8, b(i))
        for i in range(8, 15):
            self.setzen(8, n - 15 + i, b(i))
        self.setzen(8, n - 8, True)          # immer dunkel

    def daten(self, woerter):
        n, i, gesamt = self.n, 0, len(woerter) * 8
        rechts = n - 1
        while rechts >= 1:
            if rechts == 6:
                rechts = 5
            for vert in range(n):
                for j in range(2):
                    x = rechts - j
                    y = n - 1 - vert if ((rechts + 1) & 2) == 0 else vert
                    if not self.fest[y][x] and i < gesamt:
                        self.m[y][x] = (woerter[i >> 3] >> (7 - (i & 7))) & 1 == 1
                        i += 1
            rechts -= 2

    def maskieren(self, maske):
        f = MASKEN[maske]
        for y in range(self.n):
            for x in range(self.n):
                if not self.fest[y][x] and f(x, y):
                    self.m[y][x] = not self.m[y][x]

    def strafe(self):
        n, m, s = self.n, self.m, 0
        for zeilen in (m, [list(c) for c in zip(*m)]):
            for z in zeilen:
                lauf, farbe = 0, None
                for v in z:
                    if v == farbe:
                        lauf += 1
                    else:
                        if lauf >= 5:
                            s += lauf - 2
                        farbe, lauf = v, 1
                if lauf >= 5:
                    s += lauf - 2
                txt = "".join("1" if v else "0" for v in z)
                s += 40 * (txt.count("10111010000") + txt.count("00001011101"))
        for y in range(n - 1):
            for x in range(n - 1):
                if m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]:
                    s += 3
        dunkel = sum(v for z in m for v in z)
        s += 10 * (abs(dunkel * 20 - n * n * 10) // (n * n))
        return s


def kodieren(text):
    v = _version_fuer(text)
    woerter = _bits_zu_woertern(text, v)
    beste, beste_strafe = None, None
    for maske in range(8):
        f = _Feld(v)
        f.muster()
        f.daten(woerter)
        f.maskieren(maske)
        f.format(maske)
        s = f.strafe()
        if beste is None or s < beste_strafe:
            beste, beste_strafe = f, s
    return ["".join("1" if v else "0" for v in z) for z in beste.m]
