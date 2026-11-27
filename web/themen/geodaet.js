/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Oberfläche „Geodät“ (neu gestaltet für 3.0).
   Eine geodätische Glaskuppel: 320 Facetten, echt beleuchtet, mit leuchtenden Kanten und Knoten. Innen dreht sich
   gegenläufig ein zweiter Kristall um einen weißen Energiekern. Beim Sprechen heben sich die Facetten mit der
   Stimme ab, beim Denken wandert ein Lichtband über die Kuppel. Nur die Szene; läuft über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, TAU = Math.PI * 2, rnd = Math.random;
  let cx = 0, cy = 0, R = 200, rot = 0, blo = null, bc = null;
  let AUSSEN = null, INNEN = null;
  const STAUB = [];

  function bloom(ctx, a) {
    const c = ctx.canvas, T = ctx.getTransform(), bw = Math.max(1, c.width >> 2), bh = Math.max(1, c.height >> 2);
    if (blo.width !== bw || blo.height !== bh) { blo.width = bw; blo.height = bh; }
    bc.globalCompositeOperation = "copy"; bc.drawImage(c, 0, 0, bw, bh);
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = a;
    ctx.drawImage(blo, 0, 0, c.width, c.height); ctx.setTransform(T); ctx.globalAlpha = 1;
  }
  // Ikosaeder, n-mal unterteilt und auf die Kugel geschoben
  function ikosphaere(stufen) {
    const g = (1 + Math.sqrt(5)) / 2;
    let v = [[-1, g, 0], [1, g, 0], [-1, -g, 0], [1, -g, 0], [0, -1, g], [0, 1, g], [0, -1, -g], [0, 1, -g], [g, 0, -1], [g, 0, 1], [-g, 0, -1], [-g, 0, 1]]
      .map((p) => { const l = Math.hypot(...p); return p.map((c) => c / l); });
    let f = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
      [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
    for (let s = 0; s < stufen; s++) {
      const cache = {}, nf = [];
      const mitte = (a, b) => {
        const k = a < b ? a + "_" + b : b + "_" + a; if (cache[k] !== undefined) return cache[k];
        const p = [0, 1, 2].map((i) => (v[a][i] + v[b][i]) / 2), l = Math.hypot(...p); v.push(p.map((c) => c / l)); return (cache[k] = v.length - 1);
      };
      for (const [a, b, c] of f) { const ab = mitte(a, b), bc2 = mitte(b, c), ca = mitte(c, a); nf.push([a, ab, ca], [b, bc2, ab], [c, ca, bc2], [ab, bc2, ca]); }
      f = nf;
    }
    const kanten = new Set(), K = [];
    for (const [a, b, c] of f) for (const [p, q] of [[a, b], [b, c], [c, a]]) { const k = Math.min(p, q) + "_" + Math.max(p, q); if (!kanten.has(k)) { kanten.add(k); K.push([p, q]); } }
    const flaechen = f.map((tri) => ({ tri, n: [0, 1, 2].map((i) => (v[tri[0]][i] + v[tri[1]][i] + v[tri[2]][i]) / 3), ph: rnd() * TAU }));
    return { v, f: flaechen, k: K };
  }

  J.registerTheme({
    id: "geodaet", maus: "abstossen",
    init(J) {
      J.titel = (J.settings.name || "Jarvis").toUpperCase() + " · Geodät";
      blo = document.createElement("canvas"); bc = blo.getContext("2d");
      AUSSEN = ikosphaere(2); INNEN = ikosphaere(0);
      for (let i = 0; i < 140; i++) { const u = rnd() * TAU, v = Math.acos(2 * rnd() - 1), r = 1.3 + rnd() * 1.6; STAUB.push({ x: Math.sin(v) * Math.cos(u) * r, y: Math.cos(v) * r * 0.7, z: Math.sin(v) * Math.sin(u) * r, s: rnd(), ph: rnd() * TAU }); }
    },
    resize(w, h) { cx = w / 2; cy = h * 0.46; R = Math.min(w * 0.21, h * 0.245); J.orbit = { x: cx, y: cy, r: R * 1.45 }; },
    draw(ctx, w, h, S) {
      const t = S.t, sp = J.sprite;
      rot += S.dt * (0.12 + S.think * 0.7 + S.speak * 0.08);
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(w, h) * 0.8);
      bg.addColorStop(0, "#162034"); bg.addColorStop(0.45, "#090d17"); bg.addColorStop(1, "#020306");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);

      const nick = 0.38 + Math.sin(t * 0.17) * 0.1, F = 3.4;
      const mache = (dreh, nk, rr) => {
        const cr = Math.cos(dreh), sr = Math.sin(dreh), cn = Math.cos(nk), sn = Math.sin(nk);
        return (p, s) => { const x = p[0] * s, y = p[1] * s, z = p[2] * s, x1 = x * cr - z * sr, z1 = x * sr + z * cr, y1 = y * cn - z1 * sn, z2 = y * sn + z1 * cn, k = F / (F + z2); return [cx + x1 * rr * k, cy + y1 * rr * k, k, z2, x1, y1]; };
      };
      ctx.globalCompositeOperation = "lighter";
      const br = R * (1 + S.pulse * 0.03 + S.mic * 0.05);
      J.glowAt(ctx, sp(150, 190, 255), cx, cy, br * 3.4, 0.16 + S.level * 0.15 + S.think * 0.06);
      // Staub
      const P0 = mache(rot * 0.3, nick, br), sd = sp(200, 220, 255);
      for (const d of STAUB) { const p = P0([d.x, d.y, d.z], 1); J.glowAt(ctx, sd, p[0], p[1], (2 + d.s * 3) * p[2], (0.1 + 0.2 * Math.sin(t + d.ph) ** 2) * p[2]); }

      // Innerer Kristall und Kern
      const PI = mache(-rot * 1.7, nick + 0.4, br * 0.42);
      const vi = INNEN.v.map((p) => PI(p, 1));
      ctx.lineWidth = 1.2; ctx.strokeStyle = `rgba(200,220,255,${0.45 + S.level * 0.3})`; ctx.beginPath();
      for (const [a, b] of INNEN.k) { ctx.moveTo(vi[a][0], vi[a][1]); ctx.lineTo(vi[b][0], vi[b][1]); }
      ctx.stroke();
      const kr = br * (0.14 + S.level * 0.12 + S.pulse * 0.05);
      J.glowAt(ctx, sp(170, 200, 255), cx, cy, kr * 6, 0.6 + S.level * 0.3);
      J.glowAt(ctx, sp(255, 255, 255, true), cx, cy, kr * 1.8, 1);

      // Äußere Kuppel: Facetten nach Tiefe sortiert, beleuchtet von oben links
      const PA = mache(rot, nick, br), licht = [-0.45, -0.6, -0.65];
      const va = AUSSEN.v.map((p) => PA(p, 1));
      const band = (t * 0.5) % 2.4 - 1.2;
      const fl = AUSSEN.f.map((f) => {
        const n = PA(f.n, 1);
        return [n[3], f, n];
      }).sort((a, b) => b[0] - a[0]);
      ctx.lineJoin = "round";
      for (const [z, f, n] of fl) {
        const hub = 1 + (Math.max(0, Math.sin(t * 7 + f.ph * 3)) * S.level * 0.12) + Math.sin(t * 1.3 + f.ph) * 0.006;
        const pts = f.tri.map((i) => hub === 1 ? va[i] : PA(AUSSEN.v[i], hub));
        // Normale im Bildraum aus dem Mittelpunkt; vorn/hinten
        const nx = n[4], ny = n[5], nz = n[3];
        const diff = Math.max(0, -(nx * licht[0] + ny * licht[1] + nz * licht[2]));
        const vorn = nz < 0, rand = 1 - Math.abs(nz);
        const imBand = Math.exp(-((ny - band) ** 2) * 18) * S.think;
        const a = vorn ? (0.03 + diff * 0.16 + rand * 0.07 + imBand * 0.25 + (hub - 1) * 2) : 0.015 + rand * 0.02;
        ctx.globalAlpha = 1;
        ctx.fillStyle = `rgba(${vorn && diff > 0.75 ? "235,242,255" : "150,185,255"},${a})`;
        ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); ctx.lineTo(pts[1][0], pts[1][1]); ctx.lineTo(pts[2][0], pts[2][1]); ctx.closePath(); ctx.fill();
        ctx.strokeStyle = `rgba(190,215,255,${vorn ? 0.22 + rand * 0.35 + imBand * 0.4 : 0.06})`; ctx.lineWidth = vorn ? 0.9 : 0.6; ctx.stroke();
      }
      // Knoten
      const sk = sp(210, 230, 255, true), sw = sp(255, 255, 255, true);
      va.forEach((p, i) => {
        const vorn = p[3] < 0, rand = 1 - Math.abs(p[3]);
        if (!vorn && i % 2) return;
        J.glowAt(ctx, i % 13 === 0 ? sw : sk, p[0], p[1], (vorn ? 4 + rand * 4 : 2.5) * p[2] * (1 + S.level * 0.4), vorn ? 0.35 + rand * 0.45 : 0.12);
      });
      // Glanzlicht und Randlicht der Kuppel
      ctx.globalAlpha = 1;
      const rg = ctx.createRadialGradient(cx, cy, br * 0.85, cx, cy, br * 1.1);
      rg.addColorStop(0, "rgba(160,190,255,0)"); rg.addColorStop(0.75, `rgba(170,200,255,${0.12 + S.level * 0.1})`); rg.addColorStop(1, "rgba(160,190,255,0)");
      ctx.fillStyle = rg; ctx.beginPath(); ctx.arc(cx, cy, br * 1.1, 0, TAU); ctx.fill();
      const gl = ctx.createRadialGradient(cx - br * 0.4, cy - br * 0.45, 0, cx - br * 0.4, cy - br * 0.45, br * 0.6);
      gl.addColorStop(0, "rgba(255,255,255,0.14)"); gl.addColorStop(1, "rgba(255,255,255,0)");
      ctx.fillStyle = gl; ctx.beginPath(); ctx.arc(cx - br * 0.4, cy - br * 0.45, br * 0.6, 0, TAU); ctx.fill();
      // Zuhören: zwei Ringe in der Äquatorebene
      if (S.listen > 0.05) {
        for (let i = 0; i < 2; i++) {
          const p = ((t * 0.6 + i * 0.5) % 1), rr = 1.15 + p * 0.6 + S.mic * 0.2;
          ctx.strokeStyle = `rgba(200,220,255,${(1 - p) * (S.listen * 0.35 + S.mic * 0.4)})`; ctx.lineWidth = 1.2; ctx.beginPath();
          for (let k = 0; k <= 72; k++) { const a = k / 72 * TAU, q = PA([Math.cos(a), 0, Math.sin(a)], rr); k ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); }
          ctx.stroke();
        }
      }
      bloom(ctx, 0.4);
      ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over";
    }
  });
})();
