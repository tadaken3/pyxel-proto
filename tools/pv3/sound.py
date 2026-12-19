"""PV 第3弾の音（音楽・効果音）。外部の素材は使わず、ぜんぶ計算で作る。旋律と一部の効果音はゲーム本編（sauna_inc/audio.py）のもの。

make.py から呼ぶ。PV_WORK のフォルダに mix.wav（STORE=1 なら App プレビュー用の mix_store.wav）を書き出す。f = コマ番号（30fps）。
"""
import numpy as np, os, sys, subprocess, wave
WORK=os.path.abspath(os.environ.get("PV_WORK","."))
SR=48000; F=SR//30; N=1080*F+SR//2
rng=np.random.default_rng(4); L=np.zeros(N); Rr=np.zeros(N); MUS=np.zeros(N); BASSB=np.zeros(N)
T=lambda s:np.arange(int(s*SR))/SR
STORE=bool(os.environ.get("STORE"))
RT=[(0,200,200),(200,216,11),(216,286,39),(286,364,78),(364,394,12),(394,504,110),(504,546,30),(546,594,24),(594,652,58),(652,716,46),(716,776,60),(776,806,12),(806,1008,202)]
def om(f):
    if not STORE: return f
    n=0
    for a,b,k in RT:
        if f<b: return n+(f-a)*k/(b-a)
        n+=k
    return 9999
def add(buf,x,f,g=1.):
    if f>=1080: return
    i=int(f*F); 
    if i<0: x=x[-i:]; i=0
    n=min(len(x),len(buf)-i); buf[i:i+n]+=x[:n]*g
def se(x,f,g=1.,pan=0.):
    f=om(f)
    if f>=1079: return
    add(L,x,f,g*(1-max(0,pan)*.7)); add(Rr,x,f,g*(1+min(0,pan)*.7))
def flt(x,lo=None,hi=None,o=2):
    X=np.fft.rfft(x); q=np.fft.rfftfreq(len(x),1/SR)+1e-6; h=1.
    if lo: h=h/np.sqrt(1+(lo/q)**(2*o))
    if hi: h=h/np.sqrt(1+(q/hi)**(2*o))
    return np.fft.irfft(X*h,len(x))
noise=lambda s:rng.normal(0,1,int(s*SR))
hz=lambda m:440*2**((m-69)/12)
# --- ゲーム本体の効果音（コードから書き出す）
def game_se():
    os.environ["SDL_AUDIODRIVER"]="dummy"; src=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "sauna_inc")); sys.path.insert(0,src)
    import pyxel; pyxel.init(64,64,headless=True); import audio as _a
    o={}
    for k,v in _a._SE.items():
        pyxel.sounds[0].set(*v[2:]); p=f"{WORK}/se_{k}.wav"; pyxel.sounds[0].save(p[:-4],max(.1,pyxel.sounds[0].total_sec()))
        p=p if os.path.exists(p) else p[:-4]
        w=wave.open(p); d=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)/32768; d=d.reshape(-1,w.getnchannels()).mean(1); r=w.getframerate(); w.close()
        o[k]=np.interp(np.arange(int(len(d)*SR/r))*r/SR,np.arange(len(d)),d); o[k]/=max(1e-6,np.abs(o[k]).max())
    return o
# --- 音づくり
def sizzle(s,g=1.,att=.03):
    t=T(s); x=flt(noise(s),2600,11000)*.5+flt(noise(s),900,3000)*.22
    cr=np.zeros(len(t)); 
    for _ in range(int(150*s)): 
        i=int(rng.beta(1,2)*(len(t)-400)); cr[i:i+300]+=rng.uniform(.3,1.4)*np.exp(-np.arange(300)/40)*rng.normal(0,1,300)
    e=np.minimum(1,t/att)*np.exp(-t/(s*.33)); return (x*(1+.5*flt(noise(s),None,18)*25)+flt(cr,1500,9000)*.8)*e*g
def plop(f0=520,f1=1500,s=.16): t=T(s); ph=2*np.pi*np.cumsum(f0+(f1-f0)*(t/s)**2)/SR; return np.sin(ph)*np.exp(-t/.05)*np.minimum(1,t/.002)
def thud(p=1.,s=.5): t=T(s); ph=2*np.pi*np.cumsum(48*p+120*p*np.exp(-t/.03))/SR; return np.sin(ph)*np.exp(-t/.13)+flt(noise(s),200,1700)*np.exp(-t/.03)*.45+flt(noise(s),300,900)*np.exp(-t/.14)*.12
def tok(m,s=.11): t=T(s); return (np.sin(2*np.pi*hz(m)*t)+.35*np.sin(2*np.pi*hz(m)*2.76*t)*np.exp(-t/.012))*np.exp(-t/.026)+flt(noise(s),1800,6000)*np.exp(-t/.004)*.4
def glass(m,s=.5): t=T(s); return (np.sin(2*np.pi*hz(m)*t)+.4*np.sin(2*np.pi*hz(m)*3.01*t)*np.exp(-t/.05))*np.exp(-t/.11)
def whoosh(s=.35,lo=400,hi=5000,pk=.5):
    t=T(s); u=t/s; x=noise(s); e=np.where(u<pk,(u/pk)**2,((1-u)/(1-pk))**1.5); a=flt(x,lo,lo*3); b=flt(x,hi*.4,hi); return (a*(1-u)+b*u)*e
def step_(): t=T(.06); return flt(noise(.06),300,1500)*np.exp(-t/.012)
def pong(m,s=.5): t=T(s); ph=2*np.pi*np.cumsum(hz(m)*(1+.5*np.exp(-t/.012)))/SR; return (np.sin(ph)+.3*np.sin(2*ph))*np.exp(-t/.12)
G=game_se()
# 1 一滴
t=T(6.); fire=np.zeros(len(t))
for _ in range(120): i=int(rng.uniform(0,len(t)-600)); fire[i:i+500]+=rng.uniform(.1,1)**3*np.exp(-np.arange(500)/50)*rng.normal(0,1,500)
se((flt(fire,800,7000)*.9+flt(noise(6.),60,240)*.25)*np.minimum(1,(6-t)/2),0,.16)
se(whoosh(.6,700,2500,.95),0,.10); se(plop(),18,.6); se(thud(1.3,.3),18,.35); se(sizzle(.35),18,.4); se(sizzle(2.4,1,.12),25,.85); se(flt(noise(1.6),60,260)*np.exp(-T(1.6)/.5),26,.5)
for k in range(14): se(tok(72+[0,4,7,12,16][k%5],.05),44+k*1.9,.10,(-1)**k*.5)
se(G["tap"],98,.35); se(whoosh(.3,500,3000),101,.22); se(whoosh(.55,250,3800,.6),111,.5)
t=T(.8); se(np.sin(2*np.pi*np.cumsum(1250-800*(t/.8)**1.5)/SR)*(t/.8)**2*.5,120,.14); se(thud(.8,.8),144,1.15); se(sizzle(.5),145,.1)
for i,f in enumerate((162,180,198)): se(whoosh(.36,400,2600,.95),f-11,.18,(-.1,.4,-.4)[i]); se(thud(1.05+.14*i),f,.85); se(pong(60+[4,7,12][i]),f+1,.28)
for f in range(216,288,6): se(step_(),f,.22,-.4+.5*(f-216)/72)
se(whoosh(.12,900,3500),250,.2); se(pong(67,.2),287,.2); se(thud(1.6,.2),296,.3)
for i,(f,m) in enumerate(((306,55),(312,57),(318,59),(324,60),(330,62),(339,60),(348,59))): se(tok(m),f,.75); se(G["tap"],f,.10)
se(plop(),357,.5,.2); se(sizzle(1.7),360,.85,.2)
for f in range(368,394,4): se(tok(48,.05),f,.12)
t=T(.3); boing=np.sin(2*np.pi*np.cumsum(260+420*t/.3)/SR)*np.exp(-t/.11)
se(boing,394,.28)
for f in range(400,420,3): se(step_(),f,.32,(f-400)/40)
se(boing,420,.42,.2); se(whoosh(.4,500,3000,.9),420,.16)
t=T(1.8); se(flt(noise(1.8),180,5200)*np.minimum(1,t/.004)*(np.exp(-t/.14)+.28*np.exp(-t/.5)),432,.95,.1); se(thud(.7,.7),432,.95)
for _ in range(26): f=436+rng.beta(1,2.2)*66; a=rng.uniform(260,700); se(plop(a,a*2.2,.09),f,rng.uniform(.06,.22),rng.uniform(-.5,.6))
for i,f in enumerate((450,456,462,468,474,480,489)): se(glass(84-i*2 if i<6 else 70),f,.30); se(G["tap"],f,.07)
for f in range(487,503,2): se(tok(80,.04),f,.06)
se(plop(700,300,.2),504,.3); se(flt(noise(.6),900,6000)*np.exp(-T(.6)/.18),504,.22)
for f in range(512,540,6): se(step_(),f,.2,.3-.7*(f-512)/28)
se(thud(1.5,.25),546,.25)
# 外気浴: 虫の声と風
t=T(5.); ch=np.sin(2*np.pi*4150*t)*(np.sin(2*np.pi*27*t)>0)*((t*1.25)%1<.42); ee=np.clip(t/1.2,0,1)*np.clip((4.0-t)/.7,0,1)
add(L,flt(ch,3000,6000)*ee,om(530),.045); add(Rr,flt(np.roll(ch,9000),3000,6000)*ee,om(530),.03); se(flt(noise(5.),150,700)*(1+.6*np.sin(2*np.pi*.35*t))*ee,530,.10)
se(G["totonou"],594,.34); 
for i,m in enumerate((72,76,79,84,88)): se(glass(m,1.2),594+i*3,.16,(-.5+.25*i))
se(glass(91,.8),608,.26,.4); se(whoosh(.55,700,7000,.97),632,.42,.4); se(pong(84,.4),648,.55,.6); se(G["pay"],649,.3,.6); se(thud(1.1),648,.5)
for f in range(664,846,13): se(G["pay"],f+rng.integers(0,4),.07,rng.uniform(-.6,.6))
for i,f in enumerate((720,738,756,774)): se(whoosh(.36,400,2600,.95),f-11,.14); se(thud(1.+.1*i),f,.75); se(G["build"],f,.15)
for f in (807,827): se(whoosh(.6,350,5200,.55),f-4,.5)
for i,f in enumerate((864,882,900)): se(whoosh(.36,500,3500,.95),f-11,.2); se(pong(60+[0,4,7][i],.6),f,.6,(-.5,0,.5)[i]); se(thud(1.2),f,.5)
se(G["goal"],900,.28)
t=T(1.3); se(flt(noise(1.3),700,7000)*(t/1.3)**2*np.minimum(1,(1.3-t)/.15),906,.5); se(whoosh(.5,300,7000,.35),941,.95)
for i in range(8): se(tok((60,64,67,72,74,76,79,84)[i],.09),945+i*2.4,.34,-.6+.17*i)
se(pong(79,.3),968,.3,.6)
for f in (972,1008,1044): se(whoosh(.4,300,5000,.3),f,.4,-.2)
se(plop(),1063,.6); se(sizzle(1.1),1065,.5)
# --- 音楽 100BPM（1 拍 = 18 コマ）。旋律は、ゲームの BGM（audio.py）そのまま
ML="e3 . g3 . a3 . g3 . e3 . d3 . c3 . . . d3 . e3 . g3 . e3 . d3 . c3 . d3 . . .".split()
NN=dict(c=0,d=2,e=4,f=5,g=7,a=9,b=11); mid=lambda n:NN[n[0]]+12*(int(n[1])+1)+12
CH=[(36,(60,64,67,71)),(31,(59,62,67,69)),(33,(60,64,67,69)),(28,(59,62,64,67)),(29,(57,60,64,67)),(36,(60,64,67,74)),(31,(59,62,65,69)),(31,(59,65,67,71))]
def ep(ms,s): t=T(s); return sum(np.sin(2*np.pi*hz(m)*t+1.1*np.exp(-t/.25)*np.sin(2*np.pi*hz(m)*2*t))*np.exp(-t/.7) for m in ms)*np.minimum(1,(s-t)/.03)*np.minimum(1,t/.004)
def lead(m,s,duty=.25): t=T(s); p=(hz(m)*t*(1+0*t))%1; return flt(np.where(p<duty,1.,-1.)-(2*duty-1),200,5200)*np.exp(-t/.22)*np.minimum(1,(s-t)/.01)
def bass(m,s): t=T(s); ph=2*np.pi*hz(m)*t; return (np.sin(ph)+.45*np.sin(2*ph)+.2*np.sin(3*ph)*np.exp(-t/.05))*np.minimum(1,t/.004)*np.minimum(1,(s-t)/.02)*np.exp(-t/.5)
def kick(): t=T(.28); return np.sin(2*np.pi*np.cumsum(47+130*np.exp(-t/.018))/SR)*np.exp(-t/.10)
def snare(): t=T(.24); return flt(noise(.24),1100,8500)*np.exp(-t/.065)*.8+np.sin(2*np.pi*185*t)*np.exp(-t/.05)*.7
def hat(o=0): t=T(.2 if o else .06); return flt(noise(len(t)/SR),7000,15000)*np.exp(-t/(.07 if o else .016))
E8=9; sw=1.6
kicks=[]
def bar(f0,drums=1,bs=1,ld=0,chd=1,bi=0,buf=None):
    b=MUS if buf is None else buf
    a,c=CH[(bi*2)%8],CH[(bi*2+1)%8]
    if chd:
        for (r_,ms),f in ((a,f0+E8),(a,f0+18+E8+sw),(c,f0+36+E8),(c,f0+54+E8+sw)): add(b,ep(ms,.30),f,.085*chd)
    if bs:
        for r_,pat in ((a[0],((0,0),(13.5+sw,0),(18,12),(27+sw,7))),(c[0],((36,0),(49.5+sw,0),(54,12),(63+sw,10 if c[0]!=36 else 7)))):
            for p,iv in pat: add(b,bass(r_+12+iv if r_<31 else r_+iv,.26),f0+p,.34*bs)
    if drums:
        for p in (0,27+sw,36+4.5,): add(b,kick(),f0+p,.85*drums); kicks.append(f0+p)
        for p in (18,54): add(b,snare(),f0+p,.42*drums)
        for k in range(8): add(b,hat(k==7),f0+k*E8+(sw if k%2 else 0),(.16 if k%2 else .10)*drums)
        add(b,snare(),f0+31.5+sw,.08*drums)
    if ld:
        for k in range(8):
            n=ML[(bi%4)*8+k]
            if n!=".": add(b,lead(mid(n),.34),f0+k*E8+(sw if k%2 else 0),.10*ld)
if not STORE:
  for i,f0 in enumerate(range(0,1080,72)):
      if f0<72: pass
      elif f0<144: bar(f0,0,0,0,.8,i)
      elif f0<432: bar(f0,1,1,.0 if f0<216 else .9,1,(f0-144)//72)
      elif f0<504: bar(f0,.8,1,.0,1,0)
      elif f0<576: bar(f0,0,0,0,.0,1)
      elif f0<648: pass
      elif f0<864: bar(f0,1,1,1.25,1,(f0-648)//72)
      elif f0<936: bar(f0,1,1,1.0,1,3)
      elif f0<1008: bar(f0,.9,1,1.1,1,0)
  for m in (48,55,60,64,71): t=T(5.2); add(MUS,np.sin(2*np.pi*hz(m)*t+.3*np.sin(2*np.pi*.4*t))*np.clip(t/1.,0,1)*np.clip((5.2-t)/1.6,0,1),506,.035)
  bar(1008,.9,1,1.1,1,1)
  MUS[int(1062*F):]=0
  add(MUS,ep((48,60,64,67,74),1.4),1063,.12); add(MUS,bass(36,1.),1063,.35)
else:
  for i,f0 in enumerate(range(72,451,72)):
    if f0<144: bar(f0,0,0,0,.8,i+1)
    else: bar(f0,1,1,0 if f0<216 else .9,1,(f0-144)//72)
  MUS[int(450*F):]=0; kicks[:]=[k for k in kicks if k<450]
  for i,f0 in enumerate(range(558,882,72)): bar(f0,1 if f0<810 else .9,1,1.2,1,i)
  MUS[int(862*F):]=0
  add(MUS,ep((48,60,64,67,74),.8),846,.12)
  for m in (48,55,60,64,71): t=T(4.2); add(MUS,np.sin(2*np.pi*hz(m)*t+.3*np.sin(2*np.pi*.4*t))*np.clip(t/.8,0,1)*np.clip((4.2-t)/1.2,0,1),450,.035)
duck=np.ones(N)
for k in kicks: i=int(k*F); n=int(.16*SR); e=1-.35*np.exp(-np.arange(n)/(.05*SR)); duck[i:i+n]=np.minimum(duck[i:i+n],e[:len(duck[i:i+n])])
# 水にもぐると、音楽もこもる
a,b=int(om(432)*F),int(om(504)*F); wet=flt(MUS[a-SR:b+SR],None,330,2)[SR:-SR]*.85; fade=np.ones(b-a); n=int(.05*SR); fade[-int(.4*SR):]=np.linspace(1,0,int(.4*SR)); MUS[a:b]=wet*fade
k=int(.012*SR); m=MUS*duck*.74
oL=L+m+.18*np.roll(flt(m,600),k); oR=Rr+m-.18*np.roll(flt(m,600),k)
# うすい響き
ir=noise(.9)*np.exp(-T(.9)/.2); ir=flt(ir,300,5000); nf=1<<(int(np.log2(N+len(ir)))+1); rv=np.fft.irfft(np.fft.rfft((L+Rr)*.5,nf)*np.fft.rfft(ir,nf),nf)[:N]; rv/=np.abs(rv).max()+1e-9
oL+=rv*.10; oR+=np.roll(rv,700)*.10
x=np.stack([oL,oR],1)[:(882 if STORE else 1080)*F]; x=np.tanh(x*1.15/ max(.9,np.percentile(np.abs(x),99.95)))*.93
fo=int((.35 if STORE else .12)*SR); x[-fo:]*=np.linspace(1,0,fo)[:,None]
w=wave.open(f"{WORK}/mix_store.wav" if STORE else f"{WORK}/mix.wav","wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype(np.int16).tobytes()); w.close()
