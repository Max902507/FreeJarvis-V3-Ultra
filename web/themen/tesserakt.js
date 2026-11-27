/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Oberfläche „Tesserakt“ (aus 2.1, für 3.0 aufgewertet).
   Vierdimensionaler Würfel mit gläsernen Flächen, Nachleuchten der Bewegung, Lichtimpulsen auf den Kanten und
   Bloom. Nur die Szene: zeichnet in die Leinwand der Zentrale. Läuft über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, $ = id => window.JarvisBuehne.feld(id), TAU = Math.PI * 2;
  const cap = J => { const nm = (J.settings.name || "Jarvis").toUpperCase(); $("thName").textContent = nm; window.JarvisBuehne.titel = nm + " · Tesserakt";
    J.on("state", s => { $("thState").textContent = "tesserakt · " + { idle: "bereit", listening: "hört zu", thinking: "denkt nach", speaking: "spricht" }[s]; }); };
  const rnd = Math.random, gauss = () => (rnd() + rnd() + rnd() + rnd() - 2) / 2;
  let cx = 0, cy = 0, R = 200, rot = 0;
  const V = [], E = [], dust = [], FL = [], PULSE = []; let r1 = 0, r2 = 0, r3 = 0, blo = null, bc = null;
  function bloom(ctx, a) {
    const c = ctx.canvas, T = ctx.getTransform(), bw = Math.max(1, c.width >> 2), bh = Math.max(1, c.height >> 2);
    if (blo.width !== bw || blo.height !== bh) { blo.width = bw; blo.height = bh; }
    bc.globalCompositeOperation = "copy"; bc.drawImage(c, 0, 0, bw, bh);
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = a;
    ctx.drawImage(blo, 0, 0, c.width, c.height); ctx.setTransform(T); ctx.globalAlpha = 1;
  }
  J.registerTheme({
    id: "tesserakt", maus: "abstossen",
    init(J) {
      cap(J);
      for (let i = 0; i < 16; i++) V.push([i & 1 ? 1 : -1, i & 2 ? 1 : -1, i & 4 ? 1 : -1, i & 8 ? 1 : -1]);
      for (let i = 0; i < 16; i++) for (let b = 0; b < 4; b++) { const j = i ^ (1 << b); if (i < j) E.push([i, j, b]); }
      // Flächen: Paare von Achsen a<b, die anderen beiden Koordinaten fest
      for (let a = 0; a < 4; a++) for (let b = a + 1; b < 4; b++) for (let f = 0; f < 4; f++) {
        const rest = [0, 1, 2, 3].filter((x) => x !== a && x !== b), basis = (f & 1 ? 1 << rest[0] : 0) | (f & 2 ? 1 << rest[1] : 0);
        FL.push([basis, basis | (1 << a), basis | (1 << a) | (1 << b), basis | (1 << b)]);
      }
      blo = document.createElement("canvas"); bc = blo.getContext("2d");
      for (let i = 0; i < 180; i++) dust.push({ x: gauss() * 2.2, y: gauss() * 1.6, z: gauss() * 2, p: rnd() * TAU });
    },
    resize(w, h) { cx = w / 2; cy = h * 0.46; R = Math.min(w * 0.1, h * 0.12); J.orbit = { x: cx, y: cy, r: R * 2.4 }; },
    draw(ctx, w, h, S) {
      const t = S.t, dt = S.dt, sp = J.sprite, k0 = 1 + S.think * 3 + S.speak * 0.6;
      r1 += dt * 0.42 * k0; r2 += dt * 0.27 * k0; r3 += dt * 0.19;
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(w, h) * 0.75);
      bg.addColorStop(0, "#111433"); bg.addColorStop(0.5, "#070818"); bg.addColorStop(1, "#020206");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      ctx.globalCompositeOperation = "lighter";
      const br = R * (1 + S.level * 0.1 + S.pulse * 0.05), c3 = Math.cos(r3), s3 = Math.sin(r3);
      const W4 = 3.1 - S.level * 0.5, F = 4.5;
      J.glowAt(ctx, sp(90, 100, 255), cx, cy, br * 4.6, 0.26 + S.level * 0.22);
      const sD = sp(170, 180, 255, true);
      for (const d of dust) { const x = d.x * c3 + d.z * s3, z = -d.x * s3 + d.z * c3, k = F / (F + z); J.glowAt(ctx, sD, cx + x * br * k, cy + d.y * br * k, 3 * k, 0.2 + 0.3 * Math.sin(t + d.p) ** 2); }
      const proj = (r1, r2, r3) => {
        const c1 = Math.cos(r1), s1 = Math.sin(r1), c2 = Math.cos(r2), s2 = Math.sin(r2), c3 = Math.cos(r3), s3 = Math.sin(r3);
        return V.map(v => {
          let x = v[0], y = v[1], z = v[2], q = v[3];
          let a = x * c1 - q * s1; q = x * s1 + q * c1; x = a;            // Drehung in der Ebene x-w
          a = y * c2 - z * s2; z = y * s2 + z * c2; y = a;                // Drehung in der Ebene y-z
          a = z * c1 - q * s1 * 0.6; q = z * s1 * 0.6 + q * c1; z = a;    // Drehung in der Ebene z-w
          const k4 = W4 / (W4 + q * 0.9); x *= k4; y *= k4; z *= k4;      // 4D -> 3D
          a = x * c3 + z * s3; z = -x * s3 + z * c3; x = a;
          const k = F / (F + z); return [cx + x * br * k, cy + y * br * k, z, k4 * k];
        });
      };
      const P = proj(r1, r2, r3);
      // Nachleuchten: frühere Lagen der Bewegung, schwach
      const k1 = 0.42 * k0, k2 = 0.27 * k0;
      for (let g = 4; g >= 1; g--) {
        const G = proj(r1 - g * 0.07 * k1, r2 - g * 0.07 * k2, r3);
        ctx.strokeStyle = `rgba(150,140,255,${0.07 * (1 - g / 5)})`; ctx.lineWidth = 1.5; ctx.beginPath();
        for (const [i, j] of E) { ctx.moveTo(G[i][0], G[i][1]); ctx.lineTo(G[j][0], G[j][1]); }
        ctx.stroke();
      }
      // Gläserne Flächen, vorn heller
      for (const f of FL) {
        const z = (P[f[0]][2] + P[f[1]][2] + P[f[2]][2] + P[f[3]][2]) / 4, d = (P[f[0]][3] + P[f[2]][3]) / 2;
        ctx.fillStyle = `rgba(130,120,255,${Math.max(0, 0.035 - z * 0.012) * d * (1 + S.level + S.think * 0.6)})`;
        ctx.beginPath(); ctx.moveTo(P[f[0]][0], P[f[0]][1]); for (let i = 1; i < 4; i++) ctx.lineTo(P[f[i]][0], P[f[i]][1]); ctx.closePath(); ctx.fill();
      }
      const COL = ["140,150,255", "190,150,255", "120,200,255", "255,255,255"];
      for (const [i, j, b] of E) { const a = P[i], c = P[j], dep = (a[3] + c[3]) / 2;
        for (const wdt of [9, 3, 1.1]) { ctx.strokeStyle = `rgba(${wdt < 2 ? "235,238,255" : COL[b]},${(wdt > 5 ? 0.06 : wdt > 2 ? 0.26 : 0.8) * Math.min(1.4, dep) * (1 + S.level * 0.8) * (b === 3 ? 0.8 + 0.4 * Math.sin(t * 3) ** 2 : 1)})`; ctx.lineWidth = wdt * dep; ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(c[0], c[1]); ctx.stroke(); } }
      // Lichtimpulse auf den Kanten
      if (Math.random() < S.dt * (4 + S.think * 30 + S.speak * 10) && PULSE.length < 40) PULSE.push({ e: (Math.random() * E.length) | 0, p: 0, v: 0.8 + Math.random() });
      const sP = sp(240, 240, 255, true);
      for (let i = PULSE.length - 1; i >= 0; i--) {
        const pu = PULSE[i]; pu.p += S.dt * pu.v; if (pu.p > 1) { PULSE.splice(i, 1); continue; }
        const [a, b] = E[pu.e], A = P[a], B = P[b];
        for (let s = 0; s < 5; s++) { const q = Math.max(0, pu.p - s * 0.05); J.glowAt(ctx, sP, A[0] + (B[0] - A[0]) * q, A[1] + (B[1] - A[1]) * q, (12 - s * 2) * A[3], 0.9 * (1 - s / 5)); }
      }
      // Äußere Ringe
      ctx.lineWidth = 1; ctx.strokeStyle = `rgba(150,160,255,${0.22 + S.think * 0.2})`;
      ctx.beginPath(); ctx.ellipse(cx, cy, br * 2.3, br * 0.5, -0.25 + Math.sin(t * 0.2) * 0.05, 0, TAU); ctx.stroke();
      ctx.strokeStyle = `rgba(190,150,255,${0.14 + S.think * 0.2})`;
      ctx.beginPath(); ctx.ellipse(cx, cy, br * 2.1, br * 0.42, 0.6, 0, TAU); ctx.stroke();
      for (let i = 0; i < 2; i++) { const a = t * (0.5 + S.think) + i * Math.PI, rw = i ? 2.1 : 2.3, rh = i ? 0.42 : 0.5, ro = i ? 0.6 : -0.25;
        const x = Math.cos(a) * br * rw, y = Math.sin(a) * br * rh; J.glowAt(ctx, sP, cx + x * Math.cos(ro) - y * Math.sin(ro), cy + x * Math.sin(ro) + y * Math.cos(ro), 12, Math.sin(a) > 0 ? 0.9 : 0.35); }
      const sV = sp(225, 230, 255, true);
      for (const p of P) J.glowAt(ctx, sV, p[0], p[1], (9 + S.level * 12) * p[3], 0.95);
      const core = br * (0.14 + S.level * 0.24 + S.pulse * 0.08);
      J.glowAt(ctx, sp(150, 160, 255), cx, cy, core * 4.4, 0.6); J.glowAt(ctx, sp(250, 250, 255, true), cx, cy, core * 1.2, 0.95);
      if (S.listen > 0.3) { ctx.strokeStyle = `rgba(190,200,255,${(S.listen - 0.3) * 0.4 + S.mic * 0.5})`; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(cx, cy, br * (2.6 + S.mic * 0.4), 0, TAU); ctx.stroke(); }
      bloom(ctx, 0.42);
      ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over";
    }
  });
})();
