/* Project FreeJarvis · Oberfläche „Genom“. © Max Kröner
   Eine leuchtende, räumliche Doppelhelix im Stil einer Kinografik: Jeder Strang ist ein Seil aus vielen feinen
   Lichtfasern (Cyan und Violett) über einem weichen Volumen-Leuchten. Zwischen den Strängen liegen feine Basenpaare
   mit Lichtknoten. Ein Abtaststrahl wandert die Helix entlang und liest sie aus. Gläserne Moleküle mit hellem Rand
   schweben in der Tiefe (weiter hinten = weicher, wie bei Tiefenschärfe), dazu Staub und Funken auf den Strängen.
   Ein schlankes HUD-Etikett zeigt den Zustand.
   Bereit: ruhiges Drehen. Denken: schnellerer Abtaststrahl, Funken jagen die Stränge entlang. Sprechen: die Fasern
   leuchten mit der Stimme. Zuhören: die Moleküle pulsieren mit dem Mikrofon.
   Nur die Szene: zeichnet über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, TAU = Math.PI * 2;
  const glow = (c, spr, x, y, g, a) => { J.glowAt(c, spr, x, y, g, a); c.globalAlpha = 1; };
  let cx = 0, cy = 0, R = 200;
  const N = 150, FASERN = 12;
  const CYAN = [80, 220, 255], VIOLETT = [170, 140, 255], WEISS = [235, 248, 255], AMBER = [255, 196, 120];
  const rgba = (c, a) => "rgba(" + (c[0] | 0) + "," + (c[1] | 0) + "," + (c[2] | 0) + "," + a + ")";
  const mix = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
  const ZUSTAND = { idle: "BEREIT", listening: "HÖRT ZU", thinking: "ANALYSIERT", speaking: "ANTWORTET" };
  const fasern = [], staub = [], molekuele = [], funken = [];
  const glas = {};

  // Gläserne Kugel: dunkler, durchscheinender Kern, heller Rand (Fresnel), weicher Glanzpunkt, inneres Leuchten
  function glasKugel(c) {
    const k = c.join(","); if (glas[k]) return glas[k];
    const b = document.createElement("canvas"); b.width = b.height = 128; const x = b.getContext("2d");
    let g = x.createRadialGradient(64, 64, 0, 64, 64, 62);
    g.addColorStop(0, rgba(c, 0.10)); g.addColorStop(0.62, rgba(c, 0.06)); g.addColorStop(0.86, rgba(mix(c, WEISS, 0.3), 0.45));
    g.addColorStop(0.96, rgba(mix(c, WEISS, 0.7), 0.9)); g.addColorStop(1, rgba(c, 0));
    x.fillStyle = g; x.beginPath(); x.arc(64, 64, 62, 0, TAU); x.fill();
    g = x.createRadialGradient(64, 78, 0, 64, 70, 40);                 // inneres Leuchten (wie Licht im Glas)
    g.addColorStop(0, rgba(mix(c, WEISS, 0.4), 0.35)); g.addColorStop(1, rgba(c, 0));
    x.fillStyle = g; x.beginPath(); x.arc(64, 64, 58, 0, TAU); x.fill();
    g = x.createRadialGradient(44, 38, 0, 44, 38, 26);                 // Glanzpunkt oben links
    g.addColorStop(0, "rgba(255,255,255,0.85)"); g.addColorStop(0.35, "rgba(255,255,255,0.25)"); g.addColorStop(1, "rgba(255,255,255,0)");
    x.fillStyle = g; x.beginPath(); x.ellipse(44, 38, 26, 16, -0.6, 0, TAU); x.fill();
    return (glas[k] = b);
  }

  J.registerTheme({
    id: "genom", maus: "abstossen",
    init() {
      for (let s = 0; s < 2; s++) for (let f = 0; f < FASERN; f++)
        fasern.push({ s, f, ph: f / FASERN * TAU, d: 0.045 + Math.random() * 0.05, w: 0.6 + Math.random() * 0.9, a: 0.35 + Math.random() * 0.5, dreh: 5 + Math.random() * 4 });
      for (let i = 0; i < 260; i++) staub.push({ p: [(Math.random() - 0.5) * 6, (Math.random() - 0.5) * 4, (Math.random() - 0.5) * 4], s: Math.random(), ph: Math.random() * TAU });
      const farben = [CYAN, VIOLETT, WEISS, CYAN, VIOLETT, AMBER];
      for (let i = 0; i < 16; i++) {
        const a = Math.random() * TAU, d = 0.9 + Math.random() * 1.4;
        molekuele.push({ p: [Math.cos(a) * d, (Math.random() - 0.5) * 2.8, Math.sin(a) * d], s: 0.05 + Math.random() * Math.random() * 0.14,
          c: farben[i % farben.length], ph: Math.random() * TAU, faden: Math.random() < 0.45, u: Math.random() });
      }
      for (let i = 0; i < 40; i++) funken.push({ s: i % 2, u: Math.random(), v: 0.04 + Math.random() * 0.08, k: Math.random() });
    },
    resize(w, h) { cx = w / 2; cy = h * 0.48; R = Math.min(w * 0.19, h * 0.26); J.orbit = { x: cx, y: cy, r: R * 1.35 }; },
    draw(ctx, w, h, S) {
      const t = S.t, lv = S.level, denk = S.think, mic = S.mic * S.listen;
      const energie = Math.min(1, lv * 0.9 + denk * 0.5 + S.pulse * 0.4);
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      // Hintergrund: tiefes Blau mit zwei weichen Nebeln
      const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(w, h) * 0.85);
      bg.addColorStop(0, "#0a1a2c"); bg.addColorStop(0.45, "#050d19"); bg.addColorStop(1, "#01040a");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      ctx.globalCompositeOperation = "lighter";
      glow(ctx, J.sprite(40, 140, 220), cx - R * 1.4, cy - R * 0.8, R * 5, 0.10);
      glow(ctx, J.sprite(120, 80, 220), cx + R * 1.6, cy + R * 0.9, R * 5, 0.08);

      const m = J.maus, drehung = t * (0.22 + denk * 0.35);
      const neigung = -0.5 + m.an * ((m.sx - cx) / w) * 0.35, kipp = 0.3 + m.an * ((m.sy - cy) / h) * 0.35;
      const cn = Math.cos(neigung), sn = Math.sin(neigung), ck = Math.cos(kipp), sk = Math.sin(kipp);
      const proj = (x, y, z) => {
        const y1 = y * ck - z * sk, z1 = y * sk + z * ck;
        const k = 3.8 / (3.8 - z1 * 0.5);
        return [cx + (x * cn - y1 * sn) * R * k, cy + (x * sn + y1 * cn) * R * k, z1, k];
      };
      const LAENGE = 3.3, RADIUS = 0.5, WINDUNGEN = 1.8;
      const achse = (s, u) => {
        const a = u * WINDUNGEN * TAU + drehung + s * Math.PI;
        return [Math.cos(a) * RADIUS, (u - 0.5) * LAENGE, Math.sin(a) * RADIUS, a];
      };
      const scan = (t * (0.07 + denk * 0.18)) % 1.2 - 0.1;      // Abtaststrahl entlang der Helix
      const scanNah = (u) => Math.exp(-((u - scan) ** 2) / 0.003);

      // Staub in der Tiefe (Parallaxe)
      const spStaub = J.sprite(180, 220, 255, true);
      for (const d of staub) {
        const q = proj(d.p[0] * Math.cos(drehung * 0.15) - d.p[2] * Math.sin(drehung * 0.15), d.p[1], d.p[0] * Math.sin(drehung * 0.15) + d.p[2] * Math.cos(drehung * 0.15));
        glow(ctx, spStaub, q[0], q[1], (1.2 + d.s * 2) * q[3], (0.12 + 0.18 * Math.sin(t * (0.5 + d.s) + d.ph) ** 2) * Math.max(0.2, 0.6 + q[2] * 0.3));
      }

      // Volumen-Leuchten unter jedem Strang (breite, weiche Linie)
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      for (let s = 0; s < 2; s++) {
        const p = new Path2D();
        for (let i = 0; i <= 60; i++) { const A = achse(s, i / 60), q = proj(A[0], A[1], A[2]); i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1]); }
        const c = s ? VIOLETT : CYAN;
        for (const [bw, al] of [[R * 0.32, 0.035], [R * 0.16, 0.06], [R * 0.06, 0.09]]) { ctx.strokeStyle = rgba(c, al * (1 + energie)); ctx.lineWidth = bw; ctx.stroke(p); }
      }

      // Basenpaare: feine Lichtbrücken mit Knoten an den Enden, hinten zuerst
      const paare = [];
      for (let i = 2; i < N; i += 4) {
        const u = i / N, A = achse(0, u), B = achse(1, u), qa = proj(A[0], A[1], A[2]), qb = proj(B[0], B[1], B[2]);
        paare.push({ u, qa, qb, z: (qa[2] + qb[2]) / 2 });
      }
      paare.sort((a, b) => a.z - b.z);
      const spKnoten = J.sprite(220, 245, 255, true);
      for (const p of paare) {
        const tiefe = Math.max(0, Math.min(1, (p.z + 0.6) / 1.2)), hell = 0.18 + 0.5 * tiefe + scanNah(p.u) * 0.8;
        const g = ctx.createLinearGradient(p.qa[0], p.qa[1], p.qb[0], p.qb[1]);
        g.addColorStop(0, rgba(CYAN, hell)); g.addColorStop(0.5, rgba(WEISS, hell * 0.35)); g.addColorStop(1, rgba(VIOLETT, hell));
        ctx.strokeStyle = g; ctx.lineWidth = (0.8 + tiefe * 1.2) * p.qa[3];
        ctx.beginPath(); ctx.moveTo(p.qa[0], p.qa[1]); ctx.lineTo(p.qb[0], p.qb[1]); ctx.stroke();
        glow(ctx, spKnoten, p.qa[0], p.qa[1], (3 + tiefe * 4) * p.qa[3], hell);
        glow(ctx, spKnoten, p.qb[0], p.qb[1], (3 + tiefe * 4) * p.qb[3], hell);
      }

      // Lichtfasern: jedes Seil aus zwölf Fasern, die sich um die Strangmitte winden. Vorne hell, hinten zart.
      const hellFaser = 0.75 + lv * 0.7 + denk * 0.2;
      for (const F of fasern) {
        const vorn = new Path2D(), hinten = new Path2D();
        let alt = null, altVorn = null;
        for (let i = 0; i <= N; i++) {
          const u = i / N, A = achse(F.s, u), off = F.ph + u * F.dreh * TAU + t * 0.4;
          const r = F.d * (1 + 0.25 * Math.sin(u * 30 + F.ph)) * (1 + lv * 0.25);
          // Versatz im Querschnitt des Strangs: radial (zur Achse hin/weg) und entlang der Achse
          const x = A[0] + Math.cos(A[3]) * Math.cos(off) * r, z = A[2] + Math.sin(A[3]) * Math.cos(off) * r, y = A[1] + Math.sin(off) * r;
          const q = proj(x, y, z), istVorn = q[2] > -0.05;
          const pfad = istVorn ? vorn : hinten;
          if (alt && istVorn === altVorn) pfad.lineTo(q[0], q[1]); else pfad.moveTo(q[0], q[1]);
          alt = q; altVorn = istVorn;
        }
        const c = F.s ? mix(VIOLETT, WEISS, F.f % 4 === 0 ? 0.5 : 0) : mix(CYAN, WEISS, F.f % 4 === 0 ? 0.5 : 0);
        ctx.strokeStyle = rgba(c, F.a * 0.22 * hellFaser); ctx.lineWidth = F.w * 0.8; ctx.stroke(hinten);
        ctx.strokeStyle = rgba(c, Math.min(1, F.a * 0.7 * hellFaser)); ctx.lineWidth = F.w * 1.3; ctx.stroke(vorn);
      }

      // Abtaststrahl: heller Ring um die Helix an der Leseposition
      if (scan > 0 && scan < 1) {
        const A = achse(0, scan), B = achse(1, scan), qa = proj(A[0], A[1], A[2]), qb = proj(B[0], B[1], B[2]);
        const mx = (qa[0] + qb[0]) / 2, my = (qa[1] + qb[1]) / 2, rr = Math.hypot(qa[0] - qb[0], qa[1] - qb[1]) / 2;
        ctx.save(); ctx.translate(mx, my); ctx.rotate(Math.atan2(qb[1] - qa[1], qb[0] - qa[0]));
        ctx.strokeStyle = rgba(WEISS, 0.5); ctx.lineWidth = 1.2; ctx.beginPath(); ctx.ellipse(0, 0, rr * 1.25, rr * 0.35, 0, 0, TAU); ctx.stroke();
        ctx.strokeStyle = rgba(CYAN, 0.18); ctx.lineWidth = 8; ctx.stroke();
        ctx.restore();
        glow(ctx, J.sprite(200, 240, 255), mx, my, rr * 3, 0.35);
      }

      // Funken jagen die Stränge entlang
      const spFunke = J.sprite(235, 250, 255, true);
      const zahl = Math.round(funken.length * (0.35 + denk * 0.65 + lv * 0.3));
      for (let i = 0; i < Math.min(zahl, funken.length); i++) {
        const f = funken[i];
        f.u = (f.u + f.v * S.dt * (1 + denk * 3)) % 1;
        const A = achse(f.s, f.u), q = proj(A[0], A[1], A[2]);
        glow(ctx, J.sprite(f.s ? 190 : 120, f.s ? 160 : 230, 255), q[0], q[1], 22 * q[3], 0.35);
        glow(ctx, spFunke, q[0], q[1], (4 + f.k * 3) * q[3], 0.95);
      }

      // Gläserne Moleküle (weiter hinten = weicher und größer, wie Tiefenschärfe), mit feinen Lichtfäden zur Helix
      const liste = molekuele.map((mo) => {
        const a = drehung * 0.18 + mo.ph * 0.1;
        const p = [mo.p[0] + Math.sin(t * 0.25 + mo.ph) * 0.07 * (1 + denk), mo.p[1] + Math.cos(t * 0.2 + mo.ph) * 0.05, mo.p[2]];
        const q = proj(p[0] * Math.cos(a) - p[2] * Math.sin(a), p[1], p[0] * Math.sin(a) + p[2] * Math.cos(a));
        return { mo, q };
      }).sort((a, b) => a.q[2] - b.q[2]);
      let etikett = null;
      for (const { mo, q } of liste) {
        const tiefe = Math.max(0, Math.min(1, (q[2] + 0.8) / 1.6));
        const puls = 1 + mic * 0.3 * Math.sin(t * 8 + mo.ph) + lv * 0.08;
        const r = mo.s * R * q[3] * puls;
        if (mo.faden) {
          const A = achse(mo.u > 0.5 ? 1 : 0, mo.u), qa = proj(A[0], A[1], A[2]);
          ctx.strokeStyle = rgba(mo.c, 0.12 + 0.2 * tiefe); ctx.lineWidth = 1;
          ctx.beginPath(); ctx.moveTo(q[0], q[1]);
          ctx.quadraticCurveTo((q[0] + qa[0]) / 2 + 30 * Math.sin(t * 0.5 + mo.ph), (q[1] + qa[1]) / 2 - 30, qa[0], qa[1]); ctx.stroke();
        }
        const weich = 1 + (1 - tiefe) * 1.4;                 // Unschärfe: Halo statt scharfer Kugel
        glow(ctx, J.sprite(mo.c[0], mo.c[1], mo.c[2]), q[0], q[1], r * 4.5 * weich, (0.10 + 0.12 * tiefe) * (1 + energie * 0.5));
        ctx.globalCompositeOperation = "source-over";
        ctx.globalAlpha = 0.25 + 0.75 * tiefe;
        ctx.drawImage(glasKugel(mo.c), q[0] - r, q[1] - r, r * 2, r * 2);
        ctx.globalAlpha = 1; ctx.globalCompositeOperation = "lighter";
        if (tiefe > 0.6 && q[0] > cx + R * 0.3 && (!etikett || r > etikett.r)) etikett = { q, r, mo };
      }

      // HUD-Etikett: dünne Eckklammern, Zustand, kleine Pegelleiste
      ctx.globalCompositeOperation = "source-over";
      if (etikett) {
        const { q, r } = etikett, bx = Math.min(w - 210, q[0] + r + 46), by = q[1] - r - 46, bw = 176, bh = 50;
        ctx.strokeStyle = rgba(WEISS, 0.45); ctx.lineWidth = 1;
        ctx.beginPath(); ctx.moveTo(q[0] + r * 0.7, q[1] - r * 0.7); ctx.lineTo(bx - 8, by + bh / 2); ctx.lineTo(bx, by + bh / 2); ctx.stroke();
        ctx.fillStyle = "rgba(4,12,24,0.55)"; ctx.fillRect(bx, by, bw, bh);
        ctx.strokeStyle = rgba(CYAN, 0.8); ctx.lineWidth = 1.2;
        for (const [x0, y0, dx, dy] of [[bx, by, 1, 1], [bx + bw, by, -1, 1], [bx, by + bh, 1, -1], [bx + bw, by + bh, -1, -1]]) {
          ctx.beginPath(); ctx.moveTo(x0 + dx * 10, y0); ctx.lineTo(x0, y0); ctx.lineTo(x0, y0 + dy * 10); ctx.stroke();
        }
        ctx.fillStyle = rgba(WEISS, 0.92); ctx.font = "600 11px Consolas, 'Cascadia Code', monospace"; ctx.textBaseline = "top";
        ctx.fillText("SEQUENZ · " + (ZUSTAND[J.state] || "BEREIT"), bx + 12, by + 10);
        ctx.fillStyle = rgba(CYAN, 0.25); ctx.fillRect(bx + 12, by + 30, bw - 24, 3);
        ctx.fillStyle = rgba(CYAN, 0.95); ctx.fillRect(bx + 12, by + 30, (bw - 24) * Math.max(0.05, Math.min(1, scan)), 3);
        ctx.fillStyle = rgba(WEISS, 0.55); ctx.font = "10px Consolas, monospace";
        ctx.fillText(Math.round(Math.max(0, Math.min(1, scan)) * 100) + " %", bx + bw - 40, by + 36);
      }
      ctx.globalAlpha = 1;
    }
  });
})();
