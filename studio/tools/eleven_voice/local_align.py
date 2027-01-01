"""Word timings for a voice take whose text is known, without any online transcriber.

Usage: python3 tools/eleven_voice/local_align.py <take.mp3> <text.txt> <transcript.json> ['{"word": "W ER D"}']
Needs the pocketsphinx package (its wheel holds the English model; unzip it to /tmp/psx or install it).
[tags] in the text are ignored. Writes [[start, end, word], ...] as read by align.py. It aligns, it does not
recognise: a skipped word still gets a time, so check the take with a blind decode as well.
"""
import sys, json, re, subprocess
sys.path.insert(0,'/tmp/psx')
from pocketsphinx import Decoder, Config, get_model_path
import os, numpy as np
raw,txt,out=sys.argv[1:4]; EXTRA=json.loads(sys.argv[4]) if len(sys.argv)>4 else {}
pcm=subprocess.run(['ffmpeg','-v','error','-i',raw,'-ac','1','-ar','16000','-f','s16le','-'],capture_output=True).stdout
text=re.sub(r'\[[^\]]*\]',' ',open(txt).read()).replace('\u2019',"'").replace('...',' ').replace('\u2026',' ')
toks=[w for w in text.split() if re.search(r'\w',w)]
m=get_model_path(); d=Decoder(Config(hmm=m+'/en-us/en-us',dict=m+'/en-us/cmudict-en-us.dict',lm=None,beam=1e-80,wbeam=1e-60,pbeam=1e-80,loglevel='FATAL'))
k=[re.sub(r"[^a-z0-9']",'',w.lower()).strip("'") for w in toks]
for w,p in EXTRA.items(): d.add_word(w,p,True)
miss=sorted({w for w in k if d.lookup_word(w) is None})
if miss: sys.exit('not in dictionary: '+str(miss))
d.set_align_text(' '.join(k)); d.start_utt(); d.process_raw(pcm,full_utt=True); d.end_utt()
seg=[(s.word,s.start_frame/100,(s.end_frame+1)/100) for s in d.seg() if not s.word.startswith('<') and not s.word.startswith('[')]
print(len(toks),len(seg))
assert [re.sub(r'\(\d+\)','',s[0]) for s in seg]==k
r=[[round(s[1],3),round(s[2],3),t] for s,t in zip(seg,toks)]
x=np.frombuffer(pcm,np.int16)/32768; n=len(x)//160; db=20*np.log10(np.sqrt((x[:n*160].reshape(n,160)**2).mean(1))+1e-6)
for w in r:                                                        # trim silence from the word edges
    i,j=int(round(w[0]*100)),min(n,int(round(w[1]*100)))
    while j-i>6 and db[i]<-45: i+=1
    while j-i>6 and db[j-1]<-45: j-=1
    w[0],w[1]=i/100,j/100
json.dump(r,open(out,'w'))
