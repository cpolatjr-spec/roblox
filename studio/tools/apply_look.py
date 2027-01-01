#!/usr/bin/env python3
"""Put the locked look (shared/look.js) into a film's engine.js. Usage: python3 tools/apply_look.py <film | path/to/engine.js>
Safe to run twice. The 3D ground is not automatic: call streetGround/litter from look.js where the film builds its sets."""
import pathlib, re, sys

arg = pathlib.Path(sys.argv[1])
path = arg if arg.suffix == '.js' else pathlib.Path(__file__).resolve().parent.parent / 'films' / arg / 'engine.js'
s = path.read_text()
if "from './look.js'" in s:
    sys.exit(f'{path}: already has the locked look')

def put(what, pattern, new):
    global s
    s, n = re.subn(pattern, new, s, count=1, flags=re.M)
    if not n:
        sys.exit(f'{path}: could not find where to put {what}; nothing was changed. Add it by hand, see shared/look.js')

put('the import', r"^(import \* as THREE from 'three';)$", r"\1\nimport { wear, realLight, streetGround, litter } from './look.js';")
put('wear() on the models', r"^(    )(m\.needsUpdate = true;\n  \}\n  function prep)", r"\1wear(m, name); \2")
put('wear() on the sets', r"(m\.normalScale\.setScalar\(KINDS\[kind\]\.normal\);) return m; \};", r"\1 return wear(m, 'set_' + kind); };")
put('realLight()', r"^    composer\.render\(\);$",
    "    realLight({ scene, pmrem, sky: S.sky, outside: !(shot.indoor ?? !sun.visible), hemi, sun, rim, keyL, gtao, grade, renderer, bloom });\n    composer.render();")
path.write_text(s)
print(f'{path}: locked look added. Give shots in a room `indoor: true` unless the engine already turns the sun off there.')
