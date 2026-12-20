# Roblox-style shorts studio

Blender builds the models, Three.js animates and renders them, Kokoro speaks the narration, and the
finished 1080x1920 60 fps video is rendered on the Mac's GPU through the Claude app's built-in browser.

## Layout
- `blender/`: model builders (`r6lib.py` helpers; characters, the street/village, palace, throne hall + cart).
- `tools/`: shared tools: textures, glTF conversion, film build, offline stills (`render_frames.mjs`), narration (`narrate.py`).
- `films/<name>/`: one folder per film:
  - `script.txt`: narration, one line per `SPEAKER|text`.
  - `voices.json`: voice per speaker, plus pronunciation fixes.
  - `sound.py`: timeline (pauses, beats), score, effects and caption colours.
  - `story.js`: shots, cameras, poses and expressions.
  - `engine.js`: world and effects, plus the shared modules (`dome.js`, `faces.js`, `scenery.js`, `textures.js`, `recorder.js`, `index.html`).
- `setup.sh`: one-time setup. `publish.sh`: build the film and push it for GPU rendering. `finish.sh`: add the soundtrack to the rendered video.

## Making a film
1. `bash setup.sh`
2. Copy the newest film folder to `films/<new>`, then write its `script.txt` and `voices.json`.
3. `.venv/bin/python tools/narrate.py <new> --phonemes`: check every word's pronunciation and add fixes.
4. `.venv/bin/python tools/narrate.py <new>`, then `python3 films/<new>/sound.py [gain]`. This writes `timeline.js` and `audio.wav`.
5. Edit `story.js` (and `engine.js` for new sets), then check stills:
   `node tools/build_film.mjs <new> <models>` and
   `node tools/render_frames.mjs dist/<new>/local out/stills --times 2,10 --size 360x640`
6. `bash publish.sh <new> <models>`, then open the printed URL in the built-in browser. It renders and encodes on the GPU; click Save.
7. `bash finish.sh <new> <saved.mp4> <final.mp4>`

Default voices: hero `am_fenrir` (speed 0.9, no pitch change). Villain `bm_lewis` (speed 0.82) with the `evil` effect.

## ElevenLabs narrator (Adam), from 2026-12-20
`tools/eleven_voice/make_voice.py <dir> --script narration.txt [--words]` (or `--raw raw.mp3` for a file downloaded from the
ElevenLabs website). Voice Adam `pNInz6obpgDQGcFmaJgB`, model `eleven_v4`, default settings, no [tags], MP3 44.1 kHz.
Then: `asetrate=57330,aresample=48000` (1.3x speed and pitch), `even_pauses.py pitched.wav voice.mp3 1.12 0.1116`,
optional `tr.py voice.mp3` for word timings. Spoken spellings for tricky names go in `say.json` (captions keep the real spelling).
Checks: pitched = raw / 1.3 exactly; voice is about raw / 1.6. About 4.6 words per second after processing.
