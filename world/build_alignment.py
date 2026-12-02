import json,os,re,subprocess,collections
R='/workspace/oroboro-repos'
reg={x['name']:x for x in json.load(open('../launcher_registry/registry.json'))['repos']}
SENS={'oroboro-case-analysis','oroboro-peterson-sandbox','oroboro-dejavu-hivemind-epilepsy'}
EEG={'epilepsy-sim','oroboro-dejavu-hivemind-epilepsy'}
F={
'input':r'touchstart|touchmove|pointerdown|pointermove|mousedown|addEventListener\(.(?:click|keydown|wheel)|DeviceOrientation|devicemotion|geolocation|getUserMedia|navigator\.(?:bluetooth|requestMIDIAccess)|midi|gesture|drag|joystick|gamepad|OrbitControls|ARKit|ARView|CoreMotion|hand tracking|RealityKit',
'output':r'<canvas|getContext|THREE\.|WebGL|requestAnimationFrame|AudioContext|oscillator|navigator\.vibrate|SceneKit|RealityKit|SwiftUI|render\(|Plotly|d3\.|svg|particle|shader|animate',
'state':r'requestAnimationFrame|setInterval|tick\(|step\(|def step|diffuse_step|while True|state machine|stateful|Isolate|Reduce|Reconcile|Recombine|homeosta|simulation loop|timestep|dt\b',
'relationships':r'relational|graph|edge|coupling|salience|synapse|node|network|adjacency|correlation|Oasis|hub|entangle|interaction matrix|neighbors',
'memory':r'localStorage|IndexedDB|sessionStorage|persist|jar|bookmark|memory|save_state|json\.dump|pickle|sqlite|checkpoint|log\b',
}
EXT=('.js','.jsx','.ts','.tsx','.html','.py','.swift','.md','.txt','.json','.css','.cs')
def scan(repo):
    cnt={k:collections.Counter() for k in F}; n=0
    for root,ds,fs in os.walk(f'{R}/{repo}'):
        ds[:]=[d for d in ds if d!='.git']
        for f in fs:
            p=os.path.join(root,f)
            if not f.endswith(EXT) or os.path.getsize(p)>3_000_000: continue
            if re.search(r'(data|results|raw|csv)/',p) and f.endswith('.json') : continue
            try:t=open(p,errors='ignore').read()
            except: continue
            n+=1
            for k,rx in F.items():
                c=len(re.findall(rx,t,re.I))
                if c: cnt[k][os.path.relpath(p,f'{R}/{repo}')]+=c
    return cnt,n
out=[]
for repo in sorted(os.listdir(R)):
    if repo.startswith('.'): continue
    sens=repo in SENS or any('HIGH' in s for s in reg.get(repo,{}).get('sensitivity',[]))
    link_only=sens or repo in EEG
    cnt,n=scan(repo)
    fields={}
    for k in F:
        tot=sum(cnt[k].values())
        lvl='strong' if tot>=40 else 'partial' if tot>=8 else 'weak' if tot>0 else 'none'
        fields[k]={'level':lvl,'hits':tot,'files':[] if link_only else [f for f,_ in cnt[k].most_common(3)]}
    au=subprocess.run(['git','-C',f'{R}/{repo}','log','--format=%an <%ae>'],capture_output=True,text=True).stdout.split('\n')
    au=collections.Counter(a for a in au if a)
    rg=reg.get(repo,{})
    readme=''
    try: readme=re.sub(r'\s+',' ',open(f'{R}/{repo}/README.md',errors='ignore').read())[:160]
    except: pass
    entry={'repo':repo,'url':f'https://github.com/caitlynrandels-del/{repo}','handling':'link-only/pseudo-code only' if link_only else 'reusable',
     'authors':dict(au),'authored_by_owner':all('caitlynrandels' in a.lower() or 'caitlyn' in a.lower() for a in au),
     'entry_points':[] if link_only else rg.get('entry_points',[])[:3],'systems':[s if isinstance(s,str) else s.get('id') for s in rg.get('systems',[])],
     'fields':fields,'summary':'' if link_only else readme}
    entry['reusable']=[] if link_only else sorted({k for k,v in fields.items() if v['level'] in('strong','partial')})
    out.append(entry)
json.dump({'world_model':{"input":"physical_interaction","output":"environmental_response","observer":"user","state":"continuous","relationships":"dynamic","memory":"persistent"},'repos':out},open('alignment.json','w'),separators=(',',':'))
fl=list(F)
cov={k:[e['repo'] for e in out if e['fields'][k]['level'] in('strong','partial')] for k in fl}
for k in fl: print(k,len(cov[k]))
print(len(out),[e['repo'] for e in out if not e['authored_by_owner']])
json.dump(cov,open('/tmp/cov.json','w'))
