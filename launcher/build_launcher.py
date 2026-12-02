#!/usr/bin/env python3
"""Builds launcher/index.html from template.html + compact data subset of out/v2/*.json. Speculative modeling only."""
import json, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H=os.path.dirname(os.path.abspath(__file__))
def load(s): return json.load(open(f'{ROOT}/out/v2/{s}_games.json'))
def code(s): return ''.join(c for c in s if c.isalpha()).upper()[:3]
def n(x):
    s=repr(x)
    if s.endswith('.0'): s=s[:-2]
    if s.startswith('0.'): s=s[1:]
    return s
def sig(x,k=8): return float(f'{x:.{k}g}')
K={'NHL':1.0,'NBA':0.027124099,'NFL':0.14719854,'MLB':0.59521675,'Soccer':2.0650586}
A={'NHL':'COL','NBA':'DEN','NFL':'DEN','MLB':'COL','Soccer':'home'}
CFG={'NHL':('nhl','AVALANCHE'),'NBA':('nba','NUGGETS'),'NFL':('nfl','BRONCOS'),'MLB':('mlb','ROCKIES'),'Soccer':('soccer','WORLDCUP')}
SHORT={'Colorado Rockies':'Rockies'}
def spread(gs,k,must=()):
    idx={i for i,g in enumerate(gs) if g['meta']['id'] in must or g['meta']['date'] in must}
    j=0
    while len(idx)<min(k,len(gs)):
        idx.add(round(j*(len(gs)-1)/max(1,k-1))); j+=1
        if j>4*k: break
    return [gs[i] for i in sorted(idx)]
out=[]
for S,(k,tag) in CFG.items():
    d=load(k); gs=d['games']
    sel = gs[-8:][::-1] if S=='Soccer' else spread(gs,8,(2026020201,2026020425,'2025-12-14') )
    if S=='NHL': sel=sorted(sel,key=lambda g:g['meta']['id']!=2026020201)
    sp=d['spec']; games=[]
    for g in sel:
        m=g['meta']; s=g['summary']; mm=m['date'][5:7]+m['date'][8:10]
        gid=f"{tag}_{code(m['home'])}_{code(m['away'])}" if S=='Soccer' else f"{tag}_{mm}"
        if S=='Soccer': title=f"{m['home']} v {m['away']}"; fin=f"{m['hs']}-{m['as_']}"+(f" ({m['pens'][0]}-{m['pens'][1]} p)" if m.get('pens') else '')
        else:
            title=f"{m['away']} @ {m['home']}".replace('Colorado Rockies','Rockies'); fin=f"{m['as_']}-{m['hs']}"
        assert all(abs(e['amp']-K[S]*e['value'])<1e-7*max(1,e['amp']) for e in g['events'])
        e=';'.join(','.join(n(x) for x in (e['t'],e['x'],e['z'],0 if e['team']=='A' else 1,e['value'],e['C'])) for e in g['events'])
        names='|'.join(e['label'][:22] for e in g['events']) if S=='NHL' else ''
        py=[sig(s['peakE']),s['peakE_min'],sig(s['worst']),s['worst_min'],sig(s['limit']),int(s['coherent']),sig(s['finalTOTAL']),s['gates']['commit'],s['gates']['buffer'],s['gates']['recycle']]
        games.append(dict(id=gid,d=m['date'],t=title,f=fin,T=g['T'],py=py,e=e,**({'n':names} if names else {})))
    out.append((S,dict(sp=[sp['W'],sp['L'],sp['nx'],sp['nz'],sp['Treg'],sp['unit'],sp['res_k'],sp['res_window']],k=K[S],a=A[S],tot=len(gs),g=games)))
js=json.dumps(dict(out),separators=(',',':'),ensure_ascii=False)
tpl=open(f'{H}/template.html').read()
html=tpl.replace('/*__DATA__*/null',js)
open(f'{H}/index.html','w').write(html)
print('index.html bytes',len(html),'data bytes',len(js),{s:len(v['g']) for s,v in out})
