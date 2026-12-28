// A clumsy newcomer: eight directions, looks a short way ahead, reacts a third of a second late, never cuts anyone off.
const fs=require('fs');
module.exports=(dir,rounds=80,patch={},from=1)=>{const R={...JSON.parse(fs.readFileSync(dir+'/shared/rules.json')),...patch};
  const Sim=require(dir+'/web/sim.js')(R,JSON.parse(fs.readFileSync(dir+'/shared/trig.json'))),ages=[],best=[],why={kenar:0,govde:0,kafa:0};
  for(let seed=from;seed<from+rounds;seed++){const s=new Sim(seed*7919,seed%8),p=s.snakes[0];let want=p.h;
    for(let t=0;t<5400&&p.alive;t++){
      if(t%10===0){let top=-1e9;for(let a=0;a<1024;a+=128){const turn=Math.abs(((a-p.h+512)&1023)-512);if(turn>300)continue;
          let run=0;while(run<4&&!s.blocked(p,a,30*(run+1)))run++;let f=0;
          for(let j=-1;j<2;j++)for(let i=-1;i<2;i++)for(const o of s.grid.get((Math.floor(p.y/32768)+j)*64+Math.floor(p.x/32768)+i)||[]){const x=o[0]-p.x,y=o[1]-p.y,d=Math.hypot(x,y)/256;if((x*Math.cos(a*Math.PI/512)+y*Math.sin(a*Math.PI/512))/256>d*.8)f+=100/(d+40)}
          const q=run*8+f*2-turn/60;if(q>top){top=q;want=a}}}
      s.step(want,0);
      for(const e of s.ev)if(e[0]==='die'&&e[1]===0)why[e[2]<0?'kenar':s.snakes[e[2]].alive?'govde':'kafa']++}
    ages.push(s.tick/30);best.push(p.best)}
  ages.sort((a,b)=>a-b);best.sort((a,b)=>a-b);const n=ages.length;
  return{median:ages[n>>1],early:ages.filter(a=>a<10).length/n,boy:best[n>>1],why,first:ages.filter(a=>a<10).map(a=>+a.toFixed(1))}};
if(require.main===module){const r=module.exports(__dirname+'/..');console.log(`  acemi oyuncu (80 tur): ortanca ${r.median.toFixed(0)} sn, ilk 10 sn'de elenen %${Math.round(r.early*100)}, ortanca boy ${r.boy} cm`);
  if(r.early>.15||r.median<35)          // 80 rounds: the early share wobbles by about 3 points
    {console.log('  HATA yeni baslayan icin fazla zor');process.exit(1)}console.log('  ok   yeni baslayan oyuna tutunabiliyor')}
