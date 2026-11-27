/* Project FreeJarvis · Formen der Bots (aus FreeJarvis 2.1 übernommen). © Max Kröner
   Zeichnet die 14 Bot-Formen auf ein Canvas: für die kreisenden Bots in der Zentrale und die Vorschau im Bot-Editor.
   Reines Canvas, kein HTML. window.JarvisFormen.zeichnen(ctx, form, x, y, r, farbeHex, zeit, phase, aktivitaet) */
"use strict";
(function () {
  const TAU = Math.PI * 2;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const rgbOf = (hex) => { const m = /^#?([0-9a-f]{6})$/i.exec(hex || ""); const n = m ? parseInt(m[1], 16) : 0x4fb6ff; return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
  const mix = (c, w) => c.map((v) => Math.round(v + (255 - v) * w));
  const rgba = (c, a) => "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")";
  const FORMEN = [["kugel", "Kugel"], ["wuerfel", "Würfel"], ["diamant", "Diamant"], ["pyramide", "Pyramide"], ["kristall", "Kristall"], ["ring", "Ring"], ["stern", "Stern"], ["atom", "Atom"], ["plasma", "Plasma"],
    ["punktmensch", "Punktmensch"], ["arc", "Arc-Reaktor"], ["hud", "HUD-Ring"], ["auge", "Cyber-Auge"], ["globus", "Datenglobus"]];

  const PH = (1 + Math.sqrt(5)) / 2;
  const POLY = {
    wuerfel: { v: [[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], f: [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [0, 3, 7, 4]], s: 0.62 },
    diamant: { v: [[1, 0, 0], [-1, 0, 0], [0, 1.35, 0], [0, -1.35, 0], [0, 0, 1], [0, 0, -1]], f: [[0, 2, 4], [0, 4, 3], [0, 3, 5], [0, 5, 2], [1, 2, 4], [1, 4, 3], [1, 3, 5], [1, 5, 2]], s: 0.82 },
    pyramide: { v: [[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], f: [[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]], s: 0.74 },
    kristall: { v: [[-1, PH, 0], [1, PH, 0], [-1, -PH, 0], [1, -PH, 0], [0, -1, PH], [0, 1, PH], [0, -1, -PH], [0, 1, -PH], [PH, 0, -1], [PH, 0, 1], [-PH, 0, -1], [-PH, 0, 1]],
      f: [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]], s: 0.55 }
  };
  function glow(ctx, x, y, r, c, a) {
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, rgba(c, a)); g.addColorStop(0.35, rgba(c, a * 0.35)); g.addColorStop(1, rgba(c, 0));
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  }
  function drawPoly(ctx, P, x, y, r, c, t, ph) {
    const a = t * 0.7 + ph, b = t * 0.45 + ph * 1.7, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), k = r * P.s;
    const pts = P.v.map(v => { const x1 = v[0] * ca + v[2] * sa, z1 = -v[0] * sa + v[2] * ca, y1 = v[1] * cb - z1 * sb, z2 = v[1] * sb + z1 * cb; return [x + x1 * k, y + y1 * k, z2]; });
    const faces = P.f.map(f => {
      const p0 = pts[f[0]], p1 = pts[f[1]], p2 = pts[f[2]];
      const ux = p1[0] - p0[0], uy = p1[1] - p0[1], uz = (p1[2] - p0[2]) * k, vx = p2[0] - p0[0], vy = p2[1] - p0[1], vz = (p2[2] - p0[2]) * k;
      let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const nl = Math.hypot(nx, ny, nz) || 1;
      const z = f.reduce((s, i) => s + pts[i][2], 0) / f.length; if (nz * z < 0) { nx = -nx; ny = -ny; nz = -nz; }
      return { f, z, li: clamp((-nx * 0.45 - ny * 0.7 + Math.abs(nz) * 0.55) / nl, -1, 1) };
    }).sort((p, q) => p.z - q.z);
    ctx.lineJoin = "round";
    for (const F of faces) {
      const front = F.z > 0, l = 0.5 + 0.5 * F.li;
      ctx.beginPath(); F.f.forEach((i, n) => n ? ctx.lineTo(pts[i][0], pts[i][1]) : ctx.moveTo(pts[i][0], pts[i][1])); ctx.closePath();
      ctx.fillStyle = rgba(mix(c, l * 0.55), front ? 0.2 + l * 0.42 : 0.1);
      ctx.fill();
      ctx.strokeStyle = rgba(mix(c, 0.55 + l * 0.4), front ? 0.9 : 0.28); ctx.lineWidth = Math.max(0.8, r * 0.035); ctx.stroke();
    }
  }
  /* ---------- Punktmensch: Figur aus vielen Lichtpunkten (feste Verteilung, einmal berechnet) */
  const MENSCH = (() => {
    let sd = 7; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647, pts = [];
    const disc = (cx, cy, rx, ry, n) => { for (let i = 0; i < n; i++) { const a = rnd() * TAU, d = Math.sqrt(rnd()); pts.push([cx + Math.cos(a) * d * rx, cy + Math.sin(a) * d * ry, rnd()]); } };
    const strich = (x1, y1, x2, y2, br, n) => { for (let i = 0; i < n; i++) { const u = rnd(), o = (rnd() - 0.5) * br; pts.push([x1 + (x2 - x1) * u + o, y1 + (y2 - y1) * u + o * 0.4, rnd()]); } };
    disc(0, -0.72, 0.17, 0.2, 46);                                   // Kopf
    strich(0, -0.52, 0, -0.44, 0.1, 6);                              // Hals
    for (let i = 0; i < 80; i++) { const y = -0.44 + rnd() * 0.5, w = 0.3 - (y + 0.44) * 0.12; pts.push([(rnd() - 0.5) * 2 * w, y, rnd()]); }   // Rumpf
    strich(-0.3, -0.4, -0.52, 0.05, 0.1, 22); strich(0.3, -0.4, 0.52, 0.05, 0.1, 22);   // Arme
    strich(-0.12, 0.06, -0.17, 0.78, 0.13, 30); strich(0.12, 0.06, 0.17, 0.78, 0.13, 30); // Beine
    return pts;
  })();

  function drawShape(ctx, form, x, y, r, c, t, ph, act) {
    ph = ph || 0; act = act || 0;
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    glow(ctx, x, y, r * (2.1 + act * 1.1), c, 0.2 + act * 0.25);
    ctx.globalCompositeOperation = "source-over";
    if (POLY[form]) {
      drawPoly(ctx, POLY[form], x, y, r, c, t, ph);
      ctx.globalCompositeOperation = "lighter"; glow(ctx, x, y, r * 0.5, mix(c, 0.7), 0.55 + act * 0.3);
    } else if (form === "ring") {
      const tilt = 0.35 + 0.5 * (0.5 + 0.5 * Math.sin(t * 0.9 + ph)), rot = t * 0.5 + ph;
      ctx.translate(x, y); ctx.rotate(rot);
      for (let i = 0; i < 2; i++) {
        ctx.beginPath(); ctx.ellipse(0, 0, r * 0.82, r * 0.82 * (i ? 1 - tilt * 0.75 : tilt), i ? 1.2 : 0, 0, TAU);
        ctx.strokeStyle = rgba(c, 0.28); ctx.lineWidth = r * 0.3; ctx.stroke();
        ctx.strokeStyle = rgba(mix(c, 0.75), 0.95); ctx.lineWidth = Math.max(1, r * 0.07); ctx.stroke();
      }
      ctx.globalCompositeOperation = "lighter"; glow(ctx, 0, 0, r * 0.55, mix(c, 0.8), 0.9);
    } else if (form === "stern") {
      ctx.translate(x, y); ctx.rotate(t * 0.6 + ph);
      const sq = 0.55 + 0.45 * Math.abs(Math.cos(t * 0.8 + ph));
      const star = (R, w) => { ctx.beginPath(); for (let i = 0; i < 10; i++) { const a = i / 10 * TAU - Math.PI / 2, rr = i % 2 ? R * 0.42 : R; ctx[i ? "lineTo" : "moveTo"](Math.cos(a) * rr * w, Math.sin(a) * rr); } ctx.closePath(); };
      const g = ctx.createRadialGradient(0, 0, 0, 0, 0, r); g.addColorStop(0, rgba(mix(c, 0.9), 0.95)); g.addColorStop(0.5, rgba(mix(c, 0.3), 0.7)); g.addColorStop(1, rgba(c, 0.25));
      star(r, sq); ctx.fillStyle = g; ctx.fill(); ctx.strokeStyle = rgba(mix(c, 0.8), 0.95); ctx.lineWidth = Math.max(1, r * 0.05); ctx.lineJoin = "round"; ctx.stroke();
      star(r * 0.45, sq); ctx.fillStyle = rgba(mix(c, 0.95), 0.6); ctx.fill();
    } else if (form === "atom") {
      ctx.translate(x, y);
      for (let i = 0; i < 3; i++) {
        const rot = i * Math.PI / 3 + t * 0.25 + ph;
        ctx.save(); ctx.rotate(rot);
        ctx.beginPath(); ctx.ellipse(0, 0, r * 0.95, r * 0.34, 0, 0, TAU); ctx.strokeStyle = rgba(mix(c, 0.5), 0.75); ctx.lineWidth = Math.max(1, r * 0.045); ctx.stroke();
        const a = t * (2.2 + i * 0.5) + i * 2 + ph, ex = Math.cos(a) * r * 0.95, ey = Math.sin(a) * r * 0.34;
        ctx.fillStyle = rgba(mix(c, 0.9), 1); ctx.beginPath(); ctx.arc(ex, ey, Math.max(1.5, r * 0.1), 0, TAU); ctx.fill();
        ctx.restore();
      }
      const g = ctx.createRadialGradient(-r * 0.08, -r * 0.08, 0, 0, 0, r * 0.34); g.addColorStop(0, "rgba(255,255,255,1)"); g.addColorStop(0.5, rgba(mix(c, 0.4), 1)); g.addColorStop(1, rgba(c, 0.6));
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, r * 0.32, 0, TAU); ctx.fill();
    } else if (form === "punktmensch") {
      ctx.globalCompositeOperation = "lighter";
      const atem = 1 + Math.sin(t * 1.6 + ph) * 0.012, hs = r * 0.95;
      for (const p of MENSCH) {
        const tw = 0.55 + 0.45 * Math.sin(t * (1.2 + p[2] * 2.6) + p[2] * 40 + ph);
        glow(ctx, x + p[0] * hs * atem + Math.sin(t * 0.9 + p[2] * 20) * r * 0.012, y + p[1] * hs * atem, r * (0.07 + p[2] * 0.07), mix(c, 0.35 + p[2] * 0.5), (0.45 + act * 0.3) * tw);
      }
      glow(ctx, x, y - hs * 0.72, r * 0.5, mix(c, 0.7), 0.35 + act * 0.3);
    } else if (form === "arc") {                       // Arc-Reaktor wie bei Iron Man
      ctx.translate(x, y);
      ctx.beginPath(); ctx.arc(0, 0, r * 0.92, 0, TAU); ctx.strokeStyle = rgba(mix(c, 0.55), 0.95); ctx.lineWidth = Math.max(1.4, r * 0.1); ctx.stroke();
      ctx.beginPath(); ctx.arc(0, 0, r * 0.8, 0, TAU); ctx.fillStyle = "rgba(4,10,20,.55)"; ctx.fill();
      for (let i = 0; i < 10; i++) {
        const a = i / 10 * TAU + t * 0.15 + ph, a2 = a + TAU / 10 * 0.62;
        ctx.beginPath(); ctx.arc(0, 0, r * 0.7, a, a2); ctx.arc(0, 0, r * 0.46, a2, a, true); ctx.closePath();
        ctx.fillStyle = rgba(mix(c, 0.25 + 0.15 * Math.sin(t * 2 + i)), 0.55 + act * 0.25); ctx.fill();
        ctx.strokeStyle = rgba(mix(c, 0.8), 0.8); ctx.lineWidth = Math.max(0.8, r * 0.025); ctx.stroke();
      }
      ctx.beginPath(); ctx.arc(0, 0, r * 0.4, 0, TAU); ctx.strokeStyle = rgba(mix(c, 0.7), 0.9); ctx.lineWidth = Math.max(1, r * 0.05); ctx.stroke();
      ctx.globalCompositeOperation = "lighter"; glow(ctx, 0, 0, r * 0.62, [255, 255, 255], 0.9 + act * 0.1); glow(ctx, 0, 0, r * 1.05, mix(c, 0.5), 0.45 + 0.15 * Math.sin(t * 3 + ph) + act * 0.2);
    } else if (form === "hud") {                       // HUD-Ring: drehende Bögen mit Skala, wie in Jarvis-Szenen
      ctx.translate(x, y);
      const ring = (rr, n, lw, sp, al, dash) => {
        ctx.save(); ctx.rotate(t * sp + ph); ctx.lineWidth = lw; ctx.strokeStyle = rgba(mix(c, 0.55), al);
        for (let i = 0; i < n; i++) { const a = i / n * TAU, w = TAU / n * dash; ctx.beginPath(); ctx.arc(0, 0, rr, a, a + w); ctx.stroke(); }
        ctx.restore();
      };
      ring(r * 0.94, 3, Math.max(1.4, r * 0.07), 0.7, 0.95, 0.62); ring(r * 0.78, 12, Math.max(1, r * 0.04), -1.1, 0.8, 0.45);
      ring(r * 0.6, 2, Math.max(1.2, r * 0.06), 1.7 + act, 0.95, 0.4);
      ctx.save(); ctx.rotate(-t * 0.4 + ph); ctx.strokeStyle = rgba(mix(c, 0.7), 0.7); ctx.lineWidth = 1;
      for (let i = 0; i < 36; i++) { const a = i / 36 * TAU, l = i % 3 ? 0.05 : 0.1; ctx.beginPath(); ctx.moveTo(Math.cos(a) * r * 0.5, Math.sin(a) * r * 0.5); ctx.lineTo(Math.cos(a) * r * (0.5 - l), Math.sin(a) * r * (0.5 - l)); ctx.stroke(); }
      ctx.restore();
      ctx.globalCompositeOperation = "lighter"; glow(ctx, 0, 0, r * 0.5, mix(c, 0.8), 0.6 + act * 0.3);
      ctx.fillStyle = "rgba(255,255,255,.95)"; ctx.beginPath(); ctx.arc(0, 0, Math.max(1.5, r * 0.06), 0, TAU); ctx.fill();
    } else if (form === "auge") {                      // Cyber-Auge: schaut umher, blinzelt
      ctx.translate(x, y);
      const bl = Math.max(0.08, Math.abs(Math.sin(t * 0.55 + ph)) > 0.985 ? 0.08 : 1), lx = Math.sin(t * 0.7 + ph) * r * 0.16, ly = Math.cos(t * 0.5 + ph) * r * 0.08;
      ctx.beginPath(); ctx.moveTo(-r, 0); ctx.quadraticCurveTo(0, -r * 0.78 * bl, r, 0); ctx.quadraticCurveTo(0, r * 0.78 * bl, -r, 0); ctx.closePath();
      ctx.fillStyle = rgba(mix(c, 0), 0.18); ctx.fill(); ctx.strokeStyle = rgba(mix(c, 0.6), 0.95); ctx.lineWidth = Math.max(1.2, r * 0.06); ctx.stroke();
      ctx.save(); ctx.clip(); ctx.translate(lx, ly);
      ctx.beginPath(); ctx.arc(0, 0, r * 0.44, 0, TAU); ctx.fillStyle = rgba(mix(c, 0.15), 0.6); ctx.fill(); ctx.strokeStyle = rgba(mix(c, 0.8), 0.95); ctx.lineWidth = Math.max(1, r * 0.04); ctx.stroke();
      ctx.strokeStyle = rgba(mix(c, 0.7), 0.5); ctx.lineWidth = 1;
      for (let i = 0; i < 24; i++) { const a = i / 24 * TAU + t * 0.3; ctx.beginPath(); ctx.moveTo(Math.cos(a) * r * 0.2, Math.sin(a) * r * 0.2); ctx.lineTo(Math.cos(a) * r * 0.42, Math.sin(a) * r * 0.42); ctx.stroke(); }
      ctx.beginPath(); ctx.arc(0, 0, r * (0.16 + act * 0.05), 0, TAU); ctx.fillStyle = "rgba(5,10,18,.95)"; ctx.fill();
      ctx.globalCompositeOperation = "lighter"; glow(ctx, -r * 0.12, -r * 0.12, r * 0.22, [255, 255, 255], 0.8); ctx.restore();
    } else if (form === "globus") {                    // Datenglobus: drehendes Gitter mit Knotenpunkten
      ctx.translate(x, y);
      const rot = t * 0.5 + ph, R = r * 0.88; ctx.lineWidth = Math.max(0.8, r * 0.03);
      ctx.beginPath(); ctx.arc(0, 0, R, 0, TAU); ctx.strokeStyle = rgba(mix(c, 0.6), 0.9); ctx.stroke();
      for (let i = 0; i < 6; i++) {                    // Längengrade
        const w = Math.abs(Math.cos(rot + i * Math.PI / 6));
        ctx.beginPath(); ctx.ellipse(0, 0, R * w, R, 0, 0, TAU); ctx.strokeStyle = rgba(mix(c, 0.4), 0.35 + 0.25 * w); ctx.stroke();
      }
      for (let k = -2; k <= 2; k++) { const yy = k * R * 0.3, rr = Math.sqrt(Math.max(0, R * R - yy * yy)); ctx.beginPath(); ctx.ellipse(0, yy, rr, rr * 0.16, 0, 0, TAU); ctx.strokeStyle = rgba(mix(c, 0.4), 0.3); ctx.stroke(); }
      ctx.globalCompositeOperation = "lighter";
      for (let i = 0; i < 16; i++) {                   // leuchtende Knoten auf der Oberfläche
        const lo = rot * 1.3 + i * 2.4, la = Math.sin(i * 1.7) * 1.1, cl = Math.cos(la), z = Math.cos(lo) * cl;
        if (z > -0.15) glow(ctx, Math.sin(lo) * cl * R, Math.sin(la) * R, r * (0.12 + z * 0.08), mix(c, 0.8), 0.35 + z * 0.55);
      }
      glow(ctx, 0, 0, r * 0.7, mix(c, 0.3), 0.3 + act * 0.25);
    } else if (form === "plasma") {
      ctx.translate(x, y);
      for (let L = 0; L < 3; L++) {
        ctx.beginPath();
        for (let i = 0; i <= 48; i++) {
          const a = i / 48 * TAU, rr = r * (0.9 - L * 0.22) * (1 + 0.13 * Math.sin(3 * a + t * (1.4 + L * 0.5) + ph + L) + 0.08 * Math.sin(5 * a - t * 2.1 + L * 2) + act * 0.08 * Math.sin(9 * a + t * 9));
          ctx[i ? "lineTo" : "moveTo"](Math.cos(a) * rr, Math.sin(a) * rr);
        }
        ctx.closePath();
        const g = ctx.createRadialGradient(0, 0, 0, 0, 0, r); g.addColorStop(0, rgba(mix(c, 0.85 - L * 0.1), 0.85)); g.addColorStop(1, rgba(c, 0.18));
        ctx.fillStyle = g; ctx.globalCompositeOperation = L ? "lighter" : "source-over"; ctx.fill();
        if (!L) { ctx.strokeStyle = rgba(mix(c, 0.7), 0.8); ctx.lineWidth = Math.max(1, r * 0.04); ctx.stroke(); }
      }
    } else {   // kugel: Glaskugel
      const g = ctx.createRadialGradient(x - r * 0.3, y - r * 0.35, r * 0.05, x, y, r * 0.86);
      g.addColorStop(0, rgba(mix(c, 0.85), 0.95)); g.addColorStop(0.45, rgba(c, 0.6)); g.addColorStop(0.9, rgba(c, 0.32)); g.addColorStop(1, rgba(mix(c, 0.6), 0.85));
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r * 0.86, 0, TAU); ctx.fill();
      ctx.strokeStyle = rgba(mix(c, 0.8), 0.9); ctx.lineWidth = Math.max(1, r * 0.04); ctx.stroke();
      ctx.save(); ctx.beginPath(); ctx.arc(x, y, r * 0.84, 0, TAU); ctx.clip(); ctx.globalCompositeOperation = "lighter";
      for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.ellipse(x, y, r * 0.84, r * 0.84 * Math.abs(Math.sin(t * 0.6 + ph + i * 1.05)), t * 0.3 + i * 1.05 + ph, 0, TAU); ctx.strokeStyle = rgba(mix(c, 0.6), 0.3); ctx.lineWidth = Math.max(0.7, r * 0.025); ctx.stroke(); }
      glow(ctx, x, y + r * 0.1, r * 0.5, mix(c, 0.8), 0.6 + act * 0.4); ctx.restore();
      const hl = ctx.createRadialGradient(x - r * 0.32, y - r * 0.42, 0, x - r * 0.32, y - r * 0.42, r * 0.4);
      hl.addColorStop(0, "rgba(255,255,255,.75)"); hl.addColorStop(1, "rgba(255,255,255,0)"); ctx.fillStyle = hl;
      ctx.beginPath(); ctx.ellipse(x - r * 0.32, y - r * 0.42, r * 0.36, r * 0.2, -0.6, 0, TAU); ctx.fill();
    }
    ctx.restore();
  }

  window.JarvisFormen = { FORMEN, rgbOf, zeichnen: (ctx, form, x, y, r, hex, t, ph, act) => drawShape(ctx, form, x, y, r, Array.isArray(hex) ? hex : rgbOf(hex), t, ph, act), glow };
})();
