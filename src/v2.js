/* ===== Oroboro Sports Launcher v2 — public data + multi-game + other sports. SPECULATIVE MODELING ONLY. =====
   ENGINE below is a line-for-line JS port of sim/oroboro_engine.py (classify, oasis, gate, run_field, obs, reduce_state, reduced, damper, run). */
(function(){
const V=window.__V2__;const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const OW={N:.30,T:.25,C:.25,R:.20},NOV={opener:1,equalizer:.9,go_ahead:1,extend:.5,cut:.6},RELAY={alpha:.35,gain:1,restLevy:10,pressureLimit:.5};
const DEF={D:.15,decay:.02,spm:3,commit:.65,buffer:.325,admit:.5,sector:5,level:'R1'};
/* Python float // semantics (CPython float_floor_div), so ChunkGrid.locate matches bit-for-bit on cell edges */
function pyFloorDiv(a,b){let mod=a%b,div=(a-mod)/b;if(mod&&((b<0)!==(mod<0))){mod+=b;div-=1;}let fd=Math.floor(div);if(div-fd>.5)fd+=1;return fd;}
const gate=(S,p)=>S>=p.commit?'commit':(S>=p.buffer?'buffer':'recycle');
function classify(ev){let a=0,b=0;ev.forEach((e,i)=>{const lb=a-b;if(e.team==='A')a+=e.value;else b+=e.value;const la=a-b;let t;
 if(i===0)t='opener';else if(la===0)t='equalizer';else if((lb<=0&&0<la)||(lb>=0&&0>la))t='go_ahead';else if(Math.abs(la)>Math.abs(lb))t='extend';else t='cut';
 e.jlb=lb;e.jtype=t;e.jsa=[a,b];});}
function oasis(ev,s){ev.forEach(e=>{const N=NOV[e.jtype];const Tn=(1/(1+Math.abs(e.jlb)/s.unit))*(.5+.5*Math.min(e.t,s.Treg)/s.Treg);let near=0;for(const o of ev)if(o!==e&&Math.abs(o.t-e.t)<=s.res_window)near++;
 const R=Math.min(1,near/(3*s.res_k));e.jS=OW.N*N+OW.T*Tn+OW.C*e.C+OW.R*R;});}
function Engine(spec,p){const nx=spec.nx,nz=spec.nz,W=spec.W,L=spec.L,n=nx*nz;const wE=new Float64Array(n);let c=0;
 for(let z=0;z<nz;z++)for(let x=0;x<nx;x++){if((x+.5)*(W/nx)>=W*2/3){wE[z*nx+x]=1;c++;}}for(let i=0;i<n;i++)wE[i]/=c;
 const cell=e=>{const sx=W/nx,sz=L/nz;let ix=Math.min(nx-1,Math.max(0,pyFloorDiv(e.x,sx))),iz=Math.min(nz-1,Math.max(0,pyFloorDiv(e.z,sz)));if(e.x>=W)ix=nx-1;if(e.z>=L)iz=nz-1;return [ix,iz];};
 const step=u=>{const o=new Float64Array(n);for(let z=0;z<nz;z++)for(let x=0;x<nx;x++){const up=u[Math.max(z-1,0)*nx+x],dn=u[Math.min(z+1,nz-1)*nx+x],lf=u[z*nx+Math.max(x-1,0)],rt=u[z*nx+Math.min(x+1,nx-1)];o[z*nx+x]=u[z*nx+x]*(1-p.decay-p.D)+(up+dn+lf+rt)/4*p.D;}return o;};
 function runField(ev,t0,t1,init){let u=init?Float64Array.from(init):new Float64Array(n);const out=[Float64Array.from(u)];
  for(let m=t0;m<t1;m++){for(const e of ev){if(m<=e.t&&e.t<m+1){const g=gate(e.S,p);if(g!=='recycle'){const [ix,iz]=cell(e);u[iz*nx+ix]+=e.S*e.amp*(g==='commit'?1:p.admit);}}}
   for(let k=0;k<p.spm;k++)u=step(u);out.push(Float64Array.from(u));}return out;}
 const obs=F=>({E:F.map(f=>{let s=0;for(let i=0;i<n;i++)s+=f[i]*wE[i];return s;}),ALL:F.map(f=>{let s=0;for(let i=0;i<n;i++)s+=f[i];return .5*s/n;}),TOTAL:F.map(f=>{let s=0;for(let i=0;i<n;i++)s+=f[i];return s;})});
 function reduceState(u,lvl){if(lvl==='R0')return Float64Array.from(u);let tot=0;for(let i=0;i<n;i++)tot+=u[i];const r=new Float64Array(n);if(tot<=0)return r;
  if(lvl==='R1'){let sx=0,sz=0;for(let z=0;z<nz;z++)for(let x=0;x<nx;x++){sx+=u[z*nx+x]*x;sz+=u[z*nx+x]*z;}const cx=Math.round(sx/tot),cz=Math.round(sz/tot);r[cz*nx+cx]=tot;return r;}
  const h=Math.floor(nx/2);let e=0,w=0;for(let z=0;z<nz;z++)for(let x=0;x<nx;x++){if(x>=h)e+=u[z*nx+x];else w+=u[z*nx+x];}
  for(let z=0;z<nz;z++)for(let x=0;x<nx;x++)r[z*nx+x]=x>=h?e/(nz*(nx-h)):w/(nz*h);return r;}
 function reduced(ev){const T=spec.T,sm=p.sector;let carry=new Float64Array(n);const out=[];let i=0;
  for(let a=0;a<T;a+=sm){const seg=runField(ev,a,Math.min(a+sm,T),reduceState(carry,p.level));carry=seg[seg.length-1];(i===0?seg:seg.slice(1)).forEach(f=>out.push(f));i++;}return out;}
 function damper(ev){let pr=0;const rows=[];for(let m=0;m<spec.T;m++){let pulse=RELAY.restLevy;for(const e of ev){if(m<=e.t&&e.t<m+1){const g=gate(e.S,p);pulse+=g==='commit'?10:(g==='buffer'?5:1);}}
  const spike=Math.max(0,(pulse-RELAY.restLevy)/Math.max(1,RELAY.restLevy));pr=(1-RELAY.alpha)*pr+RELAY.alpha*RELAY.gain*spike;rows.push({pressure:pr,limit:Math.max(.05,.2-.15*Math.min(1,pr/RELAY.pressureLimit))});}return rows;}
 function run(ev){const F=runField(ev,0,spec.T),o=obs(F),RF=reduced(ev),ro=obs(RF),dm=damper(ev);let wm=0,worst=-1;for(let m=0;m<o.E.length;m++){const d=Math.abs(o.E[m]-ro.E[m]);if(d>worst){worst=d;wm=m;}}
  const pk=Math.max(...o.E);const lim=dm[Math.min(Math.max(wm-1,0),spec.T-1)].limit;const gates={commit:0,buffer:0,recycle:0};ev.forEach(e=>gates[gate(e.S,p)]++);
  return {F,RF,o,ro,dm,summary:{peakE:pk,peakE_min:o.E.indexOf(pk),peakALL:Math.max(...o.ALL),finalTOTAL:o.TOTAL[o.TOTAL.length-1],worst,worst_min:wm,limit:lim,coherent:worst<lim,rel:worst/Math.max(1e-12,pk),gates}};}
 return {run,runField,obs,cell};}
function simGame(sport,g,p){const sp=V.sports[sport].spec;const spec=Object.assign({},sp,{T:g.T});const ev=g.events.map(e=>Object.assign({},e));classify(ev);oasis(ev,spec);
 ev.forEach(e=>{e.pyS=e.S;e.S=e.jS;});const E=Engine(spec,Object.assign({},DEF,p||{}));const r=E.run(ev);r.ev=ev;r.spec=spec;r.eng=E;return r;}
// ---------- parity: JS port vs Python for EVERY game of every sport ----------
function parity(){const R={games:0,maxS:0,maxPeak:0,maxTot:0,maxWorst:0,intMismatch:0,typeMismatch:0,maxSeries:0};
 for(const sp in V.sports){for(const g of V.sports[sp].games){const r=simGame(sp,g);R.games++;const s=r.summary,q=g.summary;
  r.ev.forEach((e,i)=>{R.maxS=Math.max(R.maxS,Math.abs(e.S-e.pyS));if(e.jtype!==g.events[i].type)R.typeMismatch++;});
  R.maxPeak=Math.max(R.maxPeak,Math.abs(s.peakE-q.peakE));R.maxTot=Math.max(R.maxTot,Math.abs(s.finalTOTAL-q.finalTOTAL));R.maxWorst=Math.max(R.maxWorst,Math.abs(s.worst-q.worst));
  if(s.peakE_min!==q.peakE_min||s.worst_min!==q.worst_min||s.coherent!==q.coherent||['commit','buffer','recycle'].some(k=>s.gates[k]!==q.gates[k]))R.intMismatch++;
  if(g.series){g.series.E.forEach((v,m)=>R.maxSeries=Math.max(R.maxSeries,Math.abs(v-r.o.E[m])));}}}
 R.pass=R.maxS<1e-8&&R.maxPeak<2e-8&&R.maxTot<2e-7&&R.maxWorst<2e-8&&R.maxSeries<2e-7&&R.intMismatch===0&&R.typeMismatch===0;return R;}
// ---------- formatting ----------
const f3=x=>x==null?'—':(+x).toFixed(3),f4=x=>(+x).toFixed(4),f6=x=>(+x).toFixed(6);
const SPORTS=['NHL','NBA','NFL','MLB','Soccer'];
const NAMES={NHL:'Hockey · NHL',NBA:'Basketball · NBA',NFL:'Football · NFL',MLB:'Baseball · MLB',Soccer:'Soccer · World Cup / EPL'};
const LBL={NHL:'goal',NBA:'basket',NFL:'score',MLB:'run-scoring half-inning',Soccer:'goal'};
function seasonName(g,sp){if(sp==='NHL'){const s=String(g.meta.season);return s.slice(0,4)+'-'+s.slice(6)+(g.meta.gameType===3?' playoffs':'');}if(sp==='NFL')return g.meta.season+(g.meta.stype==='POST'?' playoffs':'');if(sp==='Soccer')return 'World Cup 2022';if(sp==='NBA')return '2026-27';return '2026';}
function aName(sp,g){return sp==='NHL'?'COL':sp==='NBA'?'DEN':sp==='NFL'?'DEN':sp==='MLB'?'COL':g.meta.home;}
function result(sp,g){const m=g.meta;const aHome=sp==='Soccer'?true:(sp==='NHL'?m.col_home:(sp==='MLB'?m.home==='Colorado Rockies':m.home==='DEN'));const a=aHome?m.hs:m.as_,b=aHome?m.as_:m.hs;return {a,b,w:a>b?'W':a<b?'L':(m.pens?(m.pens[0]>m.pens[1]?'W (pens)':'L (pens)'):'D'),aHome};}
// ---------- MULTI-GAME view ----------
let MS={sport:'NHL',filter:'all',sel:null,r:null,t:0,play:false,az:.06,el:.66,dist:200,drag:null,par:null};
function aggregates(sp,list){const n=list.length;if(!n)return null;const s=list.map(g=>g.summary);let W=0,L=0;list.forEach(g=>{const r=result(sp,g);if(r.w[0]==='W')W++;else if(r.w[0]==='L')L++;});
 const gt=k=>s.reduce((a,x)=>a+x.gates[k],0);const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;
 const late=s.filter((x,i)=>x.peakE_min>=list[i].T*2/3).length;const pw=list.filter(g=>result(sp,g).w[0]==='W').map(g=>g.summary.peakE),pl=list.filter(g=>result(sp,g).w[0]==='L').map(g=>g.summary.peakE);
 return {n,W,L,events:list.reduce((a,g)=>a+g.events.length,0),commit:gt('commit'),buffer:gt('buffer'),recycle:gt('recycle'),meanPeak:mean(s.map(x=>x.peakE)),meanRel:mean(s.map(x=>x.rel)),coh:s.filter(x=>x.coherent).length,late,pw:pw.length?mean(pw):null,pl:pl.length?mean(pl):null};}
function filtered(){const G=V.sports[MS.sport].games;return MS.filter==='all'?G:G.filter(g=>seasonName(g,MS.sport)===MS.filter);}
function buildMulti(){const sp=MS.sport,S=V.sports[sp];const seasons=[...new Set(S.games.map(g=>seasonName(g,sp)))];
 $('#mTabs').innerHTML=SPORTS.map(s=>`<button class="btn ${s===sp?'on':''}" data-ms="${s}"><span>${s}</span></button>`).join('');
 $('#mFilter').innerHTML=`<option value="all">All ${S.games.length} games</option>`+seasons.map(s=>`<option ${MS.filter===s?'selected':''}>${s}</option>`).join('');
 $$('[data-ms]').forEach(b=>b.onclick=()=>{MS.sport=b.dataset.ms;MS.filter='all';MS.sel=null;buildMulti();});
 const list=filtered(),A=aggregates(sp,list);
 $('#mSrc').innerHTML=`<b>Source:</b> ${S.source}${S.note?'<br><b>Note:</b> '+S.note:''}<br><b>Team of interest (attacks east, "A"):</b> ${sp==='Soccer'?'team listed first':aName(sp,S.games[0])} · grid ${S.spec.nx}×${S.spec.nz} over ${S.spec.W}×${S.spec.L} · regulation ${S.spec.Treg} min · res_k ${S.spec.res_k} · unit ${S.spec.unit}`;
 $('#mAgg').innerHTML=A?`<div class="kp"><b>${A.n}</b><span>games</span></div><div class="kp"><b>${A.W}-${A.L}${A.n-A.W-A.L?'-'+(A.n-A.W-A.L):''}</b><span>A record</span></div><div class="kp"><b>${A.events}</b><span>${LBL[sp]}s isolated</span></div><div class="kp"><b>${A.commit}/${A.buffer}/${A.recycle}</b><span>commit/buffer/recycle</span></div><div class="kp"><b>${f4(A.meanPeak)}</b><span>mean peak east cone</span></div><div class="kp"><b>${(100*A.meanRel).toFixed(1)}%</b><span>mean R1 residual / peak</span></div><div class="kp"><b>${A.coh}/${A.n}</b><span>coherent (≤ Relay limit)</span></div><div class="kp"><b>${A.late}/${A.n}</b><span>peak in final third</span></div><div class="kp"><b>${A.pw==null?'—':f4(A.pw)} / ${A.pl==null?'—':f4(A.pl)}</b><span>mean peak in A wins / losses</span></div>`:'';
 const tb=$('#mList');tb.innerHTML='<tr><th>Date</th><th>Game</th><th>Final</th><th>'+LBL[sp]+'s</th><th>C/B/R</th><th>Peak E @min</th><th>R1 resid</th><th>Coh.</th></tr>'+list.map((g,i)=>{const r=result(sp,g),s=g.summary;
  return `<tr data-gi="${V.sports[sp].games.indexOf(g)}" class="${MS.sel===g?'sel':''}"><td>${g.meta.date}</td><td>${sp==='Soccer'?g.meta.home+' v '+g.meta.away+' <small>('+g.meta.round+')</small>':g.meta.away+' @ '+g.meta.home}</td><td>${sp==='Soccer'?g.meta.hs+'–'+g.meta.as_+(g.meta.pens?' ('+g.meta.pens.join('–')+' p)':''):g.meta.as_+'–'+g.meta.hs} <b class="${r.w[0]==='W'?'gw':r.w[0]==='L'?'gl':''}">${r.w}</b>${g.meta.last&&g.meta.last!=='REG'?' '+g.meta.last:''}</td><td>${g.events.length}</td><td>${s.gates.commit}/${s.gates.buffer}/${s.gates.recycle}</td><td>${f4(s.peakE)} @${s.peakE_min}</td><td>${(100*s.rel).toFixed(1)}%</td><td>${s.coherent?'✓':'✗'}</td></tr>`;}).join('');
 $$('#mList tr[data-gi]').forEach(tr=>tr.onclick=()=>pick(V.sports[sp].games[+tr.dataset.gi]));
 $('#mFilter').onchange=e=>{MS.filter=e.target.value;buildMulti();};
 if(!MS.sel||!list.includes(MS.sel)){const pref=sp==='NHL'?list.find(g=>g.meta.id===2026020425)||list[0]:list[list.length-1];pick(pref);}else pick(MS.sel);}
function pick(g){MS.sel=g;MS.r=simGame(MS.sport,g);MS.t=0;MS.play=false;$('#mPlay span').textContent='▶ Play';
 $$('#mList tr[data-gi]').forEach(tr=>tr.classList.toggle('sel',V.sports[MS.sport].games[+tr.dataset.gi]===g));
 const sp=MS.sport,r=result(sp,g),s=MS.r.summary;
 $('#mHead').innerHTML=(sp==='Soccer'?`<div class="sbx it"><span>${g.meta.home}</span><b>${g.meta.hs}</b><i>v</i><b>${g.meta.as_}</b><span>${g.meta.away}</span></div>`:`<div class="sbx it"><span>${g.meta.away}</span><b>${g.meta.as_}</b><i>@</i><b>${g.meta.hs}</b><span>${g.meta.home}</span></div>`)+`<div class="sm">${g.meta.date}${g.meta.venue?' · '+g.meta.venue:''} · ${seasonName(g,sp)} · id ${g.meta.id}</div>`;
 $('#mFeed').innerHTML=MS.r.ev.map((e,i)=>{const gg=gate(e.S,DEF);return `<div class="it2" data-ei="${i}"><div class="h"><b class="${e.team==='A'?'col-t':'njd-t'}">${e.team==='A'?aName(sp,g):(sp==='Soccer'?g.meta.away:'OPP')} +${e.value}</b><span>${e.jsa[0]}–${e.jsa[1]}</span><span class="g g-${gg}">${gg.toUpperCase()} ${e.S.toFixed(3)}</span></div><small>min ${e.t.toFixed(2)} · ${e.jtype.replace('_','-')} · ${e.label}</small></div>`;}).join('');
 $$('#mFeed [data-ei]').forEach(d=>d.onclick=()=>{MS.t=MS.r.ev[+d.dataset.ei].t+.01;});
 $('#mRes').innerHTML=`<table class="t"><tr><th>Readout (JS port, live)</th><th>Value</th><th>Python</th></tr><tr><td>Peak east cone</td><td>${f6(s.peakE)} @ min ${s.peakE_min}</td><td>${f6(g.summary.peakE)} @ ${g.summary.peakE_min}</td></tr><tr><td>Final mesh total</td><td>${f6(s.finalTOTAL)}</td><td>${f6(g.summary.finalTOTAL)}</td></tr><tr><td>Worst R1 residual</td><td>${f6(s.worst)} @ min ${s.worst_min} (${(100*s.rel).toFixed(2)}%)</td><td>${f6(g.summary.worst)}</td></tr><tr><td>Relay coherence limit</td><td>${f4(s.limit)} → ${s.coherent?'COHERENT':'NOT coherent'}</td><td>${g.summary.coherent?'coherent':'not coherent'}</td></tr></table>`;}
// 3D field renderer (perspective, canvas 2D) — her Track-Generator cyan wireframe style (#00f3ff @ .6)
function fieldLines(sp,W,L){const ln=[],seg=(a,b,c,d)=>ln.push([[a,b],[c,d]]),rect=(x0,z0,x1,z1)=>{seg(x0,z0,x1,z0);seg(x1,z0,x1,z1);seg(x1,z1,x0,z1);seg(x0,z1,x0,z0);},
 circ=(cx,cz,r,a0=0,a1=2*Math.PI)=>{const N=28;for(let i=0;i<N;i++){const a=a0+(a1-a0)*i/N,b=a0+(a1-a0)*(i+1)/N;seg(cx+r*Math.cos(a),cz+r*Math.sin(a),cx+r*Math.cos(b),cz+r*Math.sin(b));}};
 if(sp==='NHL'){const r=28;seg(r,0,W-r,0);seg(r,L,W-r,L);seg(0,r,0,L-r);seg(W,r,W,L-r);circ(r,r,r,Math.PI,1.5*Math.PI);circ(W-r,r,r,1.5*Math.PI,2*Math.PI);circ(W-r,L-r,r,0,.5*Math.PI);circ(r,L-r,r,.5*Math.PI,Math.PI);
  [11,75,100,125,189].forEach(x=>seg(x,x===11||x===189?3:0,x,x===11||x===189?L-3:L));circ(100,L/2,15);[[31,22],[31,63],[169,22],[169,63]].forEach(([x,z])=>circ(x,z,15));rect(7,L/2-3,11,L/2+3);rect(189,L/2-3,193,L/2+3);}
 else if(sp==='NBA'){rect(0,0,W,L);seg(W/2,0,W/2,L);circ(W/2,L/2,6);[[5.25,1],[W-5.25,-1]].forEach(([bx,s])=>{rect(s>0?0:W-19,L/2-8,s>0?19:W,L/2+8);circ(s>0?19:W-19,L/2,6);circ(bx,L/2,.75);seg(bx-s*1.25,L/2-3,bx-s*1.25,L/2+3);
  const a=Math.acos(22/23.75);circ(bx,L/2,23.75,s>0?-Math.PI/2+a:Math.PI/2+a,s>0?Math.PI/2-a:3*Math.PI/2-a);});}
 else if(sp==='NFL'){rect(0,0,W,L);for(let x=10;x<=110;x+=10)seg(x,0,x,L);rect(0,0,10,L);rect(110,0,W,L);[[0,1],[W,-1]].forEach(([x])=>{seg(x,L/2-3.1,x,L/2+3.1);});}
 else if(sp==='Soccer'){rect(0,0,W,L);seg(W/2,0,W/2,L);circ(W/2,L/2,9.15);rect(0,L/2-20.15,16.5,L/2+20.15);rect(W-16.5,L/2-20.15,W,L/2+20.15);rect(0,L/2-9.16,5.5,L/2+9.16);rect(W-5.5,L/2-9.16,W,L/2+9.16);rect(-2,L/2-3.66,0,L/2+3.66);rect(W,L/2-3.66,W+2,L/2+3.66);}
 else{rect(0,0,W,L);seg(W/2,0,W/2,L);[[W*.9,1],[W*.1,-1]].forEach(([x])=>{const s=9;seg(x,L/2-s,x+s,L/2);seg(x+s,L/2,x,L/2+s);seg(x,L/2+s,x-s,L/2);seg(x-s,L/2,x,L/2-s);});}
 return ln;}
function draw3D(){const cv=$('#mCv');if(!cv||!MS.r)return;const dpr=Math.min(2,devicePixelRatio||1),w=cv.clientWidth,h=cv.clientHeight;if(cv.width!==w*dpr){cv.width=w*dpr;cv.height=h*dpr;}
 const c=cv.getContext('2d');c.setTransform(dpr,0,0,dpr,0,0);c.clearRect(0,0,w,h);const sp=MS.sport,spec=MS.r.spec,W=spec.W,L=spec.L,sc=200/W,nx=spec.nx,nz=spec.nz;
 const tx=W/2*sc,tz=L/2*sc,ce=Math.cos(MS.el),cp=[tx+MS.dist*ce*Math.sin(MS.az),MS.dist*Math.sin(MS.el),tz+MS.dist*ce*Math.cos(MS.az)];
 const fw=[tx-cp[0],-cp[1],tz-cp[2]],fl=Math.hypot(...fw);fw.forEach((v,i)=>fw[i]=v/fl);let rt=[fw[2],0,-fw[0]];const rl=Math.hypot(...rt);rt=rt.map(v=>v/rl);const up=[rt[1]*fw[2]-rt[2]*fw[1],rt[2]*fw[0]-rt[0]*fw[2],rt[0]*fw[1]-rt[1]*fw[0]];
 const F=h/2/Math.tan(19*Math.PI/180);const P=(x,y,z)=>{x*=sc;z*=sc;const d=[x-cp[0],y-cp[1],z-cp[2]];const zc=d[0]*fw[0]+d[1]*fw[1]+d[2]*fw[2];if(zc<1)return null;return [w/2-(d[0]*rt[0]+d[1]*rt[1]+d[2]*rt[2])/zc*F,h/2+(d[0]*up[0]+d[1]*up[1]+d[2]*up[2])/zc*F,zc];};
 const m=Math.min(Math.floor(MS.t),spec.T-1),fr=MS.t-m,A=MS.r.F[m],B=MS.r.F[Math.min(m+1,spec.T)];const u=A.map((v,i)=>v+(B[i]-v)*fr);
 let vmax=1e-9;MS.r.F.forEach(f=>f.forEach(v=>{if(v>vmax)vmax=v;}));const sx=W/nx,sz=L/nz;const cells=[];
 for(let iz=0;iz<nz;iz++)for(let ix=0;ix<nx;ix++){const v=u[iz*nx+ix]/vmax,hh=v*38/sc;const cr=[[ix*sx,iz*sz],[(ix+1)*sx,iz*sz],[(ix+1)*sx,(iz+1)*sz],[ix*sx,(iz+1)*sz]];const q=cr.map(([x,z])=>P(x,hh,z)),bq=cr.map(([x,z])=>P(x,0,z));if(q.some(p=>!p)||bq.some(p=>!p))continue;cells.push({q,bq,v,hh,d:q.reduce((a,p)=>a+p[2],0)/4,east:(ix+.5)*sx>=W*2/3});}
 const ground=[[0,0],[W,0],[W,L],[0,L]].map(([x,z])=>P(x,0,z));if(ground.every(p=>p)){c.fillStyle='#071430';c.beginPath();ground.forEach((p,i)=>i?c.lineTo(p[0],p[1]):c.moveTo(p[0],p[1]));c.fill();}
 c.strokeStyle='rgba(0,243,255,.6)';c.lineWidth=1.2;fieldLines(sp,W,L).forEach(([[a,b],[d,e]])=>{const p=P(a,0,b),q=P(d,0,e);if(p&&q){c.beginPath();c.moveTo(p[0],p[1]);c.lineTo(q[0],q[1]);c.stroke();}});
 cells.sort((a,b)=>b.d-a.d).forEach(k=>{const col=k.east?'0,243,255':'255,200,61';if(k.hh>.02){c.strokeStyle=`rgba(${col},${.25+.5*k.v})`;k.q.forEach((p,i)=>{const b=k.bq[i];c.beginPath();c.moveTo(b[0],b[1]);c.lineTo(p[0],p[1]);c.stroke();});}
  c.fillStyle=`rgba(${col},${.06+.6*k.v})`;c.strokeStyle=`rgba(${col},${.25+.6*k.v})`;c.beginPath();k.q.forEach((p,i)=>i?c.lineTo(p[0],p[1]):c.moveTo(p[0],p[1]));c.closePath();c.fill();c.stroke();});
 MS.r.ev.forEach(e=>{if(e.t>MS.t)return;const age=MS.t-e.t,p0=P(e.x,0,e.z),p1=P(e.x,14/sc*(1+Math.max(0,1-age)),e.z);if(!p0||!p1)return;const g=gate(e.S,DEF);c.strokeStyle=e.team==='A'?'#4aa3df':'#ff6b70';c.lineWidth=age<1?3:1.6;c.beginPath();c.moveTo(p0[0],p0[1]);c.lineTo(p1[0],p1[1]);c.stroke();
  c.strokeStyle=g==='commit'?'#00f3ff':g==='buffer'?'#ffc83d':'#889';c.lineWidth=1.5;c.beginPath();c.arc(p1[0],p1[1],age<1?7:4,0,7);c.stroke();});
 c.lineWidth=1;const sa=(()=>{let a=0,b=0;MS.r.ev.forEach(e=>{if(e.t<=MS.t){a=e.jsa[0];b=e.jsa[1];}});return [a,b];})();
 c.font='600 15px system-ui';c.fillStyle='#cfe';c.fillText(`min ${MS.t.toFixed(1)} / ${spec.T}   ·   A ${sa[0]} – ${sa[1]} B   ·   east cone ${f4(MS.r.o.E[m])}   ·   pressure ${f3(MS.r.dm[m].pressure)}`,12,22);
 c.fillStyle='#8fa4c6';c.font='12px system-ui';c.fillText(sp==='MLB'||sp==='Soccer'||sp==='NFL'?'Positions: '+(sp==='NFL'?'yard line from nflverse; lateral = midfield (no lateral data)':'symbolic (no spatial data)'):'Positions: real event coordinates from the source feed',12,40);
 // timeline chart
 const tc=$('#mTl');const tw=tc.clientWidth,th=tc.clientHeight;if(tc.width!==tw*dpr){tc.width=tw*dpr;tc.height=th*dpr;}const t=tc.getContext('2d');t.setTransform(dpr,0,0,dpr,0,0);t.clearRect(0,0,tw,th);
 const E=MS.r.o.E,RE=MS.r.ro.E,mx=Math.max(...E,...RE,1e-9),X=v=>30+v/spec.T*(tw-40),Y=v=>th-18-v/mx*(th-30);t.strokeStyle='#1f3a6e';t.strokeRect(30,8,tw-40,th-26);
 [[E,'#00f3ff'],[RE,'#ffc83d']].forEach(([a,col])=>{t.strokeStyle=col;t.lineWidth=1.6;t.beginPath();a.forEach((v,i)=>i?t.lineTo(X(i),Y(v)):t.moveTo(X(i),Y(v)));t.stroke();});
 MS.r.ev.forEach(e=>{t.fillStyle=e.team==='A'?'#4aa3df':'#ff6b70';t.fillRect(X(e.t)-1,th-16,2,8);});t.strokeStyle='#fff';t.beginPath();t.moveTo(X(MS.t),8);t.lineTo(X(MS.t),th-18);t.stroke();
 t.fillStyle='#8fa4c6';t.font='11px system-ui';t.fillText('east cone · whole (cyan) vs R1-reduced recombined (gold) · ticks = '+LBL[sp]+'s',34,20);}
let last=0;function loop(ts){const dt=Math.min(.1,(ts-last)/1000||0);last=ts;if($('#v-multi').classList.contains('on')){if(MS.play&&MS.r){MS.t+=dt*(+$('#mSpd').value);if(MS.t>=MS.r.spec.T){MS.t=MS.r.spec.T-.001;MS.play=false;$('#mPlay span').textContent='▶ Play';}}draw3D();}requestAnimationFrame(loop);}
function initMulti(){const cv=$('#mCv');cv.onpointerdown=e=>{MS.drag=[e.clientX,e.clientY,MS.az,MS.el];cv.setPointerCapture(e.pointerId);};cv.onpointermove=e=>{if(!MS.drag)return;MS.az=MS.drag[2]-(e.clientX-MS.drag[0])*.006;MS.el=Math.max(.12,Math.min(1.45,MS.drag[3]+(e.clientY-MS.drag[1])*.005));};cv.onpointerup=()=>MS.drag=null;
 cv.onwheel=e=>{e.preventDefault();MS.dist=Math.max(140,Math.min(700,MS.dist*(1+e.deltaY*.001)));};
 $('#mPlay').onclick=()=>{if(MS.r&&MS.t>=MS.r.spec.T-.01)MS.t=0;MS.play=!MS.play;$('#mPlay span').textContent=MS.play?'❚❚ Pause':'▶ Play';};$('#mRst').onclick=()=>{MS.t=0;};
 $('#mTl').onclick=e=>{const r=e.target.getBoundingClientRect();MS.t=Math.max(0,Math.min(MS.r.spec.T-.001,(e.clientX-r.left-30)/(r.width-40)*MS.r.spec.T));};
 $$('[data-mcam]').forEach(b=>b.onclick=()=>{const k=b.dataset.mcam;Object.assign(MS,k==='bc'?{az:.06,el:.66,dist:200}:k==='east'?{az:-1.25,el:.36,dist:170}:{az:0.001,el:1.45,dist:240});});requestAnimationFrame(loop);}
// ---------- FRANCHISE / SEASON BROWSER ----------
let FS={sport:'NHL',team:null};
function lineChart(cv,series,opts){const dpr=Math.min(2,devicePixelRatio||1),w=cv.clientWidth,h=cv.clientHeight;cv.width=w*dpr;cv.height=h*dpr;const c=cv.getContext('2d');c.setTransform(dpr,0,0,dpr,0,0);
 const xs=series.flatMap(s=>s.pts.map(p=>p[0])),ys=series.flatMap(s=>s.pts.map(p=>p[1])).filter(v=>v!=null&&isFinite(v));const x0=Math.min(...xs),x1=Math.max(...xs),y0=opts.y0!=null?opts.y0:Math.min(...ys),y1=Math.max(...ys);
 const X=v=>44+(v-x0)/Math.max(1,x1-x0)*(w-58),Y=v=>h-24-(v-y0)/Math.max(1e-9,y1-y0)*(h-44);c.strokeStyle='#1f3a6e';c.strokeRect(44,10,w-58,h-34);c.fillStyle='#8fa4c6';c.font='11px system-ui';
 for(let k=0;k<=4;k++){const v=y0+(y1-y0)*k/4;c.fillText(v.toFixed(opts.dec||2),4,Y(v)+4);}for(let k=0;k<=5;k++){const v=Math.round(x0+(x1-x0)*k/5);c.fillText(v,X(v)-12,h-8);}
 series.forEach(s=>{c.strokeStyle=s.col;c.lineWidth=1.8;c.beginPath();let st=false;s.pts.forEach(([x,y])=>{if(y==null||!isFinite(y)){st=false;return;}st?c.lineTo(X(x),Y(y)):c.moveTo(X(x),Y(y));st=true;});c.stroke();});
 c.font='600 12px system-ui';series.forEach((s,i)=>{c.fillStyle=s.col;c.fillText(s.name,54+i*190,24);});}
function buildFr(){const sp=FS.sport,H=V.history[sp];$('#fTabs').innerHTML=SPORTS.map(s=>`<button class="btn ${s===sp?'on':''}" data-fs="${s}"><span>${s}</span></button>`).join('');
 $$('[data-fs]').forEach(b=>b.onclick=()=>{FS.sport=b.dataset.fs;FS.team=null;buildFr();});
 const teams=Object.keys(H.franchises).sort((a,b)=>H.franchises[b].length-H.franchises[a].length||a.localeCompare(b));
 if(!FS.team)FS.team=sp==='NHL'?'Colorado Avalanche':sp==='NBA'?'Nuggets':sp==='NFL'?'DEN':sp==='MLB'?(teams.find(t=>/Rockies/.test(t))||teams[0]):(teams.includes('Arsenal')?'Arsenal':teams[0]);
 $('#fTeam').innerHTML=teams.map(t=>`<option ${t===FS.team?'selected':''}>${t}</option>`).join('');$('#fTeam').onchange=e=>{FS.team=e.target.value;buildFr();};
 const S=V.sources[sp]||{};$('#fSrc').innerHTML=`<b>Sources:</b> ${(S.history||[]).join('<br>')}<br><b>Rows read:</b> ${H.rows.toLocaleString()} · ${H.league.length} seasons · ${teams.length} ${sp==='NHL'?'franchises':'teams'}${H.note?'<br><b>Note:</b> '+H.note:''}`;
 lineChart($('#fLg'),[{name:'League '+H.unit,col:'#00f3ff',pts:H.league.map(r=>[r[0],r[1]/r[2]])}],{dec:2});
 const eq=H.eq;$('#fEq').innerHTML=`<table class="t"><tr><th colspan="2">Oroboro aggregate equivalence · ${H.unit}</th></tr><tr><td>Isolate</td><td>${eq.sectors} decade sectors, ${eq.seasons} seasons</td></tr><tr><td>Whole history</td><td>${eq.whole.toFixed(6)}</td></tr><tr><td>R0 (Σ, n per sector) recombined</td><td>${eq.R0.toFixed(6)} · residual ${eq.residual_R0.toExponential(1)}</td></tr><tr><td>R1 (mean of means only)</td><td>${eq.R1.toFixed(6)} · residual ${(100*eq.rel_R1).toFixed(2)}%</td></tr></table>`+
  `<table class="t"><tr><th>Decade</th><th>Seasons</th><th>${H.unit}</th></tr>${eq.decades.map(d=>`<tr><td>${d.decade}s</td><td>${d.seasons}</td><td>${d.ppg.toFixed(3)}</td></tr>`).join('')}</table>`;
 const rows=H.franchises[FS.team]||[];const c=H.cols;const wi=c.indexOf('W'),li=c.indexOf('L'),gi=c.indexOf('GP');
 lineChart($('#fTm'),[{name:FS.team+' win %',col:'#ffc83d',pts:rows.map(r=>[r[0],r[gi]?r[wi]/r[gi]:null])}].concat(sp==='NHL'?[{name:'point %',col:'#4aa3df',pts:rows.map(r=>[r[0],r[10]])}]:[]),{dec:2,y0:0});
 $('#fTbl').innerHTML='<tr>'+c.map(k=>`<th>${k}</th>`).join('')+'</tr>'+rows.slice().reverse().map(r=>'<tr>'+r.map((v,i)=>`<td>${i===0?(sp==='NHL'||sp==='NBA'||sp==='Soccer'?v+'-'+String(v+1).slice(2):v):(typeof v==='number'&&!Number.isInteger(v)?v.toFixed(3):v)}</td>`).join('')+'</tr>').join('');
 const pl=$('#fPl');if(sp==='NHL'){pl.style.display='block';const q=($('#fQ').value||'').toLowerCase();
  $('#fSk').innerHTML='<tr><th>#</th><th>Skater (career, NHL stats API)</th><th>Pos</th><th>GP</th><th>G</th><th>A</th><th>P</th></tr>'+H.skaters.map((r,i)=>[i+1,...r]).filter(r=>!q||String(r[1]).toLowerCase().includes(q)).slice(0,60).map(r=>'<tr>'+r.map(v=>`<td>${v}</td>`).join('')+'</tr>').join('');
  $('#fGo').innerHTML='<tr><th>#</th><th>Goalie (career)</th><th>GP</th><th>W</th><th>SO</th><th>SV%</th><th>GAA</th></tr>'+H.goalies.map((r,i)=>[i+1,...r]).filter(r=>!q||String(r[1]).toLowerCase().includes(q)).slice(0,40).map(r=>'<tr>'+r.map(v=>`<td>${typeof v==='number'&&!Number.isInteger(v)?v.toFixed(3):v}</td>`).join('')+'</tr>').join('');
  $('#fPlN').textContent=`Top ${H.skaters.length} of ${H.skater_rows.toLocaleString()} skaters by points · top ${H.goalies.length} of ${H.goalie_rows.toLocaleString()} goalies by wins`;$('#fQ').oninput=()=>buildFr();}else pl.style.display='none';}
// ---------- hooks ----------
function fwV2(){const R=V.report,el=document.createElement('div');el.innerHTML=`<h3 class="it" style="color:var(--cy);margin-top:18px">Phase 2 · generic engine (sim/oroboro_engine.py ⇄ src/v2.js)</h3>
 <p class="l">Same her-code pieces for every sport: ChunkGrid.locate, diffuse_step (D ${DEF.D}, decay ${DEF.decay}), Oasis weights .30/.25/.25/.20 with gates ${DEF.commit}/${DEF.buffer}, Relay damper α .35, Nexus/Transcriber/Levy bookkeeping. Glue (mine): team A attacks east; east cone = cells with x ≥ ⅔W; buffered events admitted at ${DEF.admit}; ${DEF.spm} sub-steps/min; ${DEF.sector}-minute sectors; R1 reduction; C = east-end (NHL) or home-team (others; neutral WC fixed .5); R = min(1, events within window / (3·res_k)); amp = value / (mean value · res_k).</p>
 <table class="t"><tr><th>Sport</th><th>Grid / field</th><th>Treg · unit · window · res_k</th><th>Games</th><th>Events</th><th>Mean peak E</th><th>Mean R1 resid</th><th>Coherent</th><th>Nexus (deltas/recon/isol) · Levy</th></tr>${Object.entries(R.sports).map(([k,v])=>`<tr><td><b>${k}</b></td><td>${v.spec.nx}×${v.spec.nz} · ${v.spec.W}×${v.spec.L}</td><td>${v.spec.Treg} · ${v.spec.unit} · ${v.spec.res_window} · ${v.spec.res_k}</td><td>${v.games}</td><td>${v.events}</td><td>${v.mean_peakE.toFixed(6)}</td><td>${(100*v.mean_rel).toFixed(2)}%</td><td>${v.coherent}/${v.games}</td><td>${v.bookkeeping.nexus.deltas}/${v.bookkeeping.nexus.reconciliations}/${v.bookkeeping.nexus.isolations} · ${v.bookkeeping.levy_total}</td></tr>`).join('')}</table>
 <h3 class="it" style="color:var(--gold)">Avalanche season aggregates (NHL PBP)</h3><table class="t"><tr><th>Season</th><th>GP</th><th>W-L (final score)</th><th>GF-GA</th><th>Commit/Buffer</th><th>Mean peak E</th><th>Peak in 3rd+</th><th>Mean peak W / L</th></tr>${Object.entries(R.nhl_seasons).map(([k,v])=>`<tr><td>${k.slice(0,4)}-${k.slice(6,8)}${k.endsWith('PO')?' playoffs':''}</td><td>${v.gp}</td><td>${v.w}-${v.l}</td><td>${v.gf}-${v.ga}</td><td>${v.commit}/${v.buffer}</td><td>${v.mean_peakE.toFixed(5)}</td><td>${v.peak_in_3rd_or_later}</td><td>${v.mean_peak_wins.toFixed(5)} / ${v.mean_peak_losses.toFixed(5)}</td></tr>`).join('')}</table><div class="warn" id="parity2b">${$('#parity2')?$('#parity2').innerHTML:''}</div>`;$('#fwPage').appendChild(el);}
let built={};window.__oroV2={onView(v){if(v==='fw')fwV2();if(v==='multi'){if(!built.m){initMulti();built.m=1;}buildMulti();}if(v==='franchise')buildFr();if(v==='sports'){MS.sport=MS.sport==='NHL'?'NBA':MS.sport;MS.filter='all';MS.sel=null;}},
 setSport(s){MS.sport=s;MS.filter='all';MS.sel=null;},MS,FS,simGame,parity,V};
addEventListener('hashchange',()=>{const h=location.hash.slice(1);if(['multi','franchise'].includes(h)&&window.__oro)window.__oro.go(h);});
const h0=location.hash.slice(1);if(h0==='multi'||h0==='franchise'||h0==='fw')window.__oroV2.onView(h0);
setTimeout(()=>{const t0=performance.now();const R=parity();R.ms=Math.round(performance.now()-t0);window.__CHECK2=R;const el=$('#parity2');if(el)el.innerHTML=`JS↔Python parity over <b>${R.games}</b> games / 5 sports: max |ΔS| ${R.maxS.toExponential(1)}, |Δpeak| ${R.maxPeak.toExponential(1)}, |Δtotal| ${R.maxTot.toExponential(1)}, |Δresidual| ${R.maxWorst.toExponential(1)}, series ${R.maxSeries.toExponential(1)}, integer mismatches ${R.intMismatch}, type mismatches ${R.typeMismatch} → <b class="${R.pass?'gw':'gl'}">${R.pass?'PASS':'FAIL'}</b> (${R.ms} ms)`;},50);
})();
