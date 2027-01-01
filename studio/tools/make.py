"""One command for a film's production steps: voices, sound mix at the right loudness, build, and one contact sheet.

Usage: python3 tools/make.py <film> [--models miner,nib,...] [--target -14.5] [--from S --to S] [--no-sheet] [--no-voice]

1. Voices. Kokoro lines (villains): tools/narrate.py, only new or changed lines are synthesized again.
   Adam narrator (voices.json speaker with "engine": "elevenlabs"): writes films/<film>/adam/narration.txt (all narrator
   lines, blank line between, say.json spellings applied). The ElevenLabs take itself is made with the connector
   (one creative_generate_speech take, then creative_transcribe_audio): save them as adam/raw.mp3 and
   adam/transcript.json (or .txt); commit both, so later rebuilds never pay for a new take.
   If the take is missing or the narration changed since it was made, this stops and
   says so (exit code 2), so no credits are ever spent by accident. Otherwise: align.py (word times + a free check that
   Scribe heard every word as written) and adam_lines.py (cut, chipmunk x1.3, even pauses, one loudness gain).
2. Mix: films/<film>/sound.py <gain>, with the gain tuned automatically until the mix is within 0.5 of --target LUFS
   (default -14.5, so -14 to -15). The last good gain is kept in films/<film>/gain.txt, so a re-run usually needs one pass.
3. Build: tools/build_film.mjs (models from --models, remembered in films/<film>/models.txt). Also encodes audio.aac
   for the render page.
4. Contact sheet: one image with a frame from the middle of every shot (out/<film>/sheet.jpg, 32 frames per sheet).
"""
import argparse, hashlib, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = os.path.join(ROOT, ".venv", "bin", "python")
EV = os.path.join(ROOT, "tools", "eleven_voice")


def run(cmd, **kw):
    print("$", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=ROOT, check=True, **kw)


def step(t):
    print(f"\n== {t}", flush=True)


def adam(fd, cfg, lines):
    nar = [t for sp, t in lines if cfg.get(sp, {}).get("engine") == "elevenlabs"]
    if not nar:
        return
    sys.path.insert(0, EV)
    from make_voice import spoken
    ad = os.path.join(fd, "adam"); os.makedirs(ad, exist_ok=True)
    text = "\n\n".join(spoken(t, fd) for t in nar) + "\n"
    sha = hashlib.sha1(text.encode()).hexdigest()[:12]
    open(os.path.join(ad, "narration.txt"), "w").write(text)
    raw, made = os.path.join(ad, "raw.mp3"), os.path.join(ad, "raw.sha")
    tr = next((os.path.join(ad, f) for f in ("transcript.json", "transcript.txt") if os.path.exists(os.path.join(ad, f))), None)
    # raw.sha = "<narration hash> <raw.mp3 size>": a new raw.mp3 (other size) is taken as made from today's narration
    rec = open(made).read().split() if os.path.exists(made) else None
    if os.path.exists(raw) and (rec is None or rec[1:] != [str(os.path.getsize(raw))]):
        open(made, "w").write(f"{sha} {os.path.getsize(raw)}\n"); rec = [sha]
    if not os.path.exists(raw) or rec[0] != sha:
        print(f"ADAM TAKE NEEDED: {len(text)} characters in {os.path.relpath(ad, ROOT)}/narration.txt"
              + (" (the narration changed since raw.mp3 was made)" if os.path.exists(raw) else "") + ".\n"
              f"Generate ONE take of it with the ElevenLabs connector (voice pNInz6obpgDQGcFmaJgB, eleven_v4, 1 generation),\n"
              f"save it as {os.path.relpath(raw, ROOT)} and its transcript (creative_transcribe_audio, free) as adam/transcript.json,\n"
              f"then run this again.")
        sys.exit(2)
    if tr and os.path.getmtime(tr) < os.path.getmtime(raw) - 1:
        tr = None                                                # the transcript belongs to an older take
    if not tr:
        print("TRANSCRIPT NEEDED: transcribe adam/raw.mp3 (creative_transcribe_audio) into adam/transcript.json, then run again.")
        sys.exit(2)
    run([sys.executable, os.path.join(EV, "align.py"), fd, tr])
    run([sys.executable, os.path.join(EV, "adam_lines.py"), fd, raw, os.path.join(fd, "adam-bounds.json")])


def lufs_of(out):
    m = re.findall(r"I:\s*(-?[\d.]+) LUFS", out)
    return float(m[-1]) if m else None


def mix(film, fd, target):
    gp = os.path.join(fd, "gain.txt")
    gain = float(open(gp).read()) if os.path.exists(gp) else 0.0
    prev = None
    for k in range(6):
        r = subprocess.run([sys.executable, os.path.join(fd, "sound.py"), f"{gain:.2f}"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode:
            print(r.stdout[-3000:], r.stderr[-3000:]); sys.exit("sound.py failed")
        dur = re.findall(r"duration ([\d.]+)", r.stdout)
        lufs = lufs_of(r.stdout)
        print(f"gain {gain:+.2f} dB -> {lufs} LUFS" + (f", {dur[0]} s" if dur else ""))
        if lufs is None:
            print(r.stdout[-2000:]); sys.exit("sound.py did not print its loudness")
        if abs(lufs - target) <= 0.5:                       # -14 to -15 LUFS with the default target
            open(gp, "w").write(f"{gain:.2f}\n")
            return lufs, gain
        slope = 1.0                                          # the limiter makes loud mixes rise slower than the gain
        if prev and abs(gain - prev[0]) > 0.05:
            slope = min(1.0, max(0.25, (lufs - prev[1]) / (gain - prev[0])))
        prev = (gain, lufs)
        gain += (target - lufs) / slope
    sys.exit(f"Loudness did not settle near {target} LUFS (the limiter may be working too hard: lower the music/sfx levels)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film"); ap.add_argument("--models"); ap.add_argument("--target", type=float, default=-14.5)
    ap.add_argument("--from", dest="t0"); ap.add_argument("--to", dest="t1")
    ap.add_argument("--no-sheet", action="store_true"); ap.add_argument("--no-voice", action="store_true")
    a = ap.parse_args()
    fd = os.path.join(ROOT, "films", a.film)
    mp = os.path.join(fd, "models.txt")
    if a.models: open(mp, "w").write(a.models + "\n")
    models = a.models or (open(mp).read().strip() if os.path.exists(mp) else None)
    if not models: sys.exit("Give --models once (it is remembered in films/<film>/models.txt)")
    cfg = json.load(open(os.path.join(fd, "voices.json")))
    lines = [l.split("|", 1) for l in open(os.path.join(fd, "script.txt")).read().strip().split("\n") if l.strip() and not l.lstrip().startswith("#")]
    if not a.no_voice:
        step("1/4 voices")
        run([PY if os.path.exists(PY) else sys.executable, "tools/narrate.py", a.film])
        adam(fd, cfg, lines)
        if any(c.get("engine") == "elevenlabs-take" for c in cfg.values() if isinstance(c, dict)):
            run([sys.executable, os.path.join(EV, "villain_lines.py"), fd])
    step(f"2/4 sound mix (target {a.target} LUFS)")
    lufs, gain = mix(a.film, fd, a.target)
    step("3/4 build")
    run(["node", "tools/build_film.mjs", a.film, models], capture_output=True)
    sheet = None
    if not a.no_sheet:
        step("4/4 contact sheet")
        sheet = os.path.join(ROOT, "out", a.film, "sheet.jpg")
        cmd = ["node", "tools/render_frames.mjs", f"dist/{a.film}/local", sheet, "--sheet"]
        if a.t0: cmd += ["--from", a.t0]
        if a.t1: cmd += ["--to", a.t1]
        r = run(cmd, capture_output=True, text=True)
        print(r.stdout.strip().splitlines()[-1]); errs = [l for l in r.stderr.splitlines() if "error" in l.lower() and "404" not in l]
        if errs: print("\n".join(errs[:10]))
    dur = json.load(open(os.path.join(fd, "lines.json")))
    print(f"\nDONE {a.film}: mix {lufs} LUFS (gain {gain:+.2f} dB), {len(dur)} lines"
          + (f", sheet {os.path.relpath(sheet, ROOT)} (+ -2, -3... if the film has more than 32 shots)" if sheet else ""))


if __name__ == "__main__":
    main()
