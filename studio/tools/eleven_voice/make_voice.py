"""Narrator voice via ElevenLabs Adam (eleven_v4), then the chipmunk + even-pauses steps.

Usage:
  python make_voice.py <dir> [--script script.txt] [--raw raw.mp3] [--words]

<dir> gets raw.mp3, pitched.wav, voice.mp3 (and voice-words.json with --words).
  --script  plain narration text (no [tags]). Spoken spellings from say.json (next to this file, plus
            <dir>/say.json if present) are applied for the voice only, e.g. "Kai Cenat" -> "Kai SIN-at".
            Captions keep the normal spelling.
  --raw     skip the API and use an MP3 already downloaded from the ElevenLabs website.
Steps:
  1. ElevenLabs TTS: voice Adam pNInz6obpgDQGcFmaJgB, model eleven_v4, default voice settings, mp3_44100_128.
  2. asetrate = rate x 1.3, aresample 48000 (speed AND pitch up 1.3x).
  3. even_pauses.py: 1.12x tempo (pitch kept), pauses cut to ~0.11 s, ends 0.3 s after the last word.
  4. (--words) tr.py: faster-whisper small.en word timings.
The API key is never stored here: ELEVENLABS_API_KEY if set (e.g. on the Mac), else a cloud Network secret
for api.elevenlabs.io (header xi-api-key) that the proxy adds.
"""
import argparse, json, os, re, shutil, ssl, subprocess, sys, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
VOICE_ID = "pNInz6obpgDQGcFmaJgB"   # Adam (premade)
MODEL = "eleven_v4"


def spoken(text, d):
    say = {}
    for p in (os.path.join(HERE, "say.json"), os.path.join(d, "say.json")):
        if os.path.exists(p):
            say.update(json.load(open(p)))
    for k in sorted(say, key=len, reverse=True):
        text = re.sub(r"(?<!\w)" + re.escape(k) + r"(?!\w)", say[k], text)
    if re.search(r"\[[^\]]*\]", text):
        sys.exit("script contains [tags]; remove them (plain script only)")
    return text


def tts(text, out):
    key = os.environ.get("ELEVENLABS_API_KEY") or "set-by-network-secret"
    body = json.dumps({"text": text, "model_id": MODEL}).encode()
    r = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}?output_format=mp3_44100_128", data=body,
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or None)
    try:
        with urllib.request.urlopen(r, context=ctx, timeout=600) as resp, open(out, "wb") as o:
            o.write(resp.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs failed: HTTP {e.code} {e.read()[:300].decode(errors='replace')}")


def probe(path, field):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", f"{field}",
                           "-of", "default=nw=1:nk=1", path], capture_output=True, text=True, check=True).stdout.split()[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir"); ap.add_argument("--script"); ap.add_argument("--raw"); ap.add_argument("--words", action="store_true")
    ap.add_argument("--tempo", default="1.12"); ap.add_argument("--cap", default="0.1116")
    a = ap.parse_args()
    os.makedirs(a.dir, exist_ok=True)
    raw = os.path.join(a.dir, "raw.mp3")
    if a.raw:
        if os.path.abspath(a.raw) != os.path.abspath(raw):
            shutil.copy(a.raw, raw)
    else:
        text = spoken(open(a.script).read().strip(), a.dir)
        open(os.path.join(a.dir, "spoken.txt"), "w").write(text + "\n")
        print(f"ElevenLabs: {len(text)} characters"); tts(text, raw)
    rate = int(probe(raw, "stream=sample_rate"))
    pitched = os.path.join(a.dir, "pitched.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"asetrate={round(rate * 1.3)},aresample=48000", pitched], check=True)
    voice = os.path.join(a.dir, "voice.mp3")
    subprocess.run([sys.executable, os.path.join(HERE, "even_pauses.py"), pitched, voice, a.tempo, a.cap], check=True)
    d = [float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", p],
                              capture_output=True, text=True).stdout) for p in (raw, pitched, voice)]
    print(f"raw {d[0]:.1f}s ({rate} Hz) -> pitched {d[1]:.1f}s (x{d[0]/d[1]:.3f}, want 1.300) -> voice {d[2]:.1f}s (x{d[0]/d[2]:.2f}, ~1.45-1.6)")
    if a.words:
        subprocess.run([sys.executable, os.path.join(HERE, "tr.py"), voice], check=True)


if __name__ == "__main__":
    main()
