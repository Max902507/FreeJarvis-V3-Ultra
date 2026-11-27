/* Project FreeJarvis · Oberfläche „Orbis“. © Max Kröner
   Eine Drahtgitter-Kugel mit feinem Netz im Inneren schwebt in einer weiten Wolke aus Lichtpunkten unterschiedlicher
   Größe. Bereit: weiß. Denken: die Kugel färbt sich violett und dreht schneller. Sprechen: hinter ihr wächst eine
   leuchtende, atmende Aura. Zuhören: die Wolke zieht sich mit der Lautstärke zusammen.
   Nur die Szene: zeichnet über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, TAU = Math.PI * 2;
  const glow = (c, spr, x, y, g, a) => { J.glowAt(c, spr, x, y, g, a); c.globalAlpha = 1; };
  let cx = 0, cy = 0, R = 200;
  const wolke = [], netz = [];
  const mix = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
  const rgba = (c, a) => "rgba(" + (c[0] | 0) + "," + (c[1] | 0) + "," + (c[2] | 0) + "," + a + ")";
  const WEISS = [235, 240, 255], VIOLETT = [128, 120, 255], GRUEN = [150, 255, 160];

  function drehen(p, ay, ax) {
    const ca = Math.cos(ay), sa = Math.sin(ay), cb = Math.cos(ax), sb = Math.sin(ax);
    const x = p[0] * ca - p[2] * sa, z = p[0] * sa + p[2] * ca;
    return [x, p[1] * cb - z * sb, p[1] * sb + z * cb];
  }

  J.registerTheme({
    id: "orbis", maus: "abstossen",
    init() {
      for (let i = 0; i < 1500; i++) {
        const u = Math.random() * 2 - 1, a = Math.random() * TAU, r = 1.3 + Math.pow(Math.random(), 0.7) * 3.4;
        const gross = Math.random() < 0.08;
        wolke.push({ p: [Math.sqrt(1 - u * u) * Math.cos(a) * r, u * r * 0.75, Math.sqrt(1 - u * u) * Math.sin(a) * r],
          s: gross ? 3 + Math.random() * 5 : 0.6 + Math.random() * 1.8, f: Math.random(), ph: Math.random() * TAU, gruen: Math.random() < 0.35 });
      }
      // feines Netz im Inneren: zufällige Bögen knapp unter der Oberfläche (wirkt wie Nervenbahnen)
      for (let i = 0; i < 34; i++) {
        const a = [Math.random() * 2 - 1, Math.random() * 2 - 1, Math.random() * 2 - 1], b = [Math.random() * 2 - 1, Math.random() * 2 - 1, Math.random() * 2 - 1];
        const l = (v) => { const n = Math.hypot(v[0], v[1], v[2]) || 1; return v.map((x) => x / n); };
        netz.push({ a: l(a), b: l(b), r: 0.55 + Math.random() * 0.4, k: Math.random() * 0.6 });
      }
    },
    resize(w, h) { cx = w / 2; cy = h * 0.47; R = Math.min(w * 0.22, h * 0.28); J.orbit = { x: cx, y: cy, r: R * 1.3 }; },
    draw(ctx, w, h, S) {
      const t = S.t, lv = S.level, denk = S.think, mic = S.mic * S.listen;
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(w, h) * 0.75);
      bg.addColorStop(0, "#0d0f14"); bg.addColorStop(0.5, "#07080b"); bg.addColorStop(1, "#030304");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      ctx.globalCompositeOperation = "lighter";
      const m = J.maus;
      const ay = t * (0.08 + denk * 0.35) + m.an * ((m.sx - cx) / w) * 0.8, ax = 0.25 + m.an * ((m.sy - cy) / h) * 0.5;
      const farbe = mix(mix(WEISS, VIOLETT, Math.min(1, denk * 1.2 + S.listen * 0.4)), GRUEN, S.speak * 0.85);

      // Aura beim Sprechen: atmender, unregelmäßiger Kreis
      if (S.speak > 0.02 || lv > 0.02) {
        const ar = R * (0.98 + lv * 0.12);
        ctx.beginPath();
        for (let i = 0; i <= 90; i++) {
          const a = i / 90 * TAU, n = 1 + 0.018 * Math.sin(a * 5 + t * 2.1) + 0.014 * Math.sin(a * 9 - t * 3.4) + lv * 0.03 * Math.sin(a * 14 + t * 8);
          i ? ctx.lineTo(cx + Math.cos(a) * ar * n, cy + Math.sin(a) * ar * n) : ctx.moveTo(cx + Math.cos(a) * ar * n, cy + Math.sin(a) * ar * n);
        }
        ctx.closePath();
        const g = ctx.createRadialGradient(cx, cy, ar * 0.2, cx, cy, ar * 1.1);
        g.addColorStop(0, rgba(GRUEN, 0.02 * S.speak)); g.addColorStop(0.7, rgba(GRUEN, 0.08 * S.speak)); g.addColorStop(0.97, rgba(GRUEN, 0.32 * S.speak)); g.addColorStop(1, rgba(GRUEN, 0));
        ctx.fillStyle = g; ctx.fill();
        for (const [bw, al] of [[10, 0.08], [4, 0.18], [1.5, 0.55]]) { ctx.strokeStyle = rgba(GRUEN, al * S.speak); ctx.lineWidth = bw; ctx.stroke(); }
        glow(ctx, J.sprite(GRUEN[0], GRUEN[1], GRUEN[2]), cx, cy, ar * 2.6, 0.25 * S.speak);
      }

      // Wolke aus Lichtpunkten (Tiefe = Größe und Helligkeit)
      const zusammen = 1 - mic * 0.25;
      const spGruen = J.sprite(190, 255, 180), spWeiss = J.sprite(235, 238, 255), spHart = J.sprite(255, 255, 255, true);
      for (const p of wolke) {
        const q = drehen(p.p, ay * 0.6, ax * 0.6), k = 4.2 / (4.2 - q[2] * 0.6);
        const x = cx + q[0] * R * zusammen * k, y = cy + q[1] * R * zusammen * k;
        if (x < -40 || x > w + 40 || y < -40 || y > h + 40) continue;
        const fl = 0.55 + 0.45 * Math.sin(t * (0.6 + p.f) + p.ph);
        const tiefe = Math.max(0.15, Math.min(1, 0.55 + q[2] * 0.12));
        if (p.s > 3) glow(ctx, p.gruen ? spGruen : spWeiss, x, y, p.s * 5 * k, 0.12 * fl * tiefe);
        else glow(ctx, spHart, x, y, p.s * 3.2 * k, (0.25 + lv * 0.2) * fl * tiefe);
      }

      // Drahtgitter-Kugel
      const r = R * 0.62 * (1 + lv * 0.05 + S.pulse * 0.03);
      const linie = (punkte) => {
        let vorne = null;
        for (let i = 0; i < punkte.length - 1; i++) {
          const a = punkte[i], b = punkte[i + 1], v = (a[2] + b[2]) / 2 > -0.05;
          if (v !== vorne) { if (vorne !== null) ctx.stroke(); ctx.beginPath(); ctx.strokeStyle = rgba(farbe, v ? 0.55 : 0.12); ctx.moveTo(cx + a[0] * r, cy + a[1] * r); vorne = v; }
          ctx.lineTo(cx + b[0] * r, cy + b[1] * r);
        }
        ctx.stroke();
      };
      ctx.lineWidth = 1;
      for (let i = 1; i < 10; i++) {                    // Breitengrade
        const la = -Math.PI / 2 + i / 10 * Math.PI, pts = [];
        for (let j = 0; j <= 48; j++) { const lo = j / 48 * TAU; pts.push(drehen([Math.cos(la) * Math.cos(lo), Math.sin(la), Math.cos(la) * Math.sin(lo)], ay, ax)); }
        linie(pts);
      }
      for (let i = 0; i < 14; i++) {                    // Längengrade
        const lo = i / 14 * Math.PI, pts = [];
        for (let j = 0; j <= 48; j++) { const la = j / 48 * TAU; pts.push(drehen([Math.cos(la) * Math.cos(lo), Math.sin(la), Math.cos(la) * Math.sin(lo)], ay, ax)); }
        linie(pts);
      }
      // inneres Netz
      for (const n of netz) {
        const pts = [];
        for (let j = 0; j <= 20; j++) {
          const u = j / 20, s = Math.sin(u * Math.PI) * n.k;
          const v = [n.a[0] * (1 - u) + n.b[0] * u, n.a[1] * (1 - u) + n.b[1] * u, n.a[2] * (1 - u) + n.b[2] * u];
          const l = Math.hypot(v[0], v[1], v[2]) || 1, rr = n.r * (1 - s * 0.3) * (1 + 0.04 * Math.sin(t * 2 + j));
          pts.push(drehen([v[0] / l * rr, v[1] / l * rr, v[2] / l * rr], ay, ax));
        }
        ctx.lineWidth = 0.8; linie(pts);
      }
      // Kern
      glow(ctx, J.sprite(farbe[0], farbe[1], farbe[2]), cx, cy, r * 1.4, 0.35 + denk * 0.2 + lv * 0.3);
      glow(ctx, J.sprite(255, 255, 255, true), cx, cy, r * 0.22 * (1 + lv), 0.8);
      ctx.strokeStyle = rgba(farbe, 0.7); ctx.lineWidth = 1.4; ctx.beginPath(); ctx.arc(cx, cy, r, 0, TAU); ctx.stroke();
      if (S.listen > 0.05) { ctx.strokeStyle = rgba(farbe, S.listen * 0.4); ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(cx, cy, r * (1.25 + mic * 0.5), 0, TAU); ctx.stroke(); }
      ctx.globalAlpha = 1;
    }
  });
})();
