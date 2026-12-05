# Opa Heinz – Übergabe für neue (lokale) Claude-Sitzungen

Lies diese Datei komplett, bevor du etwas tust. Sie fasst alles zusammen, was in der Cloud-Sitzung
zu Folge 1 und Folge 2 erarbeitet wurde. Antworte dem Nutzer auf **Deutsch**, kurz und locker.

Repo: `6y6mcmt9r7-bot/Pasi`, Branch `claude/friendly-heisenberg-7agdmd`, Projektordner `projects/opa-heinz/`.

---

## 1. Der Kanal

- **Deutscher TikTok-Satire-Kanal**: 3D-Knete-Look (Clay), Hochformat 1080×1920, ca. 45 s pro Folge.
- **Format**: „Wenn du auf [Droge/Zustand] bist und [Alltagssituation] hast“, aus der Du-Perspektive.
  - **Erzähler** (Lars) erzählt in der Du-Form.
  - **Normal-o-Meter** oben im Bild fällt von 100 % gegen 0 %.
  - Am Ende rettet **Opa Heinz** die Situation absurd („Heinz regelt.“).
  - Danach kommt eine **Umfrage** „Was kommt als Nächstes? Kommentier 1, 2 oder 3“. Die Zuschauer stimmen ab, der Gewinner wird die nächste Folge.
- **Figuren**:
  - **Du**: lockige braune Haare, blauer Hoodie.
  - **Opa Heinz**: Schiebermütze, Schnauzer, grüne Strickjacke, Rollator.
  - Folgenfiguren: EP01 der Prüfer, EP02 die Lehrerin (lila Strickjacke, Dutt, Brille, drittes Auge).
- **Erfolg**: EP01 hatte 20k Aufrufe auf TikTok. In der Umfrage gewann Option 2, daraus wurde EP02.

## 2. Harte Regeln des Nutzers

- **NUR Blender (bpy) für Bild und ElevenLabs für Stimmen.**
- **KEIN Magnific.**
- **KEINE ElevenLabs-Bildgenerierung.**
- KI-Video- und Bildgeneratoren sind ebenfalls tabu, alles wird in Blender modelliert und animiert.
- **Soundeffekte = echte Aufnahmen aus dem Internet**, keine im Code synthetisierten Sounds. Der Nutzer fand synthetische SFX „schlecht“.
  - Quellen: Freesound (nur CC0) und Mixkit (Mixkit Sound Effects Free License).
  - Jede Folge bekommt eine `CREDITS.md`.
- **Animation muss gut und deutlich sein.** Wichtige Aktionen klar zeigen, z. B. das Koks-Ziehen in EP01 (Nase direkt an der Linie, dunkles Tablett, Röhrchen sichtbar). „Tief in die Augen schauen“ heißt wirklich extremer Close-up bis in ein Auge.
- **Flüssig: volle 24 fps rendern** (env `STEP` nicht setzen). „On twos“ (STEP=2) fand der Nutzer „richtig unflüssig“.
- **Keine doppelte Stimme.** Schnitte zwischen Sprachsegmenten werden an Wortlücken aus `words.json` gesetzt (siehe `post/post.py`).
- Der Nutzer hasst lange Wartezeiten:
  - Gib immer eine ehrliche Zeitschätzung.
  - Arbeite lange Jobs automatisch in Paketen ab, ohne dass er „weiter“ schreiben muss.
  - Gib kurze Statusmeldungen.

## 3. Pipeline (pro Folge)

1. **Skript** schreiben, mit dem Nutzer abstimmen. Stil: kurze, absurde Eskalation in 8–10 Erzähler-Sätzen, 2–5 Sätze der Nebenfigur, 1–2 Sätze Opa.
2. **Stimmen** mit ElevenLabs (MCP `creative_generate_speech`, Modell eleven_v4) in einem Flow erzeugen.
   - Stimmen:
     - Erzähler **Lars – Content Creator** `raYPS0b2ZPlIzZWkcD0G`
     - Opa **Reinhardt Ego – Old & Raucous** `xTKpeAf5MDgnOmAFEywI`
     - EP01-Prüfer: Marek
     - EP02-Lehrerin: **Annika – Deep and Confident** `4iNvKTplcvykAhCiMnqz`
   - MP3s nach `<ep>/audio/{narrator,<nebenfigur>,opa}.mp3`.
   - Wort-Timings in `<ep>/audio/words.json`; IDs stehen in `<ep>/audio/VOICES.md`.
3. **Timeline**: `blender/timeline_ep02.py`. Segmente (Quelle, src_start/src_end) und Shots ergeben Frames bei 24 fps.
4. **Sets und Shots**:
   - `blender/sets_ep02.py` (Räume, Props)
   - `blender/shots_ep02.py` (eine Funktion pro Einstellung)
   - `blender/char2.py` (Figuren, Lipsync, Blick, Lider)
   - `blender/claylib.py` (Material, Kamera, Licht, `render_shot`, `outline_hulls`, `set_linear`)
5. **Render**: `python render_ep02.py` aus `blender/` (Windows/plattformübergreifend; Linux: `render_ep02.sh`).
   - Ausgabe: `renders/ep02/<shot>/NNNN.png`.
   - Der Render lässt sich fortsetzen: fertige Frames bleiben liegen.
   - GPU wird automatisch erkannt (OptiX/CUDA/HIP). Env: `SAMPLES` (Default 8), `GPU_BACKEND`.
6. **SFX**: `python post/build_sfx.py <ep-ordner>` lädt die Quellen in `SOURCES` / `SOURCES_EP02`, trimmt sie und erzeugt 48-kHz-WAVs in `<ep>/audio/sfx/`.
7. **Post**: `python post/post_ep02.py ep02-elternabend` erzeugt `ep02-elternabend/build/ep02_elternabend.mp4`.
   - Ton: Stimmen, SFX-Cues (unter die Stimme geduckt), loudnorm −14 LUFS.
   - Overlays:
     - Wort-für-Wort-Captions in Luckiest Guy, Schlüsselwörter gelb
     - Normal-o-Meter
     - Titel
     - Gags (WhatsApp-Gruppe, Stempel, „2 WOCHEN SPÄTER“, Trip-Farbeffekt)
     - Endkarte mit Umfrage
   - `--preview 1.0,15.7` erzeugt einzelne Vorschau-PNGs, `--audio-only` nur den Mix.
8. **QA**:
   - Kontaktbogen mit ffmpeg anschauen.
   - Ton mit `earshot timeline` prüfen, falls installiert.
   - Prüfen, dass das Video 1080×1920 und 24 fps hat und keine Gesichter von Overlays verdeckt werden.
9. **Commit und Push** auf den Branch. Renders sind gitignored, das fertige mp4 und die mp3/wav werden committet.

### Technische Stolperfallen

- **Blender 5 Layered Actions**: Es gibt kein `action.fcurves`. Interpolation daher immer mit `claylib.set_linear(...)` setzen.
- **Outlines**: Inverted Hull (`claylib.outline_hulls`) statt Freestyle, weil Freestyle doppelt so langsam ist. Das Hull-Material ist nur für Kamerastrahlen sichtbar (LightPath), sonst wird die Szene dunkel.
- **Pupillen-Kappen**: Die Tiefe liegt auf lokal z. Pupille vergrößern mit `scale=(s, s, 1.01)`.
- **Kamera**: Immer prüfen, dass sie nicht in Köpfen steckt. Nach Kamerafixes Stills rendern: `python shots_ep02.py <shot> <outdir> --still <frame>`, mit `PREVIEW=1` in niedriger Qualität.
- **Sitzende Eltern** in `classroom_with_du` stehen bei (-3.75,0.9), (1.05,0.9), (3.95,2.1), (-3.05,2.1). Du sitzt bei (-1.1,0.05), die Lehrerin bei (0.4,3.3), die Tafel bei y=4.3.
- **Fehlt eine mp3**, fällt `speak()` auf generisches Mundklappern zurück. Für den finalen Render müssen die mp3s da sein.
- **CPU-Render** in der Cloud dauert ca. 10–12 s pro Frame, also ca. 3,5 h pro Folge. Auf der GPU ist es viel schneller.

## 4. Stand der Folgen

### EP01 „Wenn du auf Schemm bist und Führerscheinprüfung hast“

- **Fertig und gepostet** (20k Aufrufe).
- Dateien:
  - `ep01-fuehrerschein/build/ep01_fuehrerschein.mp4`
  - Code: `blender/shots2.py`, `sets2.py`, `timeline.py`, `post/post.py`

### EP02 „Wenn du auf Pilzen bist und Elternabend hast“

- **Fertig**, flüssige 24-fps-Version: `ep02-elternabend/build/ep02_elternabend.mp4`.
- **Inhalt in Kurzform**:
  - Du isst ein Pilz-Omelett, Elternabend Klasse 3b.
  - Der Kinderstuhl atmet, die Tafel tropft, die Lehrerin hat ein drittes Auge.
  - Du meldest dich und wirst Elternsprecher (Stempel).
  - Du gründest die WhatsApp-Gruppe „Die Wände haben Gefühle“.
  - Opa Heinz kommt mit Pilzkuchen „LIEBE“ durch die Tür: „Wer ist der Caterer?“ – „Was ist da drin?“ – „Liebe.“
  - Zwei Wochen später: Pilzgarten an der Grundschule.
- **Umfrage am Ende**:
  1. Opa Heinz beim Bewerbungsgespräch
  2. Opa Heinz vor Gericht
  3. Familienfeier auf Lachgas
- **Nächster Schritt**: Der Nutzer meldet das Umfrageergebnis. Danach Skript für EP03 schreiben und abstimmen, dann Stimmen, Sets und Shots. Neue Dateien nach dem EP02-Muster anlegen (`timeline_ep03.py`, `sets_ep03.py`, `shots_ep03.py`, `post_ep03.py`, `render_ep03.py`).

## 5. Sonstiges

- Der Nutzer arbeitet am PC DESKTOP-4NEMKON (Windows). Dort wird jetzt mit der Grafikkarte gerendert.
- **Speicherplatz auf dem PC ist knapp.**
  - Render-PNGs (`renders/`) nach dem fertigen Video löschen. Pro Folge sind das ca. 2 GB.
  - Vor großen Downloads und Renders den freien Platz prüfen.
- **Kein Pull Request** ohne ausdrückliche Bitte des Nutzers. Committen und auf den Branch pushen ist erwünscht.
