/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Gehirn: Gedächtnis, Bots und Missionen als lebendiges Netz.
   Mitte = Jarvis. Themen = große Knoten, Notizen kreisen um ihr Thema. Bots außen, Missionen hängen an Jarvis oder
   ihrem Bot. Echte Daten (keine Fantasiezahlen). Ziehen = verschieben, Mausrad = zoomen, Klick = Details.
   Texte werden auf das Canvas gezeichnet bzw. per textContent ins Detailfenster gesetzt – nie als HTML. */
"use strict";
(function () {
  const J = window.Jarvis;
  const $ = (id) => document.getElementById(id);
  const cv = $("netz"), ctx = cv.getContext("2d");
  const N = { knoten: [], kanten: [], sicht: { x: 0, y: 0, z: 1 }, ziehen: null, hover: null, wahl: null, suche: "", farbe: [54, 214, 255], zeit: 0 };

  // Tempo (Handy): Leuchten als fertige Bilder statt Verläufe je Knoten und Bild, Physik schläft, wenn das Netz ruht,
  // auf Touch-Geräten weniger Pixel und höchstens 30 Bilder pro Sekunde, wenn sich nichts bewegt.
  const TOUCH = matchMedia("(pointer: coarse)").matches;
  let SPR = null, ruhe = 0, wach = true, bildNr = 0;
  function sprite(rgb, a) {
    const c = document.createElement("canvas"); c.width = c.height = 64; const x = c.getContext("2d");
    const g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
    g.addColorStop(0, "rgba(" + rgb.join(",") + "," + a + ")"); g.addColorStop(1, "rgba(" + rgb.join(",") + ",0)");
    x.fillStyle = g; x.fillRect(0, 0, 64, 64); return c;
  }
  function farbeLesen() {
    const v = getComputedStyle(document.documentElement).getPropertyValue("--akzent").trim();
    const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(v);
    if (m) N.farbe = [1, 2, 3].map((i) => parseInt(m[i], 16));
    SPR = { jarvis: sprite(N.farbe, 0.6), knoten: sprite(N.farbe, 0.3) };
    wecken();
  }
  function wecken() { wach = true; ruhe = 0; }
  const rgba = (a) => "rgba(" + N.farbe.join(",") + "," + a + ")";
  const textFarbe = () => getComputedStyle(document.documentElement).getPropertyValue("--text").trim() || "#e8f1f8";

  function groesse() {
    const d = Math.min(TOUCH ? 1.5 : 2, devicePixelRatio || 1);
    cv.width = innerWidth * d; cv.height = innerHeight * d; ctx.setTransform(d, 0, 0, d, 0, 0);
  }

  function knoten(id, art, titel, r, extra) {
    const k = Object.assign({ id, art, titel, r, x: (Math.random() - 0.5) * 600, y: (Math.random() - 0.5) * 600, vx: 0, vy: 0 }, extra || {});
    N.knoten.push(k);
    return k;
  }

  async function laden() {
    const [ged, bots, mis] = await Promise.all([J.api("/api/gedaechtnis/themen"), J.api("/api/bots"), J.api("/api/missionen")]);
    const alt = new Map(N.knoten.map((k) => [k.id, k]));
    N.knoten = []; N.kanten = [];
    const mitte = knoten("jarvis", "jarvis", "Jarvis", 34, { x: 0, y: 0, fest: true });
    const themen = Object.entries(ged.themen || {});
    let notizen = 0;
    themen.forEach(([thema, eintraege], i) => {
      const w = (i / Math.max(1, themen.length)) * Math.PI * 2;
      const t = knoten("t:" + thema, "thema", thema, 12 + Math.min(18, eintraege.length * 2), { x: Math.cos(w) * 260, y: Math.sin(w) * 260, anzahl: eintraege.length });
      N.kanten.push([mitte, t]);
      for (const e of eintraege) {
        const n = knoten("n:" + e.id, "notiz", e.text, 5, { eintrag: e, x: t.x + (Math.random() - 0.5) * 80, y: t.y + (Math.random() - 0.5) * 80 });
        N.kanten.push([t, n]); notizen++;
      }
    });
    const botliste = bots.bots || [];
    botliste.forEach((b, i) => {
      const w = (i / Math.max(1, botliste.length)) * Math.PI * 2 + 0.4;
      const k = knoten("b:" + b.name, "bot", b.name, 14, { x: Math.cos(w) * 460, y: Math.sin(w) * 460, bot: b });
      N.kanten.push([mitte, k]);
    });
    const missionen = (mis.missionen || []).slice(0, 12);
    for (const m of missionen) {
      const k = knoten("m:" + m.id, "mission", m.auftrag || "Mission", 7, { mission: m });
      const ziel = N.knoten.find((x) => x.id === "b:" + (m.bot || "")) || mitte;
      N.kanten.push([ziel, k]);
    }
    let neu = 0;
    for (const k of N.knoten) { const a = alt.get(k.id); if (a) { k.x = a.x; k.y = a.y; } else neu++; }    // Positionen behalten
    if (neu || N.knoten.length !== alt.size) wecken();
    $("zahlen").textContent = notizen + " Notizen · " + themen.length + " Themen · " + botliste.length + " Bots · " + (mis.missionen || []).length + " Missionen";
  }

  // Einfache Kräfte: Federn entlang der Kanten, Abstoßung zwischen Knoten, leichter Zug zur Mitte
  function physik(dt) {
    const ks = N.knoten;
    for (let i = 0; i < ks.length; i++) {
      const a = ks[i];
      for (let j = i + 1; j < ks.length; j++) {
        const b = ks[j]; let dx = a.x - b.x, dy = a.y - b.y; const d2 = dx * dx + dy * dy + 0.01;
        if (d2 > 90000) continue;
        const f = 900 / d2; dx *= f; dy *= f; a.vx += dx; a.vy += dy; b.vx -= dx; b.vy -= dy;
      }
    }
    for (const [a, b] of N.kanten) {
      const soll = b.art === "notiz" ? 55 : b.art === "mission" ? 90 : b.art === "bot" ? 420 : 240;
      const dx = b.x - a.x, dy = b.y - a.y, d = Math.sqrt(dx * dx + dy * dy) || 1, f = (d - soll) * 0.02;
      a.vx += dx / d * f; a.vy += dy / d * f; b.vx -= dx / d * f; b.vy -= dy / d * f;
    }
    let energie = 0;
    for (const k of ks) {
      if (k.fest || k === N.ziehen) { k.vx = k.vy = 0; continue; }
      k.vx *= 0.82; k.vy *= 0.82; k.x += k.vx * dt * 60; k.y += k.vy * dt * 60;
      energie += Math.abs(k.vx) + Math.abs(k.vy);
    }
    return energie / Math.max(1, ks.length);
  }

  const welt = (sx, sy) => ({ x: (sx - innerWidth / 2) / N.sicht.z - N.sicht.x, y: (sy - innerHeight / 2) / N.sicht.z - N.sicht.y });
  function treffer(sx, sy) {
    const p = welt(sx, sy);
    let best = null, bd = Infinity;
    for (const k of N.knoten) { const d = Math.hypot(k.x - p.x, k.y - p.y); if (d < k.r + 6 / N.sicht.z && d < bd) { best = k; bd = d; } }
    return best;
  }
  const passt = (k) => !N.suche || (k.titel || "").toLowerCase().includes(N.suche);

  function zeichnen(t) {
    requestAnimationFrame(zeichnen);
    bildNr++;
    // Ruht das Netz, reicht auf dem Handy jedes zweite Bild (nur das Pulsieren der Mitte bewegt sich noch)
    if (!wach && TOUCH && bildNr % 2) return;
    const dt = Math.min(0.05, (t - (N.zeit || t)) / 1000); N.zeit = t;
    if ((document.documentElement.dataset.bewegung !== "wenig" && wach) || N.ziehen) {
      const e = physik(dt);
      ruhe = e < 0.02 ? ruhe + 1 : 0;
      if (ruhe > 45 && !N.ziehen) wach = false;
    }
    ctx.clearRect(0, 0, innerWidth, innerHeight);
    ctx.save();
    ctx.translate(innerWidth / 2, innerHeight / 2); ctx.scale(N.sicht.z, N.sicht.z); ctx.translate(N.sicht.x, N.sicht.y);
    for (const [a, b] of N.kanten) {
      const hell = N.hover && (N.hover === a || N.hover === b);
      ctx.strokeStyle = rgba(hell ? 0.8 : (passt(b) ? 0.18 : 0.05)); ctx.lineWidth = hell ? 2 : 1;
      ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
    }
    const puls = 1 + Math.sin(t / 600) * 0.06;
    for (const k of N.knoten) {
      const sicht = passt(k) ? 1 : 0.15;
      ctx.globalAlpha = sicht;
      const r = k.r * (k.art === "jarvis" ? puls : 1);
      if (k.art !== "notiz" && SPR) {
        const s = r * 4.8;
        ctx.drawImage(k.art === "jarvis" ? SPR.jarvis : SPR.knoten, k.x - s / 2, k.y - s / 2, s, s);
      }
      ctx.fillStyle = k.art === "mission" ? "rgba(255,198,93,0.9)" : k.art === "bot" ? "rgba(166,107,255,0.95)" : rgba(k.art === "notiz" ? 0.85 : 1);
      ctx.beginPath(); ctx.arc(k.x, k.y, r, 0, Math.PI * 2); ctx.fill();
      if (k === N.hover || k === N.wahl) { ctx.strokeStyle = textFarbe(); ctx.lineWidth = 2 / N.sicht.z; ctx.stroke(); }
      const zeigeText = k.art !== "notiz" || N.sicht.z > 1.6 || k === N.hover;
      if (zeigeText) {
        ctx.fillStyle = textFarbe(); ctx.font = (k.art === "jarvis" ? 15 : k.art === "notiz" ? 10 : 12) + "px Segoe UI, sans-serif";
        ctx.textAlign = "center";
        const titel = k.titel.length > 40 ? k.titel.slice(0, 38) + "…" : k.titel;
        ctx.fillText(titel + (k.anzahl ? " (" + k.anzahl + ")" : ""), k.x, k.y + r + 14);
      }
    }
    ctx.globalAlpha = 1;
    ctx.restore();
  }

  function detail(k) {
    const box = $("detail");
    N.wahl = k;
    if (!k || k.art === "jarvis") { box.hidden = true; return; }
    box.hidden = false; box.replaceChildren();
    const zu = J.el("button", { type: "button", class: "knopf klein leer" }, "Schließen");
    zu.addEventListener("click", () => detail(null));
    if (k.art === "notiz") {
      const e = k.eintrag;
      const thema = J.el("input", { type: "text", value: e.thema || "", maxlength: 28 });
      const text = J.el("textarea", { rows: 5, maxlength: 300 }); text.value = e.text;
      const ok = J.el("button", { type: "button", class: "knopf" }, "Speichern");
      const weg = J.el("button", { type: "button", class: "knopf gefahr" }, "Löschen");
      ok.addEventListener("click", async () => { const r = await J.api("/api/gedaechtnis/bearbeiten", { id: e.id, text: text.value, thema: thema.value }); J.toast(r.ok ? "Gespeichert" : r.fehler, !r.ok); if (r.ok) laden(); });
      weg.addEventListener("click", async () => { if (!confirm("Notiz löschen?")) return; await J.api("/api/gedaechtnis/loeschen", { id: e.id }); detail(null); laden(); });
      box.append(J.el("h2", {}, "Notiz"), J.el("label", { class: "feld" }, "Thema"), thema, J.el("label", { class: "feld" }, "Text"), text,
        J.el("small", { class: "leise" }, e.datum + (e.quelle === "ki" ? " · von Jarvis gelernt" : " · von dir")), J.el("div", { class: "zeile" }), ok, weg, zu);
    } else if (k.art === "thema") {
      const ul = J.el("ul");
      for (const n of N.knoten.filter((x) => x.art === "notiz" && (x.eintrag.thema || "ohne Thema") === k.titel)) ul.appendChild(J.el("li", {}, n.titel));
      box.append(J.el("h2", {}, "Thema: " + k.titel), ul, zu);
    } else if (k.art === "bot") {
      const b = k.bot;
      box.append(J.el("h2", {}, "Bot: " + b.name), J.el("p", {}, b.rolle || "ohne Beschreibung"),
        J.el("small", { class: "leise" }, "KI: " + (b.anbieter || "wie Jarvis") + (b.modell ? " · " + b.modell : "") + " · Werkzeuge: " + (b.werkzeuge || "nur Arbeitsordner")), zu);
    } else if (k.art === "mission") {
      const m = k.mission;
      box.append(J.el("h2", {}, "Mission"), J.el("p", {}, m.auftrag), J.el("small", { class: "leise" }, (m.start || "") + " · " + (m.status || "") + (m.cloud ? " · Cloud" : " · lokal") + (m.ordner ? " · daten/arbeit/" + m.ordner : "")), zu);
    }
  }

  const finger = new Map();
  let pinch = null;
  cv.addEventListener("pointerdown", (e) => {
    finger.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (finger.size === 2) {
      const [a, b] = [...finger.values()];
      pinch = { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, z: N.sicht.z }; N.ziehen = null; return;
    }
    wecken();
    const k = treffer(e.clientX, e.clientY);
    N.ziehen = k || { leer: true, sx: e.clientX, sy: e.clientY, vx0: N.sicht.x, vy0: N.sicht.y };
    N.bewegt = false; cv.setPointerCapture(e.pointerId);
  });
  cv.addEventListener("pointermove", (e) => {
    if (finger.has(e.pointerId)) finger.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pinch && finger.size === 2) {
      const [a, b] = [...finger.values()];
      N.sicht.z = Math.max(0.25, Math.min(5, pinch.z * (Math.hypot(a.x - b.x, a.y - b.y) || 1) / pinch.d)); return;
    }
    if (N.ziehen && !N.ziehen.leer) wecken();
    if (N.ziehen && N.ziehen.leer) {
      N.sicht.x = N.ziehen.vx0 + (e.clientX - N.ziehen.sx) / N.sicht.z; N.sicht.y = N.ziehen.vy0 + (e.clientY - N.ziehen.sy) / N.sicht.z; N.bewegt = true;
    } else if (N.ziehen) { const p = welt(e.clientX, e.clientY); N.ziehen.x = p.x; N.ziehen.y = p.y; N.bewegt = true; }
    else { N.hover = treffer(e.clientX, e.clientY); cv.style.cursor = N.hover ? "pointer" : "grab"; }
  });
  const fingerWeg = (e) => { finger.delete(e.pointerId); if (finger.size < 2) pinch = null; };
  cv.addEventListener("pointercancel", (e) => { fingerWeg(e); N.ziehen = null; });
  cv.addEventListener("pointerup", (e) => {
    fingerWeg(e);
    const k = N.ziehen;
    if (k && !k.leer && !N.bewegt) detail(k);
    if (k && k.leer && !N.bewegt) detail(null);
    N.ziehen = null;
  });
  cv.addEventListener("wheel", (e) => { e.preventDefault(); N.sicht.z = Math.max(0.25, Math.min(5, N.sicht.z * (e.deltaY < 0 ? 1.12 : 0.89))); }, { passive: false });

  document.addEventListener("DOMContentLoaded", async () => {
    const ws = await J.api("/api/einstellungen");
    J.aussehen(ws.werte || {}); farbeLesen();
    groesse(); window.addEventListener("resize", groesse);
    window.addEventListener("jarvis-akzent", farbeLesen);
    $("suche").addEventListener("input", (e) => { N.suche = e.target.value.trim().toLowerCase(); });
    $("mitte").addEventListener("click", () => { N.sicht = { x: 0, y: 0, z: 1 }; });
    await laden();
    setInterval(laden, 20000);
    requestAnimationFrame(zeichnen);
  });
})();
