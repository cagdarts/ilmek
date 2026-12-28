"""Effects by Codex, code synthesis; tools/build.py replaces the music here with the piece from music.py.
The random stream is shared, so the order of the calls below matters."""
import array, math, random
S=22050
R=random.Random(2914)
def env(x,a=.003,r=.025):
    n=len(x); na=max(1,int(a*S)); nr=max(1,int(r*S))
    return [v*min(1,i/na)*min(1,(n-1-i)/nr) for i,v in enumerate(x)]
def pluck(m,d,soft=.28):
    f=440*2**((m-69)/12); n=int(S*d)
    # Slightly inharmonic damped string modes with faster upper-mode decay.
    x=[0.0]*n
    for k,g in [(1,1),(2,soft),(3,soft*.48),(4,soft*.18)]:
        omega=2*math.pi*f*k*(1+.00015*k*k)/S
        for i in range(n): x[i]+=g*math.sin(omega*i)*math.exp(-i/S*(5+2.2*k))
    return env(x,.002,.04)
def fibre(d,bright=1500,attack=.003):
    n=int(S*d); low=0.; slow=0.; x=[]
    alpha=1-math.exp(-2*math.pi*bright/S)
    for i in range(n):
        low+=alpha*(R.uniform(-1,1)-low); slow+=.045*(low-slow)
        t=i/S
        x.append((low-slow)*math.exp(-t*11)*( .7+.3*math.sin(2*math.pi*53*t)**2))
    return env(x,attack,.025)
def mix(d,parts):
    x=[0.]*round(S*d)
    for t,g,y in parts:
        j=round(t*S)
        for i,v in enumerate(y[:max(0,len(x)-j)]):x[j+i]+=g*v
    return x
def drum(d=.19):
    return env([math.sin(2*math.pi*(94*i/S+1.5*(1-math.exp(-i/S*30))))*math.exp(-i/S*25) for i in range(int(d*S))],.004,.035)
def pcm(x,peak):
    x=env(x,.001,.008); scale=peak/max(abs(v) for v in x)
    return array.array('h',(round(v*scale*32767) for v in x)).tobytes()
fx={}
fx['eat0']=(.13,.10,mix(.13,[(0,.8,pluck(76,.13,.09)),(0,.10,fibre(.045,850))]))
fx['loop']=(.54,.58,mix(.54,[(0,.8,fibre(.055,2500,.0015)),(.018,.55,fibre(.29,1100)),(.09,.22,pluck(64,.36,.25)),(.225,.17,pluck(71,.31,.19))]))
fx['cut']=(.25,.34,mix(.25,[(0,.85,fibre(.11,2100,.003)),(.061,.3,fibre(.075,1300)),(.104,.22,fibre(.07,1050)),(.151,.12,fibre(.085,800))]))
parts=[]
for i,t in enumerate([0,.058,.13,.22,.335,.475,.65,.81]):
    parts.append((t,.55*(1-i*.085),fibre(.17,1300-i*95,.004)))
    if i in (0,2,4): parts.append((t,.055,pluck(69-i,.24,.08)))
fx['die']=(1.03,.39,mix(1.03,parts))
fx['record']=(1.02,.49,mix(1.02,[(0,.5,fibre(.06,1900)),(.022,.19,pluck(72,.2,.15)),(.19,.42,fibre(.25,950,.012)),(.28,.26,pluck(67,.47,.15)),(.48,.19,pluck(74,.45,.12)),(.65,.22,fibre(.30,650,.02))]))
SOUNDS={name:pcm(x,p) for name,(_,p,x) in fx.items()}
# Eight 9/8 bars, grouped 2+2+2+3; 180 eighth notes/min, 24 seconds.
# Independently composed sparse phrase, no source melody or external samples.
e=1/3; n=S*24; music=[0.]*n
patterns=[[(0,62),(4,69),(7,66)],[(0,64),(2,69),(6,71)],[(0,66),(4,64),(7,69)],[(0,62),(6,57)],[(0,59),(4,66),(6,69)],[(0,64),(2,66),(7,71)],[(0,69),(4,66),(6,64)],[(0,62),(6,57),(8,61)]]
def wrap(t,g,x):
    j=round(t*S)
    for i,v in enumerate(x):music[(j+i)%n]+=g*v
for b,notes in enumerate(patterns):
    start=b*3
    for pos,m in notes:wrap(start+pos*e,.16 if pos else .19,pluck(m,1.5,.23))
    for pos,m in [(0,[38,38,42,38,35,40,45,38][b]),(4,57 if b%2 else 54)]:wrap(start+pos*e,.10,pluck(m,1.7,.12))
    for pos,g in [(0,.12),(2,.045),(4,.075),(6,.095)]:
        wrap(start+pos*e,g,drum());wrap(start+pos*e,.035,fibre(.065,1250))
# Tiny cyclic edge correction and zero-valued endpoints; all ring-out wraps.
SOUNDS['music']=pcm(music,.42)
# The game rotates three eating sounds: the same recipe as eat0, a little higher each time.
for name,m in (('eat1',79),('eat2',83)):
    SOUNDS[name]=pcm(mix(.13,[(0,.8,pluck(m,.13,.09)),(0,.10,fibre(.045,850))]),.10)
