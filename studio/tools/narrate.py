"""Narrate films/<film>/script.txt with Kokoro (open-source TTS, Apache-2.0) or ElevenLabs.

script.txt lines look like  SPEAKER|text . Speakers and their voices are set in films/<film>/voices.json:
  {"H": {"voice": "am_fenrir", "speed": 0.9, "lang": "en-us", "fx": "none"},
   "E": {"voice": "bm_lewis", "speed": 0.82, "lang": "en-gb", "fx": "evil"},
   "fixes": {"l\u02c8a\u026avz": "l\u02c8\u026avz"}}
fx: none | evil (deeper, sub-octave growl, grit, throne-room echo) | room (light echo).
"fixes" replaces phoneme strings before synthesis (pronunciation corrections, Kokoro only).
ElevenLabs speaker: {"engine": "elevenlabs", "voice_id": "...", "model": "eleven_multilingual_v2",
   "speed": 1.0, "settings": {"stability": 0.5, ...}, "fx": "none"}  (see tools/eleven.py for the key).
"text_fixes" replaces words in the text sent to ElevenLabs (e.g. {"Saltbone": "Salt-bone"}).
Usage: .venv/bin/python tools/narrate.py <film> [--phonemes]   (--phonemes only prints them for review)
Writes films/<film>/voice/l<N>.wav and films/<film>/lines.json (durations).
"""
import json, os, subprocess, sys
import soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))

ROOT = os.path.join(os.path.dirname(__file__), "..")
film = sys.argv[1]
FD = f"{ROOT}/films/{film}"
cfg = json.load(open(f"{FD}/voices.json"))
fixes = cfg.get("fixes", {})
text_fixes = cfg.get("text_fixes", {})
lines = [l.split("|", 1) for l in open(f"{FD}/script.txt").read().strip().split("\n") if l.strip()]
is_el = lambda sp: cfg[sp].get("engine") == "elevenlabs"
def el_text(text):
    for a, b in text_fixes.items():
        text = text.replace(a, b)
    return text
k = None
if not all(is_el(sp) for sp, _ in lines):
    from kokoro_onnx import Kokoro
    k = Kokoro(f"{ROOT}/models/kokoro-v1.0.onnx", f"{ROOT}/models/voices-v1.0.bin")
if "--phonemes" in sys.argv:
    for i, (sp, text) in enumerate(lines, 1):
        if is_el(sp):
            print(f"{i:2} {sp} {text}\n      [elevenlabs] {el_text(text)}")
            continue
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
meta = []
api_calls = 0
for i, (sp, text) in enumerate(lines, 1):
    v = cfg[sp]
    out = f"{FD}/voice/l{i}.wav"
    if is_el(sp):
        import eleven
        ph = el_text(text)
        same = lambda j: 0 <= j < len(lines) and lines[j][0] == sp
        raw = f"{FD}/voice/raw{i}.mp3"
        api_calls += eleven.tts(ph, v["voice_id"], raw, model=v.get("model"), settings=v.get("settings"),
                                speed=v.get("speed"), prev_text=el_text(lines[i - 2][1]) if same(i - 2) else None,
                                next_text=el_text(lines[i][1]) if same(i) else None, cache_dir=f"{FD}/voice/el_cache")
    else:
        ph = k.tokenizer.phonemize(text, v["lang"])
        for a, b in fixes.items():
            ph = ph.replace(a, b)
        audio, sr = k.create(ph, voice=v["voice"], speed=v["speed"], lang=v["lang"], is_phonemes=True)
        raw = f"{FD}/voice/raw{i}.wav"
        sf.write(raw, audio, sr)
    if v.get("fx") == "evil":
        cmd = ["-filter_complex", EVIL]
    else:
        cmd = ["-af", ("aecho=0.8:0.5:60:0.15," if v.get("fx") == "room" else "") + TRIM]
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", raw, *cmd, "-ar", "48000", out], check=True)
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]))
    meta.append({"i": i, "speaker": sp, "text": text, "phonemes": ph, "dur": round(d, 3)})
    print(f"{i:2} {sp} {d:5.2f}s {text}")
json.dump(meta, open(f"{FD}/lines.json", "w"), indent=1)
print("total speech", round(sum(m["dur"] for m in meta), 1), "s")
if api_calls:
    print("ElevenLabs lines generated:", api_calls, "(others came from cache)")
