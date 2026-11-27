/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Oberfläche „Synapse“ (neu gestaltet für 3.0).
   Ein räumliches Nervennetz: Zellkörper mit leuchtendem Kern, geschwungene Bahnen zu den Nachbarn, Impulse mit
   Leuchtspur. Nahe Zellen sind scharf, ferne weich (Tiefenschärfe). Denken = Gewitter aus Impulsen, Sprechen =
   Impulswellen aus dem Zentrum, Zuhören = das Netz zieht sich mit der Stimme zusammen.
   Nur die Szene; läuft über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, TAU = Math.PI * 2, rnd = Math.random;
  let cx = 0, cy = 0, R = 200, rot = 0, nick = 0, blo = null, bc = null;
  const ZELLEN = [], BAHNEN = [], IMPULSE = [], STAUB = [];

  function bloom(ctx, a) {
    const c = ctx.canvas, T = ctx.getTransform(), bw = Math.max(1, c.width >> 2), bh = Math.max(1, c.height >> 2);
    if (blo.width !== bw || blo.height !== bh) { blo.width = bw; blo.height = bh; }
    bc.globalCompositeOperation = "copy"; bc.drawImage(c, 0, 0, bw, bh);
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = a;
    ctx.drawImage(blo, 0, 0, c.width, c.height); ctx.setTransform(T); ctx.globalAlpha = 1;
  }
  function impuls(bi, rueck) { if (IMPULSE.length < 160) IMPULSE.push({ b: bi, p: 0, v: 0.5 + rnd() * 0.7, rueck: !!rueck }); }

  J.registerTheme({
    id: "synapse", maus: "anziehen",
    init(J) {
      J.titel = (J.settings.name || "Jarvis").toUpperCase() + " · Synapse";
      blo = document.createElement("canvas"); bc = blo.getContext("2d");
      // Zellen in einer abgeflachten Kugel, dichter zur Mitte
      ZELLEN.push({ x: 0, y: 0, z: 0, s: 2.2, ph: 0, feuer: 0, zentrum: true });
      for (let i = 0; i < 150; i++) {
        const u = rnd() * TAU, v = Math.acos(2 * rnd() - 1), r = 0.2 + Math.pow(rnd(), 0.7) * 0.85;
        ZELLEN.push({ x: Math.sin(v) * Math.cos(u) * r * 1.15, y: Math.cos(v) * r * 0.8, z: Math.sin(v) * Math.sin(u) * r, s: 0.6 + rnd() * rnd() * 1.6, ph: rnd() * TAU, feuer: 0 });
      }
      // Bahnen: jede Zelle zu ihren zwei bis drei nächsten Nachbarn, dazu Speichen vom Zentrum
      const schon = new Set();
      ZELLEN.forEach((a, i) => {
        const nb = ZELLEN.map((b, j) => [j, (a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2]).filter((e) => e[0] !== i).sort((p, q) => p[1] - q[1]);
        const n = i === 0 ? 9 : 2 + (rnd() < 0.4 ? 1 : 0);
        for (let k = 0; k < n; k++) {
          const j = nb[k][0], key = Math.min(i, j) + "-" + Math.max(i, j); if (schon.has(key)) continue; schon.add(key);
          const b = ZELLEN[j];
          // Kontrollpunkt leicht seitlich: geschwungene Dendriten
          const L = Math.sqrt(nb[k][1]) * 0.35;
          const mx = (a.x + b.x) / 2 + (rnd() - 0.5) * L, my = (a.y + b.y) / 2 + (rnd() - 0.5) * L, mz = (a.z + b.z) / 2 + (rnd() - 0.5) * L;
          BAHNEN.push({ a: i, b: j, m: [mx, my, mz] });
        }
      });
      for (let i = 0; i < 160; i++) STAUB.push({ x: (rnd() - 0.5) * 4, y: (rnd() - 0.5) * 2.6, z: (rnd() - 0.5) * 3, s: rnd(), ph: rnd() * TAU });
    },
    resize(w, h) { cx = w / 2; cy = h * 0.46; R = Math.min(w * 0.28, h * 0.34); J.orbit = { x: cx, y: cy, r: R * 1.1 }; },
    draw(ctx, w, h, S) {
      const t = S.t, sp = J.sprite;
      rot += S.dt * (0.07 + S.think * 0.25 + S.speak * 0.05);
      nick = 0.25 + Math.sin(t * 0.13) * 0.12;
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(w, h) * 0.8);
      bg.addColorStop(0, "#082028"); bg.addColorStop(0.4, "#041015"); bg.addColorStop(1, "#010406");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      ctx.globalCompositeOperation = "lighter";

      const zus = 1 - S.listen * S.mic * 0.18, br = R * zus * (1 + S.pulse * 0.03 + S.level * 0.04);
      const cr = Math.cos(rot), sr = Math.sin(rot), cn = Math.cos(nick), sn = Math.sin(nick), F = 3.2;
      const P = (x, y, z) => {
        const x1 = x * cr - z * sr, z1 = x * sr + z * cr, y1 = y * cn - z1 * sn, z2 = y * sn + z1 * cn, k = F / (F + z2);
        return [cx + x1 * br * k, cy + y1 * br * k, k, z2];
      };
      // Staub im Raum (Tiefe)
      const sd = sp(120, 240, 220);
      for (const d of STAUB) { const p = P(d.x, d.y, d.z); J.glowAt(ctx, sd, p[0], p[1], (2 + d.s * 3) * p[2], (0.08 + 0.12 * Math.sin(t * 0.8 + d.ph) ** 2) * p[2]); }
      J.glowAt(ctx, sp(40, 200, 180), cx, cy, br * 3.2, 0.16 + S.think * 0.1 + S.level * 0.15);

      // Zellen projizieren
      const pz = ZELLEN.map((z) => P(z.x, z.y, z.z));
      // Impulse auslösen
      const rate = 3 + S.think * 40 + S.speak * 8;
      if (rnd() < S.dt * rate) impuls((rnd() * BAHNEN.length) | 0, rnd() < 0.5);
      if (S.speak > 0.4 && rnd() < S.dt * (6 + S.level * 18)) { const sp0 = BAHNEN.filter((b) => b.a === 0); if (sp0.length) impuls(BAHNEN.indexOf(sp0[(rnd() * sp0.length) | 0])); }

      // Bahnen als Kurven, nach Tiefe gedimmt
      ctx.lineCap = "round";
      for (const b of BAHNEN) {
        const A = pz[b.a], B = pz[b.b], M = P(b.m[0], b.m[1], b.m[2]), tiefe = ((A[3] + B[3]) / 2 + 1.3) / 2.6;
        const fe = Math.max(ZELLEN[b.a].feuer, ZELLEN[b.b].feuer);
        const a = (0.05 + (1 - tiefe) * 0.18) * (1 + S.think * 0.8) + fe * 0.25;
        ctx.globalAlpha = 1; ctx.strokeStyle = `rgba(110,240,215,${a})`; ctx.lineWidth = 0.6 + (1 - tiefe) * 0.9 + fe;
        ctx.beginPath(); ctx.moveTo(A[0], A[1]); ctx.quadraticCurveTo(M[0], M[1], B[0], B[1]); ctx.stroke();
      }
      // Impulse mit Leuchtspur
      const sk = sp(160, 255, 235, true), sw = sp(235, 255, 250, true);
      for (let i = IMPULSE.length - 1; i >= 0; i--) {
        const im = IMPULSE[i], b = BAHNEN[im.b]; im.p += S.dt * im.v * (1 + S.think * 1.5);
        if (im.p >= 1) {
          const ziel = im.rueck ? b.a : b.b; ZELLEN[ziel].feuer = 1;
          if (rnd() < 0.55 + S.think * 0.3) { const weiter = BAHNEN.map((x, k) => [x, k]).filter((e) => e[0].a === ziel || e[0].b === ziel); if (weiter.length) { const e = weiter[(rnd() * weiter.length) | 0]; impuls(e[1], e[0].b === ziel); } }
          IMPULSE.splice(i, 1); continue;
        }
        const A = pz[im.rueck ? b.b : b.a], B = pz[im.rueck ? b.a : b.b], M = P(b.m[0], b.m[1], b.m[2]);
        const kx = M[0], ky = M[1];
        for (let s = 0; s < 7; s++) {
          const q = Math.max(0, im.p - s * 0.035), u = 1 - q, x = u * u * A[0] + 2 * u * q * kx + q * q * B[0], y = u * u * A[1] + 2 * u * q * ky + q * q * B[1];
          const k = A[2] + (B[2] - A[2]) * q;
          J.glowAt(ctx, s ? sk : sw, x, y, (s ? 9 - s : 14) * k, (s ? 0.5 : 0.95) * (1 - s / 7));
        }
      }
      // Zellkörper: ferne weich und groß, nahe klein und scharf (Tiefenschärfe)
      const weich = sp(60, 220, 190), hart = sp(150, 255, 230, true), kern = sp(240, 255, 252, true);
      ZELLEN.forEach((z, i) => {
        z.feuer *= Math.exp(-S.dt * 2.5);
        const p = pz[i], tiefe = (p[3] + 1.3) / 2.6, unscharf = Math.abs(tiefe - 0.45) * 2;
        const atm = 0.75 + 0.25 * Math.sin(t * 1.3 + z.ph), s = (z.zentrum ? 22 : 7 * z.s) * p[2] * (1 + z.feuer * 0.8 + S.level * 0.2);
        J.glowAt(ctx, weich, p[0], p[1], s * (2.6 + unscharf * 2.5), (0.12 + z.feuer * 0.5) * atm * (1 - tiefe * 0.4));
        J.glowAt(ctx, hart, p[0], p[1], s * (1 + unscharf * 1.6), (0.75 - unscharf * 0.45) * atm * (1 - tiefe * 0.5) + z.feuer * 0.4);
        if (unscharf < 0.55 || z.zentrum) J.glowAt(ctx, kern, p[0], p[1], s * 0.45, 0.9 - unscharf * 0.8 + z.feuer * 0.3);
      });
      // Zentrum
      const c0 = pz[0], kr = br * (0.12 + S.level * 0.12 + S.pulse * 0.05);
      J.glowAt(ctx, sp(80, 255, 215), c0[0], c0[1], kr * 6, 0.45 + S.level * 0.3 + S.think * 0.15);
      J.glowAt(ctx, kern, c0[0], c0[1], kr * 1.6, 1);
      if (S.listen > 0.05) { ctx.strokeStyle = `rgba(140,255,230,${S.listen * 0.3 + S.mic * 0.4})`; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.arc(c0[0], c0[1], br * (0.35 + S.mic * 0.25), 0, TAU); ctx.stroke(); }
      bloom(ctx, 0.42);
      ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over";
    }
  });
})();
