"""Pronunciation check that only shows what needs a human (well, Claude) look.

Usage: python3 tools/pron_check.py <film> [--accept]
Prints, per script line, only:
  - NEW words: not in pronunciation/checked.txt or common.txt (names, made-up words, numbers, rare words),
  - HETERONYMS: words in pronunciation/heteronyms.txt (lives, read, wind, tear, ...), always, with their context,
  - SPOKEN spellings from say.json (what the ElevenLabs narrator is actually sent).
For Kokoro speakers (villains) each flagged word also gets its phonemes, read in the line's context (voices.json "fixes"
applied), when the Kokoro model is installed.
After reviewing (and fixing say.json / voices.json fixes), run again with --accept to add the new words to the
checked list, so the next film only shows its own new words.
"""
import json, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PD = os.path.join(ROOT, "pronunciation")
WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'\u2019-]*")


def norm(w):
    return w.lower().replace("\u2019", "'").strip("'-")


def load_list(name):
    p = os.path.join(PD, name)
    return {l.strip().lower() for l in open(p) if l.strip() and not l.startswith("#")} if os.path.exists(p) else set()


def main():
    film = sys.argv[1]
    fd = os.path.join(ROOT, "films", film)
    lines = [l.split("|", 1) for l in open(os.path.join(fd, "script.txt")).read().strip().split("\n") if l.strip() and not l.lstrip().startswith("#")]
    cfg = json.load(open(os.path.join(fd, "voices.json")))
    checked, het = load_list("checked.txt") | load_list("common.txt"), load_list("heteronyms.txt")
    say = {}
    for p in (os.path.join(ROOT, "tools", "eleven_voice", "say.json"), os.path.join(fd, "say.json")):
        if os.path.exists(p):
            say.update(json.load(open(p)))
    kok = None
    def phon(text, lang):
        nonlocal kok
        if kok is None:
            try:
                from kokoro_onnx import Kokoro
                kok = Kokoro(f"{ROOT}/models/kokoro-v1.0.onnx", f"{ROOT}/models/voices-v1.0.bin")
            except Exception:
                kok = False
        if not kok:
            return None
        ph = kok.tokenizer.phonemize(text, lang)
        for a, b in cfg.get("fixes", {}).items():
            ph = ph.replace(a, b)
        return ph
    new_all, shown = set(), 0
    for i, (sp, text) in enumerate(lines, 1):
        v = cfg.get(sp, {})
        eleven = v.get("engine") == "elevenlabs"
        words = WORD.findall(text)
        flags = []
        for k, w in enumerate(words):
            n = norm(w)
            if n in het:
                flags.append(("HET", w, k))
            elif n not in checked and n.rstrip("s").rstrip("'") not in checked:
                flags.append(("NEW", w, k)); new_all.add(n)
        spoken = [f"{a} -> {b}" for a, b in say.items() if eleven and re.search(r"(?<!\w)" + re.escape(a) + r"(?!\w)", text)]
        if not flags and not spoken:
            continue
        shown += 1
        print(f"{i:3} {sp} {'adam' if eleven else v.get('voice', '?')}: {text}")
        for kind, w, k in flags:
            ctx = " ".join(words[max(0, k - 3):k + 4])
            ph = None if eleven else phon(" ".join(words[max(0, k - 1):k + 2]), v.get("lang", "en-us"))
            print(f"      {kind} {w:14} \u2026{ctx}\u2026" + (f"   /{ph}/" if ph else ""))
        for s in spoken:
            print(f"      SAY {s}")
    total = sum(len(WORD.findall(t)) for _, t in lines)
    print(f"\n{shown} of {len(lines)} lines need a look; {len(new_all)} new words, {total} words in all."
          + ("" if new_all else " Nothing new."))
    if new_all and "--accept" in sys.argv:
        with open(os.path.join(PD, "checked.txt"), "a") as f:
            f.write("".join(w + "\n" for w in sorted(new_all)))
        print(f"Added {len(new_all)} words to pronunciation/checked.txt")
    elif new_all:
        print("After fixing anything wrong, run again with --accept to save the new words as checked.")


if __name__ == "__main__":
    main()
