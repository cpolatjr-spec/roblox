# All films in one place

Every film's source is in `films/<name>/`, newest first. The built render pages are not in this folder any more (they were over 2 GB):
each one stays online at the commit in the last column. Open `https://raw.githack.com/cpolatjr-spec/roblox/<commit>/<name>/index.html#render` to render that film again.
To build a film from source: `bash setup.sh`, run the model builders in the table (`.venv/bin/python blender/build_<x>.py`),
then `node tools/build_film.mjs <name> $(cat films/<name>/models.txt)`.
Older films (before 22 Dec 2026) were made with older tools, so re-render them from their page instead of rebuilding them.

| Film | Last change | Model builders | Render page commit |
|---|---|---|---|
| anime-fight | 2026-12-27 | samurai_cast, samurai (library: outfits, katanas), beasts | - |
| arena | 2026-12-27 | arena_beasts, arena_cast, emperor | dc89cb7 |
| forget-year | 2026-12-27 | forget_cast | 961cf88 |
| snow-fight | 2026-12-27 | snow_cast | - |
| snow-test | 2026-12-27 | - | - |
| fishing-rods | 2026-12-26 | fish_beasts, fish_cast, fish_rods | 052a905 |
| giant-wall | 2026-12-26 | giant_cast, wall_giant | 759b6ff |
| maze | 2026-12-26 | maze_beasts, maze_cast | 036494b |
| ninja-tower | 2026-12-26 | ninja_cast | 842f1da |
| no-rules | 2026-12-26 | norules_cast | b854f99 |
| coward-sword | 2026-12-25 | sword_beasts, sword_cast | f319b2d |
| magic-eyes | 2026-12-25 | eyes_cast | 800da2f |
| nobody-sad | 2026-12-25 | lake_cast, lake_giant | 3cebc16 |
| pet-eats | 2026-12-25 | pet_beasts, pet_cast | 4ea82f6 |
| secret-alien | 2026-12-25 | alien_beasts, alien_cast | 224e63f |
| vampire-school | 2026-12-25 | vampire_cast, vampire_wolf | 7b15046 |
| mask-village | 2026-12-23 | mask_cast | 33f945f |
| snake-pyramid | 2026-12-23 | snake_cast, snakes | a18077e |
| walking-town | 2026-12-23 | turtle_beasts, turtle_cast | 5f4368f |
| demon-king | 2026-12-22 | demonking, demon_beasts | 64006c1 |
| level-zero | 2026-12-22 | zero_cast | 19b2ad3 |
| magic-year | 2026-12-22 | year | c233a0a |
| moon-prison | 2026-12-22 | moon_beasts, moon_cast | a7d377b |
| neon-samurai | 2026-12-22 | - | - |
| neon-test | 2026-12-22 | - | - |
| samurai | 2026-12-22 | samurai_cast, samurai (library: outfits, katanas), beasts | 5af539b |
| detail-test | 2026-12-21 | - | - |
| last-bus | 2026-12-21 | - | 128acd6 |
| perfect-test | 2026-12-21 | - | dfc5d4c |
| presents-open-you | 2026-12-21 | presents | 7775096 |
| samurai-test | 2026-12-21 | - | - |
| the-domes-part1-adam | 2026-12-21 | - | e54f0fe |
| the-domes-part2-adam | 2026-12-21 | - | 31c7225 |
| the-domes-part3-adam | 2026-12-21 | - | 2eedbf4 |
| wizard-wand | 2026-12-21 | - | 2dca681 |
| crystal-deep-part1 | 2026-12-20 | - | 308bd86 |
| crystal-deep-part2 | 2026-12-20 | - | 1767939 |
| crystal-deep-part3 | 2026-12-20 | - | 10bf9c4 |
| lighthouse | 2026-12-20 | - | d3289a5 |
| obby-never-ends | 2026-12-20 | - | d6c07f4 |
| pirates-part1 | 2026-12-20 | - | 104c83f |
| pirates-part2 | 2026-12-20 | - | f1c03d4 |
| pirates-part3 | 2026-12-20 | - | a4bafef |
| shrunk-backyard | 2026-12-20 | - | 6252105 |
| the-domes-part1 | 2026-12-19 | - | see `domes2/`, main |
| the-domes-part2 | 2026-12-19 | - | ba5fa79 |
| the-domes-part3 | 2026-12-19 | - | f0e4bfc |
| the-spark | 2026-12-19 | - | e15fd14 |
