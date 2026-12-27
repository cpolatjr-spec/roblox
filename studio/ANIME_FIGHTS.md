# Anime fights (user, 27 Dec 2026)

Example film: `films/anime-fight` (7 s, 7 fight shots plus 1 normal shot, no sound). Start a serious film from it, or copy its hooks into another film.

## What the user decided
- Characters keep their own locked textures, always. The anime style is in the movement, powers, effects and world.
- Anime style only in fights and big moments. Everything else keeps our normal look at 60 fps.
- Black borders on the world: only flickering on impacts, and on during the yellow (power) sky. Never all the time.
- Full, detailed surroundings. Never simplify the world to make it "cleaner". Sakura trees must look real: small blossoms, visible branches.
- No pauses. No held stares, no still poses, no slow end: "i think it wont get people to stay watching".
- Hits and powers must land like the reference: thick, colliding, with the world reacting.

## What makes a hit land (measured on the reference, 24 fps)
1. A power is a thick mass of shards with near-black, main and light tones, not a thin ribbon. Use `stream`, `swirl`, `burst`.
2. Both powers are in the picture and meet at one visible point. Shards fly off that point. Use `clash`.
3. The world pays: snow, broken stone, a ring in the air and on the ground. Use `hit`, always whole.
4. The body leaves at once: 90% of the way in the first 0.25 s, camera chasing, and it breaks something on the way. Use `fly`.
5. The next attack starts before the last one has settled. A hit at least every 0.7 s, a new shot every 0.5 to 1 s.
6. Wind-up is 1 to 2 drawings. The first frame of a fight is already an attack in flight.
7. One colour family per power (`PAL`). The sky changes colour when the hero gets serious.

## How it works
- `anime: true` on a shot: 12 drawings a second, two-tone light on the world, hard-edged clouds. Leave it out for normal scenes. Captions stay smooth.
- `S.pow = [...]`: effects from `power.js`. Everything takes `age` or `k`, so a frame depends only on its time.
- `S.ink`: black borders, 0 to 1. `FL(lt, [1, 0, 1, 0])` gives one value per drawing. Default 0.
- `S.shake = kick(lt, tHit, 4)`: camera kick. `S.tails = 1`: the hero's headband. `S.sky = 'moonN' | 'moonG'`: night, yellow.
- `S.brush`: flat ink strokes (`anime.js`), for accents behind a power only.
- Hooks in `engine.js`: search for `MODE`, `inkP`, `power(`, `brush(`, `shot.anime`, `KEEP`, `noGT`. Copy all of them when moving this to another film, plus `anime.js`, `power.js` and `look.js`.
- World: set `field` in `world.js`, with `sakura()`.
- Keep the fighters inside x = -5.3..5.3 at a camera distance of 17 or more, or 9:16 cuts them off. Start streams about 1.5 in front of the hand.
- Keep powers off faces: r 0.4 to 0.5 for a fast cut past a body, 1.3 to 2.6 for the big ones.

## Sound
Put the impact sound exactly on the contact time (`t0 + travel + hold` in `clash`, `age` 0 in `hit`). Start the whoosh 2 drawings earlier. Do not stop the narration for a fight.

## Check
`node tools/build_film.mjs anime-fight $(cat films/anime-fight/models.txt)`, then
`node tools/fight_stills.mjs anime-fight 0 1 jobs.json out`. For every hit look at 3 drawings: just before, on contact, 2 later.
Flashing: no more than 3 full-screen flashes in any second, never white and black in turn.
Checked so far on stills only. Not yet rendered on the Mac with sound; render time there is unknown.
