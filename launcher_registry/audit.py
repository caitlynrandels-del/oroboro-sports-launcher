#!/usr/bin/env python3
"""Provenance + data audit of every caitlynrandels-del repo (local clones in /workspace/oroboro-repos).
Glue written by Grok Bot executor. Speculative modeling only."""
import json, os, re, subprocess, collections
R='/workspace/oroboro-repos'; H=os.path.dirname(os.path.abspath(__file__))
meta={r['name']:r for r in json.load(open('/tmp/repos.json'))}
contrib=json.load(open(f'{H}/raw/contributors.json'))
CODE={'cs','py','js','mjs','ts','tsx','jsx','swift','sh','bat','ps1','css','html','htm','java','c','cpp','rs','go'}
DATA={'csv','tsv','json','jsonl','xlsx','xls','parquet','npz','npy','mid','midi','edf','geojson','yaml','yml','sqlite','db','h5'}
DOC={'md','txt','pdf','docx','rtf','tex'}
FIG={'svg','png','jpg','jpeg','gif','webp'}
ARCH={'zip','gz','tar','7z','b64'}
STUDY_DIR=re.compile(r'(^|/)(data|results?|out|paper|papers|chats?|chat-exports?|sources?|research|analysis|reports?|params|bio|schematic|weather|peterson|ramsey|publications|figures|charts|midi|v\d|consciousness-mapping|lexicon|archive|knowledge)(/|$)',re.I)
TP_PAT=[(re.compile(r'@license|/\*!\s*\w'),'license banner (bundled lib)'),
 (re.compile(r'React v\d|react\.production\.min|__REACT_DEVTOOLS'),'bundled React'),
 (re.compile(r'three\.module|THREE\.REVISION|three\.min\.js|three\.js/r\d'),'three.js'),
 (re.compile(r'tailwindcss v\d|--tw-'),'Tailwind CSS'),
 (re.compile(r'gsap(\.min)?\.js'),'GSAP'),
 (re.compile(r'cdn\.jsdelivr|unpkg\.com|cdnjs\.cloudflare|esm\.sh'),'CDN script'),
 (re.compile(r'fonts\.googleapis\.com'),'Google Fonts (CDN)'),
 (re.compile(r'Wikipedia|wikipedia\.org/wiki'),'Wikipedia text'),
 (re.compile(r'Copyright \(c\) (?!20\d\d caitlyn)(?!\d{4} Caitlyn)[^\n]{3,60}',re.I),'third-party copyright line')]
PII=[('email',re.compile(r'[\w.+-]+@(?!users\.noreply)[\w-]+\.[\w.]+')),
 ('phone',re.compile(r'(?<!\d)\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?!\d)')),
 ('street_address',re.compile(r'\b\d{2,5}\s+[A-Z][a-z]+(?:\s[A-Z][a-z]+)?\s(?:Street|St\.|Avenue|Ave\.?|Road|Rd\.|Drive|Dr\.|Lane|Ln\.|Court|Ct\.|Boulevard|Blvd)\b')),
 ('ssn',re.compile(r'\b\d{3}-\d{2}-\d{4}\b')),
 ('dob',re.compile(r'\b(DOB|date of birth)\b',re.I))]
SENS_KW=re.compile(r'\b(homicide|murder|victim|autopsy|defendant|warrant|police report|jonben[eé]t|ramsey|peterson|laci|patient|diagnos\w*|prescription|seizure|daughter|my kids|minor child|custody)\b',re.I)
OK_EMAIL={'caitlynrandels@gmail.com'}
def git(r,*a): return subprocess.run(['git','-C',f'{R}/{r}',*a],capture_output=True,text=True).stdout
def sniff(p):
    try: b=open(p,'rb').read(2048)
    except: return 'bin'
    if b'\0' in b: return 'bin'
    s=b.decode('utf8','ignore').lstrip().lower()
    if s.startswith(('<!doctype','<html','<head','<meta','<script','<!--')): return 'html'
    if re.search(r'^(import |from \w+ import|def |#!/usr/bin/env python|class \w+[:(])',s,re.M): return 'py'
    if re.search(r'(const |let |function |=>|export default|import React)',s): return 'js'
    return 'txt'
repos=[]
for name in sorted(os.listdir(R),key=str.lower):
    files=[f for f in git(name,'ls-files','-z').split('\0') if f]
    rec=dict(name=name,url=f'https://github.com/caitlynrandels-del/{name}',visibility='private' if meta[name]['private'] else 'public',
      fork=meta[name]['fork'],created=meta[name]['created_at'],pushed=meta[name]['pushed_at'],github_language=meta[name]['language'],
      license=(meta[name]['license'] or {}).get('spdx_id') or ('LICENSE file' if any(f.upper().startswith('LICENSE') for f in files) else 'none'),
      branch=meta[name]['default_branch'],head=git(name,'rev-parse','HEAD').strip(),contributors=contrib.get(name),n_files=len(files))
    langs=collections.Counter(); data=[]; ent=[]; tp=collections.defaultdict(set); pii=collections.defaultdict(list); sens=collections.Counter(); size=0; vendored=[]
    for f in files:
        p=f'{R}/{name}/{f}'
        try: sz=os.path.getsize(p)
        except: continue
        size+=sz; base=f.rsplit('/',1)[-1]; ext=base.rsplit('.',1)[-1].lower() if '.' in base else ''
        if ext in('','txt') or (ext not in CODE|DATA|DOC|FIG|ARCH): k=sniff(p); ext2=k if k!='txt' else ext
        else: ext2=ext
        if 'node_modules/' in f or '/vendor/' in f or base.endswith('.min.js'): vendored.append(f)
        if ext2 in CODE: langs[ext2]+=sz
        kind=('code' if ext2 in CODE else 'data' if ext in DATA else 'doc' if ext in DOC or ext=='' else 'figure' if ext in FIG else 'archive' if ext in ARCH else 'other')
        # entry points
        if ext2 in('html','htm') and (base.lower().startswith('index') or f.count('/')==0): ent.append(f)
        elif base in('Makefile','package.json','Package.swift','run.sh','run.py','setup_workspace.sh') or base=='oro': ent.append(f)
        if sz<3_000_000 and ext not in FIG and ext!='b64' and ext2!='bin':
            try: t=open(p,encoding='utf8',errors='ignore').read()
            except: t=''
            if ext2=='py' and '__main__' in t: ent.append(f)
            if ext2 in CODE or ext in('md','txt',''):
                for rx,lab in TP_PAT:
                    if rx.search(t): tp[lab].add(f)
            for lab,rx in PII:
                for m in rx.findall(t)[:5]:
                    m=m if isinstance(m,str) else m[0]
                    if lab=='email' and (m.lower() in OK_EMAIL or m.endswith(('.png','.svg','.js','.py'))): continue
                    pii[lab].append(f)
            kws=SENS_KW.findall(t)
            if kws and (kind in('data','doc') or STUDY_DIR.search(f)): sens[f]=len(kws)
        if kind in('data','doc','archive') or (kind=='figure' and STUDY_DIR.search(f)) or (STUDY_DIR.search(f) and kind!='code'):
            data.append(dict(p=f,s=sz,k=ext or 'noext'))
    rec.update(size_bytes=size,code_bytes_by_lang=dict(langs.most_common()),entry_points=sorted(set(ent))[:60],
      third_party_signals={k:sorted(v)[:25] for k,v in tp.items()},vendored_paths=vendored,
      pii_pattern_hits={k:sorted(set(v))[:25] for k,v in pii.items()},
      sensitive_keyword_files=[f for f,_ in sens.most_common(40)],n_sensitive_keyword_files=len(sens),
      data_files=data,data_bytes=sum(d['s'] for d in data))
    repos.append(rec)
json.dump(repos,open(f'{H}/raw/audit_raw.json','w'),indent=1)
for r in repos: print(r['name'],r['n_files'],len(r['data_files']),r['data_bytes']//1024,'KB',list(r['third_party_signals']),{k:len(v) for k,v in r['pii_pattern_hits'].items()},r['n_sensitive_keyword_files'],r['vendored_paths'][:3])
