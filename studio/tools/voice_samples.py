"""Make short ElevenLabs voice samples to choose a narrator.

  python3 tools/voice_samples.py --list                       # account's voices (id, name, labels)
  python3 tools/voice_samples.py out_dir "Line to read" NAME_OR_ID [NAME_OR_ID ...] [--model eleven_multilingual_v2]

Writes out_dir/<name>.mp3 per voice. Each sample costs about len(text) credits.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import eleven

args = sys.argv[1:]
if args[:1] == ["--list"]:
    for v in eleven.voices():
        lb = v.get("labels") or {}
        print(f'{v["voice_id"]}  {v["name"]:<28} {v.get("category", "")}  '
              + ", ".join(f"{k}={x}" for k, x in lb.items()))
    sys.exit()
model = None
if "--model" in args:
    j = args.index("--model"); model = args[j + 1]; del args[j:j + 2]
out, text, wanted = args[0], args[1], args[2:]
os.makedirs(out, exist_ok=True)
by_name = {v["name"].split(" - ")[0].lower(): v for v in eleven.voices()}
for w in wanted:
    v = by_name.get(w.lower())
    vid, name = (v["voice_id"], v["name"].split(" - ")[0]) if v else (w, w)
    path = f"{out}/{name.replace(' ', '_')}.mp3"
    eleven.tts(text, vid, path, model=model)
    print("wrote", path)
