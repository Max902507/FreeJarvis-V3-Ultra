/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Mikrofon und Weckwort (Spracherkennung des Browsers, Chrome/Edge).
   Modi (Einstellung „Mikrofon“): aus = nur auf Klick, nach_antwort = nach jeder Antwort wieder zuhören, immer = dauernd.
   Während Jarvis denkt oder spricht, hört er NICHT zu (sonst würde er seine eigene Stimme hören).
   Datenschutz: Die Spracherkennung von Chrome/Edge läuft über einen Online-Dienst des Herstellers. Bei „Strikt lokal“
   ist sie deshalb gesperrt. Eine lokale Spracherkennung ist für Phase 6 geplant. */
"use strict";
(function () {
  const J = window.Jarvis;
  const $ = (id) => document.getElementById(id);
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const M = { rec: null, laeuft: false, einmal: false, pause: false, werte: {}, zustand: "bereit", wachBis: 0, pegel: null, neustarts: [] };

  function darf() {
    if (!SR || M.werte.strikt_lokal) return false;
    if (M.zustand === "denken" || M.zustand === "sprechen") return false;
    if (M.einmal) return true;
    if (M.pause || M.werte.mikro === "aus") return false;
    return M.werte.mikro === "immer" || (M.werte.mikro === "nach_antwort" && M.nachAntwort);
  }

  function knopf() {
    const k = $("mikro"); if (!k) return;
    k.classList.toggle("an", M.laeuft);
    k.classList.toggle("gesperrt", !SR || !!M.werte.strikt_lokal);
    k.title = !SR ? "Spracheingabe gibt es nur in Chrome oder Edge" :
      M.werte.strikt_lokal ? "Strikt lokal: Spracheingabe des Browsers ist gesperrt (läuft über einen Online-Dienst)" :
      M.laeuft ? "Ich höre zu · klicken zum Stoppen" : "Klicken und sprechen";
  }

  function abgleichen() {
    const soll = darf();
    if (soll && !M.laeuft) starten(); else if (!soll && M.laeuft) stoppen();
    knopf();
  }

  function erkennung() {
    const r = new SR();
    r.lang = M.werte.sprache || "de-DE"; r.interimResults = true; r.maxAlternatives = 1;
    r.continuous = !M.einmal && M.werte.mikro !== "aus";
    r.onstart = () => { M.laeuft = true; knopf(); pegel(true); };
    r.onresult = (e) => {
      let zwischen = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) gehoert(t); else zwischen += t;
      }
      if (zwischen.trim()) { $("live").textContent = zwischen; if (M.zustand === "bereit") J.zustand("hoeren"); }
    };
    r.onerror = (e) => {
      if (e.error === "not-allowed" || e.error === "service-not-allowed") { M.pause = true; J.toast("Mikrofon blockiert: links in der Adresszeile erlauben.", true, 6000); }
      else if (e.error === "audio-capture") { M.pause = true; J.toast("Kein Mikrofon gefunden.", true); }
      else if (e.error === "network") J.toast("Die Spracheingabe des Browsers braucht Internet.", true);
    };
    r.onend = () => {
      M.laeuft = false; M.einmal = false; knopf();
      if (darf()) {
        const jetzt = Date.now(); M.neustarts = M.neustarts.filter((x) => jetzt - x < 10000).concat(jetzt);
        setTimeout(abgleichen, M.neustarts.length > 6 ? 3000 : 250);
      } else pegel(false);
      if (M.zustand === "hoeren") J.zustand("bereit");
    };
    return r;
  }

  function starten() { try { M.rec = erkennung(); M.rec.start(); } catch (e) { setTimeout(abgleichen, 600); } }
  function stoppen() { try { M.rec && M.rec.abort(); } catch (e) { /* schon aus */ } M.laeuft = false; pegel(false); }

  // Lautstärke für den Kern (pulsiert beim Zuhören). Eigener Mikrofon-Strom, nur solange zugehört wird.
  async function pegel(an) {
    if (an && !M.pegel && navigator.mediaDevices) {
      try {
        const st = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
        const ac = new (window.AudioContext || window.webkitAudioContext)();
        const an2 = ac.createAnalyser(); an2.fftSize = 512; ac.createMediaStreamSource(st).connect(an2);
        M.pegel = { st, ac, an: an2, d: new Uint8Array(512) };
        const tick = () => {
          if (!M.pegel) return;
          M.pegel.an.getByteTimeDomainData(M.pegel.d);
          let s = 0; for (const x of M.pegel.d) { const v = (x - 128) / 128; s += v * v; }
          window.dispatchEvent(new CustomEvent("jarvis-pegel", { detail: { pegel: Math.min(1, Math.sqrt(s / M.pegel.d.length) * 5) } }));
          requestAnimationFrame(tick);
        };
        tick();
      } catch (e) { M.pegel = null; }
    } else if (!an && M.pegel) {
      M.pegel.st.getTracks().forEach((t) => t.stop()); try { M.pegel.ac.close(); } catch (e) { /* egal */ }
      M.pegel = null; window.dispatchEvent(new CustomEvent("jarvis-pegel", { detail: { pegel: 0 } }));
    }
  }

  function gehoert(text) {
    text = text.trim(); $("live").textContent = "";
    if (!text) return;
    if (M.werte.weckwort_an && !M.einmalKlick) {
      const w = (M.werte.weckwort || "Jarvis").toLowerCase(), i = text.toLowerCase().indexOf(w);
      if (i < 0 && Date.now() > M.wachBis) return;
      if (i >= 0) text = (text.slice(0, i) + text.slice(i + w.length)).replace(/^[\s,.!?]+|[\s,]+$/g, "");
      if (text.length < 2) { M.wachBis = Date.now() + 8000; J.zustand("hoeren", "Ja? Ich höre …"); return; }
    }
    M.wachBis = 0; M.einmalKlick = false; M.nachAntwort = false;
    if (window.JarvisChat && !window.JarvisChat.laeuft()) window.JarvisChat.senden(text);
  }

  function klick() {
    if (!SR) return J.toast("Spracheingabe gibt es nur in Chrome oder Edge. Schreiben geht überall.", true, 5000);
    if (M.werte.strikt_lokal) return J.toast("Strikt lokal ist an: Die Spracheingabe des Browsers läuft über einen Online-Dienst und ist deshalb gesperrt.", true, 6000);
    if ("speechSynthesis" in window) speechSynthesis.cancel();
    if (M.laeuft) { M.pause = M.werte.mikro !== "aus"; M.einmal = false; stoppen(); knopf(); return; }
    M.pause = false; M.einmal = M.werte.mikro === "aus"; M.einmalKlick = true;
    if (M.zustand === "sprechen") J.zustand("bereit");
    abgleichen();
  }

  window.addEventListener("jarvis-zustand", (e) => { M.zustand = (e.detail || {}).zustand || "bereit"; abgleichen(); });
  window.addEventListener("jarvis-vorlesen-ende", () => { M.nachAntwort = true; abgleichen(); });

  document.addEventListener("DOMContentLoaded", async () => {
    const ws = await J.api("/api/einstellungen");
    M.werte = ws.werte || {};
    M.nachAntwort = M.werte.mikro === "immer";
    $("mikro").addEventListener("click", klick);
    abgleichen();
  });
})();
