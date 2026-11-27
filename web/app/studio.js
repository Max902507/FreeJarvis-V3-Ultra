/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Workflow-Studio: Abläufe aus Knoten bauen, speichern, ausführen und live verfolgen.
   SVG ohne Bibliothek. Alle Texte per textContent. Der Server prüft jeden Workflow (Arten, Kreise, Grenzen). */
"use strict";
(function () {
  const J = window.Jarvis;
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  const ART = { start: ["play", "Start"], jarvis: ["auftrag", "Jarvis"], bot: ["bot", "Bot"], werkzeug: ["werkzeug", "Werkzeug"], bedingung: ["bedingung", "Bedingung"], ende: ["ende", "Ende"] };
  const B = 190, H = 64;
  const S = { wf: leer(), wahl: null, sicht: { x: 0, y: 0, z: 1 }, ziehen: null, bots: [], werkzeuge: [], laeuft: false };

  function leer() { return { id: null, name: "", knoten: [{ id: "k1", typ: "start", titel: "Start", x: 80, y: 220 }], kanten: [] }; }
  const svg = (tag, attrs, text) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v); if (text !== undefined) e.textContent = text; return e; };
  const knotenVon = (id) => S.wf.knoten.find((k) => k.id === id);
  const neueId = () => "k" + (Math.max(0, ...S.wf.knoten.map((k) => parseInt(k.id.slice(1), 10))) + 1);

  function zeichnen() {
    $("welt").setAttribute("transform", "translate(" + S.sicht.x + "," + S.sicht.y + ") scale(" + S.sicht.z + ")");
    const gk = $("knoten"), ge = $("kanten");
    gk.replaceChildren(); ge.replaceChildren();
    S.wf.kanten.forEach((e, i) => {
      const a = knotenVon(e.von), b = knotenVon(e.nach); if (!a || !b) return;
      const y1 = a.y + (a.typ === "bedingung" ? (e.art === "nein" ? H * 0.75 : H * 0.25) : H / 2), x1 = a.x + B, x2 = b.x, y2 = b.y + H / 2;
      const d = "M" + x1 + "," + y1 + " C" + (x1 + 60) + "," + y1 + " " + (x2 - 60) + "," + y2 + " " + x2 + "," + y2;
      const p = svg("path", { d, class: "kante " + e.art + (S.wahl === "e" + i ? " gewaehlt" : "") });
      p.addEventListener("pointerdown", (ev) => { ev.stopPropagation(); S.wahl = "e" + i; zeichnen(); eigenschaften(); });
      ge.appendChild(p);
      if (e.art) ge.appendChild(svg("text", { x: x1 + 8, y: y1 - 6 }, e.art));
    });
    for (const k of S.wf.knoten) {
      const g = svg("g", { class: "knoten" + (S.wahl === k.id ? " gewaehlt" : "") + (k.status ? " " + k.status : ""), transform: "translate(" + k.x + "," + k.y + ")" });
      g.appendChild(svg("rect", { width: B, height: H }));
      g.appendChild(svg("text", { x: 14, y: 20, class: "art" }, ART[k.typ][1]));
      const titel = k.titel || (k.typ === "bot" ? k.bot : k.typ === "werkzeug" ? k.werkzeug : "") || ART[k.typ][1];
      g.appendChild(svg("text", { x: 14, y: 44 }, titel.length > 22 ? titel.slice(0, 21) + "…" : titel));
      g.appendChild(svg("use", { href: "/symbole/icons.svg#" + ART[k.typ][0], x: B - 30, y: 8, width: 18, height: 18, class: "ic knoten-ic" }));
      if (k.typ !== "start") g.appendChild(svg("circle", { cx: 0, cy: H / 2, r: 6, class: "eingang" }));
      if (k.typ === "bedingung") { port(g, k, H * 0.25, "ja"); port(g, k, H * 0.75, "nein"); }
      else if (k.typ !== "ende") port(g, k, H / 2, "");
      g.addEventListener("pointerdown", (ev) => {
        ev.stopPropagation(); S.wahl = k.id; eigenschaften();
        S.ziehen = { art: "knoten", k, dx: welt(ev).x - k.x, dy: welt(ev).y - k.y };
      });
      g.addEventListener("pointerup", () => { if (S.ziehen && S.ziehen.art === "kante") verbinden(S.ziehen.von, k.id, S.ziehen.zweig); });
      gk.appendChild(g);
    }
  }
  function port(g, k, y, zweig) {
    const c = svg("circle", { cx: B, cy: y, r: 7, class: "port " + zweig });
    c.addEventListener("pointerdown", (ev) => { ev.stopPropagation(); S.ziehen = { art: "kante", von: k.id, zweig, x: k.x + B, y: k.y + y }; });
    g.appendChild(c);
  }
  function verbinden(von, nach, zweig) {
    S.ziehen = null; $("ziehlinie").setAttribute("d", "");
    if (von === nach || S.wf.kanten.some((e) => e.von === von && e.nach === nach && e.art === zweig)) return zeichnen();
    S.wf.kanten.push({ von, nach, art: zweig }); zeichnen();
  }
  const welt = (ev) => ({ x: (ev.clientX - S.sicht.x) / S.sicht.z, y: (ev.clientY - S.sicht.y) / S.sicht.z });

  // ---------- Eigenschaften des gewählten Knotens oder der gewählten Verbindung
  function eigenschaften() {
    const box = $("eigenschaften"); box.replaceChildren();
    if (!S.wahl) { box.append(J.el("h2", {}, "Eigenschaften"), J.el("p", { class: "leise" }, "Knoten oder Verbindung anklicken.")); return; }
    if (S.wahl.startsWith("e")) {
      const weg = J.el("button", { type: "button", class: "knopf gefahr" }, "Verbindung löschen");
      weg.addEventListener("click", entfernen);
      box.append(J.el("h2", {}, "Verbindung"), weg); return;
    }
    const k = knotenVon(S.wahl); if (!k) return;
    box.appendChild(J.mitIcon("h2", { class: "mit-ic" }, ART[k.typ][0], ART[k.typ][1]));
    const feld = (titel, el, hilfe) => { const f = J.el("label", { class: "feld" }, titel); if (!el.getAttribute("aria-label")) el.setAttribute("aria-label", titel); f.appendChild(el); if (hilfe) f.appendChild(J.el("small", {}, hilfe)); box.appendChild(f); return el; };
    const text = (titel, schluessel, mehrzeilig, hilfe, max) => {
      const el = mehrzeilig ? J.el("textarea", { rows: 6, maxlength: max || 3000 }) : J.el("input", { type: "text", maxlength: max || 60 });
      el.value = k[schluessel] || ""; el.addEventListener("input", () => { k[schluessel] = el.value; zeichnen(); });
      return feld(titel, el, hilfe);
    };
    text("Titel", "titel");
    if (k.typ === "jarvis" || k.typ === "bot") text("Auftrag", "auftrag", true, "{vorher} = Ergebnis des vorigen Schritts. Ohne {vorher} wird es automatisch angehängt.");
    if (k.typ === "bot") {
      const s = J.el("select"); s.appendChild(J.el("option", { value: "" }, "– Bot wählen –"));
      for (const b of S.bots) { const o = J.el("option", { value: b.name }, b.name); if (b.name === k.bot) o.selected = true; s.appendChild(o); }
      s.addEventListener("change", () => { k.bot = s.value; zeichnen(); });
      feld("Bot", s);
      const [box2, cb] = (() => { const sp = J.el("span", { class: "schalter" }), i = J.el("input", { type: "checkbox" }); i.checked = !!k.mission; sp.append(i, J.el("span")); return [sp, i]; })();
      cb.addEventListener("change", () => { k.mission = cb.checked; });
      feld("Als Mission (mit den Werkzeugen des Bots)", box2);
    }
    if (k.typ === "werkzeug") {
      const s = J.el("select"); s.appendChild(J.el("option", { value: "" }, "– Werkzeug wählen –"));
      for (const w of S.werkzeuge) { const o = J.el("option", { value: w.name }, w.name + " (" + w.risiko + ")"); if (w.name === k.werkzeug) o.selected = true; s.appendChild(o); }
      s.addEventListener("change", () => { k.werkzeug = s.value; k.parameter = {}; zeichnen(); eigenschaften(); });
      feld("Werkzeug", s);
      const w = S.werkzeuge.find((x) => x.name === k.werkzeug);
      if (w) {
        box.appendChild(J.el("small", { class: "leise" }, w.beschreibung));
        k.parameter = k.parameter || {};
        for (const [p, hilfe] of Object.entries(w.parameter)) {
          const el = J.el("input", { type: "text", maxlength: 3000, value: k.parameter[p] || "" });
          el.addEventListener("input", () => { k.parameter[p] = el.value; });
          feld(p, el, hilfe);
        }
      }
    }
    if (k.typ === "bedingung") text("Enthält die vorige Ausgabe …", "suche", false, "Wenn ja: grüner Ausgang, sonst roter.", 200);
    if (k.typ !== "start") {
      const weg = J.el("button", { type: "button", class: "knopf gefahr" }, "Knoten löschen");
      weg.addEventListener("click", entfernen);
      box.appendChild(weg);
    }
  }
  function entfernen() {
    if (!S.wahl) return;
    if (S.wahl.startsWith("e")) S.wf.kanten.splice(parseInt(S.wahl.slice(1), 10), 1);
    else if (knotenVon(S.wahl) && knotenVon(S.wahl).typ !== "start") {
      S.wf.knoten = S.wf.knoten.filter((k) => k.id !== S.wahl);
      S.wf.kanten = S.wf.kanten.filter((e) => e.von !== S.wahl && e.nach !== S.wahl);
    }
    S.wahl = null; zeichnen(); eigenschaften();
  }

  // ---------- Speichern, Laden, Ausführen
  function sauber() {
    return { id: S.wf.id, name: $("name").value.trim(), kanten: S.wf.kanten,
      knoten: S.wf.knoten.map((k) => { const c = Object.assign({}, k); delete c.status; return c; }) };
  }
  async function liste(gewaehlt) {
    const r = await J.api("/api/workflows"), s = $("auswahl");
    s.replaceChildren(J.el("option", { value: "" }, "– gespeicherte Workflows –"));
    for (const w of r.workflows || []) { const o = J.el("option", { value: w.id }, w.name + " (" + w.knoten + ")"); if (w.id === gewaehlt) o.selected = true; s.appendChild(o); }
  }
  // Ablauf so verschieben und verkleinern, dass er ganz zwischen die beiden Seitenleisten passt
  function einpassen() {
    const ks = S.wf.knoten; if (!ks.length) return;
    const minx = Math.min(...ks.map((k) => k.x)), maxx = Math.max(...ks.map((k) => k.x)) + B;
    const miny = Math.min(...ks.map((k) => k.y)), maxy = Math.max(...ks.map((k) => k.y)) + H;
    const links = innerWidth > 900 ? 350 : 20, rechts = innerWidth > 900 ? 345 : 20, oben = 90, unten = 30;
    const bw = Math.max(1, innerWidth - links - rechts), bh = Math.max(1, innerHeight - oben - unten);
    const z = Math.max(0.35, Math.min(1, (bw - 40) / (maxx - minx), (bh - 40) / (maxy - miny)));
    S.sicht = { z, x: links + (bw - (maxx - minx) * z) / 2 - minx * z, y: oben + (bh - (maxy - miny) * z) / 2 - miny * z };
  }
  async function laden(id) {
    const r = await J.api("/api/workflows/einzeln?id=" + encodeURIComponent(id));
    if (!r.ok) return J.toast(r.fehler, true);
    S.wf = r.workflow; $("name").value = S.wf.name; S.wahl = null; einpassen(); zeichnen(); eigenschaften();
  }
  async function speichern() {
    const r = await J.api("/api/workflows", { workflow: sauber() });
    if (!r.ok) { J.toast(r.fehler || "Fehler", true, 6000); return false; }
    S.wf.id = r.workflow.id; J.toast("Gespeichert"); liste(S.wf.id); return true;
  }
  function protokoll(text, klasse) { const p = $("protokoll"), z = J.el("div", { class: klasse || "" }, text); p.appendChild(z); p.scrollTop = p.scrollHeight; return z; }

  async function starten() {
    if (!(await speichern())) return;
    const eingabe = window.prompt("Eingabe für den Start (optional):", "") || "";
    for (const k of S.wf.knoten) k.status = "";
    $("protokoll").replaceChildren(); S.laeuft = true; $("b-stopp").hidden = false; $("b-start").disabled = true; zeichnen();
    try {
      const r = await fetch("/api/workflows/starten", { method: "POST", cache: "no-store", headers: { "Content-Type": "application/json", "X-Jarvis": "1" }, body: JSON.stringify({ id: S.wf.id, eingabe }) });
      if (!r.ok || !r.body) { const j = await r.json().catch(() => ({})); protokoll(j.fehler || "Fehler", "fehler"); return; }
      const leser = r.body.getReader(), dek = new TextDecoder(); let rest = "";
      for (;;) {
        const { value, done } = await leser.read(); if (done) break;
        rest += dek.decode(value, { stream: true }); let i;
        while ((i = rest.indexOf("\n")) >= 0) {
          const zeile = rest.slice(0, i); rest = rest.slice(i + 1); if (!zeile.trim()) continue;
          let e; try { e = JSON.parse(zeile); } catch (x) { continue; }
          ereignis(e);
        }
      }
    } catch (x) { protokoll("Verbindung unterbrochen.", "fehler"); }
    finally { S.laeuft = false; $("b-stopp").hidden = true; $("b-start").disabled = false; }
  }
  function ereignis(e) {
    if (e.t === "workflow" && e.phase === "knoten") {
      const k = knotenVon(e.id); if (k) { k.status = e.status; zeichnen(); }
      if (e.status !== "laeuft") protokoll((k ? (k.titel || ART[k.typ][1]) : e.id) + ": " + (e.zweig ? "Zweig " + e.zweig + " · " : "") + (e.ausgabe || "").slice(0, 200), e.status === "fehler" ? "fehler" : "");
    } else if (e.t === "workflow" && e.phase === "ende") {
      protokoll("Fertig (" + e.status + "): " + (e.ergebnis || "").slice(0, 400), e.status === "fertig" ? "" : "fehler");
    } else if (e.t === "mission" && e.phase === "werkzeug") protokoll("  · Werkzeug " + e.werkzeug + " " + (e.kurz || ""));
    else if (e.t === "fehler") protokoll(e.text, "fehler");
    else if (e.t === "aktion" && e.typ === "freigabe") {
      const karte = protokoll("", "karte-frei");
      karte.append(J.el("strong", {}, "Freigabe: " + e.text), J.el("div", { class: "leise" }, e.grund || ""));
      if (e.vorschau) karte.appendChild(J.el("pre", {}, e.vorschau));
      for (const [txt, ok] of [["Erlauben", true], ["Ablehnen", false]]) {
        const b = J.el("button", { type: "button", class: "knopf klein" + (ok ? "" : " leer") }, txt);
        b.addEventListener("click", async () => { const r = await J.api("/api/freigabe", { id: e.id, ok }); karte.replaceChildren(J.el("small", {}, r.ok ? (ok ? "Erlaubt" : "Abgelehnt") : "Abgelaufen")); });
        karte.appendChild(b);
      }
    }
  }

  // ---------- Fläche: verschieben, zoomen, Verbindungen ziehen
  const flaeche = $("flaeche");
  flaeche.addEventListener("pointerdown", (ev) => { S.wahl = null; eigenschaften(); zeichnen(); S.ziehen = { art: "flaeche", sx: ev.clientX - S.sicht.x, sy: ev.clientY - S.sicht.y }; flaeche.setPointerCapture(ev.pointerId); });
  window.addEventListener("pointermove", (ev) => {
    const z = S.ziehen; if (!z) return;
    if (z.art === "flaeche") { S.sicht.x = ev.clientX - z.sx; S.sicht.y = ev.clientY - z.sy; zeichnen(); }
    else if (z.art === "knoten") { const p = welt(ev); z.k.x = Math.round(p.x - z.dx); z.k.y = Math.round(p.y - z.dy); zeichnen(); }
    else if (z.art === "kante") { const p = welt(ev); $("ziehlinie").setAttribute("d", "M" + z.x + "," + z.y + " L" + p.x + "," + p.y); }
  });
  window.addEventListener("pointerup", () => { if (S.ziehen && S.ziehen.art === "kante") { $("ziehlinie").setAttribute("d", ""); } S.ziehen = null; });
  flaeche.addEventListener("wheel", (ev) => { ev.preventDefault(); const f = ev.deltaY < 0 ? 1.1 : 0.9; S.sicht.x = ev.clientX - (ev.clientX - S.sicht.x) * f; S.sicht.y = ev.clientY - (ev.clientY - S.sicht.y) * f; S.sicht.z = Math.max(0.3, Math.min(2.5, S.sicht.z * f)); zeichnen(); }, { passive: false });
  window.addEventListener("keydown", (ev) => { if (ev.key === "Delete" && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) entfernen(); });

  document.addEventListener("DOMContentLoaded", async () => {
    const ws = await J.api("/api/einstellungen"); J.aussehen(ws.werte || {});
    const [b, w] = await Promise.all([J.api("/api/bots"), J.api("/api/workflows/werkzeuge")]);
    S.bots = (b.bots || []).filter((x) => x.aktiv); S.werkzeuge = w.werkzeuge || [];
    document.querySelectorAll(".palette button[data-typ]").forEach((btn) => btn.addEventListener("click", () => {
      if (S.wf.knoten.length >= 40) return J.toast("Höchstens 40 Knoten.", true);
      const typ = btn.dataset.typ;
      // Neuer Knoten rechts neben dem gewählten (sonst neben dem letzten) – und gleich verbunden, wenn dort noch nichts abgeht.
      const vor = S.wf.knoten.find((x) => x.id === S.wahl) || S.wf.knoten[S.wf.knoten.length - 1];
      let x = vor.x + 250, y = vor.y;
      while (S.wf.knoten.some((o) => Math.abs(o.x - x) < 60 && Math.abs(o.y - y) < 50)) y += 90;
      const k = { id: neueId(), typ, titel: ART[typ][1], x, y };
      if (typ === "jarvis" || typ === "bot") k.auftrag = "";
      if (typ === "werkzeug") k.parameter = {};
      S.wf.knoten.push(k);
      if (vor.typ !== "ende" && vor.typ !== "bedingung" && !S.wf.kanten.some((e) => e.von === vor.id)) S.wf.kanten.push({ von: vor.id, nach: k.id });
      S.wahl = k.id; zeichnen(); eigenschaften();
    }));
    $("auswahl").addEventListener("change", (e) => { if (e.target.value) laden(e.target.value); });
    // Direkt-Link auf einen gespeicherten Workflow: studio.html#<kennung>
    const anker = (location.hash || "").slice(1);
    if (/^[0-9a-f]{32}$/.test(anker)) laden(anker);
    $("b-neu").addEventListener("click", () => { S.wf = leer(); $("name").value = ""; S.wahl = null; zeichnen(); eigenschaften(); $("auswahl").value = ""; });
    $("b-speichern").addEventListener("click", speichern);
    $("b-loeschen").addEventListener("click", async () => { if (!S.wf.id || !confirm("Workflow löschen?")) return; await J.api("/api/workflows/loeschen", { id: S.wf.id }); S.wf = leer(); $("name").value = ""; zeichnen(); liste(); });
    $("b-start").addEventListener("click", starten);
    $("b-stopp").addEventListener("click", () => J.api("/api/workflows/stopp", { id: S.wf.id }));
    S.sicht = { x: 360, y: 40, z: 1 };
    liste(/^[0-9a-f]{32}$/.test(anker) ? anker : undefined); zeichnen(); eigenschaften();
  });
})();
