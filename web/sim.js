// ILMEK simulation. Integer only; mirrors device/ilmek/sim.py line by line.
function makeSim(R,COS){
const SIN=COS.map((_,i)=>COS[(i-256)&1023]),U=R.unit,W=R.w*U,H=R.h*U,GAP=R.gap,FC=R.foodCell*U,OC=R.occCell*U;
const {abs,min,max,floor}=Math,div=(a,b)=>floor(a/b),isqrt=x=>floor(Math.sqrt(x));
const nodesFor=m=>min(R.nodeMax,R.nodeBase+isqrt(m*R.nodeK)),radiusFor=m=>min(R.rMax,R.rBase+div(isqrt(m)*R.rStep,100));
function inside(X,Y,px,py){let r=false,j=X.length-1;
  for(let i=0;i<X.length;i++){const yi=Y[i],yj=Y[j];
    if((yi>py)!==(yj>py)){const a=(X[j]-X[i])*(py-yi),b=(px-X[i])*(yj-yi);if(yj>yi?b<a:b>a)r=!r}
    j=i}
  return r}
class Sim{
  constructor(seed=1,skin=0,demo=false){
    this.rng=Number((BigInt(seed)*2654435761n+1n)&0xffffffffn)||1;
    this.tick=0;this.demo=demo;this.grid=new Map;this.nfood=0;this.occ=new Map;this.ev=[];this.snakes=[];
    for(let i=0;i<=R.bots;i++){
      const s={id:i,skin:i?(skin+1+(i-1)%(R.skins-1))%R.skins:skin%R.skins,aggr:i%3,name:i===0&&!demo?'Sen':R.names[(i-1+R.names.length)%R.names.length],kills:0,loops:0};
      this.snakes.push(s);this.spawn(s)}
    while(this.nfood<R.food)this.scatter();
    this.occupy()}
  rnd(n){let x=this.rng;x=(x^(x<<13))>>>0;x=(x^(x>>>17))>>>0;x=(x^(x<<5))>>>0;this.rng=x;return x%n}
  addFood(x,y,v,c){x=max(8*U,min(W-8*U,x));y=max(8*U,min(H-8*U,y));
    const k=div(y,FC)*64+div(x,FC);let L=this.grid.get(k);if(!L)this.grid.set(k,L=[]);L.push([x,y,v,c]);this.nfood++}
  scatter(){const x=this.rnd(W),y=this.rnd(H),k=this.rnd(12),c=this.rnd(8);this.addFood(x,y,k===0?4:1,c)}
  spawn(s){let x,y;
    const N=s.id||this.demo?4:R.clear;                       // the player starts in a wider clearing
    for(let q=0;q<24;q++){x=200*U+this.rnd(W-400*U);y=200*U+this.rnd(H-400*U);
      const cx=div(x,OC),cy=div(y,OC);let hit=false;
      for(let j=-N;j<=N&&!hit;j++)for(let i=-N;i<=N;i++)if(this.occ.has((cy+j)*128+cx+i)){hit=true;break}
      if(!hit)break}
    s.alive=true;s.dead=0;s.x=x;s.y=y;s.h=s.want=this.rnd(8)*128;
    s.mass=R.startMass+(s.id||this.demo?this.rnd(60):0);
    s.best=s.mass;s.grow=0;s.boost=0;s.force=0;s.timer=0;s.cool=0;s.hunt=0;s.tx=div(W,2);s.ty=div(H,2);s.tick0=this.tick;
    const c=COS[s.h],q=SIN[s.h],k=nodesFor(s.mass)*GAP;s.px=[];s.py=[];
    for(let i=k;i>=0;i--){s.px.push(x-c*i);s.py.push(y-q*i)}
    this.body(s)}
  body(s){s.n=nodesFor(s.mass);s.r=div(radiusFor(s.mass)*(100+s.grow),100);
    const keep=s.n*GAP+1;if(s.px.length>keep+64){s.px.splice(0,s.px.length-keep);s.py.splice(0,s.py.length-keep)}
    const nx=[],ny=[];let a=Infinity,b=Infinity,c=-Infinity,d=-Infinity;
    for(let i=s.px.length-1;i>=0&&nx.length<s.n;i-=GAP){const x=s.px[i],y=s.py[i];nx.push(x);ny.push(y);a=min(a,x);b=min(b,y);c=max(c,x);d=max(d,y)}
    s.nx=nx;s.ny=ny;s.box=[a,b,c,d]}
  kill(s,by){const king=this.ranking()[0]===s;s.alive=false;s.dead=this.tick;s.boost=0;
    const n=s.nx.length,total=div(s.mass*(king?R.kingPct:R.dropPct),100),k=min(n,max(1,div(total,2))),v=max(1,div(total,k));
    for(let i=0;i<k;i++){const j=div(i*n,k),x=s.nx[j]+(this.rnd(13)-6)*U,y=s.ny[j]+(this.rnd(13)-6)*U;this.addFood(x,y,v,s.skin)}
    if(by)by.kills++;
    this.ev.push(['die',s.id,by?by.id:-1,s.x,s.y,king])}
  occupy(){const o=new Map;
    for(const s of this.snakes)if(s.alive){const b=1<<s.id;
      for(let i=0;i<s.nx.length;i++){const c=div(s.ny[i],OC)*128+div(s.nx[i],OC);o.set(c,(o.get(c)||0)|b)}
      const m=(s.r-R.fatFrom)*U;                               // a thick body also fills the cells beside its middle line
      if(m>0)for(let i=0;i<s.nx.length;i+=2)for(const [i1,j1] of [[-m,-m],[m,-m],[-m,m],[m,m]]){const c=div(s.ny[i]+j1,OC)*128+div(s.nx[i]+i1,OC);o.set(c,(o.get(c)||0)|b)}
      for(const k of s.boost?[8,16,24,32,40,48]:[8,16,24]){const c=div(s.y+SIN[s.h]*k,OC)*128+div(s.x+COS[s.h]*k,OC);o.set(c,(o.get(c)||0)|b)}}
    this.occ=o}
  blocked(s,h,d){h&=1023;const x=s.x+((COS[h]*d)>>2),y=s.y+((SIN[h]*d)>>2),m=24*U;
    if(x<m||y<m||x>W-m||y>H-m)return 1;
    return (this.occ.get(div(y,OC)*128+div(x,OC))||0)&~(1<<s.id)?1:0}
  think(s){const look=80+s.r*2,B=(h,d)=>this.blocked(s,h,d);
    if(B(s.h,look)||B(s.h,div(look,2))||B(s.h,div(look,4))||B(s.h-60,div(look,2))||B(s.h+60,div(look,2))||B(s.h-128,div(look*2,5))||B(s.h+128,div(look*2,5))){
      let top=-1,pick=0;
      for(const a of s.id&1?[0,-80,80,-160,160,-256,256,-360,360]:[0,80,-80,160,-160,256,-256,360,-360]){
        let run=0;while(run<8&&!B(s.h+a,div(look*(run+1),4)))run++;
        run-=B(s.h+a-50,div(look,2))+B(s.h+a+50,div(look,2));      // room for the shoulders
        run=run*4-div(abs(a),80)+(a*s.force>0?2:0);
        if(run>top){top=run;pick=a}}
      s.force=pick<0?-1:pick>0?1:0;s.boost=0;
      if(s.force===0){s.tx=s.x+COS[s.h]*90;s.ty=s.y+SIN[s.h]*90}
      return}
    s.force=0;s.boost=0;
    if(s.hunt>0)s.hunt--;else if(s.aggr&&s.mass>=R.startMass&&this.rnd(90)<s.aggr*2)s.hunt=12+s.aggr*8;
    if(s.hunt>0){let best=380*U,t=null;                         // cut in front of the nearest grown rival
      for(const o of this.snakes)if(o!==s&&o.alive&&o.mass>=R.huntMin){const d=abs(o.x-s.x)+abs(o.y-s.y);if(d<best){best=d;t=o}}
      if(t){const k=18+min(22,div(best,14*U));s.tx=t.x+COS[t.h]*k;s.ty=t.y+SIN[t.h]*k;s.boost=s.mass>40&&best>90*U?1:0;return}}
    const cx=div(s.x,FC),cy=div(s.y,FC);let best=null,rich=0;
    for(let j=cy-2;j<cy+3;j++)for(let i=cx-2;i<cx+3;i++){const L=this.grid.get(j*64+i)||[];let sum=0;for(const f of L)sum+=f[2];for(const f of L){
      const dx=f[0]-s.x,dy=f[1]-s.y;let q=min(f[2],6)*24*U+min(sum,40)*6*U-abs(dx)-abs(dy);
      if(COS[s.h]*dx+SIN[s.h]*dy<0)q-=120*U;
      if(best===null||q>best){best=q;rich=sum;s.tx=f[0];s.ty=f[1]}}}
    if(rich>=20&&s.mass>40&&abs(s.tx-s.x)+abs(s.ty-s.y)>100*U)s.boost=1;   // race to a big spill
    if(best===null){s.timer--;
      if(s.timer<=0||abs(s.tx-s.x)+abs(s.ty-s.y)<80*U){s.timer=60;s.tx=150*U+this.rnd(W-300*U);s.ty=150*U+this.rnd(H-300*U)}}}
  advance(s,auto){const rate=R.turnBase-div(s.r-R.rBase,2);let d;
    if(auto){if(s.force)d=s.force*rate;else{
      const dx=s.tx-s.x,dy=s.ty-s.y,c=COS[s.h],q=SIN[s.h],cr=c*dy-q*dx,dt=c*dx+q*dy;
      d=dt>0&&abs(cr)*8<dt?0:cr>=0?rate:-rate}}
    else{d=((s.want-s.h+512)&1023)-512;d=max(-rate,min(rate,d))}
    s.h=(s.h+d)&1023;s.x+=COS[s.h];s.y+=SIN[s.h];s.px.push(s.x);s.py.push(s.y)}
  eat(s){const e=(s.r+R.eatPad)*U,x=s.x,y=s.y;
    for(let j=div(y-e,FC);j<=div(y+e,FC);j++)for(let i=div(x-e,FC);i<=div(x+e,FC);i++){
      const L=this.grid.get(j*64+i);if(!L||!L.length)continue;
      const keep=[];for(const f of L)if(abs(f[0]-x)<e&&abs(f[1]-y)<e){s.mass+=f[2];this.nfood--;this.ev.push(['eat',s.id,f])}else keep.push(f);
      if(keep.length!==L.length)this.grid.set(j*64+i,keep)}}
  loop(s){const rr=s.r*U,X=s.nx,Y=s.ny,x=s.x,y=s.y;let k=R.loopMin;
    for(;k<X.length;k++)if(abs(X[k]-x)<rr&&abs(Y[k]-y)<rr)break;
    if(k>=X.length)return;
    const PX=X.slice(0,k+1),PY=Y.slice(0,k+1),x0=min(...PX),x1=max(...PX),y0=min(...PY),y1=max(...PY);
    if(x1-x0<R.loopSize*U||y1-y0<R.loopSize*U){s.cool=6;return}
    let got=0,cnt=0;
    for(let j=div(y0,FC);j<=div(y1,FC);j++)for(let i=div(x0,FC);i<=div(x1,FC);i++){
      const L=this.grid.get(j*64+i);if(!L||!L.length)continue;
      const keep=[];for(const f of L)if(inside(PX,PY,f[0],f[1])){got+=f[2]*R.loopMul;cnt++;this.nfood--;this.ev.push(['pull',s.id,f])}else keep.push(f);
      this.grid.set(j*64+i,keep)}
    s.cool=R.loopCool;
    if(cnt){s.mass+=got;s.loops++;this.ev.push(['loop',s.id,cnt,got,PX,PY])}}
  step(want=-1,boost=0){this.tick++;this.ev=[];const t=this.tick;
    if(t%2===0)this.occupy();
    const p=this.snakes[0];if(!this.demo){if(want>=0)p.want=want;p.boost=boost}
    let king=null;for(const s of this.snakes)if(s.alive&&(!king||s.mass>king.mass))king=s;
    for(const s of this.snakes){
      if(!s.alive){if((s.id||this.demo)&&t-s.dead>R.respawn){s.kills=0;this.spawn(s)}continue}
      const auto=s.id>0||this.demo;
      if(auto&&(t+s.id)%2===0)this.think(s);
      this.advance(s,auto);
      if(s.boost&&s.mass>R.minBoost){this.advance(s,auto);
        if(t%R.boostEvery===0){s.mass--;this.addFood(s.nx[s.nx.length-1],s.ny[s.ny.length-1],1,s.skin)}}
      else if(s.boost)s.boost=0;
      this.eat(s);
      if(s.cool>0)s.cool--;else if((t+s.id)%2===0)this.loop(s);
      if(t%R.growTicks===0)s.grow=s===king?min(R.kingGrow,s.grow+1):max(0,s.grow-1);      // the king swells, a fallen king shrinks back
      this.body(s);if(s.mass>s.best)s.best=s.mass}
    const dead=[];
    for(const s of this.snakes){if(!s.alive)continue;
      const x=s.x,y=s.y,e=div(s.r*U*6,10);
      if(x<e||y<e||x>W-e||y>H-e){dead.push([s,null]);continue}
      for(const o of this.snakes){if(o===s||!o.alive||t-o.tick0<R.shield||t-s.tick0<R.shield)continue;
        const q=e+o.r*U,b=o.box;if(x<b[0]-q||y<b[1]-q||x>b[2]+q||y>b[3]+q)continue;
        let hit=-1;for(let k=0;k<o.nx.length;k++){const dx=o.nx[k]-x,dy=o.ny[k]-y;if(dx*dx+dy*dy<q*q){hit=k;break}}
        if(hit<0||(hit<2&&s.mass>o.mass))continue;
        dead.push([s,o]);break}}
    for(const [s,o] of dead)this.kill(s,o);
    for(let i=0;i<2;i++)if(this.nfood<R.food)this.scatter()}
  ranking(){return this.snakes.filter(s=>s.alive).sort((a,b)=>b.mass-a.mass||a.id-b.id)}
  digest(){let h=2166136261;const add=v=>{h=Math.imul(h^(v|0),16777619)>>>0};
    add(this.tick);add(this.rng);add(this.nfood);
    for(const s of this.snakes)for(const v of [s.alive?1:0,s.x,s.y,s.h,s.mass,s.kills,s.loops,s.r,s.grow,s.px.length])add(v);
    return h}
}
Sim.SIN=SIN;return Sim}
if(typeof module!=='undefined')module.exports=makeSim;
