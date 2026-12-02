import json
a=json.load(open('alignment.json'));cl=json.load(open('consolidation_log.json'))
cov={k:len([e for e in a['repos'] if e['fields'][k]['level'] in('strong','partial')]) for k in ['input','output','state','relationships','memory']}
AL={'n':len(a['repos']),'cov':cov,'link':[e['repo'] for e in a['repos'] if e['handling']!='reusable']}
CL={'stats':cl['stats'],'clusters':[{'canonical_name':c['canonical_name'],'n':c['n']} for c in cl['clusters'][:8]]}
t=open('template.html').read().replace('/*AL*/null',json.dumps(AL,separators=(',',':'))).replace('/*CL*/null',json.dumps(CL,separators=(',',':')))
t=t.replace('/*WM*/',open('world-model.js').read().replace('</script','<\\/script'))
open('index.html','w').write(t);print(len(t),AL)
