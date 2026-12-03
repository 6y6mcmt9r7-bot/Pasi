# Opa Heinz – 3D-Clay-Shorts (Blender + ElevenLabs)

Format: „Wenn du [Zustand] bist und [Situation]" – Du-Perspektive, Normal-o-Meter, Retter **Opa Heinz** („Heinz regelt.").

## Pipeline
1. **Stimmen** (ElevenLabs, eleven_v4): Erzähler *Lars*, Prüfer *Marek*, Opa *Reinhardt Ego*.
   MP3s nach `ep01-fuehrerschein/audio/{narrator,pruefer,opa}.mp3`, Wort-Timings in `audio/words.json`.
2. **Timeline**: `blender/timeline.py` – Segmente (Quelle + Zeit) → Shot-Längen.
3. **3D**: `blender/claylib.py` (Knete-Material, Figuren, Auto, Autobahn, Kegelbahn),
   `blender/shots.py` (eine Funktion pro Einstellung). Render: `blender/render_all.sh`
   (Cycles CPU, 720×1280, 12 fps „on twos"). Vorschau: `blender/preview_all.sh`.
4. **SFX**: `post/sfx.py` erzeugt alle Effekte per Code nach `audio/sfx/`.
5. **Post**: `post/post.py ep01-fuehrerschein` – Tonmix + Overlays (Wort-für-Wort-Captions,
   Normal-o-Meter, Handy-Chat, Tempo-50-Schild, Stempel, Umfrage) → `build/ep01_fuehrerschein.mp4`
   (1080×1920, 30 fps, −14 LUFS).

Font: Luckiest Guy (Apache 2.0, Google Fonts).
