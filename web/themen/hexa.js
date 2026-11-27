/* Project FreeJarvis · Oberfläche „Hexa“. © Max Kröner
   Eine Kugel aus Sechseck-Kacheln im Inneren mehrerer breiter, gekippter Ringe aus hellen und dunklen Segmenten,
   davor und dahinter (echte Tiefe). Kleine Kacheln schweben vorbei. Denken: einzelne Kacheln leuchten mit
   Dreiecks-Zeichen auf. Sprechen: die Ringe drehen und leuchten mit der Stimme. Zuhören: die Ringe ziehen sich zusammen.
   Nur die Szene: zeichnet über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, TAU = Math.PI * 2;
  const glow = (c, spr, x, y, g, a) => { J.glowAt(c, spr, x, y, g, a); c.globalAlpha = 1; };
  let cx = 0, cy = 0, R = 200;
  const kacheln = [], chips = [];
  const ROSA = [255, 110, 170], HELL = [255, 220, 235], BLAU = [120, 150, 255];
  const rgba = (c, a) => "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")";
  // Ringe: Radius (×R), Kippung, Drehung der Kippachse, Breite (×R), Tempo, Segmentmuster
  const RINGE = [
    { r: 1.18, kx: 1.15, ky: 0.15, b: 0.12, v: 0.22, seg: [0.9, 0.1, 0.35, 0.05, 0.6, 0.15] },
    { r: 1.34, kx: 1.3, ky: -0.35, b: 0.06, v: -0.15, seg: [0.3, 0.2, 0.1, 0.1, 0.5, 0.3] },
    { r: 1.05, kx: 0.55, ky: 0.7, b: 0.025, v: 0.3, seg: [1.4, 0.4] },
    { r: 1.45, kx: 1.4, ky: 0.05, b: 0.012, v: 0.05, seg: [2, 0.02] },
  ];

  function drehen(p, ay, ax) {
    const ca = Math.cos(ay), sa = Math.sin(ay), cb = Math.cos(ax), sb = Math.sin(ax);
    const x = p[0] * ca - p[2] * sa, z = p[0] * sa + p[2] * ca;
    return [x, p[1] * cb - z * sb, p[1] * sb + z * cb];
  }

  const maus = { x: 0, y: 0 };
  function ringPunkte(ring, t, tempo) {
    const out = [], n = 160, phase = t * ring.v * tempo;
    for (let i = 0; i <= n; i++) {
      const a = i / n * TAU;
      let p = [Math.cos(a), 0, Math.sin(a)];
      p = drehen(p, ring.ky + t * 0.03 + maus.y, ring.kx + maus.x);
      out.push({ p, a: a - phase });
    }
    return out;
  }

  J.registerTheme({
    id: "hexa", maus: "wirbel",
    init() {
      const n = 300, gold = Math.PI * (3 - Math.sqrt(5));
      for (let i = 0; i < n; i++) {
        const y = 1 - (i / (n - 1)) * 2, r = Math.sqrt(1 - y * y), a = gold * i;
        kacheln.push({ p: [Math.cos(a) * r, y, Math.sin(a) * r], leucht: 0, ph: Math.random() * TAU });
      }
      for (let i = 0; i < 9; i++) chips.push({ a: Math.random() * TAU, r: 1.6 + Math.random() * 0.8, y: (Math.random() - 0.5) * 1.6, v: 0.05 + Math.random() * 0.1, s: 4 + Math.random() * 6 });
    },
    resize(w, h) { cx = w / 2; cy = h * 0.47; R = Math.min(w * 0.2, h * 0.24); J.orbit = { x: cx, y: cy, r: R * 1.35 }; },
    draw(ctx, w, h, S) {
      const t = S.t, lv = S.level, denk = S.think, mic = S.mic * S.listen;
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(w, h) * 0.8);
      bg.addColorStop(0, "#1a0b16"); bg.addColorStop(0.45, "#0c070c"); bg.addColorStop(1, "#050306");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      // Kreuzraster
      ctx.strokeStyle = "rgba(255,180,210,0.07)"; ctx.lineWidth = 1; ctx.beginPath();
      for (let x = cx % 70; x < w; x += 70) for (let y = cy % 70; y < h; y += 70) { ctx.moveTo(x - 4, y); ctx.lineTo(x + 4, y); ctx.moveTo(x, y - 4); ctx.lineTo(x, y + 4); }
      ctx.stroke();

      const m = J.maus, ay = t * (0.1 + denk * 0.3) + m.an * ((m.sx - cx) / w) * 0.9, ax = 0.2 + m.an * ((m.sy - cy) / h) * 0.6;
      const tempo = 1 + lv * 2.5 + denk * 1.5, zus = 1 - mic * 0.12;
      maus.y = m.an * ((m.sx - cx) / w) * 0.5; maus.x = m.an * ((m.sy - cy) / h) * 0.3;
      const ringe = RINGE.map((r) => ({ r, pts: ringPunkte(r, t, tempo) }));

      // Ringhälften zeichnen (hinten: z < 0, vorne: z >= 0)
      const ringZeichnen = (vorne) => {
        for (const { r, pts } of ringe) {
          const rr = R * r.r * zus, gesamt = r.seg.reduce((a, b) => a + b, 0);
          for (let i = 0; i < pts.length - 1; i++) {
            const A = pts[i].p, B = pts[i + 1].p;
            if ((A[2] >= 0) !== vorne) continue;
            let pos = ((pts[i].a % gesamt) + gesamt) % gesamt, k = 0;
            while (pos > r.seg[k]) { pos -= r.seg[k]; k = (k + 1) % r.seg.length; }
            const tiefe = 0.45 + A[2] * 0.55, breite = R * r.b * (0.6 + 0.4 * (A[2] + 1) / 2) * (1 + lv * 0.4);
            const hellSeg = k % 2 === 0, farbe = hellSeg ? (k === 0 ? HELL : ROSA) : ROSA;
            ctx.strokeStyle = rgba(farbe, hellSeg ? (0.45 + 0.5 * tiefe) * (0.85 + lv * 0.5) : 0.1);
            ctx.lineWidth = Math.max(1, breite);
            ctx.beginPath(); ctx.moveTo(cx + A[0] * rr, cy + A[1] * rr); ctx.lineTo(cx + B[0] * rr, cy + B[1] * rr); ctx.stroke();
          }
          // kleine Dreiecks-Marken auf dem Ring
          for (let j = 0; j < 3; j++) {
            const P = pts[(Math.floor((t * 6 * r.v * tempo + j * 53) % (pts.length - 1)) + pts.length - 1) % (pts.length - 1)];
            const A = P.p; if ((A[2] >= 0) !== vorne) continue;
            const x = cx + A[0] * rr * 1.04, y = cy + A[1] * rr * 1.04;
            ctx.fillStyle = rgba(HELL, 0.85); ctx.beginPath(); ctx.moveTo(x, y - 5); ctx.lineTo(x + 5, y + 4); ctx.lineTo(x - 5, y + 4); ctx.closePath(); ctx.fill();
          }
        }
      };
      ctx.globalCompositeOperation = "lighter";
      ctx.lineCap = "butt";
      ringZeichnen(false);

      // Kugel aus Sechsecken
      const r = R * 0.62 * (1 + lv * 0.05 + S.pulse * 0.03);
      const kern = ctx.createRadialGradient(cx, cy, 0, cx, cy, r * 1.1);
      kern.addColorStop(0, rgba(ROSA, 0.35 + lv * 0.25)); kern.addColorStop(0.6, rgba(ROSA, 0.12)); kern.addColorStop(1, rgba(ROSA, 0));
      ctx.fillStyle = kern; ctx.beginPath(); ctx.arc(cx, cy, r * 1.1, 0, TAU); ctx.fill();
      const groesse = 0.12;
      if (denk > 0.3 && Math.random() < 0.15 * denk) kacheln[(Math.random() * kacheln.length) | 0].leucht = 1;
      ctx.lineWidth = 1;
      for (const k of kacheln) {
        const p = drehen(k.p, ay, ax);
        k.leucht = Math.max(0, k.leucht - S.dt * 0.5);
        if (p[2] < -0.2) continue;
        // Sechseck tangential zur Kugel
        const n = p, hilf = Math.abs(n[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
        let e = [hilf[1] * n[2] - hilf[2] * n[1], hilf[2] * n[0] - hilf[0] * n[2], hilf[0] * n[1] - hilf[1] * n[0]];
        const el = Math.hypot(e[0], e[1], e[2]); e = e.map((x) => x / el);
        const f = [n[1] * e[2] - n[2] * e[1], n[2] * e[0] - n[0] * e[2], n[0] * e[1] - n[1] * e[0]];
        ctx.beginPath();
        for (let i = 0; i <= 6; i++) {
          const a = i / 6 * TAU, q = [n[0] + groesse * (Math.cos(a) * e[0] + Math.sin(a) * f[0]), n[1] + groesse * (Math.cos(a) * e[1] + Math.sin(a) * f[1]), n[2] + groesse * (Math.cos(a) * e[2] + Math.sin(a) * f[2])];
          i ? ctx.lineTo(cx + q[0] * r, cy + q[1] * r) : ctx.moveTo(cx + q[0] * r, cy + q[1] * r);
        }
        const tiefe = Math.max(0, (p[2] + 0.2) / 1.2);
        ctx.strokeStyle = rgba(ROSA, 0.15 + 0.5 * tiefe);
        ctx.stroke();
        ctx.fillStyle = rgba(ROSA, 0.03 + 0.05 * tiefe);
        ctx.fill();
        if (k.leucht > 0.02) {                       // Denken: Dreieck in der Kachel leuchtet
          ctx.fillStyle = rgba(k.ph > Math.PI ? BLAU : HELL, 0.7 * k.leucht * tiefe);
          ctx.beginPath();
          for (let i = 0; i < 3; i++) {
            const a = i / 3 * TAU + k.ph, q = [n[0] + groesse * 0.6 * (Math.cos(a) * e[0] + Math.sin(a) * f[0]), n[1] + groesse * 0.6 * (Math.cos(a) * e[1] + Math.sin(a) * f[1])];
            i ? ctx.lineTo(cx + q[0] * r, cy + q[1] * r) : ctx.moveTo(cx + q[0] * r, cy + q[1] * r);
          }
          ctx.closePath(); ctx.fill();
        }
      }
      // inneres Raster (wie ein Scanner)
      ctx.strokeStyle = rgba(ROSA, 0.12);
      for (let i = 1; i < 6; i++) { ctx.beginPath(); ctx.ellipse(cx, cy, r * 0.85, r * 0.85 * Math.abs(Math.sin(t * 0.4 + i)), 0, 0, TAU); ctx.stroke(); }
      ctx.strokeStyle = rgba(HELL, 0.35); ctx.beginPath(); ctx.arc(cx, cy, r * 0.55 * (1 + lv * 0.3), 0, TAU); ctx.stroke();
      glow(ctx, J.sprite(255, 150, 200), cx, cy, r * (0.9 + lv * 0.6), 0.25 + lv * 0.35);

      ringZeichnen(true);

      // schwebende kleine Kacheln
      for (const c of chips) {
        const a = c.a + t * c.v, x = cx + Math.cos(a) * R * c.r, y = cy + c.y * R + Math.sin(a) * R * 0.3;
        ctx.fillStyle = rgba(HELL, 0.55); ctx.beginPath();
        for (let i = 0; i < 6; i++) { const b = i / 6 * TAU + t * 0.5; i ? ctx.lineTo(x + Math.cos(b) * c.s, y + Math.sin(b) * c.s) : ctx.moveTo(x + Math.cos(b) * c.s, y + Math.sin(b) * c.s); }
        ctx.closePath(); ctx.fill();
        glow(ctx, J.sprite(255, 170, 210), x, y, c.s * 5, 0.25);
      }
      // feine äußere Linien
      ctx.strokeStyle = rgba(HELL, 0.18); ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(cx, cy, R * 1.62, -0.6 + t * 0.02, 1.4 + t * 0.02); ctx.stroke();
      ctx.beginPath(); ctx.arc(cx, cy, R * 1.7, 2.2 - t * 0.03, 3.6 - t * 0.03); ctx.stroke();
      ctx.globalAlpha = 1;
    }
  });
})();
