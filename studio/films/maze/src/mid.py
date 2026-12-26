# times in the middle of each shot whose start is in [a,b): prints a comma list
import re,sys,subprocess
a,b=float(sys.argv[1]),float(sys.argv[2]); fr=[float(x) for x in (sys.argv[3] if len(sys.argv)>3 else '.5').split(',')]
js="import('/tmp/chk/story.js').then(m=>console.log(JSON.stringify(m.SHOTS.map(s=>[s.from,s.to]))))"
r=subprocess.run(['node','-e',js],capture_output=True,text=True)
if not r.stdout: print(r.stderr[:900],file=sys.stderr); sys.exit(1)
import json
L=json.loads(r.stdout); L.sort()
for (f,t),(g,h) in zip(L,L[1:]):
    if abs(t-g)>0.02: print('GAP',t,g,file=sys.stderr)
    if t-f>2.3: print('LONG',round(f,2),round(t-f,2),file=sys.stderr)
print(len(L),'shots',file=sys.stderr)
print(','.join(str(round(f+(t-f)*k,2)) for f,t in L if a<=f<b for k in fr))
