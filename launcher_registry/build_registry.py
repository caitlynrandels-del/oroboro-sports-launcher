#!/usr/bin/env python3
"""Builds registry.json, PROVENANCE.md and widget_data.json from audit_raw.json + systems.py.
Glue written by Grok Bot executor. Speculative modeling only."""
import json, os, re, subprocess, collections, sys, datetime
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
import systems
R='/workspace/oroboro-repos'; GH='https://github.com/caitlynrandels-del'
A=json.load(open(f'{H}/raw/audit_raw.json'))
LEGAL=re.compile(r'ramsey|peterson|jonben|laci\b|homicide|murder|autopsy|police report|\bwarrants?\b',re.I)
PERSONAL_PATH=re.compile(r'(^|/)(chats?|chat-exports?)/|chat_export|CONVERSATION_SYNTHESIS|Daughters|(^|/)knowledge/',re.I)
PATIENT_PATH=re.compile(r'sources/datasets/|seizeit|chb\d\d|siena|tuh_eeg',re.I)
MARK=re.compile(r"Caitlyn(?: Connor)? Randels'|Caitlyn's|\bher (?:own |repos|code|framework|Oroboro|mechanisms)|Grok Bot|executor|Speculative modeling only|speculative, no clinical",re.I)
def git(r,*a): return subprocess.run(['git','-C',f'{R}/{r}',*a],capture_output=True,text=True).stdout
def readable(p):
    try:
        if os.path.getsize(p)>3_000_000: return ''
        b=open(p,'rb').read()
        return '' if b'\0' in b[:4096] else b.decode('utf8','ignore')
    except: return ''
ROLE={}
for s in systems.S: ROLE.setdefault(s['repo'],[]).append(s['id'])
APPS_BY=collections.defaultdict(list)
for a in systems.APPS: APPS_BY[a[0]].append(a[1])
repos=[]; data_index={}; flags=[]
for r in A:
    n=r['name']; files=[f for f in git(n,'ls-files','-z').split('\0') if f]
    markers=[]; legal_files=[]
    for f in files:
        t=readable(f'{R}/{n}/{f}')
        if not t: continue
        if MARK.search(t): markers.append(f)
        if LEGAL.search(t) and not f.endswith('.svg'): legal_files.append(f)
    pii=set(x for v in r['pii_pattern_hits'].values() for x in v)
    rows=[]; b64=collections.Counter()
    for d in r['data_files']:
        p=d['p']
        if p.endswith('.b64'): b64[p.rsplit('/',1)[0]]+=d['s']; continue
        why=''
        if n in('oroboro-case-analysis','oroboro-peterson-sandbox') or p in legal_files: why='legal'
        elif PERSONAL_PATH.search(p): why='personal'
        elif PATIENT_PATH.search(p) and n in('oroboro-dejavu-hivemind-epilepsy','epilepsy-sim'): why='patient'
        elif p in pii: why='pii'
        rows.append([p,d['s'],why])
    for folder,sz in b64.items(): rows.append([folder+'/ (packed *.b64 parts)',sz,'legal' if n=='oroboro-case-analysis' and 'peterson' in folder else ''])
    data_index[n]=rows
    nflag=collections.Counter(x[2] for x in rows if x[2])
    sens=[]
    if n in('oroboro-case-analysis','oroboro-peterson-sandbox'): sens.append('HIGH: real public criminal cases (homicides; one victim was a child). Link/lookup only; no content embedded; logic chain is structure-only.')
    elif nflag.get('legal'): sens.append(f"MEDIUM: {nflag['legal']} file(s) mention the public criminal cases. Link only.")
    if nflag.get('patient'): sens.append(f"MEDIUM: {nflag['patient']} file(s) of de-identified public patient-level EEG metadata (CHB-MIT subjects are children). Link only.")
    if nflag.get('personal'): sens.append(f"MEDIUM: {nflag['personal']} personal chat transcript / family file(s). Link only.")
    if nflag.get('pii'): sens.append(f"LOW: {nflag['pii']} file(s) contain email/phone/address patterns (mostly public paper or dataset-page contact lines). Link only.")
    if n in('epilepsy-sim','oroboro-dejavu-hivemind-epilepsy','metastatic-cascade-analysis','oroboro-metastasis-ecosystem','oroboro-metastasis-wall','oroboro-multidb-sim-v3','oroboro-multidb-sim-v4','oroboro-prevention-paper','VisionRxGuesstimate','Simulation-Platform-ORO-','OpenSourceDATASim'):
        sens.append('NOTE: medical topic; synthetic agents or public aggregate data, no personal records found by the scan.')
    tp=r['third_party_signals']; third=[]
    for lab,fs in tp.items():
        if lab=='license banner (bundled lib)': continue
        third.append({'what':lab,'files':fs[:12]})
    srcdirs=sorted({f.split('/sources/')[0]+'/sources/' if '/sources/' in f else 'sources/' for f in files if f.startswith('sources/') or '/sources/' in f})
    if srcdirs: third.append({'what':'copied public reference material (web pages, Wikipedia/OCW/PubMed text, dataset pages) under sources/','files':srcdirs[:8]})
    if n=='oroboro-dejavu-hivemind-epilepsy': third.append({'what':'ATTRIBUTION.md lists third-party licences (PhysioNet ODC-By / CC BY 4.0, Wikipedia CC BY-SA 4.0, MIT OCW)','files':['ATTRIBUTION.md']})
    contrib=r['contributors'] if isinstance(r['contributors'],list) else []
    authors=[c['login'] for c in contrib]
    repos.append(dict(name=n,url=r['url'],visibility=r['visibility'],fork=r['fork'],created=r['created'],last_push=r['pushed'],license=r['license'],
      language=r['github_language'],size_bytes=r['size_bytes'],n_files=r['n_files'],code_bytes_by_lang=r['code_bytes_by_lang'],entry_points=r['entry_points'][:25],
      commit_authors=contrib,authorship=('all commits by her GitHub account' if authors==['caitlynrandels-del'] else 'all commits by local identity "Caitl" (her machine, not linked to the GitHub account)' if authors==['Caitl'] else ', '.join(authors)),
      assistant_text_markers=len(markers),assistant_marker_examples=markers[:6],
      third_party=third,vendored_paths=r['vendored_paths'],
      data_files=len(rows),data_bytes=sum(x[1] for x in rows),data_link_only=sum(1 for x in rows if x[2]),
      sensitivity=sens,systems=ROLE.get(n,[]),apps=APPS_BY.get(n,[])))
reg=dict(generated=datetime.datetime.now().astimezone().isoformat(timespec='minutes'),owner='caitlynrandels-del',
  note='Speculative modeling only. Built by Grok Bot executor from local clones (git pull 2 Dec 2026) + GitHub API.',
  counts=dict(repos=len(repos),public=sum(r['visibility']=='public' for r in repos),private=sum(r['visibility']!='public' for r in repos),
    systems=len(systems.S),**{m:sum(1 for s in systems.S if s['mode']==m) for m in ('live-verbatim','live-port','live-pyodide','logic-chain')},apps=len(systems.APPS),
    data_files=sum(len(v) for v in data_index.values()),data_link_only=sum(1 for v in data_index.values() for x in v if x[2])),
  repos=repos,systems=systems.S,apps=[dict(repo=a,path=p,name=t,extra=x,blob=f"{GH}/{a}/blob/main/{p}") for a,p,t,x in systems.APPS])
json.dump(reg,open(f'{H}/registry.json','w'),indent=1,ensure_ascii=False)
json.dump(data_index,open(f'{H}/data_index.json','w'),separators=(',',':'),ensure_ascii=False)
print(json.dumps(reg['counts']))
for r in repos: print(r['name'],r['assistant_text_markers'],r['data_files'],r['data_link_only'],[s[:40] for s in r['sensitivity']])
