# Photosensitivity check: share of the picture with more than 3 flashes in any second (keep it under 0.25). Usage: python3 tools/flash_check.py film.mp4 0 200
import subprocess,numpy as np,sys
F,a0,T=sys.argv[1],float(sys.argv[2]),sys.argv[3]
p=subprocess.run(['ffmpeg','-loglevel','error','-ss',str(a0),'-t',T,'-i',F,'-vf','scale=27:48','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
a=np.frombuffer(p,np.uint8).reshape(-1,48*27,3)/255.; l=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)@[.2126,.7152,.0722]
n,m=l.shape; E=np.zeros((n,m),bool); hi=l[0].copy(); lo=l[0].copy(); d=np.zeros(m)
for i in range(1,n):
    v=l[i]; hi=np.maximum(hi,v); lo=np.minimum(lo,v)
    dn=(hi-v>=.1)&(d>=0)&(v<.8); up=(v-lo>=.1)&(d<=0)&(lo<.8)&~dn; E[i]=dn|up; d=np.where(dn,-1,np.where(up,1,d)); hi=np.where(dn|up|(d<0)&False,v,hi); lo=np.where(dn|up,v,lo)
c=np.cumsum(E,0); W=[(float((((c[i+60]-c[i])//2)>3).mean()),round(a0+i/60,1)) for i in range(0,n-60,6)]
b=[w for w in W if w[0]>.20]; print('worst',sorted(W)[-3:]); print('over 20% of the picture:',[(t,round(x,2)) for x,t in b])
