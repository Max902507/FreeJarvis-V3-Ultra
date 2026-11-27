/* Project FreeJarvis · Oberfläche „Torus“. © Max Kröner
   Ein räumlicher Ring aus über dreitausend Lichtpunkten, der sich langsam dreht. An aktiven Stellen wachsen goldene
   Stacheln nach außen, feine Signallinien laufen vom Ring zu den Rändern. Denken: mehr Stacheln, schnellere Drehung.
   Sprechen: eine Welle läuft mit der Stimme um den Ring. Zuhören: die Stacheln folgen dem Mikrofon.
   Nur die Szene: zeichnet über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, TAU = Math.PI * 2;
  const glow = (c, spr, x, y, g, a) => { J.glowAt(c, spr, x, y, g, a); c.globalAlpha = 1; };
  let cx = 0, cy = 0, R = 200, W = 0, H = 0;
  const NU = 150, NV = 28, punkte = [], linien = [];
  const rgba = (c, a) => "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")";
  const BLAU = [150, 190, 255], WEISS = [225, 235, 255], GOLD = [255, 200, 80];
  const hsh = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

  J.registerTheme({
    id: "torus", maus: "abstossen",
    init() {
      for (let i = 0; i < NU; i++) for (let j = 0; j < NV; j++) {
        const u = i / NU * TAU + (hsh(i * 3 + j * 17) - 0.5) * (TAU / NU) * 1.6, v = j / NV * TAU + (hsh(i * 11 + j * 5) - 0.5) * (TAU / NV) * 1.4;
        punkte.push({ u, v, s: hsh(i * 31 + j), w: hsh(i * 7 + j * 13) });
      }
      for (let i = 0; i < 10; i++) linien.push({ u: Math.random() * TAU, seite: i % 2 ? 1 : -1, y: 0.12 + Math.random() * 0.76, f: [BLAU, GOLD, [255, 120, 170], [120, 255, 190]][i % 4], ph: Math.random() });
    },
    resize(w, h) { W = w; H = h; cx = w / 2; cy = h * 0.47; R = Math.min(w * 0.2, h * 0.24); J.orbit = { x: cx, y: cy, r: R * 1.35 }; },
    draw(ctx, w, h, S) {
      const t = S.t, lv = S.level, denk = S.think, mic = S.mic * S.listen;
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(w, h) * 0.8);
      bg.addColorStop(0, "#131c2e"); bg.addColorStop(0.5, "#0b1220"); bg.addColorStop(1, "#05080f");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      // feines Raster wie in einem Leitstand
      ctx.strokeStyle = "rgba(120,150,200,0.05)"; ctx.lineWidth = 1; ctx.beginPath();
      for (let x = cx % 48; x < w; x += 48) { ctx.moveTo(x, 0); ctx.lineTo(x, h); }
      for (let y = cy % 48; y < h; y += 48) { ctx.moveTo(0, y); ctx.lineTo(w, y); }
      ctx.stroke();
      ctx.globalCompositeOperation = "lighter";

      const m = J.maus;
      const rot = t * (0.12 + denk * 0.4), kipp = 1.05 + m.an * ((m.sy - cy) / h) * 0.5, gier = m.an * ((m.sx - cx) / w) * 0.6;
      const ck = Math.cos(kipp), sk = Math.sin(kipp), cg = Math.cos(gier), sg = Math.sin(gier);
      const Rm = R, rm = R * 0.42;
      const proj = (x, y, z) => {           // erst um die Ringachse gedreht (u), dann gekippt und gegiert
        const y2 = y * ck - z * sk, z2 = y * sk + z * ck, x3 = x * cg - z2 * sg, z3 = x * sg + z2 * cg, k = 3.4 / (3.4 - z3 / R * 0.5);
        return [cx + x3 * k, cy + y2 * k, z3 / R, k];
      };
      // Schnell: Punkte und Stacheln gebündelt nach Helligkeitsstufe zeichnen (wenige Zeichenbefehle statt tausender).
      // Die Maus schiebt Punkte in ihrer Nähe weg (wie bei den anderen Oberflächen).
      const spGold = J.sprite(255, 210, 110, true), STUFEN = 5;
      const punktPfade = [], goldPfade = [], stachelPfade = [], spitzen = [];
      for (let i = 0; i < STUFEN; i++) { punktPfade.push(new Path2D()); goldPfade.push(new Path2D()); stachelPfade.push(new Path2D()); }
      const mx = m.sx, my = m.sy, man = m.an, RM2 = 130 * 130;
      for (const p of punkte) {
        const u = p.u + rot, welle = lv * 0.08 * Math.sin(p.u * 6 - t * 6), r = rm * (1 + welle);
        const cu = Math.cos(u), su = Math.sin(u), cv = Math.cos(p.v), sv = Math.sin(p.v);
        const q = proj((Rm + r * cv) * cu, (Rm + r * cv) * su, r * sv);
        let x = q[0], y = q[1];
        if (man > 0.02) {
          const dx = x - mx, dy = y - my, d2 = dx * dx + dy * dy;
          if (d2 < RM2 && d2 > 0.1) { const d = Math.sqrt(d2), f = (1 - d / 130) ** 2 * man * 40; x += dx / d * f; y += dy / d * f; }
        }
        const tiefe = Math.max(0.12, Math.min(1, 0.55 + q[2] * 0.5)), stufe = Math.min(STUFEN - 1, (tiefe * STUFEN) | 0);
        // aktive Bereiche wandern um den Ring: dort wachsen Stacheln nach außen
        const aktiv = Math.max(0, Math.sin(p.u * 3 + t * 0.4) * Math.sin(p.u * 5 - t * 0.27)) * (0.5 + denk * 0.8 + lv * 0.6 + mic);
        if (aktiv > 0.25 && cv > 0.1 && p.w > 0.45) {
          const l = (aktiv - 0.25) * rm * 0.9 * (0.5 + p.s);
          const q2 = proj((Rm + (r + l) * cv) * cu, (Rm + (r + l) * cv) * su, (r + l) * sv);
          stachelPfade[stufe].moveTo(x, y); stachelPfade[stufe].lineTo(q2[0], q2[1]);
          if (p.s > 0.7) spitzen.push(q2[0], q2[1], q2[3], tiefe);
        }
        const g = (1.2 + p.s * 1.4) * q[3];
        (aktiv > 0.35 && p.s > 0.6 ? goldPfade : punktPfade)[stufe].rect(x - g / 2, y - g / 2, g, g);
      }
      ctx.lineWidth = 1;
      for (let i = 0; i < STUFEN; i++) {
        const a = (0.18 + 0.6 * (i + 0.5) / STUFEN) * (0.8 + lv * 0.4);
        ctx.strokeStyle = rgba(GOLD, 0.35 * (i + 0.5) / STUFEN); ctx.stroke(stachelPfade[i]);
        ctx.fillStyle = rgba(WEISS, a); ctx.fill(punktPfade[i]);
        ctx.fillStyle = rgba(GOLD, Math.min(1, a * 1.2)); ctx.fill(goldPfade[i]);
      }
      for (let i = 0; i < spitzen.length; i += 4) glow(ctx, spGold, spitzen[i], spitzen[i + 1], 5 * spitzen[i + 2], 0.7 * spitzen[i + 3]);
      // weicher Schimmer über dem Ring (statt Leuchten an jedem einzelnen Punkt)
      glow(ctx, J.sprite(160, 190, 255), cx, cy, R * 3.2, 0.1 + lv * 0.08);
      // Signallinien vom Ring zu den Rändern, mit wandernden Impulsen
      for (const L of linien) {
        const u = L.u + rot, cu = Math.cos(u), su = Math.sin(u);
        const q = proj((Rm + rm) * cu, (Rm + rm) * su, 0);
        const ex = L.seite > 0 ? W * 0.97 : W * 0.03, ey = H * L.y;
        const c1x = q[0] + (ex - q[0]) * 0.45, c1y = q[1], c2x = q[0] + (ex - q[0]) * 0.6, c2y = ey;
        ctx.strokeStyle = rgba(L.f, 0.16 + denk * 0.1); ctx.lineWidth = 1;
        ctx.beginPath(); ctx.moveTo(q[0], q[1]); ctx.bezierCurveTo(c1x, c1y, c2x, c2y, ex, ey); ctx.stroke();
        const k = (t * 0.25 + L.ph) % 1, a = 1 - k, b = k;
        const px = a * a * a * q[0] + 3 * a * a * b * c1x + 3 * a * b * b * c2x + b * b * b * ex;
        const py = a * a * a * q[1] + 3 * a * a * b * c1y + 3 * a * b * b * c2y + b * b * b * ey;
        glow(ctx, J.sprite(L.f[0], L.f[1], L.f[2], true), px, py, 7, 0.9);
        glow(ctx, J.sprite(L.f[0], L.f[1], L.f[2], true), ex, ey, 6, 0.8);
      }
      // weiches Leuchten in der Mitte des Rings
      glow(ctx, J.sprite(BLAU[0], BLAU[1], BLAU[2]), cx, cy, R * 1.6, 0.12 + lv * 0.2 + denk * 0.1);
      ctx.globalAlpha = 1;
    }
  });
})();
