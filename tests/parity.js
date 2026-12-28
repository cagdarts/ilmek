const fs=require('fs'),p=__dirname+'/../';
const Sim=require(p+'web/sim.js')(JSON.parse(fs.readFileSync(p+'shared/rules.json')),JSON.parse(fs.readFileSync(p+'shared/trig.json')));
for(const seed of [1,7,42,2026]){const s=new Sim(seed,seed%8);let k=seed;
  for(let t=0;t<5400;t++){if(t%17===0)k=Number((BigInt(k)*1103515245n+12345n)%2147483648n);
    s.step((k>>8)%8*128,(k>>12)%5===0?1:0);
    if(!s.snakes[0].alive&&t%200===0)s.spawn(s.snakes[0]);
    if(t%60===59)console.log(seed,t,s.digest(),s.nfood)}}
