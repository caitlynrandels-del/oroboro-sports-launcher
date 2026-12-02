#!/usr/bin/env python3
"""Builds launcher/index.html (widget v2) from widget_template.html. Glue by Grok Bot executor. Speculative modeling only."""
import json,os
H=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(H); REPOS='/workspace/oroboro-repos'
REGD=os.path.join(ROOT,'launcher_registry')
reg=json.load(open(f'{REGD}/registry.json')); data=json.load(open(f'{REGD}/data_index.json'))
D=json.load(open(f'{H}/sports_D.json'))
def box(n):
    p=f'{REGD}/box_runs/{n}.out.txt'
    if not os.path.exists(p): return ''
    t=open(p).read().strip()
    return t if len(t)<1400 else t[:700]+'\n…\n'+t[-600:]
syst=[]
for s in reg['systems']:
    x={k:v for k,v in s.items() if k not in('box',)}
    if s.get('box') and s['box']!='sports': x['box_out']=box(s['box'])
    syst.append(x)
REG=dict(generated=reg['generated'],counts=reg['counts'],systems=syst,apps=reg['apps'],
  repos=[dict(name=r['name'],sensitivity=r['sensitivity'],systems=r['systems']) for r in reg['repos']])
def rd(repo,path): return open(f'{REPOS}/{repo}/{path}',encoding='utf8').read()
orb=rd('ORB','ORB/oroboro/brain.js'); assert orb.rstrip().endswith('window.OroboroMind = OroboroMind;'); orb=orb.rstrip()[:-len('window.OroboroMind = OroboroMind;')]
HER=dict(relay=rd('oroboro-relay','oroboro-core.js'),orb=orb,particle=rd('SimulationEngine---Template---Stateful-Particle-Engine','src/Reusable Simulation Architecture.js'),
  track=rd('Track-Generator','ORO DYNAMIC TRACK GENERATOR ENGINE'),os=rd('oroboro-os','oroboro'))
J=lambda o: json.dumps(o,separators=(',',':'),ensure_ascii=False).replace('</','<\\/')
t=open(f'{H}/widget_template.html').read()
for k,v in [('/*__SPORTS__*/null',J(D)),('/*__REG__*/null',J(REG)),('/*__DATA__*/null',J(data)),('/*__HER__*/null',J(HER)),('/*__ENGINE__*/',open(f'{H}/engine_sports.js').read())]:
    assert k in t,k; t=t.replace(k,v)
open(f'{H}/index.html','w').write(t)
print('index.html',len(t),'bytes; reg',len(J(REG)),'data',len(J(data)),'her',len(J(HER)))
