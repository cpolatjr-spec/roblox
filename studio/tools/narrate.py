"""Narrate films/<film>/script.txt with Kokoro (open-source TTS, Apache-2.0).

script.txt lines look like  SPEAKER|text . Speakers and their voices are set in films/<film>/voices.json:
  {"H": {"voice": "am_fenrir", "speed": 0.9, "lang": "en-us", "fx": "none"},
   "E": {"voice": "bm_lewis", "speed": 0.82, "lang": "en-gb", "fx": "evil"},
   "fixes": {"l\u02c8a\u026avz": "l\u02c8\u026avz"}}
fx: none | eerie (evil + ghostly whisper double, wobble, long echo) | evil (deeper, sub-octave growl, grit, throne-room echo) | room (light echo).
"fixes" replaces phoneme strings before synthesis (pronunciation corrections).
Usage: .venv/bin/python tools/narrate.py <film> [--phonemes]   (--phonemes only prints them for review)
Writes films/<film>/voice/l<N>.wav and films/<film>/lines.json (durations).
"""
import json, os, subprocess, sys
import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = os.path.join(os.path.dirname(__file__), "..")
film = sys.argv[1]
FD = f"{ROOT}/films/{film}"
cfg = json.load(open(f"{FD}/voices.json"))
fixes = cfg.get("fixes", {})
k = Kokoro(f"{ROOT}/models/kokoro-v1.0.onnx", f"{ROOT}/models/voices-v1.0.bin")
lines = [l.split("|", 1) for l in open(f"{FD}/script.txt").read().strip().split("\n") if l.strip()]
if "--phonemes" in sys.argv:
    for i, (sp, text) in enumerate(lines, 1):
        ph = k.tokenizer.phonemize(text, cfg[sp]["lang"])
        for a, b in fixes.items():
            ph = ph.replace(a, b)
        print(f"{i:2} {sp} {text}\n      {ph}")
    sys.exit()
os.makedirs(f"{FD}/voice", exist_ok=True)
TRIM = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
EVIL = ("[0]aresample=48000,asplit=2[a][b];[a]rubberband=pitch=0.89:formant=shifted,bass=g=4:f=120[main];"
        "[b]rubberband=pitch=0.5:formant=shifted,lowpass=f=700,volume=0.35[growl];"
        "[main][growl]amix=inputs=2:normalize=0,asoftclip=type=tanh:param=1.2,aecho=0.8:0.6:70|140|260:0.28|0.18|0.1,apad=pad_dur=0.6," + TRIM)
# eerie (v3, user: v2 not clear enough): a deep, clear main voice in front, a soft low growl under it,
# a faint ghost double, and a short cave echo that stays out of the way of the words
EERIE = ("[0]aresample=48000,asplit=3[a][b][c];[a]rubberband=pitch=0.82:formant=shifted,bass=g=3:f=110,"
         "equalizer=f=2800:t=q:w=1:g=5[main];"
         "[b]rubberband=pitch=0.5:formant=shifted,lowpass=f=500,volume=0.25[growl];"
         "[c]highpass=f=1500,adelay=22|22,volume=0.12[ghost];"
         "[main][growl][ghost]amix=inputs=3:normalize=0,asoftclip=type=tanh:param=1.1,"
         "aecho=0.9:0.5:180|420:0.18|0.09,volume=11dB,alimiter=limit=0.95:level=false,apad=pad_dur=0.8," + TRIM)
meta = []
for i, (sp, text) in enumerate(lines, 1):
    v = cfg[sp]
    ph = k.tokenizer.phonemize(text, v["lang"])
    for a, b in fixes.items():
        ph = ph.replace(a, b)
    audio, sr = k.create(ph, voice=v["voice"], speed=v["speed"], lang=v["lang"], is_phonemes=True)
    raw = f"{FD}/voice/raw{i}.wav"; out = f"{FD}/voice/l{i}.wav"
    sf.write(raw, audio, sr)
    if v.get("fx") in ("evil", "eerie"):
        cmd = ["-filter_complex", EVIL if v["fx"] == "evil" else EERIE]
    else:
        cmd = ["-af", ("aecho=0.8:0.5:60:0.15," if v.get("fx") == "room" else "") + TRIM]
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", raw, *cmd, "-ar", "48000", out], check=True)
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]))
    meta.append({"i": i, "speaker": sp, "text": text, "phonemes": ph, "dur": round(d, 3)})
    print(f"{i:2} {sp} {d:5.2f}s {text}")
json.dump(meta, open(f"{FD}/lines.json", "w"), indent=1)
print("total speech", round(sum(m["dur"] for m in meta), 1), "s")
