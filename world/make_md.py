import json
a=json.load(open('alignment.json'))['repos'];F=['input','output','state','relationships','memory']
L=['# WORLD_MODEL alignment\n','Speculative modeling only. WORLD_MODEL = input: physical_interaction · output: environmental_response · observer: user · state: continuous · relationships: dynamic · memory: persistent.\n',
f'{len(a)} repos (all caitlynrandels-del public repos, cloned/pulled 2 Dec 2026, including oroboro-world). Levels come from a keyword scan of code and docs: S=strong, P=partial, w=weak, -=none. Observer is the user in every repo that has any interface.\n',
'**Provenance:** authorship checked from commit authors. All repos are her account/name except `ORB` (one commit under a local git identity `Caitl <caitl@local.invalid>`, treated as hers but unconfirmed by account). Link-only (no code, files or pseudo-code beyond structure): oroboro-case-analysis, oroboro-peterson-sandbox, oroboro-dejavu-hivemind-epilepsy, epilepsy-sim (child EEG metadata). Where sources conflict, the world model uses logic chains, not copied code.\n','## Coverage\n']
for k in F:
    s=[e['repo'] for e in a if e['fields'][k]['level']=='strong'];p=[e['repo'] for e in a if e['fields'][k]['level']=='partial']
    L.append(f'- **{k}**: {len(s)} strong, {len(p)} partial. Strong: {", ".join(s[:12])}{"..." if len(s)>12 else ""}')
L.append('\n## Gaps\n- **input (physical interaction)** is the thinnest field: few repos use touch, tilt, MIDI or sensors; the world app adds tilt, shake, long-press and haptics itself.\n- No repo has haptics; none persist to IndexedDB except via localStorage in a few single-file apps.\n- Hockey/sports data lives only in the sports launcher repo.\n\n## Per repo\n\n| repo | handling | in | out | state | rel | mem | key files |\n|---|---|---|---|---|---|---|---|')
for e in a:
    g=lambda k:{'strong':'S','partial':'P','weak':'w','none':'-'}[e['fields'][k]['level']]
    kf=', '.join(sorted({f for k in F for f in e['fields'][k]['files'][:1]})[:3]) or ('link only' if e['handling']!='reusable' else '')
    L.append(f"| [{e['repo']}]({e['url']}) | {e['handling']} | "+' | '.join(g(k) for k in F)+f' | {kf} |')
open('ALIGNMENT.md','w').write('\n'.join(L)+'\n')
