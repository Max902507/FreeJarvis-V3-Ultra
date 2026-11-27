/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Oberfläche „Gitter“ (neu gestaltet für 3.0).
   Ein endloses Lichtgitter läuft auf den Horizont zu. Darüber schwebt ein Kristall aus zwei ineinander drehenden
   Körpern um einen Stern; ein Lichtstrahl verbindet ihn mit dem Boden. Sprechen = Wellen laufen durchs Gitter,
   Denken = das Gitter rast, Zuhören = Pegelringe am Boden. Nur die Szene; läuft über den Adapter app/buehne.js. */
"use strict";
(function () {
  const J = window.JarvisBuehne, TAU = Math.PI * 2, rnd = Math.random;
  let cx = 0, cy = 0, R = 200, rot = 0, fahrt = 0, blo = null, bc = null, horizont = 0, W = 0, H = 0;
  const STERNE = [], DATEN = [], WELLEN = [];
  let letzteWelle = 0;
  const g = (1 + Math.sqrt(5)) / 2;
  const IKO = [[-1, g, 0], [1, g, 0], [-1, -g, 0], [1, -g, 0], [0, -1, g], [0, 1, g], [0, -1, -g], [0, 1, -g], [g, 0, -1], [g, 0, 1], [-g, 0, -1], [-g, 0, 1]].map((p) => { const l = Math.hypot(...p); return p.map((c) => c / l); });
  const IKO_K = []; IKO.forEach((a, i) => IKO.forEach((b, j) => { if (j > i && Math.abs(Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) - 1.0515) < 0.01) IKO_K.push([i, j]); }));
  const OKTA = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
  const OKTA_K = [[0, 2], [0, 3], [0, 4], [0, 5], [1, 2], [1, 3], [1, 4], [1, 5], [2, 4], [4, 3], [3, 5], [5, 2]];

  function bloom(ctx, a) {
    const c = ctx.canvas, T = ctx.getTransform(), bw = Math.max(1, c.width >> 2), bh = Math.max(1, c.height >> 2);
    if (blo.width !== bw || blo.height !== bh) { blo.width = bw; blo.height = bh; }
    bc.globalCompositeOperation = "copy"; bc.drawImage(c, 0, 0, bw, bh);
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = a;
    ctx.drawImage(blo, 0, 0, c.width, c.height); ctx.setTransform(T); ctx.globalAlpha = 1;
  }

  J.registerTheme({
    id: "gitter", maus: "abstossen",
    init(J) {
      J.titel = (J.settings.name || "Jarvis").toUpperCase() + " · Gitter";
      blo = document.createElement("canvas"); bc = blo.getContext("2d");
      for (let i = 0; i < 200; i++) STERNE.push({ x: rnd(), y: rnd() * 0.6, s: rnd(), p: rnd() * TAU });
      for (let i = 0; i < 60; i++) DATEN.push({ x: (rnd() - 0.5) * 6, z: rnd() * 10, y: rnd(), v: 0.08 + rnd() * 0.2 });
    },
    resize(w, h) { W = w; H = h; cx = w / 2; cy = h * 0.4; R = Math.min(w * 0.14, h * 0.17); horizont = h * 0.6; J.orbit = { x: cx, y: cy, r: R * 1.7 }; },
    draw(ctx, w, h, S) {
      const t = S.t, sp = J.sprite;
      rot += S.dt * (0.3 + S.think * 1.4 + S.speak * 0.2);
      fahrt += S.dt * (0.35 + S.think * 2.2 + S.speak * 0.4);
      ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1;
      // Himmel
      const himmel = ctx.createLinearGradient(0, 0, 0, horizont);
      himmel.addColorStop(0, "#010604"); himmel.addColorStop(0.75, "#03140d"); himmel.addColorStop(1, "#0a3a26");
      ctx.fillStyle = himmel; ctx.fillRect(0, 0, w, horizont);
      const bodenF = ctx.createLinearGradient(0, horizont, 0, h);
      bodenF.addColorStop(0, "#06251a"); bodenF.addColorStop(1, "#010604");
      ctx.fillStyle = bodenF; ctx.fillRect(0, horizont, w, h - horizont);
      ctx.fillStyle = "#c8fff0";
      for (const s of STERNE) { ctx.globalAlpha = (0.1 + 0.45 * Math.sin(t * (0.3 + s.s) + s.p) ** 2) * s.s; ctx.fillRect(s.x * w, s.y * horizont, 1.2, 1.2); }

      ctx.globalCompositeOperation = "lighter";
      // Horizont-Leuchten
      const hl = ctx.createRadialGradient(cx, horizont, 0, cx, horizont, w * 0.55);
      hl.addColorStop(0, `rgba(60,255,180,${0.2 + S.level * 0.12})`); hl.addColorStop(0.3, "rgba(40,200,140,0.05)"); hl.addColorStop(1, "rgba(40,200,140,0)");
      ctx.globalAlpha = 1; ctx.fillStyle = hl; ctx.fillRect(0, horizont - w * 0.3, w, w * 0.6);
      ctx.fillStyle = "rgba(170,255,225,0.45)"; ctx.fillRect(0, horizont - 0.5, w, 1);

      // Gitter in Perspektive: Kamera knapp über dem Boden
      const camH = 1, fl = h * 0.9;
      const bodenY = (z) => horizont + camH * fl / z * 0.35;
      const bodenX = (x, z) => cx + x * fl / z * 0.35;
      if (S.speak > 0.4 && t - letzteWelle > 0.5) { WELLEN.push({ t: 0 }); letzteWelle = t; }
      for (let i = WELLEN.length - 1; i >= 0; i--) { WELLEN[i].t += S.dt; if (WELLEN[i].t > 3) WELLEN.splice(i, 1); }
      const welle = (r) => { let q = 0; for (const wv of WELLEN) { const d = r - wv.t * 4; q += Math.exp(-d * d * 1.5) * (1 - wv.t / 3); } return q; };
      // Querlinien
      const z0 = 0.6, zmax = 30, schritt = 1, off = fahrt % schritt;
      for (let z = z0 + schritt - off; z < zmax; z += schritt) {
        const y = bodenY(z), fern = 1 - z / zmax, q = welle(z);
        if (y - bodenY(z + schritt) < 2.5) break;   // am Horizont zu dicht: weglassen
        ctx.strokeStyle = `rgba(80,255,190,${0.03 + fern * fern * fern * 0.45 + q * 0.35})`; ctx.lineWidth = 0.5 + fern * fern * 1.4 + q * 1.2;
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
      }
      // Längslinien
      for (let x = -20; x <= 20; x++) {
        const xa = bodenX(x, z0), ya = bodenY(z0), xb = bodenX(x, zmax), yb = bodenY(zmax);
        const gr = ctx.createLinearGradient(xa, ya, xb, yb);
        gr.addColorStop(0, "rgba(80,255,190,0.4)"); gr.addColorStop(1, "rgba(80,255,190,0)");
        ctx.strokeStyle = gr; ctx.lineWidth = x === 0 ? 2 : 1.1; ctx.beginPath(); ctx.moveTo(xa, ya); ctx.lineTo(xb, yb); ctx.stroke();
      }
      // Datenströme auf dem Boden
      const sd = sp(120, 255, 200, true);
      for (const d of DATEN) {
        d.z -= S.dt * (1 + S.think * 4); if (d.z < 0.7) { d.z = 10 + rnd() * 6; d.x = Math.round((rnd() - 0.5) * 10); }
        const x = bodenX(d.x, d.z), y = bodenY(d.z), k = 1 / d.z;
        for (let s = 0; s < 6; s++) { const zz = d.z + s * 0.25; J.glowAt(ctx, sd, bodenX(d.x, zz), bodenY(zz), (16 - s * 2) * k * 2, (0.7 - s * 0.11) * Math.min(1, 1.6 - d.z / 10)); }
        J.glowAt(ctx, sd, x, y, 24 * k * 2, 0.4);
      }
      // Lichtstrahl vom Kristall zum Boden, Bodenfleck und Pegelringe
      const fy = bodenY(3.2);
      const strahl = ctx.createLinearGradient(0, cy, 0, fy);
      strahl.addColorStop(0, `rgba(150,255,215,${0.5 + S.level * 0.3})`); strahl.addColorStop(1, "rgba(80,255,190,0.05)");
      ctx.fillStyle = strahl; ctx.fillRect(cx - 1.5, cy, 3, fy - cy);
      ctx.globalAlpha = 0.25; ctx.fillRect(cx - 10, cy, 20, fy - cy); ctx.globalAlpha = 1;
      ctx.save(); ctx.translate(cx, fy); ctx.scale(1, 0.18);
      const fg = ctx.createRadialGradient(0, 0, 0, 0, 0, R * 2.2); fg.addColorStop(0, `rgba(120,255,200,${0.55 + S.level * 0.3})`); fg.addColorStop(1, "rgba(120,255,200,0)");
      ctx.fillStyle = fg; ctx.beginPath(); ctx.arc(0, 0, R * 2.2, 0, TAU); ctx.fill();
      ctx.lineWidth = 2 / 0.18 * 0.5;
      for (let i = 0; i < 4; i++) {
        const p = ((t * (0.35 + S.listen * 0.4) + i / 4) % 1), rr = R * (0.4 + p * 2.6) * (1 + S.mic * 0.3);
        ctx.strokeStyle = `rgba(140,255,215,${(1 - p) * (0.3 + S.listen * 0.4 + S.mic * 0.3)})`; ctx.beginPath(); ctx.arc(0, 0, rr, 0, TAU); ctx.stroke();
      }
      ctx.restore();

      // Kristall: Ikosaeder außen, Oktaeder innen gegenläufig
      const schweb = Math.sin(t * 0.9) * R * 0.06, ky = cy + schweb;
      const P = (p, s, dreh, nk) => {
        const cr = Math.cos(dreh), sr = Math.sin(dreh), cn = Math.cos(nk), sn = Math.sin(nk);
        const x = p[0] * s, y = p[1] * s, z = p[2] * s, x1 = x * cr - z * sr, z1 = x * sr + z * cr, y1 = y * cn - z1 * sn, z2 = y * sn + z1 * cn, k = 3.4 / (3.4 + z2);
        return [cx + x1 * R * k, ky + y1 * R * k, z2];
      };
      J.glowAt(ctx, sp(60, 255, 180), cx, ky, R * 4, 0.22 + S.level * 0.2 + S.think * 0.08);
      const kante = (pts, K, breit, a) => {
        for (const [i, j] of K) {
          const A = pts[i], B = pts[j], vorn = (A[2] + B[2]) < 0;
          ctx.strokeStyle = `rgba(140,255,215,${a * (vorn ? 1 : 0.35)})`; ctx.lineWidth = breit * (vorn ? 1 : 0.6);
          ctx.beginPath(); ctx.moveTo(A[0], A[1]); ctx.lineTo(B[0], B[1]); ctx.stroke();
        }
      };
      const hub = 1 + S.level * 0.12 + S.pulse * 0.05;
      const pa = IKO.map((p) => P(p, 1.05 * hub, rot * 0.6, 0.35 + Math.sin(t * 0.3) * 0.2));
      const pi2 = OKTA.map((p) => P(p, 0.55 * hub, -rot * 1.3, 0.6));
      // Flächen-Schimmer des Ikosaeders (gefüllte Dreiecke aus Kanten-Nachbarn wären teuer, daher Glanzflecken)
      kante(pa, IKO_K, 1.4, 0.65 + S.level * 0.3);
      kante(pi2, OKTA_K, 1.6, 0.8);
      const sk = sp(170, 255, 225, true);
      pa.forEach((p) => J.glowAt(ctx, sk, p[0], p[1], p[2] < 0 ? 14 : 8, p[2] < 0 ? 0.9 : 0.35));
      pi2.forEach((p) => J.glowAt(ctx, sk, p[0], p[1], 10, 0.8));
      // Stern im Kristall mit Kreuzstrahlen
      const kr = R * (0.18 + S.level * 0.14 + S.pulse * 0.05);
      J.glowAt(ctx, sp(80, 255, 190), cx, ky, kr * 5, 0.6 + S.level * 0.3);
      J.glowAt(ctx, sp(240, 255, 250, true), cx, ky, kr * 1.6, 1);
      ctx.save(); ctx.translate(cx, ky); ctx.rotate(rot * 0.2);
      for (let i = 0; i < 4; i++) {
        ctx.rotate(Math.PI / 4 * (i ? 2 : 1) * (i % 2 ? 1 : 1));
        const l = R * (0.9 + S.level * 0.6) * (i % 2 ? 0.55 : 1);
        const sg = ctx.createLinearGradient(-l, 0, l, 0); sg.addColorStop(0, "rgba(150,255,220,0)"); sg.addColorStop(0.5, "rgba(230,255,248,0.7)"); sg.addColorStop(1, "rgba(150,255,220,0)");
        ctx.fillStyle = sg; ctx.fillRect(-l, -0.8, l * 2, 1.6);
      }
      ctx.restore();
      bloom(ctx, 0.32);
      ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over";
    }
  });
})();
