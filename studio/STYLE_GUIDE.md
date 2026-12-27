# Look of the reference shorts (from 11 screenshots)

Format
- Vertical 9:16 (1080x1920), close/medium shots, camera at chest-to-head height, slight low angle.
- One word of caption at a time, centred a bit below the middle: heavy rounded sans (Poppins 800),
  white fill, thick black outline + soft shadow. Key words get a colour (green, blue, gold).

Characters
- Classic R6 proportions: torso 2x2x1, limbs 1x2x1, head ~1.25 wide, rounded-box head, softly bevelled parts.
- Rigid limbs that only rotate at shoulder/hip/neck; big readable poses (arms up in shock, flourish, lean).
- Clothing is a real material, not a flat colour: knit / wool / denim / leather with visible normal detail.
- Accessories are modelled 3D meshes: hats, hair, goggles, bow ties, buttons, belts, cuffs, props.
- Faces are 2D decals with strong expressions: closed smug eyes, wide shocked eyes, open mouths with teeth and tongue.

Environment
- Stylised toy-town: chunky bevelled buildings in saturated colours, striped scalloped awnings,
  painted wooden signs with serif lettering, a big clock, cobblestones, glowing warm windows.
- Everything textured (wood grain, plaster, cobbles), lots of small set dressing.

Lighting / camera
- Warm evening light with glowing practicals (windows, lamps) + cool sky fill; soft shadows, contact AO.
- Bloom on emissives, shallow depth of field so the background softens, subtle vignette.

Rule for this project: original characters and props only (no copyrighted characters or costumes).

# Fingerprints: what makes our videos ours (user, 2026-12-21)

Every film keeps these. Do not redesign them without asking the user.
- **Hero eyes** (user: "very unique"): flat, tall black ovals with one white glint at the top left, drawn on the simple round head.
  The simple faces stay 2D decals, also under detailed or anime hair.
- **Villain eyes** (user: "very unique"): slanted almonds with a glowing iris, heavy angry brows and a sharp-toothed grin.
- Both live in `faces.js`. Copy it unchanged from `films/wizard-wand`; new expressions may be added, the eye shapes may not change.
- Hair must never hide both eyes, and at least one eye stays fully visible in close-ups.
- Clothes with a visible knit, on blocky bodies.
- One bold caption word at a time, with key words in colour.
- The narrator's voice (Adam, as in the latest films) and the evil effect on every villain line.
- Detailed beasts, doors and rooms around simple people: the contrast is part of the look.
- Hair of main characters is always an `anime_*` style of `blender/hair.py` (user, 2026-12-21), picked or newly made to suit the character.
- **New themed outfits in every video** (user, 2026-12-21: "outfits like this for every video and make sure it's in theme"): design the
  main characters' outfits for the story's theme, as detailed as detail-test times 66-71. Start from `blender/clothes.py` (everyday, rain,
  school, Christmas, winter, toy soldier) and `blender/fantasy.py` (armour, cloaks, robes, mail) and add new designs to them. List each
  character's outfit and hairstyle in the script or shot plan, and check them on a still before rendering. Original designs only, no film,
  game or anime costumes. Crowds keep simple clothes.
- **The hidden gold crown** (user picked it, 2026-12-21; a nod to kingwizadd): exactly one in every film, always the same model,
  `hiddenCrown()` from `./crown.js` (shared, copied into every build).
  - Hide it in the set as if it belongs there: on a shelf, a branch, a rock, a sign. Not on a character and not in the first 3 seconds.
  - Findable, not obvious: fully in view and in focus for at least 1.5 s, about 3-6% of the frame width, away from the captions and
    from the edges (Shorts buttons cover the right side and the bottom).
  - **Every script marks the crown** (user, 2026-12-21): put a stage note right after the line it appears in, in the version the user
    reads and in `script.txt`, e.g. `# CROWN: on the top shelf, behind the blue jar`. The tools skip lines that start with `#`, so it is
    never spoken or captioned. If the crown moves during production, update the note.
  - The narrator never mentions it. Check it on a still, and report the time and place to the user with the finished film, so they can
    ask "Did you find the crown?" in the comments.

# Locked look: textures and light (user, 2026-12-27: "lock the texture in")

Every new film uses `shared/look.js` as it is. Do not change its numbers without asking the user. What they approved: `look/approved-street.jpg`
and `look/approved-close.jpg`.
- Surfaces are worn: dirt, uneven shine, folds in the clothes. Faces, hair and glowing parts stay clean.
- One strong light with dark shadows. Reflections and fill light come from the film's own sky, never from a grey room.
- Floors have real relief and loose bits on them (3D stones, mud, pebbles, petals or leaves, weeds). Never a flat picture of a street.
- Faces must stay readable: check one still per sky and per room. Too dark: raise that shot's `key` or `env`.
- The fingerprints above (eyes, faces, crown, captions, voice) do not change.

How to add it to a film
1. `python3 tools/apply_look.py <film>` adds the surfaces and the light to `engine.js`.
2. Build the ground where the film builds its sets: `streetGround({ parent, tm }, { half, z0, z1, stone, petals, weeds, pebbles })` for paving,
   `litter({ parent }, { half, z0, z1, y, ... })` for other floors. Pick stone and litter colours that fit the story.
3. Shots in a room get `indoor: true`, unless the engine turns the sun off there.
4. The sky mesh needs `userData.sky = true` and uniforms `top`, `mid`, `hor`.
