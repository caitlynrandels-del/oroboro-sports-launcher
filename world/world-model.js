/* WORLD_MODEL runtime. Pure JS, no deps. Speculative modeling only.
 * input: physical_interaction | output: environmental_response | observer: user
 * state: continuous | relationships: dynamic | memory: persistent
 * MIT. Concepts from caitlynrandels-del repos (see ALIGNMENT.md). */
(function(root){'use strict';
var WORLD_MODEL={input:'physical_interaction',output:'environmental_response',observer:'user',state:'continuous',relationships:'dynamic',memory:'persistent'};
var SEED=[ // id,label,role,src,value(0..1),rest
['pace','Pace','tempo','SimulationEngine',.5],['tempo','Tempo','tempo','State-Engine-Interface',.52],
['shoot','Shooting','offense','oroboro-skeletal',.5],['def','Defense','defense','oroboro-skeletal',.5],
['goalie','Goalie','goalie','sky-ari-ai',.5],['pp','Power play','special','ORB',.5],
['fatigue','Fatigue','load','AegisMesh',.3],['home','Home edge','home','oroboro-launcher',.55],
['sal_a','Salience (Oasis)','salience','Oroboro',.5],['sal_b','Salience gate','salience','sky-ari-ai',.5],
['damp_a','Relay damper','damper','oroboro-relay',.4],['damp_b','Damper','damper','oroboro-skeletal',.42],
['luck','Luck','luck','Paradox-Engine-via-Oroboro',.5],['momentum','Momentum','momentum','BROADWAY-PROJECTION-MASTER',.5]];
var STAGES=['isolate','reduce','process','reconcile','recombine'];
function clamp(x,a,b){return x<a?a:x>b?b:x}
function World(opts){opts=opts||{};this.rng=opts.rng||Math.random;this.reset();}
var P=World.prototype;
P.reset=function(){
  this.nodes=SEED.map(function(s){return{id:s[0],label:s[1],role:s[2],src:[s[3]],v:s[4],rest:s[4],pin:false,alias:[]}});
  var n=this.nodes.length;this.W=[];for(var i=0;i<n;i++){this.W.push(new Array(n).fill(0))}
  var s=this;function c(a,b,w){var i=s.idx(a),j=s.idx(b);s.W[i][j]=w;s.W[j][i]=w}
  c('pace','fatigue',.4);c('pace','shoot',.3);c('shoot','goalie',-.2);c('def','shoot',-.25);c('fatigue','def',-.2);
  c('momentum','shoot',.3);c('luck','momentum',.3);c('home','momentum',.2);c('pp','shoot',.3);c('sal_a','momentum',.2);
  c('tempo','pace',.5);c('sal_a','sal_b',.5);c('damp_a','damp_b',.5);
  this.jars={};this.bookmarks=[];this.history=[];this.pending=[];this.consolidations=[];this.undoStack=[];
  this.t=0;this.tick_n=0;this.stage='idle';this.tilt={x:0,y:0};this.score={h:0,a:0};this.out={};this.lastTouch={};
  this.puck={x:.5,y:.5,vx:.2,vy:.1};this.sk=[];for(i=0;i<10;i++)this.sk.push({x:this.rng(),y:this.rng(),vx:0,vy:0,team:i%2});
  this.recombine();
};
P.idx=function(id){for(var i=0;i<this.nodes.length;i++)if(this.nodes[i].id===id||this.nodes[i].alias.indexOf(id)>=0)return i;return -1};
P.node=function(id){return this.nodes[this.idx(id)]};
/* ---- INPUT: physical interaction events, queued for the next tick ---- */
P.input=function(ev){this.pending.push(ev);this.history.push({t:this.t,k:ev.type,id:ev.id||null,d:ev.d||0});if(this.history.length>500)this.history.shift();return this};
P.drag=function(id,d){return this.input({type:'drag',id:id,d:d})};
P.setTilt=function(beta,gamma){this.tilt={x:clamp((gamma||0)/45,-1,1),y:clamp((beta||0)/45,-1,1)};return this};
P.shake=function(mag){return this.input({type:'shake',d:mag==null?1:mag})};
P.longpress=function(id){return this.input({type:'longpress',id:id})};
/* ---- CONTINUOUS STATE: one Oroboro pipeline pass per tick ---- */
P.tick=function(dt){dt=dt||1/60;var r={}, s=this;
  this.stage='isolate';var evs=this.pending;this.pending=[];                       // Isolate: take this frame's inputs only
  this.stage='reduce';var delta={},hap=0,jolt=0,touched=[];                          // Reduce: collapse to per-node deltas
  evs.forEach(function(e){if(e.type==='drag'){delta[e.id]=(delta[e.id]||0)+e.d;hap=Math.max(hap,Math.abs(e.d))}
    else if(e.type==='shake')jolt+=e.d;else if(e.type==='longpress'){var n=s.node(e.id);if(n){n.pin=!n.pin;s.bookmark((n.pin?'pin ':'unpin ')+n.id);hap=Math.max(hap,.8)}}});
  this.stage='process';                                                               // Process: apply + propagate through coupling W
  Object.keys(delta).forEach(function(id){var i=s.idx(id);if(i<0)return;var n=s.nodes[i];if(n.pin)return;var d=delta[id];n.v=clamp(n.v+d,0,1);touched.push(i);
    for(var j=0;j<s.nodes.length;j++)if(j!==i&&!s.nodes[j].pin&&s.W[i][j]){var m=s.nodes[j];m.v=clamp(m.v+d*s.W[i][j]*s.sal(i),0,1)}});
  if(jolt){var l=this.node('luck');if(l&&!l.pin)l.v=clamp(l.v+(this.rng()-.5)*.4*jolt,0,1);this.puck.vx+=(this.rng()-.5)*jolt;this.puck.vy+=(this.rng()-.5)*jolt;hap=Math.max(hap,1)}
  this.stage='reconcile';                                                             // Reconcile: damper + relax to rest, Hebbian relationship update
  var dmp=clamp((this.node('damp_a')?this.node('damp_a').v:.4),.05,.95);
  this.nodes.forEach(function(n,i){if(n.pin)return;n.v+=(n.rest-n.v)*(1-Math.exp(-dt*(.15+dmp*.6)))});
  this.learn(touched,delta);
  this.stage='recombine';this.recombine(dt);this.t+=dt;this.tick_n++;this.stage='idle';  // Recombine: derive environment response
  if(hap&&this.onHaptic)this.onHaptic(hap);return this.out};
P.sal=function(i){var a=this.nodeBy('salience');return .5+(a?a.v:.5)};               // Oasis-style gate: salience scales coupling
P.nodeBy=function(role){for(var i=0;i<this.nodes.length;i++)if(this.nodes[i].role===role)return this.nodes[i]};
/* dynamic relationships: nodes dragged together strengthen their coupling (Hebbian), weak ones fade */
P.learn=function(touched,delta){var ids=Object.keys(delta),lr=.15;
  for(var a=0;a<ids.length;a++)for(var b=a+1;b<ids.length;b++){var i=this.idx(ids[a]),j=this.idx(ids[b]);if(i<0||j<0||i===j)continue;
    var w=this.W[i][j]+lr*Math.sign(delta[ids[a]]*delta[ids[b]])*Math.min(1,Math.abs(delta[ids[a]]*delta[ids[b]])*50);w=clamp(w,-1,1);this.W[i][j]=this.W[j][i]=w}
  if(touched.length){var key=touched.map(function(i){return this.nodes[i].role}.bind(this)).sort().join('+')+':'+(this.out.winP>.5?'fav':'dog');
    var j=this.jars[key]||(this.jars[key]={n:0,sum:0,tags:touched.map(function(i){return this.nodes[i].role}.bind(this))});j.n++;j.sum+=this.out.winP||0}};
P.get=function(role,avg){var s=0,c=0;this.nodes.forEach(function(n){if(n.role===role){s+=n.v;c++}});return c?s/c:.5};
P.model=function(){ // pure function of nodes -> game expectations (speculative hockey goal model)
  var g=this,pace=g.get('tempo'),off=g.get('offense'),def=g.get('defense'),gk=g.get('goalie'),pp=g.get('special'),fat=g.get('load'),home=g.get('home'),mom=g.get('momentum'),luck=g.get('luck');
  var base=2.9*(.7+.6*pace);
  var xh=base*(.6+.8*off)*(1.15-.5*def)*(1.12-.45*gk)*(1+.2*(pp-.5))*(1-.25*(fat-.3))*(1+.1*(home-.5)+.1*(mom-.5));
  var xa=base*(.6+.8*(1-off*.6))*(1.15-.5*(1-def*.5))*(1.12-.45*(1-gk*.5))*(1+.15*(fat-.3));
  var sp=.5+(luck-.5)*.6;return{xh:xh,xa:xa,spread:sp}};
function pois(l,k){var p=Math.exp(-l);for(var i=1;i<=k;i++)p*=l/i;return p}
P.winProb=function(xh,xa){var w=0,t=0;for(var h=0;h<=10;h++)for(var a=0;a<=10;a++){var p=pois(xh,h)*pois(xa,a);if(h>a)w+=p;else if(h===a)t+=p}return w+t*(xh/(xh+xa))};
P.recombine=function(dt){dt=dt||1/60;var m=this.model(),wp=this.winProb(m.xh,m.xa);
  var minutes=[],pw=[];for(var q=0;q<=60;q+=5){var f=q/60;pw.push(this.winProb(m.xh*Math.max(.02,1-f)+ (m.xh*f),m.xa*Math.max(.02,1-f)+(m.xa*f)))}
  var proj=[],ptsPer=wp*2+ (1-wp)*.2;for(var g=0;g<=82;g+=2)proj.push(ptsPer*g);
  var sh=this.nodeBy('offense').v;this.out={xh:m.xh,xa:m.xa,winP:wp,series:pw,proj:proj,score:this.score,
    energy:Math.abs(this.puck.vx)+Math.abs(this.puck.vy)};
  // rink environment: puck + skaters respond to tilt, shake, and node state continuously
  var p=this.puck;p.vx+=this.tilt.x*.9*dt+ (this.rng()-.5)*.02*m.spread;p.vy+=this.tilt.y*.9*dt;p.vx*=1-dt*.8;p.vy*=1-dt*.8;p.x+=p.vx*dt*(.5+this.get('tempo'));p.y+=p.vy*dt*(.5+this.get('tempo'));
  if(p.x<0.02||p.x>.98){p.vx*=-1;p.x=clamp(p.x,.02,.98)}if(p.y<.04||p.y>.96){p.vy*=-1;p.y=clamp(p.y,.04,.96)}
  var self=this;this.sk.forEach(function(s){s.vx+=(p.x-s.x)*.6*dt*(.4+self.get('offense'))+(self.rng()-.5)*.05*dt;s.vy+=(p.y-s.y)*.6*dt+(self.rng()-.5)*.05*dt;s.vx*=.97;s.vy*=.97;s.x=clamp(s.x+s.vx*dt,0,1);s.y=clamp(s.y+s.vy*dt,0,1)});
  if(this.rng()<dt*.12*(m.xh+m.xa)/6){var inL=p.x<.1,inR=p.x>.9;if(inL&&this.rng()<.5){this.score.a++}if(inR&&this.rng()<.5){this.score.h++}}
};
/* ---- MEMORY: persistent ---- */
P.snapshot=function(){return{v:2,world_model:WORLD_MODEL,nodes:this.nodes.map(function(n){return{id:n.id,label:n.label,role:n.role,src:n.src,v:+n.v.toFixed(4),rest:+n.rest.toFixed(4),pin:n.pin,alias:n.alias}}),
  W:this.W.map(function(r){return r.map(function(x){return +x.toFixed(4)})}),jars:this.jars,bookmarks:this.bookmarks,history:this.history.slice(-200),consolidations:this.consolidations,undo:this.undoStack.slice(-5),t:this.t}};
P.restore=function(d){if(!d||!d.nodes||!d.W)throw new Error('bad snapshot');var n=d.nodes.length;
  if(d.W.length!==n)throw new Error('bad matrix');
  this.nodes=d.nodes.map(function(x){return{id:x.id,label:x.label,role:x.role,src:x.src||[],v:x.v,rest:x.rest==null?x.v:x.rest,pin:!!x.pin,alias:x.alias||[]}});
  this.W=d.W;this.jars=d.jars||{};this.bookmarks=d.bookmarks||[];this.history=d.history||[];this.consolidations=d.consolidations||[];this.undoStack=d.undo||[];this.t=d.t||0;this.recombine();return this};
P.exportJSON=function(){return JSON.stringify(this.snapshot())};
P.importJSON=function(s){return this.restore(JSON.parse(s))};
P.bookmark=function(label){var b={label:label||'bookmark',t:+this.t.toFixed(2),values:this.nodes.map(function(n){return +n.v.toFixed(3)}),ids:this.nodes.map(function(n){return n.id}),winP:this.out.winP};this.bookmarks.push(b);if(this.bookmarks.length>50)this.bookmarks.shift();return b};
P.recall=function(i){var b=this.bookmarks[i];if(!b)return false;var s=this;b.ids.forEach(function(id,k){var n=s.node(id);if(n)n.v=b.values[k]});this.recombine();return true};
/* store: IndexedDB with localStorage fallback */
function Store(name){this.name=name||'world-model-v1'}
Store.prototype.save=function(obj){var s=JSON.stringify(obj),n=this.name;try{root.localStorage&&root.localStorage.setItem(n,s)}catch(e){}
  return new Promise(function(res){try{var rq=root.indexedDB.open(n,1);rq.onupgradeneeded=function(){rq.result.createObjectStore('kv')};
    rq.onsuccess=function(){var tx=rq.result.transaction('kv','readwrite');tx.objectStore('kv').put(s,'state');tx.oncomplete=function(){res('idb')};tx.onerror=function(){res('ls')}};rq.onerror=function(){res('ls')}}catch(e){res('ls')}})};
Store.prototype.load=function(){var n=this.name;return new Promise(function(res){var ls=null;try{ls=root.localStorage&&root.localStorage.getItem(n)}catch(e){}
  try{var rq=root.indexedDB.open(n,1);rq.onupgradeneeded=function(){rq.result.createObjectStore('kv')};rq.onsuccess=function(){var g=rq.result.transaction('kv').objectStore('kv').get('state');g.onsuccess=function(){res(JSON.parse(g.result||ls||'null'))};g.onerror=function(){res(ls&&JSON.parse(ls))}};rq.onerror=function(){res(ls&&JSON.parse(ls))}}catch(e){res(ls&&JSON.parse(ls))}})};
/* ---- SELF-RECOGNITION + CONSOLIDATION ---- */
function cos(a,b,skip){var d=0,x=0,y=0;for(var i=0;i<a.length;i++){if(skip.indexOf(i)>=0)continue;d+=a[i]*b[i];x+=a[i]*a[i];y+=b[i]*b[i]}return x&&y?d/Math.sqrt(x*y):(x===y?1:0)}
P.recognize=function(opts){opts=opts||{};var vt=opts.valueTol==null?.12:opts.valueTol,ct=opts.coupleTol==null?.6:opts.coupleTol,found=[];
  for(var i=0;i<this.nodes.length;i++)for(var j=i+1;j<this.nodes.length;j++){var a=this.nodes[i],b=this.nodes[j];if(a.role!==b.role)continue;
    var dv=Math.abs(a.v-b.v),cs=cos(this.W[i],this.W[j],[i,j]);if(dv<=vt&&cs>=ct||opts.force)found.push({a:a.id,b:b.id,role:a.role,valueDist:+dv.toFixed(3),couplingCos:+cs.toFixed(3),src:a.src.concat(b.src)})}
  // jars: same sorted tag set (modulo alias) are equivalent
  var jk={};Object.keys(this.jars).forEach(function(k){var t=this.jars[k].tags.slice().sort().join('+');(jk[t]=jk[t]||[]).push(k)}.bind(this));
  var jf=Object.keys(jk).filter(function(t){return jk[t].length>1}).map(function(t){return{jars:jk[t],tags:t}});
  return{nodes:found,jars:jf}};
P.consolidate=function(opts){var rec=this.recognize(opts),self=this,done=[];if(!rec.nodes.length&&!rec.jars.length)return{merged:[],undo:false};
  this.undoStack.push(JSON.stringify(this._core()));if(this.undoStack.length>5)this.undoStack.shift();
  var used={};rec.nodes.forEach(function(p){if(used[p.a]||used[p.b])return;var i=self.idx(p.a),j=self.idx(p.b);if(i<0||j<0)return;
    var A=self.nodes[i],B=self.nodes[j];used[p.a]=used[p.b]=1;
    A.v=(A.v+B.v)/2;A.rest=(A.rest+B.rest)/2;A.alias=A.alias.concat([B.id],B.alias);A.src=A.src.concat(B.src.filter(function(s){return A.src.indexOf(s)<0}));A.pin=A.pin||B.pin;
    for(var k=0;k<self.nodes.length;k++){if(k===i||k===j)continue;var w=Math.abs(self.W[i][k])>=Math.abs(self.W[j][k])?self.W[i][k]:self.W[j][k];self.W[i][k]=self.W[k][i]=w}
    self.nodes.splice(j,1);self.W.splice(j,1);self.W.forEach(function(r){r.splice(j,1)});
    var e={t:+self.t.toFixed(2),kind:'node',kept:A.id,folded:B.id,role:A.role,why:'same role; value distance '+p.valueDist+', coupling cosine '+p.couplingCos,provenance:A.src.slice()};self.consolidations.push(e);done.push(e)});
  rec.jars.forEach(function(g){var keep=g.jars[0],K=self.jars[keep];g.jars.slice(1).forEach(function(k){K.n+=self.jars[k].n;K.sum+=self.jars[k].sum;delete self.jars[k]});
    var e={t:+self.t.toFixed(2),kind:'jar',kept:keep,folded:g.jars.slice(1),why:'same tag set '+g.tags};self.consolidations.push(e);done.push(e)});
  this.recombine();return{merged:done,undo:true}};
P._core=function(){return{nodes:this.nodes,W:this.W,jars:this.jars,consolidations:this.consolidations}};
P.undo=function(){var s=this.undoStack.pop();if(!s)return false;var c=JSON.parse(s);this.nodes=c.nodes;this.W=c.W;this.jars=c.jars;this.consolidations=c.consolidations;this.recombine();return true};
P.exportConsolidationLog=function(){return JSON.stringify({consolidations:this.consolidations,nodes:this.nodes.map(function(n){return{id:n.id,alias:n.alias,src:n.src}})})};
/* tiny interface shared with index.html */
root.WorldModel={WORLD_MODEL:WORLD_MODEL,World:World,Store:Store,STAGES:STAGES,SEED:SEED};
if(typeof module!=='undefined')module.exports=root.WorldModel;
})(typeof window!=='undefined'?window:(typeof globalThis!=='undefined'?globalThis:this));
