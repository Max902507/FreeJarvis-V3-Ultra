/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Oberfläche „Strata“ (neu gestaltet für 3.0).
   Eine holografische Klangskulptur: gestapelte Lichtringe im Raum, deren Form der Stimme folgt, eine Lichtsäule
   durch die Mitte, eine Abtastebene, die auf und ab fährt, und eine Spiegelung auf dem Boden.
   Sprechen = die Ringe werden zum Spektrum, Denken = die Schichten drehen gegeneinander, Zuhören = Pegel im Boden.
   Nur die Szene; läuft über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, TAU = Math.PI * 2, rnd = Math.random;
  let cx = 0, cy = 0, R = 200, rot = 0, blo = null, bc = null;
  const RINGE = 15, PUNKTE = 84, FUNKEN = [], STERNE = [];

  function bloom(ctx, a) {
    const c = ctx.canvas, T = ctx.getTransform(), bw = Math.max(1, c.width >> 2), bh = Math.max(1, c.height >> 2);
    if (blo.width !== bw || blo.height !== bh) { blo.width = bw; blo.height = bh; }
    bc.globalCompositeOperation = "copy"; bc.drawImage(c, 0, 0, bw, bh);
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = a;
    ctx.drawImage(blo, 0, 0, c.width, c.height); ctx.setTransform(T); ctx.globalAlpha = 1;
  }

  J.registerTheme({
    id: "strata", maus: "abstossen",
    init(J) {
      J.titel = (J.settings.name || "Jarvis").toUpperCase() + " · Strata";
      blo = document.createElement("canvas"); bc = blo.getContext("2d");
      for (let i = 0; i < 120; i++) FUNKEN.push({ a: rnd() * TAU, r: 0.1 + rnd() * 1.2, y: rnd(), v: 0.05 + rnd() * 0.15, s: rnd() });
      for (let i = 0; i < 180; i++) STERNE.push({ x: rnd(), y: rnd() * 0.7, s: rnd(), p: rnd() * TAU });
    },
    resize(w, h) { cx = w / 2; cy = h * 0.44; R = Math.min(w * 0.2, h * 0.23); J.orbit = { x: cx, y: cy, r: R * 1.35 }; },
    draw(ctx, w, h, S) {
      const t = S.t, sp = J.sprite;
      rot += S.dt * (0.15 + S.think * 0.6);
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      const bg = ctx.createRadialGradient(cx, cy + R * 0.6, 0, cx, cy, Math.max(w, h) * 0.8);
      bg.addColorStop(0, "#2a0a1e"); bg.addColorStop(0.4, "#12040d"); bg.addColorStop(1, "#040104");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = "#ffd0e4";
      for (const s of STERNE) { ctx.globalAlpha = (0.12 + 0.4 * Math.sin(t * (0.3 + s.s) + s.p) ** 2) * s.s; ctx.fillRect(s.x * w, s.y * h, 1.3, 1.3); }

      ctx.globalCompositeOperation = "lighter";
      const tilt = 0.3 + Math.sin(t * 0.2) * 0.04, ct = Math.cos(tilt), st = Math.sin(tilt), F = 3.6, hoehe = 1.9;
      const boden = cy + R * (hoehe * 0.5 * ct + 0.35);
      const P = (x, y, z) => { const y1 = y * ct - z * st, z1 = y * st + z * ct, k = F / (F + z1); return [cx + x * R * k, cy + y1 * R * k, k, z1]; };
      const scan = (Math.sin(t * (0.6 + S.think * 1.5)) * 0.5 + 0.5);

      // Bodenglühen und Bodenringe
      const bg2 = ctx.createRadialGradient(cx, boden, 0, cx, boden, R * 2.2);
      bg2.addColorStop(0, `rgba(255,70,150,${0.22 + S.level * 0.2 + S.mic * 0.2})`); bg2.addColorStop(1, "rgba(255,70,150,0)");
      ctx.globalAlpha = 1; ctx.fillStyle = bg2; ctx.save(); ctx.translate(cx, boden); ctx.scale(1, 0.28); ctx.beginPath(); ctx.arc(0, 0, R * 2.2, 0, TAU); ctx.fill(); ctx.restore();
      ctx.lineWidth = 1;
      for (let i = 0; i < 5; i++) {
        const p = ((t * 0.25 + i / 5) % 1), rr = R * (0.3 + p * 1.9) * (1 + S.mic * 0.15);
        ctx.strokeStyle = `rgba(255,120,180,${(1 - p) * (0.25 + S.listen * 0.3 + S.mic * 0.3)})`;
        ctx.beginPath(); ctx.ellipse(cx, boden, rr, rr * 0.28, 0, 0, TAU); ctx.stroke();
      }
      // Lichtsäule
      const sg = ctx.createLinearGradient(0, cy - R * 1.6, 0, boden);
      sg.addColorStop(0, "rgba(255,90,170,0)"); sg.addColorStop(0.5, `rgba(255,150,200,${0.18 + S.level * 0.25})`); sg.addColorStop(1, "rgba(255,90,170,0.05)");
      ctx.fillStyle = sg; ctx.fillRect(cx - R * 0.06, cy - R * 1.6, R * 0.12, boden - cy + R * 1.6);
      ctx.fillStyle = `rgba(255,230,240,${0.35 + S.level * 0.3})`; ctx.fillRect(cx - 0.8, cy - R * 1.2, 1.6, boden - cy + R * 1.2);

      // Ringe: von hinten nach vorn gezeichnet, jede Hälfte separat für die Tiefe
      const sHart = sp(255, 110, 180, true), sHell = sp(255, 220, 235, true);
      for (let j = 0; j < RINGE; j++) {
        const f = j / (RINGE - 1), y = (f - 0.5) * hoehe;
        // Grundform: Vase, dazu Spektrum beim Sprechen
        const basis = 0.55 + 0.35 * Math.sin(f * Math.PI * 0.95 + 0.2) - 0.12 * Math.cos(f * TAU * 1.5);
        const dreh = rot * (j % 2 ? 1 : -0.6) * (1 + S.think * 0.5) + j * 0.3;
        const nahScan = Math.exp(-((f - scan) ** 2) * 90);
        const pts = [];
        for (let i = 0; i < PUNKTE; i++) {
          const a = i / PUNKTE * TAU + dreh;
          const spek = Math.abs(Math.sin(a * 3 + t * 6 + j) * Math.sin(a * 5 - t * 4 + j * 0.7)) * (S.level * 0.55 + S.speak * 0.08);
          const ruhe = 0.03 * Math.sin(a * 4 + t * 1.2 + j);
          const r = basis * (1 + spek + ruhe + S.mic * 0.12 * Math.sin(a * 6 + t * 10));
          pts.push(P(Math.cos(a) * r, y, Math.sin(a) * r));
        }
        // Linie
        ctx.globalAlpha = 1; ctx.strokeStyle = `rgba(255,120,185,${0.18 + nahScan * 0.5 + S.level * 0.15})`; ctx.lineWidth = 1 + nahScan * 1.2;
        ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath(); ctx.stroke();
        // Punkte
        for (let i = 0; i < PUNKTE; i += 2) {
          const p = pts[i], vorn = p[3] < 0 ? 1 : 0.35;
          J.glowAt(ctx, nahScan > 0.4 && i % 6 === 0 ? sHell : sHart, p[0], p[1], (4 + nahScan * 6 + S.level * 3) * p[2], (0.25 + nahScan * 0.6) * vorn);
        }
        // Spiegelung am Boden
        ctx.strokeStyle = `rgba(255,90,160,${(0.05 + nahScan * 0.08) * (1 - f * 0.6)})`; ctx.lineWidth = 1;
        ctx.beginPath(); pts.forEach((p, i) => { const ry = boden + (boden - p[1]) * 0.35; i ? ctx.lineTo(p[0], ry) : ctx.moveTo(p[0], ry); }); ctx.closePath(); ctx.stroke();
      }
      // Abtastebene
      const ys = (scan - 0.5) * hoehe, rs = 1.05;
      ctx.strokeStyle = `rgba(255,200,225,${0.25 + S.think * 0.3})`; ctx.lineWidth = 1;
      ctx.beginPath(); for (let i = 0; i <= 90; i++) { const a = i / 90 * TAU, p = P(Math.cos(a) * rs, ys, Math.sin(a) * rs); i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); } ctx.stroke();
      // aufsteigende Funken
      for (const fk of FUNKEN) {
        fk.y += S.dt * fk.v * (1 + S.speak * 2 + S.think); if (fk.y > 1) { fk.y = 0; fk.a = rnd() * TAU; }
        const p = P(Math.cos(fk.a + rot * 0.3) * fk.r, (0.5 - fk.y) * hoehe * 1.2, Math.sin(fk.a + rot * 0.3) * fk.r);
        J.glowAt(ctx, sHart, p[0], p[1], (2 + fk.s * 3) * p[2], Math.sin(fk.y * Math.PI) * 0.5);
      }
      // Kern
      const kr = R * (0.1 + S.level * 0.1 + S.pulse * 0.05);
      J.glowAt(ctx, sp(255, 80, 160), cx, cy, kr * 9, 0.4 + S.level * 0.3);
      J.glowAt(ctx, sHell, cx, cy, kr * 2.4, 1);
      bloom(ctx, 0.4);
      ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over";
    }
  });
})();
