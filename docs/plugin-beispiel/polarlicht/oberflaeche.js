/* Project FreeJarvis · Beispiel-Plugin „Polarlicht“: eine Oberfläche. © Max Kröner
   Eine Oberfläche ist nur ein Zeichenskript. Sie spricht ausschließlich mit dem Adapter window.JarvisBuehne:
     J.registerTheme({ maus, init(J), resize(w, h), draw(ctx, w, h, S) })
     S.level (Stimme 0–1), S.think, S.listen, S.speak, S.mic, S.pulse, S.t (Zeit), S.dt
     J.sprite(r, g, b, hart) = Leucht-Sprite, J.glowAt(ctx, sprite, x, y, groesse, alpha) = reagiert auf die Maus
     J.orbit = { x, y, r } = Mittelpunkt, um den die Bots kreisen */
"use strict";
(function () {
  const J = window.JarvisBuehne;
  let cx = 0, cy = 0, R = 200;
  const sterne = [];
  for (let i = 0; i < 260; i++) sterne.push({ x: Math.random(), y: Math.random() * 0.7, s: Math.random(), p: Math.random() * 6.28 });
  J.registerTheme({
    id: "p_polarlicht", maus: "wirbel",
    resize(w, h) { cx = w / 2; cy = h * 0.47; R = Math.min(w, h) * 0.3; J.orbit = { x: cx, y: cy, r: R }; },
    draw(ctx, w, h, S) {
      const t = S.t;
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      const bg = ctx.createLinearGradient(0, 0, 0, h); bg.addColorStop(0, "#01040c"); bg.addColorStop(1, "#04121a");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      for (const s of sterne) { ctx.globalAlpha = 0.25 + 0.5 * Math.sin(t * (0.5 + s.s) + s.p) ** 2; ctx.fillStyle = "#fff"; ctx.fillRect(s.x * w, s.y * h, 1.2, 1.2); }
      ctx.globalCompositeOperation = "lighter";
      const gruen = J.sprite(61, 255, 176), hell = J.sprite(201, 255, 240, true);
      for (let band = 0; band < 3; band++) {
        for (let i = 0; i <= 90; i++) {
          const u = i / 90, x = w * (0.08 + u * 0.84);
          const welle = Math.sin(u * 7 + t * (0.5 + band * 0.2) + band) * 40 + Math.sin(u * 17 - t * 0.9) * 12 * (1 + S.level * 2);
          const y = h * (0.28 + band * 0.08) + welle;
          for (let k = 0; k < 6; k++) J.glowAt(ctx, gruen, x, y + k * 16, 22 - k * 2, (0.12 - k * 0.016) * (1 + S.level + S.think * 0.6));
        }
      }
      J.glowAt(ctx, hell, cx, cy, R * (0.35 + S.level * 0.2 + S.pulse * 0.1), 0.8);
      if (S.listen > 0.1) J.glowAt(ctx, gruen, cx, cy, R * (1 + S.mic), S.listen * 0.3);
      ctx.globalAlpha = 1;
    }
  });
})();
