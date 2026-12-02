(function(){
'use strict';
const D = window.__UI_DATA__;
const NX=D.grid.nx, NZ=D.grid.nz, W=200, L=85, T=60;
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)), lerp=(a,b,t)=>a+(b-a)*t;
const EV=D.events;

/* ====================== SIM PORT (mirrors sim/run_sim.py) ====================== */
const DEF={commit:D.params_her.commit,buffer:D.params_her.buffer,admit:D.params_mine.buffer_admit,D:D.params_her.diffusion.D,decay:D.params_her.diffusion.decay,spm:D.params_mine.steps_per_game_minute,level:'R1'};
const gateOf=(S,p)=>S>=p.commit?'commit':(S>=p.buffer?'buffer':'recycle');
function netCell(end){const x=end==='east'?189:11;return [clamp(Math.floor(x/(W/NX)),0,NX-1),clamp(Math.floor(42.5/(L/NZ)),0,NZ-1)];}
function step(u,Dd,dec){const o=new Float64Array(u.length);for(let z=0;z<NZ;z++)for(let x=0;x<NX;x++){const c=u[z*NX+x];const up=u[Math.max(z-1,0)*NX+x],dn=u[Math.min(z+1,NZ-1)*NX+x],lf=u[z*NX+Math.max(x-1,0)],rt=u[z*NX+Math.min(x+1,NX-1)];o[z*NX+x]=c*(1-dec-Dd)+(up+dn+lf+rt)/4*Dd;}return o;}
function runField(active,p,t0=0,t1=T,init=null){let u=init?Float64Array.from(init):new Float64Array(NX*NZ);const out=[Float64Array.from(u)];
 for(let m=t0;m<t1;m++){for(const e of EV){if(!active[e.n])continue;const g=gateOf(e.S,p);if(m<=e.t&&e.t<m+1&&g!=='recycle'){const [ix,iz]=netCell(e.end);u[iz*NX+ix]+=e.S*(g==='commit'?1:p.admit);}}
  for(let s=0;s<p.spm;s++)u=step(u,p.D,p.decay);out.push(Float64Array.from(u));}return out;}
const xs=Array.from({length:NX},(_,i)=>(i+.5)*W/NX);
const w140=(()=>{const a=new Float64Array(NX*NZ);let s=0;for(let z=0;z<NZ;z++)for(let x=0;x<NX;x++){if(xs[x]>=133){a[z*NX+x]=1;s++;}}return a.map(v=>v/s);})();
function obs(fields){return {S140:fields.map(f=>{let s=0;for(let i=0;i<f.length;i++)s+=f[i]*w140[i];return s;}),S342:fields.map(f=>{let s=0;for(let i=0;i<f.length;i++)s+=f[i];return .5*s/(NX*NZ);}),TOTAL:fields.map(f=>f.reduce((a,b)=>a+b,0))};}
function reduceState(u,lvl){if(lvl==='R0')return Float64Array.from(u);let tot=0;for(const v of u)tot+=v;const r=new Float64Array(u.length);if(tot<=0)return r;
 if(lvl==='R1'){let cx=0,cz=0;for(let z=0;z<NZ;z++)for(let x=0;x<NX;x++){cx+=u[z*NX+x]*x;cz+=u[z*NX+x]*z;}cx=Math.round(cx/tot);cz=Math.round(cz/tot);r[cz*NX+cx]=tot;return r;}
 const half=Math.floor(NX/2);let e=0,w=0;for(let z=0;z<NZ;z++)for(let x=0;x<NX;x++){if(x>=half)e+=u[z*NX+x];else w+=u[z*NX+x];}
 for(let z=0;z<NZ;z++)for(let x=0;x<NX;x++)r[z*NX+x]=x>=half?e/(NZ*(NX-half)):w/(NZ*half);return r;}
function reduced(active,p,whole){const sm=D.params_mine.sector_minutes;let carry=new Float64Array(NX*NZ);const pieces=[];
 for(let a=0,i=0;a<T;a+=sm,i++){const seg=runField(active,p,a,a+sm,reduceState(carry,p.level));carry=seg[seg.length-1];pieces.push(i===0?seg:seg.slice(1));}
 return [].concat(...pieces);}
function damperRows(active,p){const A=D.params_her.relay_damper;let pr=0;const rows=[];for(let m=0;m<T;m++){let pulse=A.restLevy;for(const e of EV){if(!active[e.n])continue;if(m<=e.t&&e.t<m+1){const g=gateOf(e.S,p);pulse+=g==='commit'?10:(g==='buffer'?5:1);}}
 const spike=Math.max(0,(pulse-A.restLevy)/Math.max(1,A.restLevy));pr=(1-A.alpha)*pr+A.alpha*A.gain*spike;rows.push({minute:m+1,pulse,pressure:pr,limit:Math.max(.05,.2-.15*Math.min(1,pr/A.pressureLimit))});}return rows;}
function compute(active,p){const f=runField(active,p),o=obs(f),dm=damperRows(active,p);let rf=null,ro=null,res=null;
 rf=reduced(active,p);ro=obs(rf);let worst=0,wm=0;for(let m=0;m<=T;m++){const d=Math.abs(o.S140[m]-ro.S140[m]);if(d>worst){worst=d;wm=m;}}
 const lim=dm[clamp(wm-1,0,T-1)].limit;res={worst,minute:wm,limit:lim,coherent:worst<lim,rel:worst/Math.max(1e-12,Math.max(...o.S140))};
 return {fields:f,obs:o,rfields:rf,robs:ro,damper:dm,res,active:{...active},p:{...p}};}
const allOn=()=>{const a={};EV.forEach(e=>a[e.n]=true);return a;};
let SIM=compute(allOn(),DEF);

/* self-check vs Python */
const pyWhole=D.fields.whole;let chkMax=0;for(let m=0;m<=T;m++){for(let i=0;i<NX*NZ;i++){const d=Math.abs(SIM.fields[m][i]-pyWhole[m][Math.floor(i/NX)][i%NX]);if(d>chkMax)chkMax=d;}}
const pyR1=D.fields.R1;let chkR1=0;for(let m=0;m<=T;m++){for(let i=0;i<NX*NZ;i++){const d=Math.abs(SIM.rfields[m][i]-pyR1[m][Math.floor(i/NX)][i%NX]);if(d>chkR1)chkR1=d;}}
window.__CHECK={whole:chkMax,R1:chkR1};

/* ====================== 3D ENGINE ====================== */
const cv=$('#gl'),ctx=cv.getContext('2d');let VW=0,VH=0,DPR=1;
function resize(){DPR=Math.min(2,window.devicePixelRatio||1);VW=innerWidth;VH=innerHeight;cv.width=VW*DPR;cv.height=VH*DPR;ctx.setTransform(DPR,0,0,DPR,0,0);sizeTL();}
addEventListener('resize',resize);
const CAMS={broadcast:{az:Math.PI/2,el:.4,dist:172,t:[100,0,42],fov:54},sec140:{az:-.1,el:.2,dist:140,t:[110,2,42.5],fov:58},sec342:{az:-Math.PI/2,el:.78,dist:112,t:[100,0,42.5],fov:60},over:{az:Math.PI/2,el:1.45,dist:170,t:[100,0,42.5],fov:52},net:{az:-.5,el:.12,dist:62,t:[176,3,42.5],fov:62}};
const cam={az:Math.PI/2,el:.42,dist:150,t:[100,0,42],fov:54},camT={...CAMS.broadcast,t:[...CAMS.broadcast.t]};
let camName='broadcast',orbitAuto=false;
function setCam(n){camName=n;const c=CAMS[n];camT.az=c.az;camT.el=c.el;camT.dist=c.dist;camT.t=[...c.t];camT.fov=c.fov;$$('[data-cam]').forEach(b=>b.classList.toggle('on',b.dataset.cam===n));}
function camUpdate(dt){const k=1-Math.pow(.0015,dt);cam.az+=(camT.az-cam.az)*k;cam.el+=(camT.el-cam.el)*k;cam.dist+=(camT.dist-cam.dist)*k;cam.fov+=(camT.fov-cam.fov)*k;for(let i=0;i<3;i++)cam.t[i]+=(camT.t[i]-cam.t[i])*k;}
let P,Rr,Uu,Ff,FP;
function camSetup(){const ce=Math.cos(cam.el),se=Math.sin(cam.el);P=[cam.t[0]+cam.dist*ce*Math.cos(cam.az),cam.t[1]+cam.dist*se,cam.t[2]+cam.dist*ce*Math.sin(cam.az)];
 let f=[cam.t[0]-P[0],cam.t[1]-P[1],cam.t[2]-P[2]];const n=Math.hypot(...f);Ff=f.map(v=>v/n);let r=[Ff[2]*0-Ff[1]*0, 0,0];
 // right = f x up(0,1,0) = (f.z*0? ) compute explicitly
 r=[ -Ff[2], 0, Ff[0] ];const rn=Math.hypot(...r)||1;Rr=r.map(v=>v/rn);
 Uu=[Rr[1]*Ff[2]-Rr[2]*Ff[1],Rr[2]*Ff[0]-Rr[0]*Ff[2],Rr[0]*Ff[1]-Rr[1]*Ff[0]];
 // Rr x Ff gives down in this handedness; flip so up is +y
 if(Uu[1]<0)Uu=Uu.map(v=>-v);
 FP=(VH/2)/Math.tan(cam.fov*Math.PI/360);}
const NEAR=1;
function cp(p){const d=[p[0]-P[0],p[1]-P[1],p[2]-P[2]];return [d[0]*Rr[0]+d[1]*Rr[1]+d[2]*Rr[2],d[0]*Uu[0]+d[1]*Uu[1]+d[2]*Uu[2],d[0]*Ff[0]+d[1]*Ff[1]+d[2]*Ff[2]];}
function sp(c){return [VW/2+c[0]/c[2]*FP,VH/2-c[1]/c[2]*FP];}
function proj(p){const c=cp(p);return c[2]<NEAR?null:sp(c);}
function line(a,b){let ca=cp(a),cb=cp(b);if(ca[2]<NEAR&&cb[2]<NEAR)return null;if(ca[2]<NEAR){const t=(NEAR-ca[2])/(cb[2]-ca[2]);ca=[lerp(ca[0],cb[0],t),lerp(ca[1],cb[1],t),NEAR];}else if(cb[2]<NEAR){const t=(NEAR-cb[2])/(ca[2]-cb[2]);cb=[lerp(cb[0],ca[0],t),lerp(cb[1],ca[1],t),NEAR];}return [sp(ca),sp(cb),(ca[2]+cb[2])/2];}
function drawLines(segs,color,lw,alpha){ctx.strokeStyle=color;ctx.lineWidth=lw;ctx.globalAlpha=alpha;ctx.beginPath();for(const s of segs){const l=line(s[0],s[1]);if(l){ctx.moveTo(l[0][0],l[0][1]);ctx.lineTo(l[1][0],l[1][1]);}}ctx.stroke();ctx.globalAlpha=1;}
function polyLine(pts,close){const s=[];for(let i=0;i<pts.length-1;i++)s.push([pts[i],pts[i+1]]);if(close)s.push([pts[pts.length-1],pts[0]]);return s;}
/* rink geometry */
function rrect(x0,z0,x1,z1,r,y,n=8){const pts=[];const c=[[x1-r,z0+r,-Math.PI/2],[x1-r,z1-r,0],[x0+r,z1-r,Math.PI/2],[x0+r,z0+r,Math.PI]];for(const [cx,cz,a0] of c){for(let i=0;i<=n;i++){const a=a0+i*(Math.PI/2)/n;pts.push([cx+r*Math.cos(a),y,cz+r*Math.sin(a)]);}}return pts;}
const OUT=rrect(0,0,W,L,28,0);
const RINK_SEGS=(()=>{const s=[];const add=(a,b)=>s.push([a,b]);
 // lines
 add([100,0.02,0],[100,0.02,L]);add([75,0.02,0],[75,0.02,L]);add([125,0.02,0],[125,0.02,L]);add([11,0.02,2],[11,0.02,L-2]);add([189,0.02,2],[189,0.02,L-2]);
 const circ=(cx,cz,r,n=36)=>{const p=[];for(let i=0;i<=n;i++){const a=i*2*Math.PI/n;p.push([cx+r*Math.cos(a),0.02,cz+r*Math.sin(a)]);}return polyLine(p);};
 circ(100,42.5,15).forEach(x=>s.push(x));[[31,20.5],[31,64.5],[169,20.5],[169,64.5]].forEach(([x,z])=>circ(x,z,15).forEach(q=>s.push(q)));
 // creases
 [[11,1],[189,-1]].forEach(([x,d])=>{const p=[];for(let i=0;i<=16;i++){const a=-Math.PI/2+i*Math.PI/16;p.push([x+d*6*Math.cos(a),0.02,42.5+6*Math.sin(a)]);}polyLine(p).forEach(q=>s.push(q));});
 return s;})();
const BOARD_SEGS=(()=>{const s=[];for(let i=0;i<OUT.length;i++){const a=OUT[i],b=OUT[(i+1)%OUT.length];s.push([a,b]);s.push([[a[0],3.2,a[2]],[b[0],3.2,b[2]]]);s.push([[a[0],7,a[2]],[b[0],7,b[2]]]);if(i%2===0)s.push([a,[a[0],7,a[2]]]);}return s;})();
const BOWL=(()=>{const rings=[];for(let i=0;i<9;i++)rings.push(rrect(-8-i*3.6,-8-i*3.6,W+8+i*3.6,L+8+i*3.6,28+8+i*3.6,6+i*2.5,5));for(let j=0;j<7;j++)rings.push(rrect(-50-j*3.6,-50-j*3.6,W+50+j*3.6,L+50+j*3.6,28+50+j*3.6,38+j*2.6,5));return rings;})();
const BOWL_SEGS=[].concat(...BOWL.map(r=>polyLine(r,true)));
const NETS=[11,189].map((x,k)=>{const d=k?1:-1;const s=[];const y0=0.03,y1=4,z0=39.5,z1=45.5,xb=x+d*4.2;const pts=[[x,y0,z0],[x,y0,z1],[xb,y0,z1],[xb,y0,z0]];s.push(...polyLine(pts,true));const top=pts.map(p=>[p[0],y1,p[2]]);s.push(...polyLine(top,true));pts.forEach((p,i)=>s.push([p,top[i]]));for(let i=1;i<6;i++){const z=z0+i;s.push([[xb,y0,z],[xb,y1,z]]);s.push([[x,y1,z],[xb,y1,z]]);}return s;});
function sphereSegs(c,r,n=12){const s=[];for(let i=1;i<n/2;i++){const a=Math.PI*i/(n/2),rr=r*Math.sin(a),y=c[1]+r*Math.cos(a);const p=[];for(let j=0;j<=n;j++){const b=2*Math.PI*j/n;p.push([c[0]+rr*Math.cos(b),y,c[2]+rr*Math.sin(b)]);}s.push(...polyLine(p));}for(let j=0;j<n;j++){const b=2*Math.PI*j/n,p=[];for(let i=0;i<=n;i++){const a=Math.PI*i/n;p.push([c[0]+r*Math.sin(a)*Math.cos(b),c[1]+r*Math.cos(a),c[2]+r*Math.sin(a)*Math.sin(b)]);}s.push(...polyLine(p));}return s;}
const BALL=sphereSegs([207,9,42.5],5.5,12);
const PIN140=[232,17,42.5],PIN342=[100,58,-62];

/* ====================== SKELETONS (her 15-bone format) ====================== */
const SK=D.example_skeleton;const SKS=0.52;
const JN=Object.keys(SK.joints);const base={};JN.forEach(j=>base[j]=[(SK.joints[j][0]-40)*SKS,SK.joints[j][1]*SKS,(SK.joints[j][2]-30)*SKS]);
function rng(seed){return function(){seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};}
/* Track-Generator algorithm: bounded random nodes + loop closure, Catmull-Rom (uniform) */
const TB={xMin:10,xMax:190,zMin:6,zMax:79};
function genTrack(seed,n=8){const R=rng(seed);const pts=[];for(let i=0;i<n;i++)pts.push([TB.xMin+R()*(TB.xMax-TB.xMin),TB.zMin+R()*(TB.zMax-TB.zMin)]);return pts;}
function cr(p0,p1,p2,p3,t){const t2=t*t,t3=t2*t;return [0,1].map(k=>.5*((2*p1[k])+(-p0[k]+p2[k])*t+(2*p0[k]-5*p1[k]+4*p2[k]-p3[k])*t2+(-p0[k]+3*p1[k]-3*p2[k]+p3[k])*t3));}
function sampleCurve(pts,N=400){const n=pts.length;const out=[];for(let i=0;i<N;i++){const f=i/N*n,k=Math.floor(f),t=f-k;out.push(cr(pts[(k-1+n)%n],pts[k],pts[(k+1)%n],pts[(k+2)%n],t));}
 const len=[0];for(let i=1;i<=N;i++){const a=out[i-1],b=out[i%N];len.push(len[i-1]+Math.hypot(b[0]-a[0],b[1]-a[1]));}return {s:out,len,total:len[N]};}
function atCurve(c,d){d=((d%c.total)+c.total)%c.total;let lo=0,hi=c.len.length-1;while(hi-lo>1){const m=(lo+hi)>>1;if(c.len[m]<=d)lo=m;else hi=m;}const N=c.s.length;const a=c.s[lo%N],b=c.s[(lo+1)%N];const f=(d-c.len[lo])/Math.max(1e-9,c.len[lo+1]-c.len[lo]);return {x:lerp(a[0],b[0],f),z:lerp(a[1],b[1],f),h:Math.atan2(b[0]-a[0],b[1]-a[1])};}
const SKATERS=[];[['COL',[11,12,13]],['NJD',[21,22,23]]].forEach(([team,seeds])=>seeds.forEach((s,i)=>{const c=sampleCurve(genTrack(s*7919));SKATERS.push({team,curve:c,off:i*c.total/3+(team==='NJD'?c.total/6:0),speed:19+i*2.5,x:100,z:42,h:0,ph:i*1.7,vx:0,vz:0,pos:null});}));
const USER={x:60,z:42.5,h:Math.PI/2,vx:0,vz:0,ph:0,hx:1,hz:0};
function pose(x,z,h,ph,moving,team,extra){const out={};const sh=Math.sin(h),ch=Math.cos(h);const sw=moving?Math.sin(ph):0;const lift=moving?Math.max(0,Math.sin(ph)):0,lift2=moving?Math.max(0,-Math.sin(ph)):0;
 const lean=moving?1.2:0;
 for(const j of JN){let [bx,by,bz]=base[j];let dz=0,dy=0,dx=0;
  if(j==='r_ankle'){dz=sw*3.4;dy=lift*.9;}else if(j==='l_ankle'){dz=-sw*3.4;dy=lift2*.9;}else if(j==='r_knee'){dz=sw*1.8;}else if(j==='l_knee'){dz=-sw*1.8;}
  else if(j==='r_wrist'||j==='r_elbow'){dz=-sw*(j==='r_wrist'?2.6:1.3);}else if(j==='l_wrist'||j==='l_elbow'){dz=sw*(j==='l_wrist'?2.6:1.3);}
  if(by>3.5)dz+=lean*(by/6);if(extra&&extra.shoot){if(j==='r_wrist'||j==='l_wrist'){dz+=extra.shoot*5;}}
  const lx=bx+dx,lz=bz+dz;out[j]=[x+lx*ch+lz*sh,by+dy,z-lx*sh+lz*ch];}
 return out;}
function drawSkeleton(pj,team,alpha){const col=team==='COL'?'#4aa3df':(team==='NJD'?'#ff6b70':'#00f3ff');const segs=SK.bones.map(([a,b])=>[pj[a],pj[b]]);
 ctx.globalCompositeOperation='lighter';drawLines(segs,'#00f3ff',2.2,.6*alpha);drawLines([[pj.l_shoulder,pj.r_shoulder],[pj.l_hip,pj.r_hip]],col,3.4,.9*alpha);
 const hp=proj(pj.head);if(hp){ctx.fillStyle=col;ctx.globalAlpha=.85*alpha;ctx.beginPath();ctx.arc(hp[0],hp[1],Math.max(2,FP*1.7/Math.max(1,cp(pj.head)[2])),0,7);ctx.fill();ctx.globalAlpha=1;}
 for(const j of JN){const q=proj(pj[j]);if(q){ctx.fillStyle='rgba(0,243,255,.6)';ctx.globalAlpha=alpha;ctx.fillRect(q[0]-1.4,q[1]-1.4,2.8,2.8);ctx.globalAlpha=1;}}
 // ice shadow
 const sh=proj([pj.hip[0],0.05,pj.hip[2]]);if(sh){ctx.fillStyle='rgba(0,0,0,.3)';ctx.beginPath();ctx.ellipse(sh[0],sh[1],FP*2.4/Math.max(1,cp(pj.hip)[2]),FP*.9/Math.max(1,cp(pj.hip)[2]),0,0,7);ctx.fill();}
 ctx.globalCompositeOperation='source-over';}

/* ====================== GAME STATE ====================== */
let VIEW='menu',gt=0,playing=false,speed=1,lastTs=0,rt=0;
let goalSeq=null,lastGt=0,flashV=0;const puck={x:100,z:42.5,y:.4,vx:0,vz:0,carrier:0,passT:0,from:null,to:null};
let freeMode=false,fsGoals=0,fsField=new Float64Array(NX*NZ),keys={};
function fmtClock(m){const p=Math.min(3,Math.floor(m/20)+1);const r=Math.max(0,20*p-m);const mm=Math.floor(r),ss=Math.floor((r-mm)*60);return [['1ST','2ND','3RD'][p-1],String(mm).padStart(2,'0')+':'+String(ss).padStart(2,'0')];}
function activeScore(m){let c=0,n=0;for(const e of EV){if(!SIM.active[e.n])continue;const g=gateOf(e.S,SIM.p);if(e.t<=m){if(e.team==='COL')c++;else n++;}}return [c,n];}
function fieldAt(m){const f=SIM.fields,k=clamp(Math.floor(m),0,T-1),t=m-k;const a=f[k],b=f[k+1];const o=new Float64Array(a.length);for(let i=0;i<a.length;i++)o[i]=lerp(a[i],b[i],t);return o;}
function tempoAt(arr,m){const k=clamp(Math.floor(m),0,T-1);return lerp(arr[k],arr[k+1],m-k);}
function triggerGoal(e){goalSeq={e,t0:performance.now(),dur:3200};const s=SKATERS.filter(q=>q.team===e.team)[0];goalSeq.sk=s;goalSeq.targetX=e.end==='east'?160:40;goalSeq.targetZ=42.5+(e.n%2?9:-9);goalSeq.netX=e.end==='east'?190:10;
 const g=gateOf(e.S,SIM.p);const nm=e.scorer.toUpperCase();$('#gbN').textContent=nm;const sa=e.score_after;$('#gbS').textContent=(e.team==='COL'?'Colorado':'New Jersey')+' · '+sa[0]+'–'+sa[1]+' · '+['1st','2nd','3rd'][e.period-1]+' period · Oasis S='+e.S.toFixed(3)+' '+g.toUpperCase();
 const b=$('#goalBanner');b.classList.remove('on');void b.offsetWidth;b.classList.add('on');flashV=1;if(VIEW==='game'&&$('#tAuto').checked){setCam(e.end==='east'?'net':'sec140');if(e.end==='west'){camT.az=Math.PI+.5;camT.t=[24,3,42.5];camT.dist=62;}}
 setTimeout(()=>{b.classList.remove('on');if(VIEW==='game'&&$('#tAuto').checked)setCam('broadcast');},3200);}
function heatColor(v){const t=clamp(v/.35,0,1);const r=Math.round(lerp(10,t>.6?255:0,t)),g=Math.round(lerp(60,t>.7?255:243,t*.9)),b=Math.round(lerp(120,255,t));return [r,g,b];}
function drawMesh(field){const polys=[];const cw=W/NX,ch=L/NZ;const maxH=10;
 for(let z=0;z<NZ;z++)for(let x=0;x<NX;x++){const v=field[z*NX+x];const x0=x*cw+.4,x1=(x+1)*cw-.4,z0=z*ch+.4,z1=(z+1)*ch-.4;const h=.06+clamp(v/.35,0,1)*maxH;const col=heatColor(v);
  const top=[[x0,h,z0],[x1,h,z0],[x1,h,z1],[x0,h,z1]];const bot=[[x0,.05,z0],[x1,.05,z0],[x1,.05,z1],[x0,.05,z1]];
  const faces=[[top,1],[[bot[0],bot[1],top[1],top[0]],.6],[[bot[1],bot[2],top[2],top[1]],.45],[[bot[2],bot[3],top[3],top[2]],.6],[[bot[3],bot[0],top[0],top[3]],.45]];
  for(const [f,sh] of faces){const pp=f.map(proj);if(pp.some(q=>!q))continue;let d=0;for(const q of f){d+=cp(q)[2];}polys.push({pp,d:d/4,col,sh,v});}}
 polys.sort((a,b)=>b.d-a.d);for(const p of polys){const a=.12+clamp(p.v/.35,0,1)*.55;ctx.fillStyle=`rgba(${p.col[0]*p.sh|0},${p.col[1]*p.sh|0},${p.col[2]*p.sh|0},${a})`;ctx.strokeStyle=`rgba(0,243,255,${.12+a*.3})`;ctx.lineWidth=.7;ctx.beginPath();ctx.moveTo(p.pp[0][0],p.pp[0][1]);for(let i=1;i<4;i++)ctx.lineTo(p.pp[i][0],p.pp[i][1]);ctx.closePath();ctx.fill();ctx.stroke();}}
function label(txt,p,col){const q=proj(p);if(!q)return;ctx.font='700 14px "Barlow Condensed","Arial Narrow",Arial';const w=ctx.measureText(txt).width+10;ctx.fillStyle='rgba(2,6,16,.8)';ctx.fillRect(q[0]-w/2,q[1]-26,w,18);ctx.strokeStyle=col;ctx.lineWidth=1;ctx.strokeRect(q[0]-w/2,q[1]-26,w,18);ctx.fillStyle=col;ctx.fillText(txt,q[0]-w/2+5,q[1]-12);ctx.beginPath();ctx.moveTo(q[0],q[1]-8);ctx.lineTo(q[0]-5,q[1]-1);ctx.lineTo(q[0]+5,q[1]-1);ctx.fill();}

function updateSkaters(dt,tm){
 SKATERS.forEach((s,i)=>{const d=atCurve(s.curve,s.off+tm*s.speed);const prevx=s.x,prevz=s.z;s.x=d.x;s.z=d.z;s.h=d.h;s.ph=tm*s.speed*.55+i;s.moving=true;});
 if(goalSeq&&!freeMode){const k=clamp((performance.now()-goalSeq.t0)/goalSeq.dur,0,1);const s=goalSeq.sk;if(k<.35){const f=k/.35;s.x=lerp(s.x,goalSeq.targetX,f);s.z=lerp(s.z,goalSeq.targetZ,f);s.h=Math.atan2(goalSeq.netX-s.x,42.5-s.z);}else{s.x=goalSeq.targetX;s.z=goalSeq.targetZ;s.h=Math.atan2(goalSeq.netX-s.x,42.5-s.z);s.moving=k<.4;}}
}
function updatePuck(dt,tm){
 if(freeMode){puck.x+=puck.vx*dt;puck.z+=puck.vz*dt;puck.vx*=Math.pow(.55,dt);puck.vz*=Math.pow(.55,dt);puck.z=clamp(puck.z,2,L-2);
  const sp=Math.hypot(puck.vx,puck.vz);const du=Math.hypot(puck.x-USER.x,puck.z-USER.z);if(sp<40&&du<5){puck.x=USER.x+USER.hx*3.2;puck.z=USER.z+USER.hz*3.2;puck.vx=puck.vz=0;}
  if(puck.x<2||puck.x>W-2){const east=puck.x>W-2;if(Math.abs(puck.z-42.5)<3.2&&Math.abs(puck.vx)>1){userGoal(east?'east':'west');}puck.x=clamp(puck.x,3,W-3);puck.vx*=-.5;}return;}
 if(goalSeq){const k=clamp((performance.now()-goalSeq.t0)/goalSeq.dur,0,1);const s=goalSeq.sk;if(k<.35){puck.x=s.x+Math.sin(s.h)*3;puck.z=s.z+Math.cos(s.h)*3;}else if(k<.55){const f=(k-.35)/.2;puck.x=lerp(goalSeq.targetX,goalSeq.netX+(goalSeq.netX>100?2:-2),f);puck.z=lerp(goalSeq.targetZ,42.5,f);puck.y=.4+Math.sin(f*Math.PI)*2;}else{puck.x=goalSeq.netX+(goalSeq.netX>100?2:-2);puck.z=42.5;puck.y=.4;}return;}
 const ci=Math.floor(tm/4.5)%SKATERS.length;const c=SKATERS[ci];const nx=SKATERS[(ci+1)%SKATERS.length];const f=(tm/4.5)%1;
 if(f<.8){puck.x=c.x+Math.sin(c.h)*3.2;puck.z=c.z+Math.cos(c.h)*3.2;}else{const g=(f-.8)/.2;puck.x=lerp(c.x,nx.x,g);puck.z=lerp(c.z,nx.z,g);}puck.y=.4;}
function userGoal(end){fsGoals++;const [ix,iz]=netCell(end);fsField[iz*NX+ix]+=.7;$('#fsG').textContent=fsGoals;const b=$('#goalBanner');$('#gbN').textContent='YOU';$('#gbS').textContent='Free skate · not part of the 10/28 record · impulse S=0.70 → mesh';b.classList.remove('on');void b.offsetWidth;b.classList.add('on');flashV=1;setTimeout(()=>b.classList.remove('on'),3200);puck.x=100;puck.z=42.5;puck.vx=puck.vz=0;}

function drawScene(dt,tm,field,opts){
 camSetup();
 const g=ctx.createLinearGradient(0,0,0,VH);g.addColorStop(0,'#02040a');g.addColorStop(.55,'#071433');g.addColorStop(1,'#0a1d44');ctx.fillStyle=g;ctx.fillRect(0,0,VW,VH);
 // arena light sync: pulses on goals
 if(flashV>0){const r=ctx.createRadialGradient(VW/2,VH*.05,10,VW/2,VH*.05,VH);r.addColorStop(0,`rgba(0,243,255,${.35*flashV})`);r.addColorStop(1,'transparent');ctx.fillStyle=r;ctx.fillRect(0,0,VW,VH);}
 if(!opts||opts.bowl!==false)drawLines(BOWL_SEGS,'#1b3d7a',1,.55);
 // ice
 const ip=OUT.map(proj);if(!ip.some(q=>!q)){const ig=ctx.createLinearGradient(0,VH*.3,0,VH*.9);ig.addColorStop(0,'rgba(120,180,230,.20)');ig.addColorStop(1,'rgba(200,235,255,.28)');ctx.fillStyle=ig;ctx.beginPath();ip.forEach((q,i)=>i?ctx.lineTo(q[0],q[1]):ctx.moveTo(q[0],q[1]));ctx.closePath();ctx.fill();}
 ctx.globalCompositeOperation='lighter';
 drawLines(RINK_SEGS.slice(0,1),'#ff3b4f',3,.85);drawLines(RINK_SEGS.slice(1,3),'#3b8dff',3,.8);drawLines(RINK_SEGS.slice(3,5),'#ff3b4f',1.4,.7);drawLines(RINK_SEGS.slice(5),'#8fc8ff',1.2,.55);
 drawLines(BOARD_SEGS,'#00f3ff',1.1,.55);
 ctx.globalCompositeOperation='source-over';
 if(!opts||opts.mesh!==false)drawMesh(field);
 ctx.globalCompositeOperation='lighter';
 NETS.forEach((n,k)=>{let boost=0;if(goalSeq&&!freeMode){const east=goalSeq.e.end==='east';if((k===1)===east){const kk=(performance.now()-goalSeq.t0)/goalSeq.dur;if(kk>.5&&kk<.9)boost=1;}}drawLines(n,boost?'#ffffff':'#ffd2d8',boost?2.4:1.3,boost?1:.8);});
 if($('#tBall').checked||VIEW==='menu')drawLines(BALL,'#ffc83d',1.1,.7);
 ctx.globalCompositeOperation='source-over';
 // cones + pins
 if(VIEW!=='menu'&&$('#tCone').checked){ctx.globalCompositeOperation='lighter';const c140=[[133,0,2],[200,0,2],[200,0,83],[133,0,83]];drawLines(polyLine(c140,true).map(s=>[[s[0][0],.1,s[0][2]],[s[1][0],.1,s[1][2]]]),'#00f3ff',1.6,.65);drawLines(c140.map(p=>[PIN140,[p[0],0,p[2]]]),'#00f3ff',.8,.18);drawLines(OUT.filter((_,i)=>i%6===0).map(p=>[PIN342,p]),'#ffc83d',.8,.12);ctx.globalCompositeOperation='source-over';label('SEC 140 · R12 S4',PIN140,'#00f3ff');label('SEC 342 · R6 S7',PIN342,'#ffc83d');if($('#tBall').checked)label('EPCOT BALL (toggle node)',[207,16,42.5],'#ffc83d');}
 // skaters
 if(!opts||opts.skel!==false){const all=SKATERS.map(s=>({pj:pose(s.x,s.z,s.h,s.ph,s.moving!==false,s.team),team:s.team}));if(freeMode)all.push({pj:pose(USER.x,USER.z,USER.h,USER.ph,Math.hypot(USER.vx,USER.vz)>2,'USER',{shoot:USER.shoot||0}),team:'USER'});
  all.sort((a,b)=>cp(b.pj.hip)[2]-cp(a.pj.hip)[2]);all.forEach(a=>drawSkeleton(a.pj,a.team,1));}
 // puck
 {const q=proj([puck.x,puck.y,puck.z]);if(q){const r=Math.max(2.5,FP*1.4/Math.max(1,cp([puck.x,0,puck.z])[2]));ctx.fillStyle='#000';ctx.strokeStyle='#00f3ff';ctx.lineWidth=1.5;ctx.beginPath();ctx.ellipse(q[0],q[1],r*1.6,r*.8,0,0,7);ctx.fill();ctx.stroke();}}
 if(flashV>0){flashV=Math.max(0,flashV-dt*1.6);$('#flash').style.opacity=flashV*.55;}else $('#flash').style.opacity=0;
}

/* ====================== TIMELINE ====================== */
const tlc=$('#tlc'),tctx=tlc.getContext('2d');let TW=0,TH=0;
function sizeTL(){const r=tlc.getBoundingClientRect();TW=r.width;TH=r.height;tlc.width=TW*DPR;tlc.height=TH*DPR;tctx.setTransform(DPR,0,0,DPR,0,0);}
function drawTL(){if(!TW)return;tctx.clearRect(0,0,TW,TH);const X=m=>m/T*TW;tctx.fillStyle='rgba(0,243,255,.05)';[1,3].forEach(p=>tctx.fillRect(X((p-1)*20),0,X(20),TH));
 tctx.strokeStyle='#2a4a82';tctx.lineWidth=1;[20,40].forEach(m=>{tctx.beginPath();tctx.moveTo(X(m),0);tctx.lineTo(X(m),TH);tctx.stroke();});
 tctx.font='700 12px Arial Narrow,Arial';tctx.fillStyle='#6f87ad';['1ST','2ND','3RD'].forEach((t,i)=>tctx.fillText(t,X(i*20)+6,12));
 const o=SIM.obs;const mx=Math.max(...o.S140,.001);const curve=(arr,col,sc)=>{tctx.strokeStyle=col;tctx.lineWidth=1.6;tctx.beginPath();arr.forEach((v,i)=>{const x=X(i),y=TH-4-(v/mx)*(TH-18)*sc;i?tctx.lineTo(x,y):tctx.moveTo(x,y);});tctx.stroke();};curve(o.S140,'#00f3ff',1);curve(o.S342.map(v=>v*1),'#ffc83d',1);
 EV.forEach(e=>{if(!SIM.active[e.n])return;const g=gateOf(e.S,SIM.p),x=X(e.t),col=e.team==='COL'?'#4aa3df':'#ff6b70';tctx.fillStyle=col;tctx.beginPath();tctx.moveTo(x,TH-2);tctx.lineTo(x-5,TH-12);tctx.lineTo(x+5,TH-12);tctx.fill();tctx.strokeStyle=g==='commit'?'#00f3ff':g==='buffer'?'#ffc83d':'#889';tctx.lineWidth=1.5;tctx.beginPath();tctx.arc(x,TH-17,3.5,0,7);tctx.stroke();
  if(e.t_unc>0){tctx.fillStyle='rgba(255,255,255,.08)';tctx.fillRect(X(e.t-e.t_unc),TH-10,X(e.t_unc*2),8);}});
 tctx.strokeStyle='#fff';tctx.lineWidth=2;tctx.beginPath();tctx.moveTo(X(gt),0);tctx.lineTo(X(gt),TH);tctx.stroke();}
let drag=false;function tlSeek(ev){const r=tlc.getBoundingClientRect();gt=clamp((ev.clientX-r.left)/r.width*T,0,T);lastGt=gt;goalSeq=null;}
tlc.addEventListener('mousedown',e=>{drag=true;tlSeek(e);});addEventListener('mousemove',e=>{if(drag)tlSeek(e);});addEventListener('mouseup',()=>drag=false);

/* ====================== UI WIRING ====================== */
function buildFeed(){const f=$('#feed');f.innerHTML='';EV.forEach(e=>{const g=gateOf(e.S,SIM.p),on=SIM.active[e.n];const d=document.createElement('div');d.className='it2';d.style.opacity=on?1:.35;
 d.innerHTML=`<div class="h"><b class="${e.team==='COL'?'col-t':'njd-t'} it">${e.team} · ${e.scorer}</b><span>${e.score_after[0]}–${e.score_after[1]}</span><span class="g g-${g}">${g.toUpperCase()} ${e.S.toFixed(3)}</span></div><small>P${e.period} · min ${e.t.toFixed(1)}${e.t_unc?' ±'+e.t_unc.toFixed(1):' (exact)'} · ${e.type.replace('_','-')} · N ${e.N.toFixed(1)} T ${e.T_.toFixed(2)} C ${e.C.toFixed(1)} R ${e.R.toFixed(2)}<br>♪ ${e.soundtrack_estimate}</small>`;
 d.onclick=()=>{gt=Math.max(0,e.t-.6);lastGt=gt;goalSeq=null;playing=true;$('#bPlay span').textContent='❚❚ Pause';};f.appendChild(d);});}
function hud(){const [c,n]=activeScore(gt);$('#scCOL').textContent=c;$('#scNJD').textContent=n;const [p,cl]=fmtClock(Math.min(gt,59.999));$('#scP').textContent=p;$('#scC').textContent=cl;$('#gt').textContent='Game min '+gt.toFixed(1)+' / 60';
 const o=SIM.obs,mx=Math.max(...o.S140,.001);const a=tempoAt(o.S140,gt),b=tempoAt(o.S342,gt);$('#m140').textContent=a.toFixed(4);$('#m342').textContent=b.toFixed(4);$('#b140').style.width=(a/mx*100)+'%';$('#b342').style.width=(b/mx*100)+'%';
 const dm=SIM.damper[clamp(Math.floor(gt),0,T-1)];$('#mP').textContent=dm.pressure.toFixed(3);$('#bP').style.width=clamp(dm.pressure/.8,0,1)*100+'%';$('#mL').textContent=dm.limit.toFixed(3);$('#bL').style.width=dm.limit/.2*100+'%';
 const sector=Math.floor(gt/D.params_mine.sector_minutes);$('#s1t').textContent='sector '+(sector+1)+'/12 · min '+sector*5+'–'+(sector*5+5);$('#s2t').textContent='carry-in '+SIM.p.level+' (reduced state only)';$('#s3t').textContent='D '+SIM.p.D+' · decay '+SIM.p.decay+' · '+SIM.p.spm+' sub-steps/min';
 $('#s4t').textContent='residual '+SIM.res.worst.toFixed(4)+' vs limit '+SIM.res.limit.toFixed(3)+' → '+(SIM.res.coherent?'coherent':'ISOLATE');['#st1','#st2','#st3','#st4'].forEach((s,i)=>$(s).classList.toggle('act',Math.floor(performance.now()/500)%4===i));}

function go(v){VIEW=v;freeMode=v==='free';$$('.view').forEach(x=>x.classList.remove('on'));if(v==='free'){$('#v-free').classList.add('on');$('#v-game').classList.add('on');$('#score').style.display='none';$('#right').style.display='none';$('#bottom').style.display='none';$('#left').style.top='56px';$('#left').style.left='auto';$('#left').style.right='14px';$('#left .panel:nth-child(2)').style.display='none';}
 else{$('#v-'+v).classList.add('on');if(v==='game'){$('#score').style.display='flex';$('#right').style.display='flex';$('#bottom').style.display='flex';$('#left').style.top='122px';$('#left').style.left='18px';$('#left').style.right='auto';$('#left .panel:nth-child(2)').style.display='block';}}
 $$('#nav button').forEach(b=>b.classList.toggle('on',b.dataset.v===v||(v==='free'&&b.dataset.v==='free')));
 if(v==='lab')labRender();if(v==='audit')buildAudit();if(v==='fw')buildFW();if(v==='game'){setCam('broadcast');sizeTL();}if(v==='free'){setCam('broadcast');camT.t=[100,0,42];camT.dist=165;puck.x=100;puck.z=42.5;puck.vx=puck.vz=0;}
 if(v==='menu'){cam.az=0;}if(window.__oroV2)window.__oroV2.onView(v);history.replaceState(null,'','#'+v);}
$$('#nav button').forEach(b=>b.onclick=()=>go(b.dataset.v));$$('[data-go]').forEach(b=>b.onclick=()=>{if(b.dataset.sport&&window.__oroV2)window.__oroV2.setSport(b.dataset.sport);go(b.dataset.go);if(b.dataset.go==='game'){gt=0;playing=true;$('#bPlay span').textContent='❚❚ Pause';}});
$$('[data-cam]').forEach(b=>b.onclick=()=>setCam(b.dataset.cam));
$('#bPlay').onclick=()=>{playing=!playing;$('#bPlay span').textContent=playing?'❚❚ Pause':'▶ Play';};$('#bRst').onclick=()=>{gt=0;lastGt=0;goalSeq=null;};$('#spd').onchange=e=>speed=+e.target.value;
let dragC=false,lx=0,ly=0;cv.addEventListener('mousedown',e=>{dragC=true;lx=e.clientX;ly=e.clientY;});addEventListener('mouseup',()=>dragC=false);addEventListener('mousemove',e=>{if(!dragC||VIEW==='menu')return;camT.az-=(e.clientX-lx)*.006;camT.el=clamp(camT.el+(e.clientY-ly)*.005,.05,1.5);lx=e.clientX;ly=e.clientY;});
cv.addEventListener('wheel',e=>{camT.dist=clamp(camT.dist*(1+e.deltaY*.001),25,320);e.preventDefault();},{passive:false});
addEventListener('keydown',e=>{keys[e.key.toLowerCase()]=true;if(freeMode){if(e.code==='Space'){const s=Math.hypot(USER.vx,USER.vz);puck.x=USER.x+USER.hx*3.5;puck.z=USER.z+USER.hz*3.5;puck.vx=USER.hx*160;puck.vz=USER.hz*160;USER.shoot=1;setTimeout(()=>USER.shoot=0,200);e.preventDefault();}if(e.key==='r'||e.key==='R'){puck.x=USER.x+USER.hx*3.5;puck.z=USER.z+USER.hz*3.5;puck.vx=puck.vz=0;}}if(VIEW==='game'&&e.code==='Space'){$('#bPlay').click();e.preventDefault();}});addEventListener('keyup',e=>keys[e.key.toLowerCase()]=false);

/* LAB */
let LABA=allOn(),LABP={...DEF};
function labRender(){const gl=$('#labGoals');gl.innerHTML='';EV.forEach(e=>{const l=document.createElement('label');l.className='chk';l.style.margin='2px 0';l.innerHTML=`<input type="checkbox" ${LABA[e.n]?'checked':''}> #${e.n} ${e.team} ${e.scorer} · P${e.period} · S ${e.S.toFixed(3)} <span class="g-${gateOf(e.S,LABP)}" style="margin-left:auto;font-weight:700">${gateOf(e.S,LABP).toUpperCase()}</span>`;l.querySelector('input').onchange=ev=>{LABA[e.n]=ev.target.checked;labRun();};gl.appendChild(l);});labRun(true);}
function labRun(skipBuild){const p=LABP;$('#oC').textContent=p.commit.toFixed(3);$('#oA').textContent=p.admit.toFixed(2);$('#oD').textContent=p.D.toFixed(2);$('#oS').textContent=p.spm;const S=compute(LABA,p);LABS=S;
 if(!skipBuild){$$('#labGoals .chk').forEach((l,i)=>{const g=gateOf(EV[i].S,p);const s=l.querySelector('span');s.className='g-'+g;s.textContent=g.toUpperCase();});}
 const cvs=$('#labChart'),c=cvs.getContext('2d');const w=cvs.width,h=cvs.height;c.clearRect(0,0,w,h);c.fillStyle='#050c1c';c.fillRect(0,0,w,h);const pad=44;const base=SIM_PY;const mx=Math.max(...base.S140,...S.obs.S140)*1.1;const X=m=>pad+m/T*(w-pad-10),Y=v=>h-30-(v/mx)*(h-56);
 c.strokeStyle='#17305f';c.fillStyle='#6f87ad';c.font='13px Arial Narrow,Arial';for(let i=0;i<=4;i++){const v=mx*i/4;c.beginPath();c.moveTo(pad,Y(v));c.lineTo(w-10,Y(v));c.stroke();c.fillText(v.toFixed(3),4,Y(v)+4);}for(let m=0;m<=60;m+=10){c.fillText(m,X(m)-6,h-12);}[20,40].forEach(m=>{c.strokeStyle='#2a4a82';c.beginPath();c.moveTo(X(m),10);c.lineTo(X(m),h-30);c.stroke();});
 const ln=(arr,col,lw,dash)=>{c.strokeStyle=col;c.lineWidth=lw;c.setLineDash(dash||[]);c.beginPath();arr.forEach((v,i)=>i?c.lineTo(X(i),Y(v)):c.moveTo(X(i),Y(v)));c.stroke();c.setLineDash([]);};
 ln(base.S140,'#4d6a99',1.6,[5,4]);ln(base.S342,'#7a6a3a',1.2,[5,4]);ln(S.obs.S140,'#00f3ff',2.4);ln(S.obs.S342,'#ffc83d',2);ln(S.robs.S140,'#ff4fd8',1.6,[2,3]);
 EV.forEach(e=>{c.fillStyle=LABA[e.n]?(e.team==='COL'?'#4aa3df':'#ff6b70'):'#333';c.beginPath();c.moveTo(X(e.t),h-30);c.lineTo(X(e.t)-5,h-40);c.lineTo(X(e.t)+5,h-40);c.fill();});
 c.font='700 14px Arial Narrow,Arial';[['#00f3ff','Sec 140 cone (this run)'],['#ffc83d','Sec 342 cone ×0.5 (this run)'],['#ff4fd8','Sec 140 recombined from '+p.level+' sectors'],['#4d6a99','Python baseline (dashed)']].forEach(([col,t],i)=>{const cx=pad+10+(i%2)*330,cy=14+Math.floor(i/2)*18;c.fillStyle=col;c.fillRect(cx,cy,14,4);c.fillText(t,cx+20,cy+6);});
 const pk=Math.max(...S.obs.S140),pm=S.obs.S140.indexOf(pk);const tb=$('#labTbl');tb.innerHTML=`<tr><th>Readout</th><th>This run</th><th>Python baseline</th></tr><tr><td>Peak Sec 140 cone</td><td>${pk.toFixed(5)} @ min ${pm}</td><td>${SIM_PY.S140.reduce((a,b)=>Math.max(a,b)).toFixed(5)} @ min ${SIM_PY.S140.indexOf(Math.max(...SIM_PY.S140))}</td></tr><tr><td>Peak Sec 342 cone (×0.5)</td><td>${Math.max(...S.obs.S342).toFixed(5)}</td><td>${Math.max(...SIM_PY.S342).toFixed(5)}</td></tr><tr><td>Mesh total @ min 60</td><td>${S.obs.TOTAL[60].toFixed(4)}</td><td>${SIM_PY.TOTAL[60].toFixed(4)}</td></tr><tr><td>Δ reconcile (${p.level}) worst |residual|</td><td>${S.res.worst.toFixed(5)} @ min ${S.res.minute} (${(S.res.rel*100).toFixed(1)}% of peak)</td><td>—</td></tr><tr><td>Damped coherence limit there</td><td>${S.res.limit.toFixed(4)} → <b style="color:${S.res.coherent?'#5cff9c':'#ff6b70'}">${S.res.coherent?'coherent (recombine accepted)':'incoherent (isolate sector)'}</b></td><td>—</td></tr><tr><td>Gates</td><td>${['commit','buffer','recycle'].map(g=>g+' '+EV.filter(e=>gateOf(e.S,p)===g).length).join(' · ')}</td><td>commit 4 · buffer 3 · recycle 0</td></tr>`;
 $('#labChk').innerHTML=`JS-port self-check vs Python at default settings: max |Δ| whole-field = <b>${chkMax.toExponential(2)}</b>, R1 recombined field = <b>${chkR1.toExponential(2)}</b> ${chkMax<2e-7&&chkR1<2e-7?'✔ identical (to the 7-decimal precision shipped in ui_data.json)':'⚠ differs'}.`;}
let LABS=null;const SIM_PY={S140:D.obs.S140,S342:D.obs.S342,TOTAL:D.obs.TOTAL};
$('#pC').oninput=e=>{LABP.commit=+e.target.value;labRun();};$('#pA').oninput=e=>{LABP.admit=+e.target.value;labRun();};$('#pD').oninput=e=>{LABP.D=+e.target.value;labRun();};$('#pS').oninput=e=>{LABP.spm=+e.target.value;labRun();};$('#pR').onchange=e=>{LABP.level=e.target.value;labRun();};
$('#labReset').onclick=()=>{LABA=allOn();LABP={...DEF};$('#pC').value=DEF.commit;$('#pA').value=DEF.admit;$('#pD').value=DEF.D;$('#pS').value=DEF.spm;$('#pR').value=DEF.level;labRender();};
$('#labGo').onclick=()=>{SIM=compute(LABA,LABP);buildFeed();go('game');gt=0;lastGt=0;playing=true;$('#bPlay span').textContent='❚❚ Pause';};

/* AUDIT + FRAMEWORK pages */
function buildAudit(){const A=D.audit;$('#auditPage').innerHTML=`<h2 class="it">Data <em>Audit</em></h2><p class="l">What sports data exists in Caitlyn's public repos (42 repos scanned: every file searched for NHL / hockey / puck / goalie / Stanley / NBA / NFL / MLB / soccer / football / baseball / basketball / tennis / golf / lacrosse / team names). <b>Phase 1</b> used only her repos (tables below). <b>Phase 2</b> adds public data and her Drive — see the phase 2 table first.</p>${window.__V2__?v2Audit():''}<h3 class="it" style="color:var(--gold)">Phase 1 · repo-only coverage</h3>
 <div class="grid">${A.coverage.map(c=>`<div class="cov ${c.has?'has':'none'}"><h4>${c.sport}</h4><p><b style="color:${c.has?'#5cff9c':'#8a96ab'}">${c.status}</b><br>${c.note}</p></div>`).join('')}</div>
 <h3 class="it" style="margin-top:18px;color:var(--gold)">NHL data found</h3><table class="t"><tr><th>Item</th><th>Status</th><th>Where (repo / path)</th></tr>${A.nhl.map(r=>`<tr><td>${r[0]}</td><td class="${r[1]}">${r[2]}</td><td><code>${r[3]}</code></td></tr>`).join('')}</table>
 <h3 class="it" style="color:var(--gold)">Repo assets this build reuses</h3><table class="t"><tr><th>Asset</th><th>What it is</th><th>Used here as</th></tr>${A.assets.map(r=>`<tr><td><code>${r[0]}</code></td><td>${r[1]}</td><td>${r[2]}</td></tr>`).join('')}</table>
 <div class="warn">Phase 1 · not in any repo: player/team stats, shot data, rosters, standings, schedules, tracking data, Spotify export (kept local), the Avalanche cross-reference spreadsheet. The 28 Nov Avs 6–3 game has only a score, a window and one estimated goal, so it was not simulated in v1. Phase 2 fills these gaps from public sources (above).</div>`;}
function v2Audit(){const R=window.__V2__.report,S=window.__V2__.sources;return `<h3 class="it" style="color:var(--cy)">Phase 2 · public data + Drive</h3><table class="t"><tr><th>Sport</th><th>Source (rows read)</th><th>Games simulated · scoring events</th><th>Gates C/B/R</th><th>Coherent</th></tr>${Object.entries(R.sports).map(([k,v])=>`<tr><td><b>${k}</b></td><td>${v.raw.map(r=>r[0]+': <b>'+r[1].toLocaleString()+'</b>').join('<br>')}<br><small>${S[k].history.concat(S[k].games).join('<br>')}</small></td><td>${v.games} · ${v.events}</td><td>${v.gates.commit}/${v.gates.buffer}/${v.gates.recycle}</td><td>${v.coherent}/${v.games}</td></tr>`).join('')}</table><div class="warn">Google Drive (searched: Avalanche, hockey/NHL/Sharks/goal, crossref, Delta Reconcile, recent spreadsheets): <b>no Avalanche cross-reference spreadsheet and no game-stat files</b>. Found only <code>Sharks_Just_Scored_Window_2026-11-28.txt</code> (same text as in her repo) and <code>pip_window_chat_excerpt.mp3</code>. The cross-reference workbook exists on this box from her earlier run (<code>/workspace/avalanche-oroboro/Avalanche_Ball_Arena_2026-11-28_Oroboro_CrossRef.xlsx</code>); all 9 of its Nov 28 goals match NHL play-by-play. Gaps: Lahman CSV mirror 404 (MLB history from statsapi instead); cdn.nba.com 403 (ESPN used); MoneyPuck/shot-level xG not used; MLB and soccer positions are symbolic.</div>`;}
function buildFW(){const R=D.reconcile;const f=x=>x.toFixed(6);$('#fwPage').innerHTML=`<h2 class="it">Frame<em>work</em> · what ran</h2>
 <p class="l"><b>Launcher:</b> <code>oroboro-launcher/oro-v2/oro</code> (<code>oro serve</code>) copies/serves this page. It is a packaging tool — it does not process stats. Processing is done by her Python/JS mechanisms called from <code>sim/run_sim.py</code>; the page itself is served by <code>oro</code>.</p>
 <table class="t"><tr><th>Stage</th><th>Her mechanism (file)</th><th>What it did in this run</th></tr>
 <tr><td>Isolate</td><td><code>oroboro-skeletal/skeletal.py</code> OroboroNexus.register / ChunkGrid</td><td>Game split into 12 five-game-minute sectors (Nexus: ${D.nexus_metrics.isolations} isolations); rink = ${NX}×${NZ} chunk mesh on her 200×85 domain.</td></tr>
 <tr><td>Reduce</td><td><code>get_independent_state</code> (state reduction)</td><td>Each sector gets only a reduced carry-in of its predecessor: R0 full field · R1 total + centroid cell · R2 east/west half-mass.</td></tr>
 <tr><td>Process</td><td><code>oroboro-skeletal/diffusion.py</code> (her SignalField stencil D=0.15, decay=0.02) + Oasis gate (<code>oroboro-redstone-unified/MAPPING.md</code> S=.30N+.25T+.25C+.20R; commit ≥.65, buffer ≥.325)</td><td>Each goal is scored by Oasis then injected at its net cell (commit ×1, buffer ×0.5); mesh diffuses ${D.params_mine.steps_per_game_minute} sub-steps / game-minute.</td></tr>
 <tr><td>Δ Reconcile</td><td><code>oroboro-relay/oroboro-core.js</code> damped pressure α .35, limit 0.2−0.15·min(1,p/.5)</td><td>Recombined sector run compared with whole-game run; accepted if residual &lt; damped coherence limit.</td></tr>
 <tr><td>Recombine</td><td>skeletal.py <code>recombine</code></td><td>Sector outputs concatenated → observable per seat cone.</td></tr></table>
 <h3 class="it" style="color:var(--gold)">Exact reconcile results (Python run)</h3><table class="t"><tr><th>Level</th><th>S140 worst |Δ|</th><th>% of S140 peak</th><th>S342 / TOTAL worst |Δ|</th><th>Max cell residual</th><th>Verdict at limit</th></tr>
 ${['R0','R1','R2'].map(l=>`<tr><td>${l}</td><td>${f(R[l].residual_max.S140)}</td><td>${(R[l].residual_rel_of_peak.S140*100).toFixed(2)}%</td><td>${R[l].residual_max.S342.toExponential(1)} / ${R[l].residual_max.TOTAL.toExponential(1)}</td><td>${R[l].field_residual_max.toFixed(4)}</td><td>${R[l].coherence.S140.coherent?'coherent':'incoherent'} (limit ${R[l].coherence.S140.limit.toFixed(4)} @ min ${R[l].coherence.S140.minute})</td></tr>`).join('')}</table>
 <h3 class="it" style="color:var(--gold)">Parameters</h3><table class="t"><tr><th>From her repos</th><th>Mine (glue — please review)</th></tr><tr><td><pre style="font:13px monospace;white-space:pre-wrap">${JSON.stringify(D.params_her,null,1)}</pre></td><td><pre style="font:13px monospace;white-space:pre-wrap">${JSON.stringify(D.params_mine,null,1)}</pre></td></tr></table>
 <div class="warn">Speculative modeling only. Salience inputs (novelty/tension/coherence/resonance), net positions, buffer admission, mesh size and the wall-clock→game-minute map are my choices, not facts about hockey. The "peak in the 3rd period" result is partly built in by those choices: three of the 4 committed goals fall there, and resonance rewards clustering.</div>`;}

/* ====================== MAIN LOOP ====================== */
function frame(ts){const dt=Math.min(.05,(ts-lastTs)/1000||.016);lastTs=ts;rt+=dt;camUpdate(dt);
 if(VIEW==='menu'){camT.az+=dt*.12;camT.el=.5;camT.dist=210;camT.t=[100,0,42];camT.fov=52;cam.az+=dt*.12;
  updateSkaters(dt,rt);updatePuck(dt,rt);drawScene(dt,rt,SIM.fields[48],{});}
 else if(VIEW==='game'){if(playing){gt+=dt*speed;if(gt>=T){gt=T;playing=false;$('#bPlay span').textContent='▶ Play';}
   for(const e of EV){if(SIM.active[e.n]&&lastGt<=e.t&&gt>e.t)triggerGoal(e);}}
  lastGt=gt;updateSkaters(dt,rt);updatePuck(dt,rt);drawScene(dt,rt,$('#tMesh').checked?fieldAt(gt):new Float64Array(NX*NZ),{skel:$('#tSkel').checked,bowl:$('#tBowl').checked,mesh:$('#tMesh').checked});hud();drawTL();}
 else if(VIEW==='free'){const ax=(keys['d']||keys['arrowright']?1:0)-(keys['a']||keys['arrowleft']?1:0),az=(keys['s']||keys['arrowdown']?1:0)-(keys['w']||keys['arrowup']?1:0);
  const spd=46;if(ax||az){const n=Math.hypot(ax,az);USER.vx=lerp(USER.vx,ax/n*spd,.2);USER.vz=lerp(USER.vz,az/n*spd,.2);USER.hx=ax/n;USER.hz=az/n;USER.h=Math.atan2(USER.hx,USER.hz);}else{USER.vx*=.9;USER.vz*=.9;}
  USER.x=clamp(USER.x+USER.vx*dt,6,W-6);USER.z=clamp(USER.z+USER.vz*dt,4,L-4);USER.ph+=Math.hypot(USER.vx,USER.vz)*dt*.35;
  // live field: her diffusion stencil, 3 sub-steps per 1 s
  fsAcc=(fsAcc||0)+dt;while(fsAcc>1/3){fsField=step(fsField,DEF.D,DEF.decay);fsAcc-=1/3;}
  camT.t=[lerp(camT.t[0],USER.x,.02)||100,0,42];updateSkaters(dt,rt);updatePuck(dt,rt);drawScene(dt,rt,fsField,{});
  let tot=0,s140=0;for(let i=0;i<fsField.length;i++){tot+=fsField[i];s140+=fsField[i]*w140[i];}$('#fsT').textContent=tot.toFixed(3);$('#fs140').textContent=s140.toFixed(4);}
 else{ctx.fillStyle='#050a15';ctx.fillRect(0,0,VW,VH);}
 requestAnimationFrame(frame);}
let fsAcc=0;
function buildAuditData(){return D.audit;}
resize();buildFeed();
const h0=(location.hash||'#menu').slice(1);go(['menu','game','lab','free','audit','fw','multi','franchise'].includes(h0)?h0:'menu');
const mt=/[?&]t=([\d.]+)/.exec(location.search);if(mt){gt=+mt[1];lastGt=gt;}
const mc=/[?&]cam=(\w+)/.exec(location.search);if(mc&&CAMS[mc[1]]){setCam(mc[1]);Object.assign(cam,{az:camT.az,el:camT.el,dist:camT.dist,fov:camT.fov,t:[...camT.t]});}
if(/[?&]play=1/.test(location.search)){playing=true;$('#bPlay span').textContent='❚❚ Pause';}
requestAnimationFrame(frame);
window.__oro={SIM:()=>SIM,go,setCam,compute,EV};
})();
