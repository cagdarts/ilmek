// Browser front end. The device front end (device/ilmek/main.py) draws the same scenes.
(async()=>{
const R=DATA.rules,M=DATA.meta,Sim=makeSim(R,DATA.trig),VW=640,VH=480,C=64;
const cv=document.getElementById('c'),g=cv.getContext('2d');g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';
const img={};await Promise.all(Object.entries(DATA.img).map(([k,u])=>new Promise(r=>{const i=new Image;i.onload=r;i.src=u;img[k]=i})));
// a damaged or hand-edited save must never stop the game: keep only what has the right shape
const whole=v=>Number.isInteger(v)&&v>=0&&v<1e7?v:0;
let store={};try{const s=JSON.parse(localStorage.getItem('ilmek'))||{};store={skin:whole(s.skin),best:whole(s.best),muted:s.muted===true};if(s.lang==='tr'||s.lang==='en')store.lang=s.lang}catch(e){}
const save=()=>{try{localStorage.setItem('ilmek',JSON.stringify(store))}catch(e){}};

// ---- language: the first screen asks; the last choice, or else the browser's language, is already picked there. English lives in shared/en.json
let lang=store.lang||((navigator.language||'').toLowerCase().startsWith('tr')?'tr':'en');
const say=s=>lang==='tr'?s:M.en[s]||s;
function setLang(v){lang=v;document.documentElement.lang=v;for(const e of document.querySelectorAll('[data-tr]'))e.innerHTML=e.dataset[v];cv.ariaLabel=say('İLMEK oyun ekranı')}
setLang(lang);

// ---- sound
let ac,music,muted=!!store.muted;const buf={};
function wake(){if(!ac){try{ac=new(window.AudioContext||window.webkitAudioContext)}catch(e){return}
    for(const n in DATA.snd){const b=Uint8Array.from(atob(DATA.snd[n]),c=>c.charCodeAt(0));if(n==='music'&&DATA.flac){ac.decodeAudioData(b.buffer).then(loopMusic,()=>{});continue}const v=new Int16Array(b.buffer),a=ac.createBuffer(1,v.length,44100),d=a.getChannelData(0);for(let i=0;i<v.length;i++)d[i]=v[i]/32768;buf[n]=a}
    if(buf.music)loopMusic(buf.music)}
  muted?ac.suspend():ac.resume()}
function loopMusic(b){music=ac.createBufferSource();music.buffer=b;music.loop=true;const v=ac.createGain();v.gain.value=.45;music.connect(v).connect(ac.destination);music.start()}
function play(n,vol=1){if(!ac||muted)return;const s=ac.createBufferSource(),v=ac.createGain();s.buffer=buf[n];v.gain.value=vol;s.connect(v).connect(ac.destination);s.start()}

// ---- text: 5x7 stitches cached as canvases
const tc=new Map;
function text(s,x,y,k=2,col='#2a1410',al=0,stitch=false){s=s.toLocaleUpperCase(lang);const id=s+k+col+stitch;let t=tc.get(id);
  if(!t){if(tc.size>300)tc.clear();t=document.createElement('canvas');t.width=Math.max(1,s.length*6*k);t.height=12*k;const q=t.getContext('2d');q.fillStyle=q.strokeStyle=col;q.lineWidth=k*.36;q.lineCap='round';
    [...s].forEach((ch,i)=>(M.font[ch]||M.font[' ']).forEach((b,j)=>{for(let c=0;c<5;c++)if(b>>(4-c)&1){const X=(i*6+c)*k,Y=j*k;
      if(stitch){const e=k*.2;q.beginPath();q.moveTo(X+e,Y+e);q.lineTo(X+k-e,Y+k-e);q.moveTo(X+k-e,Y+e);q.lineTo(X+e,Y+k-e);q.stroke()}else q.fillRect(X,Y,k,k)}}));
    tc.set(id,t)}
  g.drawImage(t,Math.round(x-(al===1?(t.width-k)/2:al===2?t.width-k:0)),Math.round(y-3*k))}
const spr=(c,r,x,y,w,a)=>{if(a===undefined)g.drawImage(img.atlas,c*C,r*C,C,C,x-w/2,y-w/2,w,w);
  else{g.save();g.translate(x,y);g.rotate(a);g.drawImage(img.atlas,c*C,r*C,C,C,-w/2,-w/2,w,w);g.restore()}};
// animal faces: n = 'faces' (96 px, second row blinks) or 'portraits' (160 px, four a row); the chin points along the angle
const face=(n,i,x,y,w,a,shut)=>{const p=n==='portraits',c=p?160:96;g.save();g.translate(x,y);g.rotate(a);g.drawImage(img[n],(p?i%4:i)*c,(p?i>>2:shut?1:0)*c,c,c,-w/2,-w/2,w,w);g.restore()};
const panel=(x,y,w,h)=>{g.fillStyle='#2a1410';g.fillRect(x-3,y-3,w+6,h+6);g.fillStyle='#f0d9a8';g.fillRect(x,y,w,h);
  g.strokeStyle='#b8322a';g.lineWidth=2;g.setLineDash([8,5]);g.strokeRect(x+6,y+6,w-12,h-12);g.setLineDash([])};

// ---- scene
const TOUCH=matchMedia('(pointer:coarse)').matches,BX=54,BY=VH-66,SX=56,SW=66;   // boost button, face strip
let was=0,sim,mode='lang',sel=(store.skin||0)%M.skins.length,cam={x:0,y:0},fx=[],shown=[],lb=[],over=null,frame=0,eatN=0,toast=null,view=[0,0],reign=0,turn=null,then=0,arrow=null;
const newDemo=()=>{sim=new Sim(Date.now()%1e6+1,0,true)};newDemo();
function start(){sim=new Sim(Date.now()%1e6+1,sel);mode='play';fx=[];toast={t:110,s:say('Halka kur, içindekini topla')};was=reign=0;play('ok');store.skin=sel;save()}
const U=R.unit;
function drawWorld(al){
  const f=sim.snakes[0].alive||!sim.demo?sim.snakes[0]:sim.ranking()[0]||sim.snakes[0];
  const n=f.px.length,q=(1-al)*(f.boost&&f.alive?2:1),bx=f.alive?lerpPath(f,q):[f.x/U,f.y/U];
  if(sim.demo){cam.x+=(bx[0]-cam.x)*.05;cam.y+=(bx[1]-cam.y)*.05}else{cam.x=bx[0];cam.y=bx[1]}
  let ox=Math.round(cam.x-VW/2),oy=Math.round(cam.y-VH/2);
  const m=110;ox=Math.max(-m,Math.min(R.w+m-VW,ox));oy=Math.max(-m,Math.min(R.h+m-VH,oy));
  const T=256,tile=(im,x0,y0,x1,y1)=>{for(let y=Math.floor(y0/T)*T;y<y1;y+=T)for(let x=Math.floor(x0/T)*T;x<x1;x+=T)g.drawImage(im,x-ox,y-oy)};
  const out=ox<0||oy<0||ox+VW>R.w||oy+VH>R.h;
  if(out)tile(img.wood,ox,oy,ox+VW,oy+VH);
  g.save();g.beginPath();g.rect(-ox,-oy,R.w,R.h);g.clip();tile(img.ground,Math.max(0,ox),Math.max(0,oy),Math.min(R.w,ox+VW),Math.min(R.h,oy+VH));g.restore();
  if(out)border(ox,oy);
  const vis=(x,y,r)=>x>ox-r&&y>oy-r&&x<ox+VW+r&&y<oy+VH+r;
  const F=R.foodCell;
  for(let j=Math.max(0,Math.floor((oy-20)/F));j<=(oy+VH+20)/F;j++)for(let i=Math.max(0,Math.floor((ox-20)/F));i<=(ox+VW+20)/F;i++)
    for(const o of sim.grid.get(j*64+i)||[]){const x=o[0]/U-ox,y=o[1]/U-oy;o[2]===4?spr(6,o[3]%4,x,y,24):spr(5,o[3],x,y,o[2]>4?26:o[2]>1?21:17)}
  view=[ox,oy];shown=sim.snakes.filter(s=>s.alive);
  for(const s of shown){const b=s.box;const m=s.r*4;if(b[0]/U>ox+VW+m||b[1]/U>oy+VH+m||b[2]/U<ox-m||b[3]/U<oy-m)continue;snake(s,(1-al)*(s.boost?2:1),ox,oy,vis)}
  for(const e of fx){const p=e.t/e.d;
    if(e.k==='pull'){const s=sim.snakes[e.id],x=e.x+(s.x/U-e.x)*p*p,y=e.y+(s.y/U-e.y)*p*p;spr(e.v===4?6:5,e.v===4?e.c%4:e.c,x-ox,y-oy,18*(1-p*.5),p*6)}
    if(e.k==='loop'){g.globalAlpha=1-p;g.strokeStyle='#fff7e0';g.lineWidth=7;g.setLineDash([14,9]);g.lineDashOffset=-e.t*3;g.beginPath();e.P.forEach((P,i)=>g[i?'lineTo':'moveTo'](P[0]-ox,P[1]-oy));g.closePath();g.stroke();g.setLineDash([]);g.globalAlpha=1}
    if(e.k==='die'){g.globalAlpha=1-p;for(let i=0;i<8;i++){const a=i*Math.PI/4+e.c,d=10+p*60;spr(6,6,e.x-ox+Math.cos(a)*d,e.y-oy+Math.sin(a)*d,14,a+p*3)}g.globalAlpha=1}
    if(e.k==='puff'){g.globalAlpha=.75*(1-p);spr(6,6,e.x-ox,e.y-oy,15*(1-p*.6),p*2);g.globalAlpha=1}
    if(e.k==='num'){g.globalAlpha=Math.min(1,2-2*p);text(e.s,e.x-ox,e.y-oy-p*36,3,'#7a1c1f',1);g.globalAlpha=1}}
  for(const s of shown)if(s.id||sim.demo){const h=lerpPath(s,(1-al)*(s.boost?2:1)),x=h[0]-ox,y=h[1]-oy;if(vis(h[0],h[1],0))text(lb[0]===s?say('Kral ')+say(s.name):say(s.name),x,y-(lb[0]===s?s.r*.8+crown(s):s.r*1.9)-14,1,lb[0]===s?'#7a1c1f':'#2a1410',1)}}
function lerpPath(s,back){const L=s.px.length-1,i=Math.floor(back),f=back-i,a=Math.max(0,L-i),b=Math.max(0,a-1);return[(s.px[a]*(1-f)+s.px[b]*f)/U,(s.py[a]*(1-f)+s.py[b]*f)/U]}
function snake(s,back,ox,oy,vis){const P=[],w=s.r*C/27,m=w,shut=(frame+s.id*37)%110<5,pat=M.skins[s.skin].pattern,ghost=!sim.demo&&sim.tick-s.tick0<R.shield;g.globalAlpha=ghost?.55+.15*Math.sin(frame*.5):1;   // see-through: cannot hit or be hit yet
  for(let i=0;i<s.n;i++){if(s.px.length-1-back-i*R.gap<0)break;P.push(lerpPath(s,back+i*R.gap))}
  for(let i=P.length-1;i>0;i-=2)if(vis(P[i][0],P[i][1],m))spr(6,4,P[i][0]-ox+3,P[i][1]-oy+6,w*1.08);
  const an=i=>Math.atan2(P[i-1][1]-P[i][1],P[i-1][0]-P[i][0]),e=P.length-1;
  if(e>0){const a=an(e);spr(4,s.skin,P[e][0]-ox-Math.cos(a)*s.r*1.3,P[e][1]-oy-Math.sin(a)*s.r*1.3,w*.95,a)}
  for(let i=e;i>0;i--)if(vis(P[i][0],P[i][1],m))spr(pat[i%pat.length],s.skin,P[i][0]-ox,P[i][1]-oy,w*(i>e-4?.72+.07*(e-i):1),an(i));
  const hx=P[0][0]-ox,hy=P[0][1]-oy;spr(6,4,hx+4,hy+8,w*1.4);face(s.r>28&&!shut?'portraits':'faces',s.skin,hx,hy,s.r*3.8,s.h*Math.PI/512,shut);      // big heads need the sharper picture
  
  g.globalAlpha=1;if(lb[0]===s){const c=crown(s);spr(6,5,hx,hy-s.r*.95-c/2,c)}}
const crown=s=>Math.min(s.r*2.7,72);           // stops growing before it hides what is ahead
function border(ox,oy){const B=96,D=93,seg=(x,y,a,len)=>{g.save();g.translate(x-ox,y-oy);g.rotate(a);for(let i=0;i<len;i+=128){const w=Math.min(128,len-i);g.drawImage(img.border,0,0,w,B,i,-D,w,B)}g.restore()};
  // the band lies outside the field; its dark inner line is the edge that unravels you
  if(ox<60)seg(0,R.h,-Math.PI/2,R.h);if(ox+VW>R.w-60)seg(R.w,0,Math.PI/2,R.h);if(oy<60)seg(0,0,0,R.w);if(oy+VH>R.h-60)seg(R.w,R.h,Math.PI,R.w)}
// the king is the longest snake: a crown and an arrow around your head point to him while he is out of sight
function kingArrow(p){const k=lb[0];if(!p.alive||!k||k===p||!k.alive)return;
  const kx=k.x/U-view[0],ky=k.y/U-view[1];if(kx>20&&ky>20&&kx<VW-20&&ky<VH-20){turn=null;return}
  // hang from the smooth camera, not from the 30 Hz rules, or the badge shakes; a new king swings the arrow round instead of making it jump
  const mid=(v,h)=>Math.abs(v-h)<.6?h:v,x=mid(cam.x-view[0],VW/2),y=mid(cam.y-view[1],VH/2),now=performance.now(),to=Math.atan2(ky-y,kx-x);
  turn=turn===null?to:turn+Math.atan2(Math.sin(to-turn),Math.cos(to-turn))*(1-Math.exp(-Math.min(100,now-then)/150));then=now;
  const a=turn,d=p.r+100,c=Math.cos(a),q=Math.sin(a);arrow=[x+c*d,y+q*d];
  spr(7,1,x+c*(d-40),y+q*(d-40),52);spr(6,5,x+c*(d-40),y+q*(d-40)-1,38);spr(7,0,x+c*d,y+q*d,42,a)}
function hud(){const p=sim.snakes[0];kingArrow(p);
  g.fillStyle='rgba(240,217,168,.88)';g.fillRect(10,10,132,50);text(p.mass+' cm',20,18,3,'#7a1c1f');text(say('İlmek ')+p.loops+say('  Söküm ')+p.kills,20,46,1);
  const L=lb.slice(0,5),me=lb.indexOf(p);if(me>4)L.push(p);
  g.fillStyle='rgba(240,217,168,.88)';g.fillRect(VW-150,10,140,L.length*17+8);
  spr(6,5,VW-166,24,28);L.forEach((s,i)=>{const y=17+i*17,c=s===p?'#b8322a':'#2a1410';text((i<5?i+1:me+1)+' '+say(s.name),VW-142,y,s===p?1.5:1.5,c);text(''+s.mass,VW-16,y,1.5,c,2)});
  const mw=84,mh=63,x=VW-mw-10,y=VH-mh-10;g.fillStyle='rgba(42,20,16,.75)';g.fillRect(x-2,y-2,mw+4,mh+4);g.fillStyle='#d9bd8b';g.fillRect(x,y,mw,mh);
  for(const s of shown){g.fillStyle=`rgb(${M.skins[s.skin].rgb})`;const z=s===p?5:3;g.fillRect(x+s.x/U/R.w*mw-z/2,y+s.y/U/R.h*mh-z/2,z,z)}
  if(lb[0]&&lb[0].alive)spr(6,5,x+lb[0].x/U/R.w*mw,y+lb[0].y/U/R.h*mh-7,20);
  // the boost button is always in view: it sinks while held and fades when there is no yarn left to burn
  if(!TOUCH){g.globalAlpha=p.mass>R.minBoost?1:.35;spr(6,7,BX,BY,p.boost?64:74);g.globalAlpha=1;text(mouse?say('Tıkla'):say('Boşluk'),BX,BY+42,1.5,'#2a1410',1)}
  if(toast){g.globalAlpha=Math.min(1,toast.t/15);const w=toast.s.length*12+24;g.fillStyle='#2a1410';g.fillRect(VW/2-w/2,VH-58,w,32);text(toast.s,VW/2,VH-49,2,'#f0d9a8',1);g.globalAlpha=1}}
// the way in: two big buttons, each in its own language; moving between them turns the whole page at once
const LANGS=[['tr','TÜRKÇE',72],['en','ENGLISH',328]],langAt=(x,y)=>y>316&&y<392?LANGS.find(l=>x>l[2]&&x<l[2]+240):0;
function pick(v){if(v!==lang){setLang(v);play('move')}}
function langMenu(){panel(190,16,260,88);text('İLMEK',VW/2,42,7,'#b8322a',1,true);panel(30,122,580,340);text('DİL / LANGUAGE',VW/2,150,3,'#b8322a',1);
  face('portraits',sel,VW/2,242+Math.sin(frame*.1)*3,128,Math.PI/2);
  for(const [v,s,x] of LANGS){const on=v===lang;g.fillStyle=on?'#ffd257':'#2a1410';g.fillRect(x,316,240,76);g.fillStyle=on?'#b8322a':'#d9bd8b';g.fillRect(x+5,321,230,66);text(s,x+120,344,4,on?'#fff0c4':'#2a1410',1)}
  text(say('Dilini seç'),VW/2,424,1.5,'#2a1410',1);version()}
const version=()=>text('v'+R.version,594,440,1.5,'#7a1c1f',2);      // from shared/rules.json
function title(){
  panel(190,16,260,88);text('İLMEK',VW/2,42,7,'#b8322a',1,true);
  panel(30,122,580,340);const s=M.skins[sel],hx=292,hy=228+Math.sin(frame*.1)*3,pt=t=>{   // the chosen snake hangs over its own back, looking at you
    if(t<16)return[hx,hy-t];if(t<82){const a=(t-16)/42;return[hx-42+42*Math.cos(a),hy-16-42*Math.sin(a)]}
    const x=t-82;return[hx-42-x,hy-58+26*(1-Math.cos(x/62))+Math.sin(x*.05-frame*.13)*4*Math.min(1,x/40)]};
  for(let i=9;i>0;i--){const p=pt(i*24),q=pt(i*24-6),a=Math.atan2(q[1]-p[1],q[0]-p[0]);if(i===9)spr(4,sel,p[0]-Math.cos(a)*34,p[1]-Math.sin(a)*34,64,a);spr(s.pattern[i%s.pattern.length],sel,p[0],p[1],i>6?78-(i-6)*7:78,a)}
  face('portraits',sel,hx,hy+4,136,Math.PI/2);
  say(s.name).split(' ').forEach((n,i)=>text(n,488,150+i*32,i?2:3,i?'#2a1410':'#b8322a',1));
  if(store.best)text(say('Rekor ')+store.best+' cm',488,208,1.5,'#2a1410',1);
  g.fillStyle='#7a1c1f';g.fillRect(400,238,176,44);g.fillStyle=frame%60<42?'#b8322a':'#d0483c';g.fillRect(400,234,176,44);text(say('Başla'),488,246,3,'#fff0c4',1);
  for(let i=0;i<M.skins.length;i++){const x=SX+SW*i+SW/2,on=i===sel;if(on){g.fillStyle='#b8322a';g.fillRect(x-35,312,70,82);g.fillStyle='#ffd257';g.fillRect(x-32,315,64,76)}
    face('faces',i,x,354+(on?Math.sin(frame*.2)*3:0),on?66:54,Math.PI/2,(frame+i*23)%130<5)}
  text(TOUCH?say('Yılanını seç, dokun'):say('Yılanına tıkla, sonra Başla   Esc: Dil'),VW/2,424,1.5,'#2a1410',1);version()}
function gameover(){panel(150,96,340,290);text(over.rec?say('Yeni rekor!'):say('Söküldün'),VW/2,126,4,'#b8322a',1);
  [['Boy',over.best+' cm'],['En iyi sıra',over.rank+(lang==='tr'?'.':'')],['Söküm',over.kills],['İlmek',over.loops],['Rekor',store.best+' cm']].forEach(([a,b],i)=>{text(say(a),184,184+i*27,2);text(''+b,456,184+i*27,2,'#7a1c1f',2)});
  for(const [x,s,c] of [[168,'Tekrar','#b8322a'],[326,'Yılan seç','#2b4a86']]){g.fillStyle='#2a1410';g.fillRect(x,331,146,40);g.fillStyle=c;g.fillRect(x,328,146,40);text(say(s),x+73,341,2,'#fff0c4',1)}
  face('portraits',sel,VW/2,64,118,Math.PI/2)}

// ---- input
const key={},DIRS={'1,0':0,'1,1':128,'0,1':256,'-1,1':384,'-1,0':512,'-1,-1':640,'0,-1':768,'1,-1':896};let stick=-1,tb=0,rank=99,mouse=!TOUCH,mx=VW/2+99,my=VH/2,ax=0,ay=0;
const map={ArrowUp:'u',KeyW:'u',ArrowDown:'d',KeyS:'d',ArrowLeft:'l',KeyA:'l',ArrowRight:'r',KeyD:'r',Space:'a',Enter:'a',Escape:'b',Backspace:'b',KeyP:'p',KeyM:'m'};
function press(k){wake();
  if(k==='m'){muted=!muted;store.muted=muted;save();wake();return}
  if(mode==='title'){if(k==='l'||k==='r'){sel=(sel+(k==='r'?1:M.skins.length-1))%M.skins.length;play('move')}if(k==='a')start();if(k==='b')mode='lang'}
  else if(mode==='lang'){if(k==='l'||k==='u')pick('tr');if(k==='r'||k==='d')pick('en');if(k==='a'){store.lang=lang;save();mode='title';play('ok')}}
  else if(mode==='play'){if(k==='p'||k==='b')mode='pause'}
  else if(mode==='pause'){if(k==='b'){mode='title';newDemo()}else if(k==='p'||k==='a')mode='play'}
  else if(mode==='over'&&over.t>20){if(k==='a')start();if(k==='b'){mode='title';newDemo()}}}
addEventListener('keydown',e=>{const k=map[e.code];if(!k||e.metaKey||e.ctrlKey)return;e.preventDefault();if('udlr'.includes(k)&&mode==='play'){mouse=false;ax=mx;ay=my}if(!key[k]&&!e.repeat){key[k]=1;press(k)}});
addEventListener('keyup',e=>{const k=map[e.code];if(k)key[k]=0});
addEventListener('blur',()=>{for(const k in key)key[k]=0;if(mode==='play')mode='pause'});
const at=e=>{const b=cv.getBoundingClientRect();return[(e.clientX-b.left)*VW/b.width,(e.clientY-b.top)*VH/b.height]};
const st=document.getElementById('stick'),nub=st.firstElementChild,bo=document.getElementById('boost');
const mv=e=>{const b=st.getBoundingClientRect(),x=e.clientX-b.left-66,y=e.clientY-b.top-66,d=Math.hypot(x,y),c=Math.min(1,40/(d||1));nub.style.translate=`${x*c}px ${y*c}px`;
  if(d>12){stick=Math.round(Math.atan2(y,x)*512/Math.PI)&1023}};
st.addEventListener('pointerdown',e=>{st.setPointerCapture(e.pointerId);mv(e);if(sim.demo)press(e.clientX<st.getBoundingClientRect().left+66?'l':'r')});
st.addEventListener('pointermove',e=>{if(e.buttons)mv(e)});st.addEventListener('pointerup',()=>{stick=-1;nub.style.translate='0 0'});
bo.addEventListener('pointerdown',()=>{tb=1;press('a')});for(const n of ['pointerup','pointercancel','pointerleave'])bo.addEventListener(n,()=>tb=0);
document.getElementById('lang').addEventListener('click',()=>{setLang(lang==='tr'?'en':'tr');store.lang=lang;save();cv.focus()});
document.getElementById('pause').addEventListener('click',()=>press('p'));
cv.addEventListener('pointerdown',e=>{cv.focus();const [x,y]=at(e);
  if(mode==='play'){if(e.pointerType==='mouse'){mouse=true;mx=x;my=y;tb=1;cv.setPointerCapture(e.pointerId)}}
  else if(mode==='lang'){wake();const l=langAt(x,y);if(l){pick(l[0]);press('a')}}
  else if(mode==='title'){wake();const i=Math.floor((x-SX)/SW);if(y>300&&y<404&&i>=0&&i<M.skins.length){if(i===sel)start();else{sel=i;play('move')}}else if(x>385&&y>228&&y<290)start()}
  else if(mode==='over'){if(y>322&&y<376&&x>162&&x<478)press(x<320?'a':'b')}
  else press('a')});
for(const n of ['pointerup','pointercancel'])cv.addEventListener(n,()=>tb=0);
cv.addEventListener('contextmenu',e=>e.preventDefault());                       // the right button boosts too
// the snake heads for the mouse, also when it leaves the canvas; arrow keys take over until the mouse really moves again
addEventListener('pointermove',e=>{if(e.pointerType!=='mouse')return;[mx,my]=at(e);if(!mouse&&!(key.u||key.d||key.l||key.r)&&Math.hypot(mx-ax,my-ay)>12)mouse=true;
  const hot=mode==='lang'?langAt(mx,my):mode==='title'?my>300&&my<404&&mx>SX&&mx<SX+SW*M.skins.length||mx>385&&mx<590&&my>228&&my<290:mode==='over'?my>322&&my<376&&mx>162&&mx<478:mode==='pause';cv.style.cursor=mode==='play'?'crosshair':hot?'pointer':'default'});
const aim=p=>{const x=mx+view[0]-p.x/U,y=my+view[1]-p.y/U;return Math.hypot(x,y)<14?-1:Math.round(Math.atan2(y,x)*512/Math.PI)&1023};

function tick(){frame++;
  if(mode==='pause')return;
  const p=sim.snakes[0],x=(key.r?1:0)-(key.l?1:0),y=(key.d?1:0)-(key.u?1:0);
  sim.step(mode==='play'?(stick>=0?stick:DIRS[x+','+y]??(mouse?aim(p):-1)):-1,mode==='play'&&(key.a||tb)?1:0);
  if(mode==='play'){if(p.boost&&!was)play('boost',.8);was=p.boost}
  for(const s of shown)if(s.alive&&s.boost&&frame%2===0){const q=frame%4?1:-1,a=s.h*Math.PI/512;fx.push({k:'puff',x:s.nx[2]/U-Math.sin(a)*s.r*q,y:s.ny[2]/U+Math.cos(a)*s.r*q,t:0,d:14})}
  if(frame%10===0||!lb.length)lb=sim.ranking();
  if(mode==='play'&&p.alive&&sim.tick>30)rank=Math.min(rank,sim.ranking().indexOf(p)+1);
  if(mode==='play'&&p.alive&&lb[0]){const k=lb[0];if(k===p){if(!reign&&sim.tick>150){reign=1;play('record',.7);toast={t:80,s:say('Artık kral sensin!')}}}else{if(k.mass>p.mass+15)reign=0;if(sim.tick===200&&!toast)toast={t:110,s:say('Ok, kralı gösteriyor')}}}
  const cx=cam.x,cy=cam.y;
  for(const e of sim.ev){const me=e[1]===0&&!sim.demo;
    if(e[0]==='eat'||e[0]==='pull')fx.push({k:'pull',id:e[1],x:e[2][0]/U,y:e[2][1]/U,v:e[2][2],c:e[2][3],t:0,d:e[0]==='eat'?4:11});
    if(e[0]==='eat'&&me)e[2][2]===4?play('button'):play('eat'+(eatN++%3),.8);
    if(e[0]==='loop'){fx.push({k:'loop',P:e[4].map((v,i)=>[v/U,e[5][i]/U]),t:0,d:18});if(me){const s=sim.snakes[0];fx.push({k:'num',s:'+'+e[3],x:s.x/U,y:s.y/U-s.r*2.6-14,t:0,d:32});play('loop')}}
    if(e[0]==='die'){fx.push({k:'die',x:e[3]/U,y:e[4]/U,c:e[1],t:0,d:16});
      if(me){play('die');const rec=p.best>(store.best||0);if(rec)store.best=p.best;save();over={best:p.best,kills:p.kills,loops:p.loops,rank,rec,t:0};rank=99;mode='over';if(rec)setTimeout(()=>play('record'),700)}
      else if(e[2]===0&&!sim.demo){play('cut');toast=e[5]?{t:90,s:say('Kralı söktün, ipleri topla!')}:{t:60,s:say(sim.snakes[e[1]].name)+say(' söküldü')}}
      else if(Math.abs(e[3]/U-cx)<400&&Math.abs(e[4]/U-cy)<300&&mode==='play')play('cut',.3)}}
  fx=fx.filter(e=>++e.t<e.d);if(fx.length>200)fx.splice(0,fx.length-200);
  if(toast&&--toast.t<=0)toast=null;if(over)over.t++}
function draw(al){drawWorld(mode==='pause'?1:al);
  if(mode==='play'||mode==='pause')hud();
  if(mode==='lang')langMenu();if(mode==='title')title();if(mode==='over'&&over.t>14)gameover();
  if(mode==='pause'){panel(180,170,280,120);text(say('Mola'),VW/2,196,4,'#b8322a',1);text(TOUCH?say('Dokun: Devam'):say('Tıkla: Devam  Esc: Çık'),VW/2,246,2,'#2a1410',1)}}
let last=performance.now(),acc=0;
(function loop(now){acc+=Math.min(200,now-last);last=now;const s=1000/R.hz;while(acc>=s){tick();acc-=s}draw(acc/s);requestAnimationFrame(loop)})(last);
cv.focus();
window.__ilmek={get sim(){return sim},get mode(){return mode},get lang(){return lang},tick,draw,press,key,start,setSel:v=>sel=v,get mouse(){return mouse},get arrow(){return arrow},get view(){return view}};
})();
