/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Gestensteuerung (Grundmodul)
   Handerkennung: MediaPipe Hands (Apache 2.0, unverändert in /vendor/mediapipe). Läuft komplett im Browser:
   Das Kamerabild verlässt den PC nicht und wird nirgends gespeichert.

   Erkannte Gesten (eine Hand):
     zeigen    Zeigefinger gestreckt: Zeiger folgt
     tippen    Zeigefinger kurz einknicken und wieder strecken: Klick an der Zeigerposition
     faust     Faust 1 Sekunde halten: „Stopp“
     wischen   offene Hand schnell nach links/rechts/oben/unten

   Das Modul meldet Gesten nur (Ereignis "jarvis-geste" auf window, detail = {art, richtung, x, y}).
   Was eine Geste bewirkt, entscheidet die jeweilige Seite. Klicks gehen nur an Knöpfe und Links dieser Seite. */
"use strict";
(function () {
  const J = window.Jarvis;
  const G = { an: false, hands: null, video: null, strom: null, beschaeftigt: false, zeiger: { x: 0, y: 0 },
    pose: "", faustSeit: 0, faustGemeldet: false, verlauf: [], wischSperre: 0, zeigWar: false, knickSeit: 0 };
  let punkt = null, anzeige = null, vorschau = null;

  function melden(art, extra) {
    window.dispatchEvent(new CustomEvent("jarvis-geste", { detail: Object.assign({ art, x: G.zeiger.x, y: G.zeiger.y }, extra || {}) }));
    if (anzeige) anzeige.textContent = "Geste: " + ({ tippen: "Klick", faust: "Stopp", wischen: "Wischen " + ((extra || {}).richtung || "") }[art] || art);
  }

  function laden(src) {
    return new Promise((ok, nein) => {
      const s = document.createElement("script"); s.src = src; s.onload = ok;
      s.onerror = () => nein(new Error("Dateien der Handerkennung fehlen (" + src + ")."));
      document.head.appendChild(s);
    });
  }

  function gestreckt(lm, spitze, mitte) { return lm[spitze].y < lm[mitte].y; }

  function auswerten(lm) {
    const jetzt = performance.now();
    // Bildschirmposition: gespiegelt (wie ein Spiegel), Zeigefingerspitze = Punkt 8
    G.zeiger.x = (1 - lm[8].x) * innerWidth; G.zeiger.y = lm[8].y * innerHeight;
    if (punkt) { punkt.style.transform = "translate(" + (G.zeiger.x - 8) + "px," + (G.zeiger.y - 8) + "px)"; punkt.hidden = false; }
    const finger = [gestreckt(lm, 8, 6), gestreckt(lm, 12, 10), gestreckt(lm, 16, 14), gestreckt(lm, 20, 18)];
    const offen = finger.every(Boolean), faust = !finger.some(Boolean), zeig = finger[0] && !finger[1] && !finger[2] && !finger[3];
    // Faust 1 Sekunde = Stopp (einmal je Faust)
    if (faust) {
      if (!G.faustSeit) G.faustSeit = jetzt;
      if (!G.faustGemeldet && jetzt - G.faustSeit > 1000) { G.faustGemeldet = true; melden("faust"); }
    } else { G.faustSeit = 0; G.faustGemeldet = false; }
    // Tippen: Zeigefinger war gestreckt, knickt kurz ein (unter 450 ms), streckt sich wieder
    if (zeig) {
      if (G.knickSeit && jetzt - G.knickSeit < 450) melden("tippen");
      G.knickSeit = 0; G.zeigWar = true;
    } else if (G.zeigWar && !finger[1] && !finger[2]) { G.knickSeit = G.knickSeit || jetzt; G.zeigWar = false; }
    // Wischen: offene Hand, große Bewegung in kurzer Zeit
    const hand = { x: 1 - lm[9].x, y: lm[9].y, t: jetzt };
    G.verlauf = G.verlauf.filter((p) => jetzt - p.t < 300).concat(offen ? [hand] : []);
    if (offen && G.verlauf.length > 3 && jetzt > G.wischSperre) {
      const a = G.verlauf[0], dx = hand.x - a.x, dy = hand.y - a.y;
      if (Math.max(Math.abs(dx), Math.abs(dy)) > 0.25) {
        melden("wischen", { richtung: Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "rechts" : "links") : (dy > 0 ? "unten" : "oben") });
        G.wischSperre = jetzt + 700; G.verlauf = [];
      }
    }
  }

  async function schleife() {
    if (!G.an) return;
    if (!G.beschaeftigt && G.video && G.video.readyState >= 2) {
      G.beschaeftigt = true;
      try { await G.hands.send({ image: G.video }); } catch (e) { /* einzelnes Bild übersprungen */ }
      G.beschaeftigt = false;
    }
    requestAnimationFrame(schleife);
  }

  async function starten() {
    if (G.an) return;
    G.an = true;
    try {
      if (!window.Hands) await laden("/vendor/mediapipe/hands.js");
      G.hands = new window.Hands({ locateFile: (f) => "/vendor/mediapipe/" + f });
      G.hands.setOptions({ maxNumHands: 1, modelComplexity: 0, minDetectionConfidence: 0.6, minTrackingConfidence: 0.5 });
      G.hands.onResults((r) => {
        const lm = r.multiHandLandmarks && r.multiHandLandmarks[0];
        if (lm) auswerten(lm); else if (punkt) punkt.hidden = true;
      });
      G.strom = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" }, audio: false });
      G.video = document.createElement("video"); G.video.muted = true; G.video.playsInline = true; G.video.srcObject = G.strom;
      await G.video.play();
      punkt = J.el("div", { class: "geste-punkt", hidden: true });
      anzeige = J.el("div", { class: "geste-anzeige" }, "Gesten an");
      vorschau = G.video; vorschau.className = "geste-vorschau"; vorschau.title = "Kamera für die Gesten. Das Bild bleibt auf deinem PC.";
      document.body.append(punkt, anzeige, vorschau);
      schleife();
    } catch (e) {
      stoppen();
      throw e;
    }
  }

  function stoppen() {
    G.an = false;
    if (G.strom) G.strom.getTracks().forEach((t) => t.stop());
    G.strom = null;
    [punkt, anzeige, vorschau].forEach((x) => x && x.remove());
    punkt = anzeige = vorschau = G.video = null;
    if (G.hands && G.hands.close) { try { G.hands.close(); } catch (e) { /* egal */ } }
    G.hands = null;
  }

  // Klick nur auf Knöpfe und Links dieser Seite, nie auf Kamera-/Systemdialoge
  function klickAn(x, y) {
    const el = document.elementFromPoint(x, y);
    const ziel = el && el.closest("button, a[href], summary, [data-geste-klick]");
    if (ziel && !ziel.disabled) ziel.click();
  }

  J.gesten = { starten, stoppen, an: () => G.an, klickAn };
})();
