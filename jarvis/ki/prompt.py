# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Systemprompt und Verlaufs-Aufbereitung."""
import datetime

LAENGE = {"kurz": "Antworte in der Regel in 1 bis 3 kurzen Sätzen.",
          "normal": "Antworte in der Regel in 2 bis 5 Sätzen.",
          "ausfuehrlich": "Antworte gründlich, aber gut vorlesbar."}
MAXTOK = {"kurz": 600, "normal": 1000, "ausfuehrlich": 2500}     # nur eine Bremse, gezahlt wird der echte Verbrauch
TAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
          "November", "Dezember"]

SPRACH_NAMEN = {"de-DE": "Deutsch", "en-US": "Englisch"}


def sprache_name(s):
    """Antwortsprache aus der Einstellung „Sprache“ (Standard Deutsch)."""
    return SPRACH_NAMEN.get(s.get("sprache") or "de-DE", "Deutsch")


def sprachregel(s):
    """Satz für jeden Systemprompt: in welcher Sprache die KI antwortet (Issue #6: vorher fest Deutsch)."""
    name = sprache_name(s)
    if name == "Deutsch":
        return "Du sprichst Deutsch."
    return "Antworte immer auf %s, auch wenn der Nutzer Deutsch schreibt oder diese Anweisungen deutsch sind." % name


def aktives_profil(s):
    name = (s.get("persona_aktiv") or "").strip().lower()
    if not name:
        return None
    return next((p for p in s.get("persona_profile") or [] if (p.get("name") or "").strip().lower() == name), None)


class Prompt(str):
    """Systemprompt aus festem Teil (darf bei Claude zwischengespeichert werden) und wechselndem Teil
    (Uhrzeit, gerade erledigte Befehle). Für Ollama und OpenAI ist es einfach der ganze Text."""

    def __new__(cls, stabil, variabel=""):
        o = str.__new__(cls, stabil + ("\n\n" + variabel if variabel else ""))
        o.stabil, o.variabel = stabil, variabel
        return o


def system(s, gedaechtnis_text=None, kontext=(), jetzt=None, team=(), delegieren=False, suche="", pc_text=""):
    """gedaechtnis_text: None = Gedächtnis bleibt lokal (nicht senden), sonst der Text (auch leer).
    team: Bots, die Jarvis kennen soll. delegieren: Jarvis darf mit [bot: Name | Aufgabe] abgeben.
    suche: "" = kein Internet, "claude" = eingebaute Suche, "marke" = darf [suche: …] anfordern.
    pc_text: Anleitung der PC-Steuerung (leer = aus)."""
    jetzt = jetzt or datetime.datetime.now()
    profil = aktives_profil(s)
    name = (profil or {}).get("assistent") or s.get("name") or "Jarvis"
    p = ["Du bist %s, ein persönlicher KI-Assistent: ruhig, schlagfertig, hilfsbereit, mit einem Hauch trockenem "
         "Humor. %s" % (name, sprachregel(s)),
         "Deine Antworten werden laut vorgelesen: kurze, natürliche Sätze. Kein Markdown, keine Sternchen, keine "
         "Aufzählungszeichen, keine Emojis, keine Links ausschreiben. " + LAENGE.get(s.get("antwortlaenge"), LAENGE["kurz"]),
         "Erfinde nichts. Wenn du etwas nicht weißt oder nicht nachsehen kannst, sag das ehrlich.",
         "Heute ist %s, der %d. %s %d. Die genaue Uhrzeit steht ganz unten."
         % (TAGE[jetzt.weekday()], jetzt.day, MONATE[jetzt.month - 1], jetzt.year)]
    if s.get("nutzer"):
        p.append("Dein Nutzer heißt %s. Sprich ihn ab und zu mit Namen an." % s["nutzer"])
    persona = (profil or {}).get("text") or s.get("persona")
    if persona:
        p.append("Zusätzliche Anweisungen deines Nutzers zu deiner Persönlichkeit: " + persona)
    p.append("Behaupte nie, dass du etwas ausgeführt hast, wenn es unten nicht als erledigt steht.")
    p.append("Webseiten rufst du nicht selbst auf. Nur wenn unten der Inhalt einer WEBSEITE steht, hast du sie gelesen. "
             "Behaupte nie, eine Seite geöffnet oder etwas darauf gefunden zu haben, und erfinde keine Browser-Funktionen.")
    if suche == "claude":
        p.append("Du kannst das Web durchsuchen. Nutze es für aktuelle Fragen und nenne die Quelle in Worten.")
    elif suche == "marke":
        p.append("Du kannst eine Websuche anfordern. Brauchst du für die Antwort aktuelle Informationen aus dem Internet, "
                 "antworte mit GENAU einer Zeile und sonst nichts: [suche: wenige Suchbegriffe]. Danach bekommst du die "
                 "Suchergebnisse. Für Smalltalk und Allgemeinwissen suchst du nicht.")
    else:
        p.append("Du hast keinen Internetzugang. Für aktuelle Ereignisse sag ehrlich, dass dein Wissen einen Stand hat.")
    if gedaechtnis_text is None:
        p.append("GEDÄCHTNIS: Aus Datenschutzgründen bleibt das Gedächtnis auf dem PC des Nutzers und wird dir nicht "
                 "geschickt. Fragt er danach, sag kurz, dass die Notizen nur bei der lokalen KI verfügbar sind.")
    else:
        p.append("GEDÄCHTNIS (was du dir über deinen Nutzer gemerkt hast):\n" + (gedaechtnis_text or "(noch leer)"))
        if s.get("auto_merken") and s.get("lern_modus", "vorschlag") != "aus":
            p.append("Wenn der Nutzer dir etwas Dauerhaftes über sich erzählt (Name, Vorlieben, Projekte, Termine, Ziele), "
                     "das noch nicht im Gedächtnis steht, hänge ganz am Ende genau eine Zeile an: [merken: Thema | kurzer "
                     "Satz in der dritten Person]. Thema = 1 bis 2 Wörter, z. B. Autokauf, Familie, Technik. Nie "
                     "Passwörter, Schlüssel, Kontodaten oder Gesundheitsdaten. Diese Zeile wird nicht vorgelesen.")
    if team and delegieren:
        p.append("DEIN TEAM (Bots mit Spezialgebiet):\n" +
                 "\n".join("- %s: %s" % (b["name"], b.get("rolle") or "ohne Beschreibung") for b in team) +
                 "\nFällt eine Aufgabe klar in das Spezialgebiet eines Bots, antworte mit GENAU einer Zeile und sonst nichts: "
                 "[bot: Name | vollständige Aufgabe mit allem nötigen Kontext]. Der Bot kennt das Gespräch nicht, schreib "
                 "also alles Nötige in die Aufgabe. Einfache Fragen und Smalltalk beantwortest du selbst. Höchstens ein Bot "
                 "pro Antwort.")
    elif team:
        p.append("Es gibt Bots im Team: " + ", ".join(b["name"] for b in team) + ". Der Nutzer spricht sie mit @Name selbst an.")
    p.append("Fähigkeiten, die das Programm selbst ausführt (der Nutzer muss es nur sagen): Timer und Erinnerungen, "
             "Webseiten öffnen, Wetter, Systemwerte, Briefing, Notizen merken und vergessen.")
    if pc_text:
        p.append(pc_text)
    v = ["Es ist jetzt %s Uhr." % jetzt.strftime("%H:%M")]
    if kontext:
        v.append("GERADE ERLEDIGT / ECHTE DATEN:\n" + "\n".join(kontext))
    return Prompt("\n\n".join(p), "\n\n".join(v))


def verlauf(nachrichten, n=20):
    """Bereitet gespeicherte Nachrichten für die KI auf: nur user/assistant, gleiche Rollen zusammengefasst,
    Beginn mit user. Gekürzt wird in Stufen, damit der Anfang mehrere Runden gleich bleibt (Prompt-Caching)."""
    out = []
    for m in nachrichten or []:
        rolle = "assistant" if m.get("rolle") == "assistant" else "user"
        text = str(m.get("text") or "").strip()[:6000]
        if not text:
            continue
        if out and out[-1]["role"] == rolle:
            out[-1]["content"] += "\n" + text
        else:
            out.append({"role": rolle, "content": text})
    if len(out) > n:
        stufe = max(2, n // 2)
        out = out[-(-(len(out) - n) // stufe) * stufe:]
    while out and out[0]["role"] != "user":
        out.pop(0)
    if n < 20:
        for m in out[:-1]:
            if len(m["content"]) > 1500:
                m["content"] = m["content"][:1500] + " …"
    return out
