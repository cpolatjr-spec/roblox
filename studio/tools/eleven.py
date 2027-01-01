"""ElevenLabs text-to-speech for the studio (used by narrate.py and voice_samples.py).

The API key is never stored in the repo. It is read from, in order:
  1. the ELEVENLABS_API_KEY environment variable (e.g. on the Mac: export it, or keep it in Keychain), or
  2. nothing: in a Claude cloud session the key is saved as a Network secret for api.elevenlabs.io
     (header xi-api-key) and the network proxy adds it to each request, so a placeholder is sent.

Every request is cached in films/<film>/voice/el_cache/ (keyed by voice, model, settings and text), so
re-running narrate.py after changing one line only pays for that line.
"""
import hashlib, json, os, ssl, urllib.request, urllib.error

API = "https://api.elevenlabs.io/v1"
DEFAULT_MODEL = "eleven_multilingual_v2"
DEFAULT_SETTINGS = {"stability": 0.5, "similarity_boost": 0.75, "style": 0.15, "use_speaker_boost": True}


def _key():
    return os.environ.get("ELEVENLABS_API_KEY") or "set-by-network-secret"


def _req(method, path, body=None, accept="application/json"):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(API + path, data=data, method=method,
                               headers={"xi-api-key": _key(), "Content-Type": "application/json", "Accept": accept})
    ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or None)
    try:
        with urllib.request.urlopen(r, context=ctx, timeout=120) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise SystemExit(f"ElevenLabs {method} {path} failed: HTTP {e.code} {e.read()[:400].decode(errors='replace')}")


def voices():
    """The account's voices (premade + added from the library): list of dicts with voice_id, name, labels."""
    return json.loads(_req("GET", "/voices"))["voices"]


def user_info():
    return json.loads(_req("GET", "/user/subscription"))


def tts(text, voice_id, out_mp3, model=None, settings=None, speed=None, prev_text=None, next_text=None, cache_dir=None):
    """Synthesize text to out_mp3 (44.1 kHz 128 kbps). Returns True if it called the API, False if cached."""
    s = dict(DEFAULT_SETTINGS, **(settings or {}))
    if speed is not None:
        s["speed"] = speed
    body = {"text": text, "model_id": model or DEFAULT_MODEL, "voice_settings": s}
    if prev_text:
        body["previous_text"] = prev_text
    if next_text:
        body["next_text"] = next_text
    cached = None
    if cache_dir:
        os.makedirs(cache_dir, exist_ok=True)
        h = hashlib.sha1(json.dumps([voice_id, body], sort_keys=True).encode()).hexdigest()[:16]
        cached = f"{cache_dir}/{h}.mp3"
        if os.path.exists(cached):
            with open(cached, "rb") as f, open(out_mp3, "wb") as o:
                o.write(f.read())
            return False
    audio = _req("POST", f"/text-to-speech/{voice_id}?output_format=mp3_44100_128", body, accept="audio/mpeg")
    with open(out_mp3, "wb") as o:
        o.write(audio)
    if cached:
        with open(cached, "wb") as o:
            o.write(audio)
    return True
