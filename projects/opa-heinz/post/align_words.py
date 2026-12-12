"""Local word timings for a voice take when no transcript is available.

The take's script is split into phrases (one per spoken chunk). ffmpeg silencedetect finds the chunks;
words inside a chunk get times proportional to their length. Good enough for captions and for cutting at pauses.
Usage: python align_words.py <audio_dir>   (reads SCRIPTS below, writes <audio_dir>/words.json)
"""
import json
import os
import re
import subprocess
import sys

SCRIPTS = {
    "narrator": ["Samstag.", "Opa Heinz will mit dir zu IKEA.", "Nur ein Regal kaufen.",
                 "Auf dem Parkplatz nimmst du eine Fingerspitze Speed.", "Dann noch eine.",
                 "Du rennst in vier Minuten durch die komplette Ausstellung.", "Zweimal.",
                 "Du kaufst 40 Regale.", "Und eine Küche.", "Bar.", "Du baust alles direkt im Laden auf.",
                 "Ohne Anleitung.", "Du sortierst die Teelichter nach Farbe.", "Sie sind alle weiß.",
                 "Dann kommt Opa Heinz.", "Langsam.", "Mit dem Inbusschlüssel.", "Du schläfst 14 Stunden.",
                 "Im Ausstellungsbett.", "Opa kriegt das Regal umsonst."],
    "bjoern": ["Hej! Kann ich dir irgendwie helfen?", "Das ist eine Ausstellung! Du kannst hier nicht wohnen!"],
    "opa": ["Nur ein Regal.", "Und Köttbullar.", "Guck mal hier, Junge.", "Hin und her.", "Hin und her.",
            "Heinz regelt."],
}
SCRIPTS_EP05 = {
    "narrator": ["Montag.", "Du musst vor Gericht.", "Wegen Falschparken.", "Auf dem Klo nimmst du Ketamin.",
                 "Mit dem Haustürschlüssel.", "Der Gerichtssaal ist plötzlich drei Kilometer lang.", "Du stehst auf.",
                 "Es dauert vier Minuten.", "Du bist jetzt ein Stuhl.", "Ein Schöffe setzt sich auf dich.",
                 "Opa Heinz hupt.", "Opa Heinz klaut den Hammer.", "Opa Heinz wird verhaftet.",
                 "Du wirst freigesprochen.", "Als Stuhl.", "Opa baut die Zelle ab.", "Mit dem Inbusschlüssel."],
    "opa": ["Ich mach deinen Anwalt.", "Ich hab jede Gerichtsshow geguckt.", "Einspruch!", "Gegen alles!",
            "Heinz regelt."],
    "richterin": ["Der Angeklagte möge sich erheben.", "Herr Verteidiger,", "ist Ihr Mandant ein Möbelstück?",
                  "Wogegen?"],
}
SCRIPTS_EP06 = {   # v2 (EP01 style)
    "narrator": ["Du warst die ganze Nacht mit Opa Heinz auf einem Rave.", "Und heute hast du einen Zahnarzttermin.",
                 "Du bist noch voll auf LSD.", "Du musst normal wirken.", "Easy.", "Du gibst dem Zahnarzt die Hand.",
                 "Allen acht.", "Du machst den Mund auf.", "Ein Regenbogen kommt raus.", "Du schreibst Opa Heinz.",
                 "Heinz regelt.", "Plötzlich geht die Tür auf.", "Opa Heinz.", "Im Kittel.",
                 "Glückwunsch. Keine Löcher.", "Und dein Zahnarzt geht jetzt jeden Dienstag mit Opa Heinz raven."],
    "opa": ["Ich bin der Oberarzt.", "Seit 1971.", "Hier.", "Zwei Paar."],
    "zahnarzt": ["Einmal ganz weit aufmachen!", "Das ist kein Karies.", "Und wer sind Sie?", "Haben Sie überhaupt Zähne?"],
}
SCRIPTS_EP07 = {
    "narrator": ["Du warst die ganze Nacht mit Opa Heinz in der Seniorendisco.", "Und heute kommt die Steuerprüfung.",
                 "Du bist noch voll auf MDMA.", "Du musst normal wirken.", "Easy.", "Du umarmst den Prüfer.",
                 "Zwölf Minuten lang.", "Du gibst ihm einen Schuhkarton.", "Und sagst, dass du ihn lieb hast.",
                 "Du schreibst Opa Heinz.", "Heinz regelt.", "Plötzlich geht dein Kleiderschrank auf.", "Opa Heinz.",
                 "Mit Krawatte.", "Glückwunsch. Alles abgesetzt.",
                 "Und dein Prüfer geht jetzt jeden Freitag mit Opa Heinz in die Seniorendisco."],
    "opa": ["Ich bin das Finanzamt.", "Seit 1971.", "Spesen.", "Seniorendisco."],
    "pruefer": ["Ich bräuchte dann Ihre Belege.", "Hier fehlen achtzigtausend Euro.", "Und wer sind Sie?",
                "Und die achtzigtausend Euro?"],
}
SCRIPTS_EP08 = {
    "narrator": ["Du warst gestern mit Opa Heinz in seinem Kleingarten.", "Und heute hast du ein Bewerbungsgespräch.",
                 "Du bist noch voll auf Gras.", "Du musst normal wirken.", "Easy.", "Du denkst nach.",
                 "Vier Minuten lang.", "Dann isst du ihre Kekse.", "Und ihre Zimmerpflanze.",
                 "Du fängst an zu lachen.", "Und hörst nicht mehr auf.", "Du schreibst Opa Heinz.", "Heinz regelt.",
                 "Plötzlich raschelt der Gummibaum.", "Opa Heinz.", "Im Anzug.", "Glückwunsch. Du bist eingestellt.",
                 "Und deine Chefin gießt jetzt jeden Sonntag mit Opa Heinz die Tomaten."],
    "opa": ["Ich bin seine Referenz.", "Seit 1971.", "Gärtnern.", "Tomaten."],
    "chefin": ["Was sind Ihre Stärken?", "Wo sehen Sie sich in fünf Jahren?", "Und wer sind Sie?", "Und was kann er?"],
}
SCRIPTS_EP09 = {
    "narrator": ["Du warst die ganze Nacht mit Opa Heinz auf dem Junggesellenabschied.", "Und heute ist die Hochzeit.",
                 "Du bist noch voll auf Koks.", "Du musst normal wirken.", "Easy.", "Du bist Trauzeuge.",
                 "Du hältst eine Rede.", "Vierzig Minuten lang.", "Du stehst auf.", "Du hast siebzehn Einwände.",
                 "Du schreibst Opa Heinz.", "Heinz regelt.", "Plötzlich wackelt die Hochzeitstorte.", "Opa Heinz.",
                 "Mit Fliege.", "Glückwunsch. Beste Hochzeit aller Zeiten.",
                 "Und der Pfarrer macht jetzt jeden Samstag mit Opa Heinz Polonaise."],
    "opa": ["Ich bin der DJ.", "Seit 1971.", "Polonaise.", "Alle!"],
    "pfarrer": ["Wenn jemand Einwände hat,", "spreche er jetzt.", "Das ist eine Hochzeit!", "Und wer sind Sie?",
                "Und was machen wir jetzt?"],
}
SCRIPTS_EP10 = {
    "narrator": ["Du hast mit Opa Heinz den ganzen Morgen Eierlikör getrunken.", "Drei Promille.", "Und heute ist TÜV.",
                 "Fahren geht nicht. Also schiebst du.", "Du musst normal wirken.", "Easy.",
                 "Er hält das Messgerät an den Auspuff.", "Du stehst direkt daneben.", "Und atmest aus.",
                 "Du schreibst Opa Heinz.", "Heinz regelt.", "Plötzlich rollt was unterm Auto raus.", "Opa Heinz.",
                 "Auf dem Rollbrett.", "Zwei Stunden später.", "Das Auto hat Plakette.",
                 "Und der Prüfer trinkt jetzt jeden Morgen mit Opa Heinz Eierlikör."],
    "opa": ["Ich bin der Mechaniker.", "Seit 1971.", "Eierlikör?"],
    "pruefer": ["So.", "Abgasuntersuchung.", "Drei Promille?!", "Ihr Auto ist betrunken!", "Durchgefallen!",
                "Und wer sind Sie?", "Na gut.", "Einen."],
}
SCRIPTS_EP11 = {
    "narrator": ["Du hast mit Opa Heinz Speed genommen.", "Zweihundert Puls.",
                 "Und heute ist Seniorennachmittag im Altersheim.", "Du musst normal wirken.", "Easy.",
                 "Du machst dreihundert Hampelmänner.", "Sie pumpt.", "Die Nadel dreht durch.",
                 "Du schreibst Opa Heinz.", "Heinz regelt.", "Plötzlich rast der Treppenlift runter.", "Opa Heinz.",
                 "Mit Vollgas.", "Drei Runden später.", "Die Heimleiterin hat gewonnen.",
                 "Und jetzt fährt sie jeden Mittwoch mit Opa Heinz Rollator-Rennen."],
    "opa": ["Ich wohne hier.", "Seit 1971.", "Rollator-Rennen!"],
    "heimleiterin": ["Wir machen jetzt Sitzgymnastik.", "Ganz", "langsam.", "Zeit fürs Blutdruckmessen.",
                     "Zweihundertachtzig?!", "Ich rufe den Notarzt!", "Und wer sind Sie?", "Hach.", "Na gut.",
                     "Eine Runde."],
}
SCRIPTS_EP12 = {
    "narrator": ["Du hast mit Opa Heinz LSD genommen.", "Die Wände atmen.", "Und heute hast du einen Friseurtermin.",
                 "Du musst normal wirken.", "Easy.", "Du bestellst einmal Regenbogen.",
                 "Opa schläft unter der Trockenhaube.", "Deine Haare fangen an zu tanzen.", "Die Maschine kommt näher.",
                 "Du schreibst Opa Heinz.", "Heinz regelt.", "Plötzlich geht die Trockenhaube hoch.", "Opa Heinz.",
                 "Mit Lockenwicklern.", "Drei Minuten später.", "Und jetzt trägt der Friseur auch Regenbogen."],
    "opa": ["Ich bin der Friseurmeister.", "Seit 1971.", "Waschen, schneiden, hupen!"],
    "friseur": ["Hallo Schatz!", "Was machen wir heute?", "Ganz still sitzen bleiben, ja?", "Halt still!", "Ups.",
                "Das wollte ich so.", "Und wer sind Sie?", "Ein Irokese.", "Das ist Kunst."],
}
SCRIPTS_EP13 = {
    "narrator": ["Du hast mit Opa Heinz Ecstasy genommen.", "Du liebst einfach alles.", "Und heute fliegst du nach Mallorca.",
                 "Du musst normal wirken.", "Easy.", "Du umarmst sie.", "Neun Sekunden lang.",
                 "Du massierst deinem Sitznachbarn den Nacken.", "Opa ist seit einer Stunde auf Klo.",
                 "Du streichelst den Notausgang.", "Du schreibst Opa Heinz.", "Heinz regelt.",
                 "Plötzlich knackt der Lautsprecher.", "Opa Heinz.", "Im Cockpit.", "Zwei Stunden später.",
                 "Und die Stewardess kuschelt jetzt auf jedem Flug mit Opa Heinz."],
    "opa": ["Hier spricht Ihr Kapitän.", "Ich bin der Pilot.", "Seit 1971.", "Der Autopilot.", "Bitte anschnallen.",
            "Und kuscheln!"],
    "stewardess": ["Willkommen an Bord!", "Bitte hinsetzen.", "Und bitte nichts anfassen.", "Nicht!", "Den!", "Hebel!",
                   "Sie sind doch über achtzig!", "Und wer fliegt gerade?", "Hach.", "Alles ist so schön."],
}
SCRIPTS_EP14 = {
    "narrator": ["Du hast mit Opa Heinz Ketamin genommen.", "Alles ist ganz weit weg.", "Und heute ist Seniorenschwimmen.",
                 "Du musst normal wirken.", "Easy.", "Deine Beine sehen das anders.", "Du bist jetzt ein Seestern.",
                 "Und Opa?", "Opa klärt die Trainerin.", "Plötzlich stehst du auf dem Zehner.",
                 "Wie bist du hier hochgekommen?", "Du schreibst", "Opa Heinz.", "Heinz regelt.",
                 "Plötzlich fährt was die Leiter hoch.", "Opa Heinz.", "Mit Schwimmflügeln.", "Zehn Minuten später.",
                 "Und plötzlich ist alles ganz nah."],
    "opa": ["Hallo schöne Frau.", "Schwimmst du öfter hier?", "Ich bin nicht langsam.", "Ich genieße.",
            "Ich bin der Turmspringer.", "Seit 1971.", "Arschbombe!", "Seestern-Gymnastik!", "Jeden Dienstag!"],
    "trainerin": ["Und jetzt alle die Arme hoch!", "Heinz du bist ja ganz langsam.", "Was für ein Mann!", "(seufz)",
                  "Hach Heinz."],
    "bademeister": ["Ey!", "Nicht vom Rand springen!", "Runter da!", "Sofort!", "Und", "wer sind Sie?", "Zehn Punkte."],
}
# EP08: 'Du bist noch voll auf Gras. Du musst normal wirken.' has only a 0.09 s pause -> split there by hand
CHUNK_SPLIT = {("ep08", "narrator"): [6.36], ("ep11", "narrator"): [1.88, 5.30], ("ep12", "narrator"): [5.56],
               ("ep12", "friseur"): [6.90], ("ep14", "narrator"): [15.38]}
CHUNK_D = {"pruefer": 0.16}   # the Prüfer take has a 0.155 s breath inside 'Hier fehlen ... Euro'
# spoken length weight of a word (digits are read as words)
SPOKEN = {"40": "vierzig", "14": "vierzehn", "LSD": "elesde", "MDMA.": "emdeema", "DJ.": "didschei", "TÜV.": "tüf", "1971.": "neunzehnhunderteinundsiebzig", "1971": "neunzehnhunderteinundsiebzig"}


def chunks(path, noise="-38dB", d=0.13):
    log = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-af", f"silencedetect=noise={noise}:d={d}", "-f",
                          "null", "-"], capture_output=True, text=True).stderr
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                               capture_output=True, text=True).stdout)
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    out, t = [], 0.03
    for a, b in zip(st, en):
        if a - t > 0.1:
            out.append((t, a))
        t = b
    if dur - t > 0.1:
        out.append((t, dur))
    return out


def main(adir):
    res = {}
    p = os.path.abspath(adir)
    scripts = SCRIPTS_EP14 if "ep14" in p else SCRIPTS_EP13 if "ep13" in p else SCRIPTS_EP12 if "ep12" in p else SCRIPTS_EP11 if "ep11" in p else SCRIPTS_EP10 if "ep10" in p else SCRIPTS_EP09 if "ep09" in p else SCRIPTS_EP08 if "ep08" in p else SCRIPTS_EP07 if "ep07" in p else SCRIPTS_EP06 if "ep06" in p else SCRIPTS_EP05 if "ep05" in p else SCRIPTS
    for src, phrases in scripts.items():
        ch = chunks(os.path.join(adir, src + ".mp3"), d=CHUNK_D.get(src, 0.13) if "ep07" in p else 0.13)
        for ep_key, src_key in CHUNK_SPLIT:
            if ep_key in p and src_key == src:
                for t in CHUNK_SPLIT[(ep_key, src_key)]:
                    ch = [c for x in ch for c in (((x[0], t - 0.045), (t + 0.045, x[1])) if x[0] < t < x[1] else (x,))]
        if len(ch) != len(phrases):
            raise SystemExit(f"{src}: {len(ch)} chunks vs {len(phrases)} phrases: {ch}")
        words = []
        for (a, b), ph in zip(ch, phrases):
            ws = ph.split()
            wt = [len(SPOKEN.get(w.strip(".,!?"), w.strip(".,!?"))) + 2 for w in ws]
            tot, t = sum(wt), a
            for w, k in zip(ws, wt):
                d = (b - a) * k / tot
                words.append([w, round(t, 3), round(t + d * 0.92, 3)])
                t += d
        res[src] = words
        print(src, len(words), "words", ch[0], ch[-1])
    with open(os.path.join(adir, "words.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main(sys.argv[1])
