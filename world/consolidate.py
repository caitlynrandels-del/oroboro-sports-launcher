import json,os,re,collections,itertools
R='/workspace/oroboro-repos'
al=json.load(open('alignment.json'))['repos']
link={e['repo'] for e in al if e['handling']!='reusable'}
ROLES={'tick/step':r'^(step|tick|update|advance|relay_tick|simulate_step|run_step)$',
'pipeline-reconcile':r'^(reconcile\w*|recombine\w*|isolate\w*|reduce\w*|process\w*)$',
'diffuse/locate':r'^(diffuse\w*|locate\w*|chunk\w*)$',
'salience/gate':r'^(\w*salience\w*|\w*oasis\w*|\w*gate\w*)$',
'damper':r'^(\w*damp\w*|relay_resize)$',
'memory/persist':r'^(save\w*|load\w*|persist\w*|remember\w*|\w*checkpoint\w*|\w*jar\w*)$',
'graph/coupling':r'^(\w*coupl\w*|\w*adjac\w*|add_edge|link_nodes|build_graph|\w*neighbo\w*)$'}
PY=re.compile(r'^(\s*)def\s+(\w+)\s*\(([^)]*)\)',re.M)
JS=re.compile(r'(?:function\s+(\w+)\s*\(([^)]*)\)|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\(([^)]*)\)\s*=>)')
def toks(s): return set(re.findall(r'[A-Za-z_]\w+',s))
items=[]
for e in al:
    r=e['repo']
    for root,ds,fs in os.walk(f'{R}/{r}'):
        ds[:]=[d for d in ds if d not in('.git','node_modules')]
        for f in fs:
            if not f.endswith(('.py','.js','.html','.jsx','.ts')): continue
            p=os.path.join(root,f)
            if os.path.getsize(p)>2_000_000: continue
            t=open(p,errors='ignore').read()
            ms=[(m.start(),m.group(2),m.group(3)) for m in PY.finditer(t)] if f.endswith('.py') else [(m.start(),m.group(1) or m.group(3),m.group(2) or m.group(4)) for m in JS.finditer(t)]
            for i,(pos,name,args) in enumerate(ms):
                if not name: continue
                for role,rx in ROLES.items():
                    if re.match(rx,name,re.I):
                        end=ms[i+1][0] if i+1<len(ms) else len(t)
                        body=t[pos:min(end,pos+3000)]
                        items.append(dict(role=role,name=name,repo=r,file=os.path.relpath(p,f'{R}/{r}'),line=t.count('\n',0,pos)+1,
                          nargs=len([a for a in (args or '').split(',') if a.strip() and a.strip()!='self']),toks=toks(body),loc=body.count('\n')+1))
def jac(a,b): return len(a&b)/max(1,len(a|b))
clusters=[]
for role in ROLES:
    its=[i for i in items if i['role']==role and i['repo'] not in link]
    used=[False]*len(its)
    for i,a in enumerate(its):
        if used[i]: continue
        grp=[a];used[i]=True
        for j in range(i+1,len(its)):
            b=its[j]
            if not used[j] and (a['name'].lower()==b['name'].lower() or jac(a['toks'],b['toks'])>0.5) and jac(a['toks'],b['toks'])>=0.35 and abs(a['nargs']-b['nargs'])<=2:
                grp.append(b);used[j]=True
        repos={g['repo'] for g in grp}
        if len(grp)>=2 and len(repos)>=2:
            can=max(grp,key=lambda g:(g['loc']<=200,len(g['toks'])))
            sims=[round(jac(can['toks'],g['toks']),2) for g in grp]
            clusters.append(dict(role=role,canonical_name=can['name'],canonical_source=f"{can['repo']}:{can['file']}:{can['line']}",
              members=[dict(repo=g['repo'],file=g['file'],line=g['line'],name=g['name'],nargs=g['nargs'],similarity_to_canonical=s) for g,s in zip(grp,sims)],
              n=len(grp),repos=sorted(repos),why='same role+name/signature class; token-overlap evidence',merged_into=f"WorldModel.canonical.{role.replace('/','_').replace('-','_')}"))
linkcount=collections.Counter(i['role'] for i in items if i['repo'] in link)
log=dict(note='Detection only reads reusable repos. Link-only repos contribute counts, no code. Source repos untouched; provenance retained per member.',
 clusters=sorted(clusters,key=lambda c:-c['n']),link_only_role_counts=linkcount,
 stats=dict(functions_scanned_in_roles=len(items),clusters=len(clusters),functions_merged=sum(c['n'] for c in clusters)))
json.dump(log,open('consolidation_log.json','w'),separators=(',',':'))
md=['# Consolidation log (build time)\n',f"{log['stats']}\n"]
for c in log['clusters'][:40]:
    md.append(f"- **{c['role']}** `{c['canonical_name']}` ← {c['n']} implementations in {len(c['repos'])} repos ({', '.join(c['repos'][:6])}); canonical source `{c['canonical_source']}` → `{c['merged_into']}`")
open('CONSOLIDATION.md','w').write('\n'.join(md)+'\n')
print(log['stats']);print('\n'.join(md[2:12]))
