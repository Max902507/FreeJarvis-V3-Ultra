/* Project FreeJarvis · Oberfläche „Gehirn“ (aus dem Max-Klon übernommen). © Max Kröner
   Gehirn in Seitenansicht aus rund 700 Glaskugel-Knoten mit feinem Netz. Blitze laufen über die Bahnen, am Rand
   zucken Funken, schräge Ringe mit wandernden Punkten kreisen darum. Denken = mehr Blitze und Pulsieren, Sprechen =
   das Gehirn leuchtet mit der Stimme, Zuhören = Signale laufen nach innen. Dreht sich leicht zur Maus.
   Nur die Szene: zeichnet in die Leinwand der Zentrale, über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, TAU = Math.PI * 2;
  const BASIS = [255, 150, 40];                         // Grundton aus dem Max-Klon (orange), wird auf die Grundfarbe gedreht
  const mixc = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
  const col = (c, a, l) => { l = l || 0; return "rgba(" + ((c[0] + (255 - c[0]) * l) | 0) + "," + ((c[1] + (255 - c[1]) * l) | 0) + "," + ((c[2] + (255 - c[2]) * l) | 0) + "," + a + ")"; };
  const K = (a, l) => col(BASIS, a, l);
  function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  const rand = rng(11);

  // ------------------------------------------------------------------ Gehirn-Punkte (feste Verteilung)
  const UMRISS = [[0, -.62], [.32, -.58], [.58, -.46], [.78, -.26], [.9, -.04], [.88, .14], [.74, .26], [.52, .3], [.42, .36], [.3, .5], [.08, .56], [-.15, .5], [-.35, .36], [-.6, .3], [-.82, .18], [-.92, -.02], [-.88, -.24], [-.72, -.44], [-.46, -.58], [-.22, -.63]];
  function innen(x, y) {
    let c = false;
    for (let i = 0, j = UMRISS.length - 1; i < UMRISS.length; j = i++) {
      const xi = UMRISS[i][0], yi = UMRISS[i][1], xj = UMRISS[j][0], yj = UMRISS[j][1];
      if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi)) c = !c;
    }
    return c;
  }
  const dicke = (x, y) => 0.46 * Math.sqrt(Math.max(0.04, 1 - 0.75 * (x * x / 0.9 + y * y / 0.4)));
  const BR = [];
  while (BR.length < 600) {
    const x = rand() * 1.9 - 0.95, y = rand() * 1.25 - 0.66; if (!innen(x, y)) continue;
    const th = dicke(x, y), z = rand() < 0.72 ? (rand() < 0.5 ? -1 : 1) * th * (0.78 + 0.22 * rand()) : (rand() * 2 - 1) * th * 0.8;
    BR.push({ x, y, z, rand: !innen(x * 1.09, y * 1.09) });
  }
  for (let i = 0; i < 70; i++) { const u = rand() * TAU, rr = Math.sqrt(rand()); BR.push({ x: -0.56 + Math.cos(u) * 0.26 * rr, y: 0.43 + Math.sin(u) * 0.15 * rr, z: (rand() * 2 - 1) * 0.26 * Math.sqrt(1 - rr * rr * 0.8), rand: rr > 0.85 }); }   // Kleinhirn
  for (let i = 0; i < 16; i++) { const u = i / 15; BR.push({ x: -0.30 - 0.06 * u + (rand() - 0.5) * 0.04, y: 0.47 + 0.4 * u, z: (rand() - 0.5) * 0.06, rand: false }); }   // Hirnstamm
  const N = BR.length;
  BR.forEach((n) => { n.g = 0; n.adj = []; n.hub = rand() < 0.07; n.ph = rand() * TAU; });
  const hubs = [], raender = [];
  BR.forEach((n, i) => { if (n.hub) hubs.push(i); if (n.rand) raender.push(i); });
  const kanten = [];
  (function () {
    const gesehen = new Set();
    for (let i = 0; i < N; i++) {
      const a = BR[i], c = [];
      for (let j = 0; j < N; j++) { if (i === j) continue; const b = BR[j], d = Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z); if (d < 0.2) c.push([d, j]); }
      c.sort((p, q) => p[0] - q[0]);
      for (const [, j] of c.slice(0, 4)) {
        const key = i < j ? i * 4096 + j : j * 4096 + i; if (gesehen.has(key)) continue; gesehen.add(key);
        kanten.push({ a: i, b: j, k: (rand() - 0.5) * 0.3 }); a.adj.push(j); BR[j].adj.push(i);
      }
    }
  })();
  const px = new Float32Array(N), py = new Float32Array(N), pz = new Float32Array(N), ps = new Float32Array(N);

  // Glaskugel-Sprite
  const kugel = document.createElement("canvas"); kugel.width = kugel.height = 32;
  (function () {
    const g = kugel.getContext("2d");
    let gr = g.createRadialGradient(16, 16, 6, 16, 16, 16); gr.addColorStop(0, col(BASIS, 0.35)); gr.addColorStop(1, col(BASIS, 0));
    g.fillStyle = gr; g.fillRect(0, 0, 32, 32);
    gr = g.createRadialGradient(13, 12, 0, 16, 16, 9); gr.addColorStop(0, "rgba(255,255,255,.95)"); gr.addColorStop(0.22, col(mixc(BASIS, [255, 255, 255], 0.6), 0.7));
    gr.addColorStop(0.7, col(BASIS, 0.28)); gr.addColorStop(1, col(mixc(BASIS, [255, 255, 255], 0.3), 0.75));
    g.fillStyle = gr; g.beginPath(); g.arc(16, 16, 9, 0, 7); g.fill();
  })();

  // ------------------------------------------------------------------ Blitze und Funken
  let blitze = [], funken = [];
  function zacken(x1, y1, x2, y2, ausl, tiefe, out) {
    if (tiefe === 0) { out.push(x2, y2); return; }
    const mx = (x1 + x2) / 2 + (Math.random() - 0.5) * ausl, my = (y1 + y2) / 2 + (Math.random() - 0.5) * ausl;
    zacken(x1, y1, mx, my, ausl / 2, tiefe - 1, out); zacken(mx, my, x2, y2, ausl / 2, tiefe - 1, out);
  }
  function neuerBlitz() {
    let i = hubs[(Math.random() * hubs.length) | 0]; const pfad = [i];
    const a = Math.random() * TAU, dx = Math.cos(a), dy = Math.sin(a), L = 6 + ((Math.random() * 10) | 0);
    for (let k = 0; k < L; k++) {
      const n = BR[i]; let best = -1, bs = -1e9;
      for (const j of n.adj) { if (pfad.includes(j)) continue; const m = BR[j], sc = (m.x - n.x) * dx + (m.y - n.y) * dy + Math.random() * 0.05; if (sc > bs) { bs = sc; best = j; } }
      if (best < 0) break; pfad.push(best); i = best;
    }
    return pfad.length < 3 ? null : { pfad, alter: 0, leben: 0.2 + Math.random() * 0.55, jt: 0, P: null, Q: null, fl: 1, w: 0.7 + Math.random() * 0.7 };
  }
  function blitzBauen(b) {
    const P = new Path2D(), Q = new Path2D();
    P.moveTo(px[b.pfad[0]], py[b.pfad[0]]);
    for (let k = 0; k < b.pfad.length - 1; k++) {
      const a = b.pfad[k], c = b.pfad[k + 1], x1 = px[a], y1 = py[a], x2 = px[c], y2 = py[c], len = Math.hypot(x2 - x1, y2 - y1), out = [];
      zacken(x1, y1, x2, y2, len * 0.5, 3, out);
      for (let i = 0; i < out.length; i += 2) P.lineTo(out[i], out[i + 1]);
      if (Math.random() < 0.5) {
        const m = ((Math.random() * (out.length / 2)) | 0) * 2, bx = out[m], by = out[m + 1], an = Math.atan2(y2 - y1, x2 - x1) + (Math.random() < 0.5 ? 1 : -1) * (0.5 + Math.random() * 0.9), bl = len * (0.4 + Math.random() * 0.6), o2 = [];
        zacken(bx, by, bx + Math.cos(an) * bl, by + Math.sin(an) * bl, bl * 0.5, 3, o2);
        Q.moveTo(bx, by); for (let i = 0; i < o2.length; i += 2) Q.lineTo(o2[i], o2[i + 1]);
      }
    }
    b.P = P; b.Q = Q; b.fl = 0.55 + Math.random() * 0.45;
  }

  // ------------------------------------------------------------------ Ringe um das Gehirn
  const RINGE = [{ kipp: -0.35, r: 1.12, v: 0.22, n: 5 }, { kipp: 0.28, r: 1.26, v: -0.16, n: 4 }, { kipp: 0.05, r: 1.42, v: 0.1, n: 6 }];

  let cx = 0, cy = 0, S = 100;
  J.registerTheme({
    id: "gehirn", maus: "abstossen",
    init(J) { window.JarvisBuehne.titel = (J.settings.name || "Jarvis").toUpperCase() + " · Gehirn"; },
    resize(w, h) { cx = w / 2; cy = h * 0.47; S = Math.min(h * 0.38, w * 0.3) / 2.2; J.orbit = { x: cx, y: cy, r: S * 1.55 }; },
    draw(ctx, w, h, St) {
      const t = St.t, dt = St.dt, lv = St.level, denk = St.think, hoer = St.listen, sp = J.sprite;
      const energie = Math.min(1, lv * 1.2 + denk * 0.6 + St.pulse * 0.5 + St.mic * hoer);
      const pu = 0.5 + 0.5 * Math.sin(t * 5);
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(w, h) * 0.75);
      bg.addColorStop(0, "#1a0d03"); bg.addColorStop(0.5, "#0a0602"); bg.addColorStop(1, "#030201");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      ctx.globalCompositeOperation = "lighter";

      // Leuchten hinter dem Gehirn
      const R0 = S * 1.7 * (1 + lv * 0.08 + denk * 0.12 * pu);
      const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, R0);
      g.addColorStop(0, K(0.16 + energie * 0.18 + denk * 0.18 * pu)); g.addColorStop(0.6, K(0.05 + energie * 0.06)); g.addColorStop(1, K(0));
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(cx, cy, R0, 0, TAU); ctx.fill();

      // Projektion: langsames Schwenken, zur Maus geneigt
      const m = J.maus, mx = m.an * Math.max(-1, Math.min(1, (m.sx - cx) / (w / 2))), my = m.an * Math.max(-1, Math.min(1, (m.sy - cy) / (h / 2)));
      const yaw = 0.5 * Math.sin(t * 0.12) + mx * 0.45, pit = 0.1 * Math.sin(t * 0.08) + my * 0.15;
      const BSc = S * 1.72 * (1 + lv * 0.03 + St.pulse * 0.02);
      const cyw = Math.cos(yaw), syw = Math.sin(yaw), cp = Math.cos(pit), spn = Math.sin(pit);
      const f60 = dt * 60;
      for (let i = 0; i < N; i++) {
        const n = BR[i], x = n.x, y = n.y - 0.1, z = n.z;
        const x1 = x * cyw - z * syw, z1 = x * syw + z * cyw, y2 = y * cp - z1 * spn, z2 = y * spn + z1 * cp, s = 3.5 / (3.5 - z2);
        px[i] = cx + x1 * BSc * s; py[i] = cy + y2 * BSc * s; pz[i] = z2; ps[i] = s;
        n.g *= Math.pow(0.9, f60);
      }
      // feines Netz in vier Tiefen
      const eimer = [[], [], [], []];
      for (const E of kanten) { const d = (pz[E.a] + pz[E.b]) * 0.5; eimer[Math.max(0, Math.min(3, ((d + 0.5) * 4) | 0))].push(E); }
      for (let k = 0; k < 4; k++) {
        ctx.beginPath();
        for (const E of eimer[k]) { const ax = px[E.a], ay = py[E.a], bx = px[E.b], by = py[E.b]; ctx.moveTo(ax, ay); ctx.quadraticCurveTo((ax + bx) / 2 - (by - ay) * E.k, (ay + by) / 2 + (bx - ax) * E.k, bx, by); }
        ctx.lineWidth = 0.45 + k * 0.15; ctx.strokeStyle = K((0.05 + k * 0.05) * (0.8 + energie * 0.5), 0.6); ctx.stroke();
      }
      // Ringe mit wandernden Punkten
      ctx.lineWidth = 1;
      for (const r of RINGE) {
        const rr = S * 2.05 * r.r, ck = Math.cos(r.kipp), sk = Math.sin(r.kipp);
        ctx.strokeStyle = K(0.1 + energie * 0.08, 0.3); ctx.beginPath(); ctx.ellipse(cx, cy, rr, rr * 0.22, r.kipp, 0, TAU); ctx.stroke();
        for (let i = 0; i < r.n; i++) {
          const a = t * r.v * (1 + denk * 2) + i * TAU / r.n, ex = Math.cos(a) * rr, ey = Math.sin(a) * rr * 0.22;
          J.glowAt(ctx, sp(255, 190, 110, true), cx + ex * ck - ey * sk, cy + ex * sk + ey * ck, 9 + energie * 6, 0.5 + 0.4 * Math.sin(a));
        }
      }
      // Knoten (über glowAt: reagieren auf Maus und Klick-Wellen)
      const sKugel = S / 100;
      for (let i = 0; i < N; i++) {
        const n = BR[i], d = Math.max(0, Math.min(1, pz[i] + 0.5)), s = ps[i];
        const sz = (1.3 + d * 1.5) * s * sKugel * (1 + n.g * 0.5) * 3.6;
        J.glowAt(ctx, kugel, px[i], py[i], sz, Math.min(1, 0.25 + d * 0.5 + n.g * 0.3));
        if (n.hub || n.g > 0.3) {
          const fl = n.hub ? 0.55 + 0.45 * Math.sin(t * (2 + n.ph) + n.ph * 3) : 0, hs = (n.hub ? 9 + fl * 6 : 0) + n.g * 16;
          J.glowAt(ctx, sp(255, 170, 80), px[i], py[i], hs * 2, Math.min(0.95, (n.hub ? 0.25 + 0.35 * fl * (0.6 + energie) : 0) + n.g * 0.6));
        }
      }
      ctx.globalAlpha = 1;
      // Blitze
      const zustand = J.state, maxB = { idle: 3, thinking: 7, speaking: 6 + Math.round(lv * 4), listening: 4 }[zustand] || 3;
      const rate = ({ idle: 4, thinking: 18, speaking: 9 + lv * 10, listening: 6 }[zustand] || 4) * dt;
      if (blitze.length < maxB && Math.random() < rate) { const b = neuerBlitz(); if (b) blitze.push(b); }
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      blitze = blitze.filter((b) => {
        b.alter += dt; if (b.alter > b.leben) return false;
        b.jt -= dt; if (b.jt <= 0 || !b.P) { blitzBauen(b); b.jt = 0.05 + Math.random() * 0.05; }
        const a = Math.pow(1 - b.alter / b.leben, 0.6) * b.fl;
        ctx.globalAlpha = 1;
        ctx.lineWidth = 9 * b.w; ctx.strokeStyle = K(0.08 * a); ctx.stroke(b.P);
        ctx.lineWidth = 3.2 * b.w; ctx.strokeStyle = K(0.4 * a, 0.35); ctx.stroke(b.P);
        ctx.lineWidth = 1.3 * b.w; ctx.strokeStyle = K(0.95 * a, 0.9); ctx.stroke(b.P);
        ctx.lineWidth = 0.7; ctx.strokeStyle = K(0.5 * a, 0.65); ctx.stroke(b.Q);
        for (const j of b.pfad) BR[j].g = Math.max(BR[j].g, 0.7 * a);
        return true;
      });
      // Funken am Rand
      const frate = ({ idle: 0.8, thinking: 9, speaking: 4 + lv * 5, listening: 3 }[zustand] || 0.8) * dt;
      if (Math.random() < frate && raender.length) funken.push({ i: raender[(Math.random() * raender.length) | 0], alter: 0, leben: 0.12 + Math.random() * 0.3, len: 14 + Math.random() * 48, ang: (Math.random() - 0.5) * 0.9, P: null, jt: 0 });
      funken = funken.filter((s) => {
        s.alter += dt; if (s.alter > s.leben) return false;
        s.jt -= dt;
        if (s.jt <= 0 || !s.P) {
          const x0 = px[s.i], y0 = py[s.i], an = Math.atan2(y0 - cy, x0 - cx) + s.ang, out = [], P = new Path2D();
          zacken(x0, y0, x0 + Math.cos(an) * s.len, y0 + Math.sin(an) * s.len, s.len * 0.5, 4, out);
          P.moveTo(x0, y0); for (let i = 0; i < out.length; i += 2) P.lineTo(out[i], out[i + 1]); s.P = P; s.jt = 0.06;
        }
        const a = 1 - s.alter / s.leben;
        ctx.globalAlpha = 1; ctx.lineWidth = 2.4; ctx.strokeStyle = K(0.25 * a, 0.4); ctx.stroke(s.P);
        ctx.lineWidth = 0.9; ctx.strokeStyle = K(0.9 * a, 0.85); ctx.stroke(s.P);
        return true;
      });
      // Zuhören: Signale laufen von außen ins Gehirn
      if (hoer > 0.05) {
        for (let i = 0; i < 14; i++) {
          const a = i / 14 * TAU + t * 0.3, u = 1 - ((t * 0.6 + i * 0.137) % 1), rr = S * (1.2 + u * 1.6);
          J.glowAt(ctx, sp(255, 210, 150, true), cx + Math.cos(a) * rr, cy + Math.sin(a) * rr * 0.7, 8 + St.mic * 10, hoer * (1 - u) * 0.8);
        }
      }
      ctx.globalAlpha = 1;
    }
  });
})();
