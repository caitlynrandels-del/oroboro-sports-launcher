/**
 * Oroboro launcher engine.
 * Copyright (c) 2026 Caitlyn Randels. MIT License.
 * JS port of Caitlyn Randels' Oroboro pipeline (ChunkGrid.locate, diffuse_step,
 * Oasis gate, Relay damper, R1 reduction).
 * Speculative modeling only.
 * Takes a data object D (sports keyed to sport dicts with k, sp, and games).
 * Call simulate(sd, g) on a sport dict and game from D, then parity(result, g).
 */

const SPORTS=["NHL","NBA","NFL","MLB","Soccer"];
const OW={N:.3,T:.25,C:.25,R:.2},NOV={opener:1,equalizer:.9,go_ahead:1,extend:.5,cut:.6},RELAY={alpha:.35,gain:1,restLevy:10,pressureLimit:.5};
const P={D:.15,decay:.02,spm:3,commit:.65,buffer:.325,admit:.5,sector:5};
function pyFloorDiv(a,b){let mod=a%b,div=(a-mod)/b;if(mod!==0&&((b<0)!==(mod<0))){mod+=b;div-=1;}let fd=Math.floor(div);if(div-fd>.5)fd+=1;return fd;}
const gateOf=S=>S>=P.commit?"commit":S>=P.buffer?"buffer":"recycle";
function parseEv(g,k){const names=g.n?g.n.split("|"):[];return g.e.split(";").map((s,i)=>{const p=s.split(",").map(Number);return{t:p[0],x:p[1],z:p[2],team:p[3],value:p[4],amp:k*p[4],C:p[5],label:names[i]||"",S:0,jlb:0,jtype:"",gate:""};});}
/* Oroboro engine: JS port of ChunkGrid.locate, diffuse_step, Oasis gate, Relay damper, R1 reduction (same as src/v2.js) */
function simulate(sd,g){const t0=performance.now(),s=sd.sp;const spec={W:s[0],L:s[1],nx:s[2],nz:s[3],Treg:s[4],unit:s[5],res_k:s[6],res_window:s[7],T:g.T};
const ev=parseEv(g,sd.k);let a=0,b=0;const types={opener:0,equalizer:0,go_ahead:0,extend:0,cut:0};
ev.forEach((e,i)=>{const lb=a-b;if(e.team===0)a+=e.value;else b+=e.value;const la=a-b;let ty;
 if(i===0)ty="opener";else if(la===0)ty="equalizer";else if((lb<=0&&0<la)||(lb>=0&&0>la))ty="go_ahead";else if(Math.abs(la)>Math.abs(lb))ty="extend";else ty="cut";e.jlb=lb;e.jtype=ty;types[ty]++;});
ev.forEach(e=>{const N=NOV[e.jtype],Tn=(1/(1+Math.abs(e.jlb)/spec.unit))*(.5+.5*Math.min(e.t,spec.Treg)/spec.Treg);let near=0;for(const o of ev)if(o!==e&&Math.abs(o.t-e.t)<=spec.res_window)near++;
 const R=Math.min(1,near/(3*spec.res_k));e.S=OW.N*N+OW.T*Tn+OW.C*e.C+OW.R*R;e.gate=gateOf(e.S);});
const {nx,nz,W,L,T}=spec,n=nx*nz,wE=new Float64Array(n);let cnt=0;
for(let z=0;z<nz;z++)for(let x=0;x<nx;x++){if((x+.5)*(W/nx)>=W*2/3){wE[z*nx+x]=1;cnt++;}}for(let i=0;i<n;i++)wE[i]/=cnt;
const cell=e=>{const sx=W/nx,sz=L/nz;let ix=Math.min(nx-1,Math.max(0,pyFloorDiv(e.x,sx))),iz=Math.min(nz-1,Math.max(0,pyFloorDiv(e.z,sz)));if(e.x>=W)ix=nx-1;if(e.z>=L)iz=nz-1;return[ix,iz];};
const step=u=>{const o=new Float64Array(n);for(let z=0;z<nz;z++)for(let x=0;x<nx;x++){const up=u[Math.max(z-1,0)*nx+x],dn=u[Math.min(z+1,nz-1)*nx+x],lf=u[z*nx+Math.max(x-1,0)],rt=u[z*nx+Math.min(x+1,nx-1)];o[z*nx+x]=u[z*nx+x]*(1-P.decay-P.D)+(up+dn+lf+rt)/4*P.D;}return o;};
const runField=(t0,t1,init)=>{let u=init?Float64Array.from(init):new Float64Array(n);const out=[Float64Array.from(u)];
 for(let m=t0;m<t1;m++){for(const e of ev){if(m<=e.t&&e.t<m+1&&e.gate!=="recycle"){const c=cell(e);u[c[1]*nx+c[0]]+=e.S*e.amp*(e.gate==="commit"?1:P.admit);}}for(let k=0;k<P.spm;k++)u=step(u);out.push(Float64Array.from(u));}return out;};
const sumw=(F,w)=>F.map(f=>{let q=0;for(let i=0;i<n;i++)q+=f[i]*(w?w[i]:1);return q;});
const reduceR1=u=>{let tot=0;for(let i=0;i<n;i++)tot+=u[i];const r=new Float64Array(n);if(tot<=0)return r;let sx=0,sz=0;for(let z=0;z<nz;z++)for(let x=0;x<nx;x++){sx+=u[z*nx+x]*x;sz+=u[z*nx+x]*z;}r[Math.round(sz/tot)*nx+Math.round(sx/tot)]=tot;return r;};
const F=runField(0,T);let carry=new Float64Array(n);const RF=[];
for(let a0=0,i=0;a0<T;a0+=P.sector,i++){const seg=runField(a0,Math.min(a0+P.sector,T),reduceR1(carry));carry=seg[seg.length-1];(i===0?seg:seg.slice(1)).forEach(f=>RF.push(f));}
const E=sumw(F,wE),RE=sumw(RF,wE),tots=sumw(F),rtots=sumw(RF);
let pr=0;const dm=[];for(let m=0;m<T;m++){let pulse=RELAY.restLevy;for(const e of ev)if(m<=e.t&&e.t<m+1)pulse+=e.gate==="commit"?10:e.gate==="buffer"?5:1;const spike=Math.max(0,(pulse-RELAY.restLevy)/Math.max(1,RELAY.restLevy));pr=(1-RELAY.alpha)*pr+RELAY.alpha*RELAY.gain*spike;dm.push({pressure:pr,limit:Math.max(.05,.2-.15*Math.min(1,pr/RELAY.pressureLimit))});}
let wm=0,worst=-1;for(let m=0;m<E.length;m++){const d=Math.abs(E[m]-RE[m]);if(d>worst){worst=d;wm=m;}}
const pk=Math.max(...E),dmr=dm[Math.min(Math.max(wm-1,0),T-1)],gates=[0,0,0];ev.forEach(e=>{gates[e.gate==="commit"?0:e.gate==="buffer"?1:2]++;});
const peakAll=Math.max(...F.map(f=>{let q=0;for(let i=0;i<n;i++)q+=f[i];return .5*q/n;}));
return{ev,E,RE,peakAll,tot:tots[tots.length-1],rtot:rtots[rtots.length-1],pk,pkm:E.indexOf(pk),worst,wm,lim:dmr.limit,pr:dmr.pressure,coh:worst<dmr.limit,rel:worst/Math.max(1e-12,pk),gates,ms:Math.round(performance.now()-t0),spec,types};}
function parity(r,g){const py=g.py,dPk=Math.abs(r.pk-py[0]),dW=Math.abs(r.worst-py[2]),dTot=Math.abs(r.tot-py[6]);
const ok=dPk<=1e-6*py[0]+1e-9&&dW<=1e-6*py[2]+1e-9&&dTot<=1e-6*py[6]+1e-9&&r.pkm===py[1]&&r.wm===py[3]&&r.coh===(py[5]===1)&&r.gates[0]===py[7]&&r.gates[1]===py[8]&&r.gates[2]===py[9];return{ok,dPk,dW,dTot};}
