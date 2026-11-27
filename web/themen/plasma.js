/* Project FreeJarvis · Oberfläche „Plasma“. © Max Kröner
   Klassischer Jarvis-HUD: blaue Plasmakugel mit elektrischen Fäden im Inneren, umgeben von vielen Präzisionsringen
   (Segmente, Skalen, bernsteinfarbene Markierungen) und einer Wellenform darunter. Zuhören: Ringe hellen auf und die
   Wellenform folgt dem Mikrofon. Denken: Ringe drehen schneller, Fäden zucken. Sprechen: Kugel pulsiert mit der Stimme.
   Nur die Szene: zeichnet über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, TAU = Math.PI * 2;
  const glow = (c, spr, x, y, g, a) => { J.glowAt(c, spr, x, y, g, a); c.globalAlpha = 1; };
  let cx = 0, cy = 0, R = 200, w0 = 0, h0 = 0;
  const C = [70, 200, 255], CH = [190, 245, 255], AMBER = [255, 196, 90];
  const rgba = (c, a) => "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")";
  const sterne = [], faeden = [], punkte = [];
  // Ringe: Radius (×R), Breite, Muster [Strich, Lücke] in Grad oder null, Tempo, Deckkraft, Bernstein?
  const RINGE = [
    [0.66, 2.2, null, 0.05, 0.9, false], [0.72, 7, [26, 6], -0.12, 0.55, false], [0.8, 1, [2, 3], 0.2, 0.6, false],
    [0.86, 3, [70, 14, 8, 14], 0.07, 0.75, false], [0.93, 1.2, null, 0, 0.35, false], [0.99, 10, [3, 2], -0.04, 0.22, false],
    [1.07, 2, [40, 30, 4, 20], 0.15, 0.7, false], [1.07, 2.5, [6, 84], 0.15, 0.95, true], [1.15, 1, null, 0, 0.3, false],
    [1.22, 4, [110, 70], -0.06, 0.5, false], [1.3, 1, [1, 6], 0.03, 0.45, false], [1.38, 2, [14, 120], -0.1, 0.8, true],
  ];

  J.registerTheme({
    id: "plasma", maus: "wirbel",
    init() {
      for (let i = 0; i < 260; i++) sterne.push({ x: Math.random(), y: Math.random(), s: Math.random(), p: Math.random() * TAU });
      for (let i = 0; i < 9; i++) faeden.push({ a: Math.random() * TAU, b: Math.random() * TAU, v: 0.4 + Math.random() * 0.9, p: Math.random() * TAU, d: 0.55 + Math.random() * 0.45 });
      for (let i = 0; i < 160; i++) {          // Funken im Inneren der Kugel (3D)
        const u = Math.random() * 2 - 1, a = Math.random() * TAU, r = Math.cbrt(Math.random()) * 0.92;
        punkte.push({ x: Math.sqrt(1 - u * u) * Math.cos(a) * r, y: u * r, z: Math.sqrt(1 - u * u) * Math.sin(a) * r, s: Math.random() });
      }
    },
    resize(w, h) { w0 = w; h0 = h; cx = w / 2; cy = h * 0.47; R = Math.min(w * 0.24, h * 0.27); J.orbit = { x: cx, y: cy, r: R * 1.25 }; },
    draw(ctx, w, h, S) {
      const t = S.t, lv = S.level, mic = S.mic * S.listen, energie = Math.min(1, lv + S.think * 0.6 + mic + S.pulse * 0.4);
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(w, h) * 0.8);
      bg.addColorStop(0, "#06223a"); bg.addColorStop(0.35, "#041422"); bg.addColorStop(1, "#01060c");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      // feines Punktraster und Sterne
      ctx.fillStyle = rgba(C, 0.05);
      for (let x = (cx % 28); x < w; x += 28) for (let y = (cy % 28); y < h; y += 28) ctx.fillRect(x, y, 1, 1);
      for (const s of sterne) { ctx.globalAlpha = 0.12 + 0.25 * Math.sin(t * (0.4 + s.s) + s.p) ** 2; ctx.fillStyle = "#bfe9ff"; ctx.fillRect(s.x * w, s.y * h, 1 + s.s, 1 + s.s); }
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = "lighter";

      // Halo
      const hr = R * (1.9 + energie * 0.2);
      const halo = ctx.createRadialGradient(cx, cy, R * 0.3, cx, cy, hr);
      halo.addColorStop(0, rgba(C, 0.22 + energie * 0.15)); halo.addColorStop(0.45, rgba(C, 0.06)); halo.addColorStop(1, rgba(C, 0));
      ctx.fillStyle = halo; ctx.beginPath(); ctx.arc(cx, cy, hr, 0, TAU); ctx.fill();

      // Ringe
      const tempo = 1 + S.think * 3 + lv * 0.8;
      for (const [rf, bw, muster, v, a, amber] of RINGE) {
        const r = R * rf * (1 + mic * 0.04 * rf);
        ctx.strokeStyle = rgba(amber ? AMBER : C, Math.min(1, a * (0.75 + energie * 0.4 + S.listen * 0.2)));
        ctx.lineWidth = bw;
        const start = t * v * tempo;
        if (!muster) { ctx.beginPath(); ctx.arc(cx, cy, r, 0, TAU); ctx.stroke(); continue; }
        const grad = Math.PI / 180;
        let winkel = start, i = 0;
        while (winkel < start + TAU - 0.001) {
          const len = muster[i % muster.length] * grad;
          if (i % 2 === 0) { ctx.beginPath(); ctx.arc(cx, cy, r, winkel, Math.min(winkel + len, start + TAU)); ctx.stroke(); }
          winkel += len; i++;
        }
      }
      // Skala mit langen und kurzen Strichen
      ctx.strokeStyle = rgba(C, 0.55); ctx.lineWidth = 1; ctx.beginPath();
      for (let i = 0; i < 180; i++) {
        const a = i / 180 * TAU - t * 0.02, l = i % 15 === 0 ? 12 : i % 5 === 0 ? 7 : 3, r = R * 1.45;
        ctx.moveTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r); ctx.lineTo(cx + Math.cos(a) * (r + l), cy + Math.sin(a) * (r + l));
      }
      ctx.stroke();
      // Peilmarke oben mit senkrechter Linie
      ctx.strokeStyle = rgba(C, 0.6); ctx.beginPath(); ctx.moveTo(cx, cy - R * 1.62); ctx.lineTo(cx, cy - R * 1.48); ctx.stroke();
      ctx.beginPath(); ctx.arc(cx, cy - R * 1.68, 5, 0, TAU); ctx.stroke();
      glow(ctx, J.sprite(CH[0], CH[1], CH[2], true), cx, cy - R * 1.68, 14, 0.8);
      // umlaufende Punkte auf den Ringen
      for (let i = 0; i < 6; i++) {
        const a = t * (0.3 + i * 0.07) * tempo + i * 1.1, r = R * (0.8 + i * 0.1);
        glow(ctx, J.sprite(i % 3 ? C[0] : AMBER[0], i % 3 ? C[1] : AMBER[1], i % 3 ? C[2] : AMBER[2], true), cx + Math.cos(a) * r, cy + Math.sin(a) * r, 10, 0.9);
      }

      // Plasmakugel
      const pr = R * 0.56 * (1 + lv * 0.07 + S.pulse * 0.03);
      const kugel = ctx.createRadialGradient(cx, cy, pr * 0.1, cx, cy, pr);
      kugel.addColorStop(0, rgba([30, 90, 160], 0.6)); kugel.addColorStop(0.7, rgba([20, 70, 140], 0.45)); kugel.addColorStop(0.93, rgba(C, 0.55)); kugel.addColorStop(1, rgba(CH, 0));
      ctx.fillStyle = kugel; ctx.beginPath(); ctx.arc(cx, cy, pr, 0, TAU); ctx.fill();
      for (let k = 0; k < 3; k++) { ctx.strokeStyle = rgba(CH, [0.9, 0.35, 0.12][k] * (0.7 + energie * 0.3)); ctx.lineWidth = [2, 6, 14][k]; ctx.beginPath(); ctx.arc(cx, cy, pr, 0, TAU); ctx.stroke(); }
      // Funken im Inneren (drehen sich)
      const ry = t * 0.25, cyw = Math.cos(ry), syw = Math.sin(ry);
      for (const p of punkte) {
        const x = p.x * cyw - p.z * syw, z = p.x * syw + p.z * cyw;
        glow(ctx, J.sprite(CH[0], CH[1], CH[2], true), cx + x * pr, cy + p.y * pr, 2 + p.s * 3, (0.15 + (z + 1) * 0.25) * (0.6 + energie * 0.5));
      }
      // elektrische Fäden: gekippte Großkreise mit Zittern, einer davon als helle „S“-Schleife
      ctx.lineCap = "round";
      const zittern = 0.02 + S.think * 0.06 + lv * 0.05;
      for (let f = 0; f < faeden.length; f++) {
        const F = faeden[f], a = F.a + t * F.v * 0.3 * tempo, b = F.b + t * 0.17;
        ctx.beginPath();
        for (let i = 0; i <= 64; i++) {
          const u = i / 64 * TAU, cu = Math.cos(u), su = Math.sin(u);
          let x = cu, y = su * Math.cos(b), z = su * Math.sin(b);
          const x2 = x * Math.cos(a) - z * Math.sin(a);
          const rr = pr * F.d * (1 + zittern * Math.sin(u * 9 + t * 12 + F.p));
          i ? ctx.lineTo(cx + x2 * rr, cy + y * rr) : ctx.moveTo(cx + x2 * rr, cy + y * rr);
        }
        ctx.strokeStyle = rgba(f === 0 ? CH : C, f === 0 ? 0.75 : 0.22 + energie * 0.2);
        ctx.lineWidth = f === 0 ? 2.4 : 1;
        ctx.stroke();
        if (f === 0) { ctx.strokeStyle = rgba(C, 0.25); ctx.lineWidth = 9; ctx.stroke(); }
      }
      glow(ctx, J.sprite(CH[0], CH[1], CH[2], true), cx, cy, pr * (0.5 + lv * 0.4), 0.35 + lv * 0.4);

      // Wellenform unten
      const wy = cy + R * 1.68, wb = R * 0.9, n = 48;
      const pegel = Math.max(lv, mic, 0.06 + S.think * 0.15);
      for (let i = 0; i < n; i++) {
        const u = i / (n - 1) - 0.5, huell = Math.cos(u * Math.PI) ** 2;
        const hoch = (3 + huell * 22 * pegel * (0.6 + 0.4 * Math.sin(t * 9 + i * 0.7) * Math.sin(t * 5.3 + i))) ;
        ctx.fillStyle = rgba(i % 7 === 3 ? CH : C, 0.5 + huell * 0.4);
        ctx.fillRect(cx + u * wb * 2 - 1.2, wy - hoch / 2, 2.4, hoch);
      }
      ctx.strokeStyle = rgba(C, 0.5); ctx.lineWidth = 1;
      for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(cx + s * (wb + 30), wy - 8); ctx.lineTo(cx + s * (wb + 18), wy); ctx.lineTo(cx + s * (wb + 30), wy + 8); ctx.stroke(); }
      ctx.globalAlpha = 1;
    }
  });
})();
