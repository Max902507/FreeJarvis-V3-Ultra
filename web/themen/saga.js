/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Oberfläche „Saga“ (neu gestaltet für 3.0).
   Ein glühender Stern im Herzen eines roten Nebels: räumliche Wolkenschichten kreisen um den Kern, Funken
   stürzen spiralförmig hinein, ein Lichtstreifen liegt quer über dem Stern. Beim Sprechen laufen Schockwellen
   durch den Nebel, beim Denken zieht der Wirbel an. Nur die Szene; läuft über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, TAU = Math.PI * 2, rnd = Math.random;
  let cx = 0, cy = 0, R = 200, rot = 0;
  const WOLKEN = [], FUNKEN = [], STERNE = [], WELLEN = [];
  const TEX = [];
  let blo = null, bc = null, letzteWelle = 0;

  // Wolken-Texturen: viele weiche Flecken übereinander, ergibt eine unregelmäßige Nebelflocke
  function wolke(r, g, b) {
    const c = document.createElement("canvas"); c.width = c.height = 192; const x = c.getContext("2d");
    for (let i = 0; i < 44; i++) {
      const a = rnd() * TAU, d = Math.pow(rnd(), 0.7) * 56, px = 96 + Math.cos(a) * d, py = 96 + Math.sin(a) * d, s = 8 + rnd() * rnd() * 52;
      const gr = x.createRadialGradient(px, py, 0, px, py, s);
      gr.addColorStop(0, `rgba(${r},${g},${b},${0.04 + rnd() * 0.09})`); gr.addColorStop(1, `rgba(${r},${g},${b},0)`);
      x.fillStyle = gr; x.fillRect(0, 0, 192, 192);
    }
    return c;
  }
  function bloom(ctx, a) {
    const c = ctx.canvas, T = ctx.getTransform(), bw = Math.max(1, c.width >> 2), bh = Math.max(1, c.height >> 2);
    if (blo.width !== bw || blo.height !== bh) { blo.width = bw; blo.height = bh; }
    bc.globalCompositeOperation = "copy"; bc.drawImage(c, 0, 0, bw, bh);
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = a;
    ctx.drawImage(blo, 0, 0, c.width, c.height); ctx.setTransform(T); ctx.globalAlpha = 1;
  }

  J.registerTheme({
    id: "saga", maus: "wirbel",
    init(J) {
      J.titel = (J.settings.name || "Jarvis").toUpperCase() + " · Saga";
      blo = document.createElement("canvas"); bc = blo.getContext("2d");
      TEX.push(wolke(255, 40, 80), wolke(255, 90, 60), wolke(200, 30, 120), wolke(255, 150, 120), wolke(120, 20, 60));
      for (let i = 0; i < 60; i++) {
        const r = 0.35 + Math.pow(rnd(), 0.9) * 1.6;
        WOLKEN.push({ a: rnd() * TAU, r, y: (rnd() - 0.5) * 0.5 * (1.2 - r * 0.3), s: 0.6 + rnd() * 1.3, tex: TEX[(rnd() * TEX.length) | 0],
          dreh: rnd() * TAU, dv: (rnd() - 0.5) * 0.3, al: 0.15 + rnd() * 0.26 });
      }
      for (let i = 0; i < 420; i++) FUNKEN.push({ a: rnd() * TAU, r: 0.15 + rnd() * 1.9, y: (rnd() - 0.5) * 0.3, s: 0.4 + rnd() * rnd() * 1.8, ph: rnd() * TAU, hell: rnd() < 0.12 });
      for (let i = 0; i < 260; i++) STERNE.push({ x: rnd(), y: rnd(), s: rnd(), p: rnd() * TAU });
    },
    resize(w, h) { cx = w / 2; cy = h * 0.46; R = Math.min(w * 0.24, h * 0.3); J.orbit = { x: cx, y: cy, r: R * 0.95 }; },
    draw(ctx, w, h, S) {
      const t = S.t, sp = J.sprite;
      rot += S.dt * (0.05 + S.think * 0.35 + S.speak * 0.06);
      // Hintergrund
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(w, h) * 0.8);
      bg.addColorStop(0, "#22060f"); bg.addColorStop(0.35, "#0f0308"); bg.addColorStop(1, "#030103");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = "#ffd6dd";
      for (const s of STERNE) { ctx.globalAlpha = (0.15 + 0.5 * Math.sin(t * (0.3 + s.s) + s.p) ** 2) * (0.4 + s.s * 0.6); const g = s.s > 0.92 ? 2 : 1; ctx.fillRect(s.x * w, s.y * h, g, g); }

      ctx.globalCompositeOperation = "lighter";
      const br = R * (1 + S.level * 0.08 + S.mic * 0.06 + S.pulse * 0.04), tilt = 0.42, ct = Math.cos(tilt), st = Math.sin(tilt), F = 3.4;
      const projiz = (a, r, y) => {
        const x0 = Math.cos(a) * r, z0 = Math.sin(a) * r, y1 = y * ct - z0 * st, z1 = y * st + z0 * ct, k = F / (F + z1);
        return [cx + x0 * br * k, cy + y1 * br * k, k, z1];
      };
      // Schockwellen beim Sprechen
      if (S.speak > 0.4 && t - letzteWelle > 0.55 + (1 - S.level) * 0.6) { WELLEN.push({ t: 0 }); letzteWelle = t; }
      for (let i = WELLEN.length - 1; i >= 0; i--) { WELLEN[i].t += S.dt; if (WELLEN[i].t > 2.4) WELLEN.splice(i, 1); }
      const wellenHub = (r) => { let q = 0; for (const wv of WELLEN) { const d = r - wv.t * 0.9; q += Math.exp(-d * d * 30) * (1 - wv.t / 2.4); } return q; };

      // Nebel (hinten zuerst)
      const liste = WOLKEN.map((c) => {
        const a = c.a + rot / (0.4 + c.r * 0.6), p = projiz(a, c.r, c.y); return [p[3], c, p];
      }).sort((a, b) => b[0] - a[0]);
      for (const [, c, p] of liste) {
        c.dreh += S.dt * c.dv;
        const hub = wellenHub(c.r), s = br * c.s * 0.85 * p[2] * (1 + hub * 0.3 + S.level * 0.15);
        ctx.globalAlpha = Math.min(1, c.al * (0.7 + S.think * 0.25 + S.level * 0.25 + hub * 0.6) * (p[3] > 0 ? 0.8 : 1) * Math.min(1, c.r * 1.4));
        ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(c.dreh); ctx.drawImage(c.tex, -s / 2, -s / 2 * 0.7, s, s * 0.7); ctx.restore();
      }
      // Tiefes Glühen um den Stern
      J.glowAt(ctx, sp(255, 40, 70), cx, cy, br * 3.6, 0.32 + S.level * 0.25 + S.think * 0.1);
      J.glowAt(ctx, sp(255, 110, 80), cx, cy, br * 1.7, 0.35 + S.level * 0.3);

      // Funken, die spiralförmig in den Kern stürzen
      const s1 = sp(255, 90, 120, true), s2 = sp(255, 225, 200, true), s3 = sp(255, 160, 90, true);
      for (const f of FUNKEN) {
        f.r -= S.dt * (0.02 + S.think * 0.18 + S.speak * 0.04) * (0.4 + 1 / (f.r + 0.3));
        if (f.r < 0.08) { f.r = 1.5 + rnd() * 0.5; f.a = rnd() * TAU; }
        const a = f.a + rot * 2.2 / (0.25 + f.r) + t * 0.05, p = projiz(a, f.r, f.y * f.r), hub = wellenHub(f.r);
        const tw = 0.55 + 0.45 * Math.sin(t * (1.5 + f.s) + f.ph), nah = Math.max(0, 1 - f.r / 0.5);
        J.glowAt(ctx, f.hell ? s2 : (f.r < 0.6 ? s3 : s1), p[0], p[1], (2.6 + f.s * 3.4 + hub * 6 + nah * 3) * p[2], (0.25 + 0.4 * tw) * (p[3] > 0 ? 0.55 : 1) + hub * 0.5 + nah * 0.2);
      }
      // Schockwellen als Ringe in der Scheibenebene
      ctx.lineWidth = 1.5;
      for (const wv of WELLEN) {
        const r = wv.t * 0.9, a = (1 - wv.t / 2.4) * 0.5; if (r <= 0.02) continue;
        ctx.strokeStyle = `rgba(255,120,140,${a})`; ctx.beginPath();
        for (let i = 0; i <= 80; i++) { const p = projiz(i / 80 * TAU, r, 0); i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); }
        ctx.stroke();
      }
      // Stern
      const core = br * (0.18 + S.level * 0.16 + S.pulse * 0.06 + Math.sin(t * 1.6) * 0.01);
      J.glowAt(ctx, sp(255, 120, 150), cx, cy, core * 5, 0.75 + S.level * 0.25);
      J.glowAt(ctx, sp(255, 230, 220, true), cx, cy, core * 2.2, 1);
      J.glowAt(ctx, sp(255, 255, 255, true), cx, cy, core * 0.9, 1);
      // Lichtstreifen (anamorph) und Kreuz
      const streif = (len, dicke, a, winkel) => {
        ctx.save(); ctx.translate(cx, cy); ctx.rotate(winkel);
        const g = ctx.createLinearGradient(-len, 0, len, 0);
        g.addColorStop(0, "rgba(255,80,110,0)"); g.addColorStop(0.5, `rgba(255,220,225,${a})`); g.addColorStop(1, "rgba(255,80,110,0)");
        ctx.globalAlpha = 1; ctx.fillStyle = g; ctx.fillRect(-len, -dicke / 2, len * 2, dicke); ctx.restore();
      };
      streif(br * (1.7 + S.level * 1.0), 2, 0.55 + S.level * 0.3, 0);
      streif(br * (1.3 + S.level * 0.6), 7, 0.12 + S.level * 0.1, 0);
      streif(br * 0.5, 1.2, 0.35, Math.PI / 2);
      // Zuhören: pulsierender Ring
      if (S.listen > 0.05) {
        const p = (t * 0.7) % 1;
        ctx.strokeStyle = `rgba(255,170,190,${(S.listen * 0.4 + S.mic * 0.4) * (1 - p)})`; ctx.lineWidth = 1.5;
        ctx.beginPath(); ctx.arc(cx, cy, br * (0.4 + p * 0.9 + S.mic * 0.2), 0, TAU); ctx.stroke();
      }
      bloom(ctx, 0.3);
      ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over";
    }
  });
})();
