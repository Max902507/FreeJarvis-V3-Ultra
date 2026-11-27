/* Project FreeJarvis · Oberfläche „Filament“. © Max Kröner
   Eine senkrechte Säule aus hunderten fließenden Lichtfäden, wie gebündelte Energie. Funken wandern an den Fäden
   entlang, unten leuchtet eine Plattform, eine flache Umlaufbahn liegt um die Säule. Denken: die Fäden wogen schneller
   und es wandern mehr Funken. Sprechen: die Säule leuchtet mit der Stimme auf. Zuhören: sie zieht sich zusammen.
   Nur die Szene: zeichnet über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, TAU = Math.PI * 2;
  const glow = (c, spr, x, y, g, a) => { J.glowAt(c, spr, x, y, g, a); c.globalAlpha = 1; };
  let cx = 0, cy = 0, R = 200;
  const faeden = [], funken = [];
  const rgba = (c, a) => "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")";
  const gauss = () => (Math.random() + Math.random() + Math.random() + Math.random() - 2) / 2;
  const FARBEN = [[200, 225, 255], [230, 240, 255], [150, 190, 255], [255, 170, 220], [170, 255, 220]];

  // Breite der Säule entlang der Höhe: spindelförmig, oben und unten schmal
  const profil = (u) => Math.pow(Math.sin(Math.PI * Math.min(1, Math.max(0, u))), 0.75);

  function punkt(f, u, t, S, h) {
    const y = cy - R * 1.55 + u * R * 3.1;
    const welle = Math.sin(u * f.k + t * f.v + f.ph) * f.amp * (1 + S.think * 1.5) + Math.sin(u * 13 + t * 2.3 + f.ph * 2) * 4;
    const zus = 1 - S.mic * S.listen * 0.25;
    return [cx + (f.x * profil(u) * R * zus + welle * profil(u)), y];
  }

  J.registerTheme({
    id: "filament", maus: "anziehen",
    init() {
      for (let i = 0; i < 150; i++) {
        faeden.push({ x: gauss() * 0.55, k: 2 + Math.random() * 4, v: 0.3 + Math.random() * 0.8, ph: Math.random() * TAU,
          amp: 6 + Math.random() * 22, a: 0.05 + Math.random() * 0.16, b: 0.5 + Math.random() * 0.9,
          c: Math.random() < 0.88 ? (Math.random() < 0.5 ? 0 : 1) : 2 + ((Math.random() * 3) | 0), von: Math.random() * 0.15, bis: 0.85 + Math.random() * 0.15 });
      }
      for (let i = 0; i < 80; i++) funken.push({ f: (Math.random() * 150) | 0, u: Math.random(), v: (Math.random() < 0.5 ? -1 : 1) * (0.05 + Math.random() * 0.18), s: Math.random() });
    },
    resize(w, h) { cx = w / 2; cy = h * 0.46; R = Math.min(w * 0.2, h * 0.27); J.orbit = { x: cx, y: cy + R * 0.2, r: R * 1.1 }; },
    draw(ctx, w, h, S) {
      const t = S.t, lv = S.level, denk = S.think, energie = Math.min(1, lv + denk * 0.6 + S.pulse * 0.5);
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(w, h) * 0.8);
      bg.addColorStop(0, "#0b2a6e"); bg.addColorStop(0.35, "#061a46"); bg.addColorStop(1, "#01050f");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      ctx.globalCompositeOperation = "lighter";

      // Leuchten hinter der Säule
      const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, R * 1.8);
      g.addColorStop(0, rgba([90, 150, 255], 0.35 + energie * 0.25)); g.addColorStop(0.5, rgba([60, 110, 255], 0.1)); g.addColorStop(1, rgba([40, 80, 255], 0));
      ctx.fillStyle = g; ctx.fillRect(cx - R * 2, cy - R * 2, R * 4, R * 4);

      // flache Umlaufbahn und Plattform
      ctx.strokeStyle = rgba([120, 170, 255], 0.22); ctx.lineWidth = 1;
      ctx.beginPath(); ctx.ellipse(cx, cy + R * 0.25, R * 2.1, R * 0.62, 0, 0, TAU); ctx.stroke();
      ctx.setLineDash([3, 9]); ctx.beginPath(); ctx.ellipse(cx, cy + R * 0.25, R * 2.5, R * 0.75, 0, 0, TAU); ctx.stroke(); ctx.setLineDash([]);
      const py = cy + R * 1.5;
      const pg = ctx.createRadialGradient(cx, py, 0, cx, py, R * 1.1);
      pg.addColorStop(0, rgba([110, 170, 255], 0.5 + energie * 0.3)); pg.addColorStop(1, rgba([60, 110, 255], 0));
      ctx.save(); ctx.translate(cx, py); ctx.scale(1, 0.22); ctx.translate(-cx, -py);
      ctx.fillStyle = pg; ctx.beginPath(); ctx.arc(cx, py, R * 1.1, 0, TAU); ctx.fill(); ctx.restore();

      // Fäden
      ctx.lineCap = "round";
      const hell = 0.75 + energie * 0.6;
      for (const f of faeden) {
        ctx.beginPath();
        for (let i = 0; i <= 26; i++) {
          const u = f.von + (f.bis - f.von) * i / 26, p = punkt(f, u, t, S, h);
          i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]);
        }
        ctx.strokeStyle = rgba(FARBEN[f.c], Math.min(0.6, f.a * hell));
        ctx.lineWidth = f.b;
        ctx.stroke();
      }
      // heller Kern der Säule
      ctx.save(); ctx.translate(cx, cy); ctx.scale(0.32, 1.25);
      const kg = ctx.createRadialGradient(0, 0, 0, 0, 0, R);
      kg.addColorStop(0, rgba([225, 238, 255], 0.22 + energie * 0.18)); kg.addColorStop(0.6, rgba([170, 200, 255], 0.07)); kg.addColorStop(1, "rgba(170,200,255,0)");
      ctx.fillStyle = kg; ctx.beginPath(); ctx.arc(0, 0, R, 0, TAU); ctx.fill(); ctx.restore();

      // Funken wandern entlang der Fäden
      const sp = J.sprite(150, 200, 255), spH = J.sprite(235, 245, 255, true);
      const aktiv = Math.round(funken.length * (0.45 + denk * 0.55 + lv * 0.3));
      for (let i = 0; i < Math.min(aktiv, funken.length); i++) {
        const k = funken[i];
        k.u += k.v * S.dt * (1 + denk * 2);
        if (k.u > 1) k.u -= 1; if (k.u < 0) k.u += 1;
        const f = faeden[k.f], u = f.von + (f.bis - f.von) * k.u, p = punkt(f, u, t, S, h);
        const s = 3 + k.s * 5 + lv * 4;
        glow(ctx, sp, p[0], p[1], s * 4, 0.35);
        glow(ctx, spH, p[0], p[1], s, 0.95);
      }
      // ein paar Lichtpunkte schweben um die Säule
      for (let i = 0; i < 18; i++) {
        const a = t * 0.15 + i * 2.1, rr = R * (0.9 + (i % 5) * 0.25);
        glow(ctx, spH, cx + Math.cos(a) * rr * 1.6, cy + R * 0.25 + Math.sin(a) * rr * 0.4, 3 + (i % 3), 0.5);
      }
      ctx.globalAlpha = 1;
    }
  });
})();
