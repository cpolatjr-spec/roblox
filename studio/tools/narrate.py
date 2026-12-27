"""Narrate films/<film>/script.txt with Kokoro (open-source TTS, Apache-2.0).

script.txt lines look like  SPEAKER|text . Lines starting with # are stage notes and are skipped. Speakers and their voices are set in films/<film>/voices.json:
  {"H": {"voice": "am_fenrir", "speed": 0.9, "lang": "en-us", "fx": "none"},
   "E": {"voice": "bm_lewis", "speed": 0.82, "lang": "en-gb", "fx": "evil"},
   "fixes": {"l\u02c8a\u026avz": "l\u02c8\u026avz"}}
fx: none | emperor (hero + villain double, see EMPEROR) | eerie (evil + ghostly whisper double, wobble, long echo) | evil (deeper, sub-octave growl, grit, throne-room echo) | room (light echo).
"fixes" replaces phoneme strings before synthesis (pronunciation corrections).
A speaker with "engine": "elevenlabs" (the Adam narrator) is skipped here: tools/eleven_voice/adam_lines.py makes those
lines from one ElevenLabs take (tools/make.py runs both).
Lines whose text, voice settings and fixes did not change since the last run are reused (voice/cache.json), so only
new or edited lines are synthesized again. --all redoes every line.
Usage: .venv/bin/python tools/narrate.py <film> [--phonemes] [--all]   (--phonemes prints every line; prefer
tools/pron_check.py, which shows only new words and heteronyms)
Writes films/<film>/voice/l<N>.wav and films/<film>/lines.json (durations).
"""
import json, os, subprocess, sys
import soundfile as sf

ROOT = os.path.join(os.path.dirname(__file__), "..")
film = sys.argv[1]
FD = f"{ROOT}/films/{film}"
cfg = json.load(open(f"{FD}/voices.json"))
fixes = cfg.get("fixes", {})
k = None
if "--phonemes" in sys.argv or any(isinstance(v, dict) and "lang" in v for v in cfg.values()):     # films with only the ElevenLabs narrator need no Kokoro
    from kokoro_onnx import Kokoro
    k = Kokoro(f"{ROOT}/models/kokoro-v1.0.onnx", f"{ROOT}/models/voices-v1.0.bin")
lines = [l.split("|", 1) for l in open(f"{FD}/script.txt").read().strip().split("\n") if l.strip() and not l.lstrip().startswith("#")]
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
# emperor (pirates part 3): the hero's own voice, slow and deep, with Saltbone's voice speaking the same words
# underneath (time-matched), a whisper layer and a long dark hall echo
EMPEROR = ("[0]aresample=48000,asplit=3[a][b][c];[a]rubberband=pitch=0.84:formant=shifted,bass=g=3:f=110,"
           "equalizer=f=2600:t=q:w=1:g=4[main];"
           "[b]rubberband=pitch=0.5:formant=shifted,lowpass=f=450,volume=0.3[growl];"
           "[c]highpass=f=2200,adelay=35|35,volume=0.16[ghost];"
           "[1]aresample=48000,rubberband=pitch=0.8:formant=shifted,lowpass=f=2400,volume=0.45[sb];"
           "[main][growl][ghost][sb]amix=inputs=4:normalize=0,asoftclip=type=tanh:param=1.1,"
           "aecho=0.9:0.55:240|560:0.22|0.12,volume=10dB,alimiter=limit=0.95:level=false,apad=pad_dur=1.4," + TRIM)
meta = []
CACHE = f"{FD}/voice/cache.json"
cache = json.load(open(CACHE)) if os.path.exists(CACHE) and "--all" not in sys.argv else {}
old = {m["i"]: m for m in json.load(open(f"{FD}/lines.json"))} if os.path.exists(f"{FD}/lines.json") else {}
made = 0
for i, (sp, text) in enumerate(lines, 1):
    v = cfg[sp]
    if v.get("engine") == "elevenlabs":
        o = old.get(i, {})
        same = o.get("text") == text and o.get("voice") == "elevenlabs-adam"
        meta.append({"i": i, "speaker": sp, "text": text, "dur": o.get("dur", 0) if same else 0, **({"voice": "elevenlabs-adam"} if same else {})})
        continue
    if v.get("engine") == "elevenlabs-take":        # a villain take, cut by tools/eleven_voice/villain_lines.py
        o = old.get(i, {}); same = o.get("text") == text and o.get("voice") == v["voice"]
        meta.append({"i": i, "speaker": sp, "text": text, "dur": o.get("dur", 0) if same else 0, **({"voice": v["voice"]} if same else {})})
        continue
    key = json.dumps([text, v, fixes], sort_keys=True, ensure_ascii=False)
    if cache.get(str(i)) == key and os.path.exists(f"{FD}/voice/l{i}.wav") and i in old:
        meta.append(old[i]); continue
    made += 1
    ph = k.tokenizer.phonemize(text, v["lang"])
    for a, b in fixes.items():
        ph = ph.replace(a, b)
    audio, sr = k.create(ph, voice=v["voice"], speed=v["speed"], lang=v["lang"], is_phonemes=True)
    pk = float(abs(audio).max()); audio = audio * (0.9 / pk if pk > 0.9 else 1.0)   # no clipped samples in the 16-bit wav
    raw = f"{FD}/voice/raw{i}.wav"; out = f"{FD}/voice/l{i}.wav"
    sf.write(raw, audio, sr)
    if v.get("fx") == "emperor":
        d2 = v["double"]; ph2 = k.tokenizer.phonemize(text, d2["lang"])
        for a, b in fixes.items():
            ph2 = ph2.replace(a, b)
        a2, sr2 = k.create(ph2, voice=d2["voice"], speed=d2["speed"], lang=d2["lang"], is_phonemes=True)
        import numpy as np
        def trim(x):
            idx = np.where(np.abs(x) > 0.01)[0]; return x[idx[0]:idx[-1] + 1]
        a1, a2 = trim(audio), trim(a2)
        sf.write(raw, a1, sr); raw2 = f"{FD}/voice/raw{i}b.wav"; sf.write(raw2, a2, sr2)
        tempo = len(a2) / len(a1)                                  # stretch the double to the hero's length
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", raw2, "-af", f"rubberband=tempo={tempo:.4f}", raw2 + ".m.wav"], check=True)
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", raw, "-i", raw2 + ".m.wav", "-filter_complex", EMPEROR, "-ar", "48000", out], check=True)
        d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]))
        meta.append({"i": i, "speaker": sp, "text": text, "phonemes": ph, "dur": round(d, 3)})
        print(f"{i:2} {sp} {d:5.2f}s {text}")
        cache[str(i)] = key
        continue
    if v.get("fx") in ("evil", "eerie"):
        cmd = ["-filter_complex", EVIL if v["fx"] == "evil" else EERIE]
    else:
        cmd = ["-af", ("aecho=0.8:0.5:60:0.15," if v.get("fx") == "room" else "") + TRIM]
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", raw, *cmd, "-ar", "48000", out], check=True)
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]))
    meta.append({"i": i, "speaker": sp, "text": text, "phonemes": ph, "dur": round(d, 3)})
    print(f"{i:2} {sp} {d:5.2f}s {text}")
    cache[str(i)] = key
json.dump(cache, open(CACHE, "w"))
print(f"{made} line(s) synthesized, {sum(1 for m in meta if m['speaker'] in cfg and not cfg[m['speaker']].get('engine', '').startswith('elevenlabs')) - made} reused")
json.dump(meta, open(f"{FD}/lines.json", "w"), indent=1)
print("total speech", round(sum(m["dur"] for m in meta), 1), "s")
