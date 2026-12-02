const {World}=require('./world-model.js');const assert=require('assert');
let s=1;const rng=()=>(s=(s*16807)%2147483647)/2147483647;const w=new World({rng});
for(let i=0;i<60;i++)w.tick(1/60);assert(w.out.winP>0&&w.out.winP<1);
const p0=w.out.winP,shoot0=w.node('shoot').v,g0=w.node('goalie').v;
w.drag('shoot',.3);w.tick(1/60);assert(w.node('shoot').v>shoot0,'drag moves');assert(w.node('goalie').v!==g0,'coupling propagates');
const wsg=w.W[w.idx('shoot')][w.idx('goalie')];
for(let i=0;i<20;i++){w.drag('shoot',.03);w.drag('pp',.03);w.tick(1/60)}assert(w.W[w.idx('shoot')][w.idx('pp')]>.3,'hebbian strengthens');
let hap=0;w.onHaptic=h=>hap=h;w.shake(1);w.tick(1/60);assert(hap===1);
w.longpress('def');w.tick(1/60);assert(w.node('def').pin);const dv=w.node('def').v;w.drag('def',.3);w.tick(1/60);assert(w.node('def').v===dv,'pinned');
w.setTilt(30,-30);for(let i=0;i<30;i++)w.tick(1/60);assert(w.out.winP!==p0);
// persistence roundtrip
const j=w.exportJSON();const w2=new World({rng});w2.importJSON(j);w2.nodes.forEach((n,i)=>assert(Math.abs(n.v-w.nodes[i].v)<1e-3));assert.strictEqual(Object.keys(w2.jars).length,Object.keys(w.jars).length);
// consolidation
const n0=w.nodes.length;w.node('sal_a').v=.5;w.node('sal_b').v=.52;w.node('damp_a').v=.4;w.node('damp_b').v=.42;
const r=w.consolidate();console.log('merged',r.merged.map(m=>m.kept+'<-'+m.folded),'nodes',n0,'->',w.nodes.length);
assert(w.nodes.length<n0);assert(w.idx('sal_b')>=0,'alias resolves');assert(w.W.length===w.nodes.length&&w.W.every(x=>x.length===w.nodes.length));
w.tick(1/60);assert(w.undo());assert(w.nodes.length===n0);w.tick(1/60);
assert(JSON.parse(w.exportConsolidationLog()));console.log('core tests passed');
