# Roblox-style shorts studio

Blender builds the models, Three.js animates and renders them, ElevenLabs Adam narrates every line (older films: villains in Kokoro with
effects), and the finished 1080x1920 60 fps video, with its soundtrack, is rendered on the Mac's GPU by a web page.

**Start here in a new chat:** all films and where their render pages are: `FILMS.md`. Two settings (user, 27 Dec 2026): normal = copy `films/arena`;
"(anime)" = copy `films/snow-fight` and read `ANIME_FIGHTS.md`. Scripts that are not built yet: `scripts/`.

## Layout
- `blender/`: model builders (`r6lib.py` helpers; characters, sets, `build_pirates.py`, `build_crystal.py`).
- `shared/`: the render page code every build gets (`render.js`, `recorder.js`).
- `tools/`: `make.py` (the one production command), `narrate.py` (Kokoro), `eleven_voice/` (Adam narrator),
  `pron_check.py`, `build_film.mjs`, `render_frames.mjs` (contact sheets, stills), `final_check.sh` (runs on the Mac).
- `pronunciation/`: `checked.txt` (words already checked), `common.txt` (common English), `heteronyms.txt`.
- `films/<name>/`: one folder per film: `script.txt` (`SPEAKER|text`), `voices.json`, `sound.py` (timeline, score,
  effects, caption colours), `story.js` (shots), `engine.js`/`world.js`/`fx.js` (sets and effects), `adam/`
  (narration.txt, raw.mp3 and transcript of the one ElevenLabs take), `gain.txt`, `models.txt`.
  Template: `films/arena` (shots live in `src/`, joined into `story.js` by `src/up.sh`).

## Making a film
1. `bash setup.sh` (plus `.venv/bin/python blender/build_crystal.py` etc. for the sets the film uses).
2. Copy the template to `films/<new>`, write `script.txt`, keep `voices.json` (Adam speaks every line).
3. `python3 tools/pron_check.py <new>`: shows only words not checked before, heteronyms and say.json spellings.
   Fix, then `--accept`.
4. `python3 tools/make.py <new> --models a,b,c`: Kokoro lines, Adam lines (asks for the one ElevenLabs take the first
   time), the sound mix tuned to -14 to -15 LUFS, the build and ONE contact sheet (`out/<new>/sheet.jpg`).
5. `bash publish.sh <new> <models>` prints `RENDER_URL`. The user opens it on the Mac; the MP4 (with sound) downloads
   itself as `<new>-<date>-<time>.mp4`.
6. On the Mac: `bash ~/mnt/Movies/roblox-anim/tools/final_check.sh <new>`: streams, loudness, clipping/dropouts,
   one contact sheet, and a copy to `Movies/roblox-anim/finished/<new>-final.mp4`.

## Locked look (every new film)
`python3 tools/apply_look.py <film>` puts the approved textures and light (`shared/look.js`) into the film; the ground is placed by hand.
The rules are in `STYLE_GUIDE.md` under "Locked look". Do this before the first contact sheet.

## Detailed beasts and interiors
- `blender/sculpt.py` + `build_beasts.py`: sculpted creatures (scales, horns, teeth, wet eyes, ember cracks). In the film: `dressBeast(root)`
  from `./beast.js` (shared, copied into every build). Only for beasts; people keep the simple Roblox heads.
- `blender/build_interior.py`: detail kit for doors and rooms (`door`, `casing`, `wall_panels`, `bookshelf`, `rug`, ...).
- `films/detail-test`: one page with both, for stills: `node tools/build_film.mjs detail-test wiz,dragonhead,interior`, times 0-2 dragon, 10-11 room.
- `blender/hair.py`: hairstyles made of layered locks (messy, curtain, spiky, ponytail, braids, wavy, curly, puffs; anime_hero, anime_wolf, anime_villain, anime_twintails, anime_hime, anime_bob, anime_shadow, anime_storm, anime_topknot, anime_buns, anime_ghost):
  `hair.add(rig, "messy", L.mat("hair_brown", "#6a3a1c", 0.42), tie=...)` after `b.head(...)`, instead of the hair balls. 40-160k triangles
  each, so use them for main characters and keep the simple hair for crowds. Stills: detail-test at times 20-40.

**Outfits** (`blender/clothes.py`): hoodie, raincoat, varsity, sweater, toggle_coat, toy_soldier. In a character builder call
`C.hoodie(b, skin, main="#3a4a6a")` instead of the body boxes, and `C.finish(b, rig, name)` instead of `b.to_object` (it adds fluffy trim).
Every colour is an argument. Keep whites near `#d0c8b8`: pure white glows under the film lights. Examples: `films/detail-test` at times 60-65.
Epic-fantasy outfits (`blender/fantasy.py`, same use): ranger, elf, knight, dwarf, dark_lord, sorceress; also `cloak`, `mantle`, `skirt`,
`mail`, `scales`, `pauldron` to build more. Examples: times 66-71. Main characters only (100k-200k triangles).
Rule: outfits follow the theme of the story; hair is always one of the `anime_*` styles.

## Fingerprints
The signature look every film keeps (hero and villain eyes first of all) is listed in `STYLE_GUIDE.md` under "Fingerprints".
