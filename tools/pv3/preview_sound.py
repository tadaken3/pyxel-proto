"""App プレビューの音: ゲーム本編の BGM と、preview.py で撮ったときに鳴った効果音だけ。make.py から呼ぶ（PV_WORK に preview.wav）。"""
import json, os, sys, wave, numpy as np
SRC=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "sauna_inc")); sys.path.insert(0,SRC)
import pyxel; pyxel.init(64,64,headless=True); import audio as A
WORK=os.path.abspath(os.environ.get("PV_WORK","."))
SR=48000; n=json.load(open(f"{WORK}/preview_n.json")); N=int(n/30*SR)
def ex(args,name):
    s=pyxel.sounds[0]; s.set(*args); p=f"{WORK}/ap_{name}.wav"; s.save(p[:-4],s.total_sec()); w=wave.open(p); d=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)/32768; d=d.reshape(-1,w.getnchannels()).mean(1); r=w.getframerate(); w.close()
    m=int(round(s.total_sec()*SR)); return np.interp(np.arange(m)*r/SR,np.arange(len(d)),d,right=0)
bgm=ex((A._MELODY,"t","3","f",34),"mel")+ex((A._BASS,"t","4","f",34),"bas"); print("loop sec",len(bgm)/SR)
o=np.tile(bgm,N//len(bgm)+1)[:N]
for f,k in json.load(open(f"{WORK}/preview_ev.json")):
    d=ex(A._SE[k][2:],k); i=int(f/30*SR); m=min(len(d),N-i)
    if m>0: o[i:i+m]+=d[:m]*.6
X=np.fft.rfft(o); q=np.fft.rfftfreq(N,1/SR); o=np.fft.irfft(X/np.sqrt(1+(q/9000)**4),N)
o*=.5/np.abs(o).max(); f=int(.5*SR); o[-f:]*=np.linspace(1,0,f); o[:480]*=np.linspace(0,1,480)
w=wave.open(f"{WORK}/preview.wav","wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([o,o],1)*32767).astype(np.int16).tobytes()); w.close()
