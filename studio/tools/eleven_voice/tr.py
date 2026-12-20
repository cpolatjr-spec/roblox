"""Word timings for one-word captions. pip install faster-whisper numpy; python tr.py voice.mp3 -> voice-words.json"""
import sys, json, subprocess, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel("small.en", device="cpu", compute_type="int8")
for f in sys.argv[1:]:
    pcm = subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout
    a = np.frombuffer(pcm, np.float32)
    segs, _ = m.transcribe(a, word_timestamps=True)
    ws = [[round(w.start,2), round(w.end,2), w.word] for s in segs for w in s.words]
    json.dump(ws, open(f.replace('.mp3','-words.json'),'w'))
    print(f, len(ws), 'words')
