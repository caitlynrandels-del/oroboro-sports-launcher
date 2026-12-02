const {JSDOM}=require('jsdom');const fs=require('fs');const {IDBFactory}=require('fake-indexeddb');const assert=require('assert');
const html=fs.readFileSync('/workspace/oroboro-sports/world/index.html','utf8');const idb=new IDBFactory();
const ctx=new Proxy({}, {get:(t,k)=>k==='measureText'?()=>({width:0}):()=>{},set:()=>true});
function open(){const errs=[];const d=new JSDOM(html,{runScripts:'dangerously',pretendToBeVisual:true,url:'https://x.test/world/',
 beforeParse(w){w.indexedDB=idb;w.HTMLCanvasElement.prototype.getContext=()=>ctx;w.addEventListener('error',e=>errs.push(e.message));w.Element.prototype.setPointerCapture=()=>{};w.confirm=()=>true;
 Object.defineProperty(w.HTMLElement.prototype,'clientWidth',{get:()=>300});w.HTMLCanvasElement.prototype.getBoundingClientRect=()=>({width:300,height:190})}});return {d,errs}}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{let {d,errs}=open();await sleep(500);let w=d.window,W=w.__W;assert(W,'world up');
 assert(w.document.querySelectorAll('.bar').length===14,'14 bars');assert(W.tick_n>5,'loop running');
 const bar=w.document.querySelector('.bar[data-id=shoot]');const ev=(t,x)=>{const e=new w.MouseEvent(t,{clientX:x,bubbles:true});e.pointerId=1;bar.dispatchEvent(e)};
 const v0=W.node('shoot').v;ev('pointerdown',0);ev('pointermove',120);ev('pointerup',120);await sleep(300);assert(W.node('shoot').v>v0,'drag via UI');
 w.document.getElementById('bm').click();w.document.getElementById('force').click();await sleep(300);const n=W.nodes.length;assert(n<14,'merged '+n);assert(w.document.getElementById('clog').textContent.includes('←'));
 w.document.getElementById('undo').click();assert(W.nodes.length===14);w.document.getElementById('force').click();await sleep(1200);
 const saved=W.nodes.length,sv=W.node('shoot').v;
 const o=open();await sleep(800);const W2=o.d.window.__W;assert.strictEqual(W2.nodes.length,saved,'persisted merge across reload');assert(Math.abs(W2.node('shoot').v-sv)<.05,'persisted values');assert(W2.bookmarks.length>=1);
 W2.importJSON(W.exportJSON());console.log('errors',errs,o.errs);assert(!errs.length&&!o.errs.length);console.log('UI tests passed; nodes',saved);process.exit(0)})().catch(e=>{console.error(e);process.exit(1)});
