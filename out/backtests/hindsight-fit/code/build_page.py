import json
t=open("/workspace/oroboro-sports/hindsight_work/nodes_template.html").read()
d=open("/workspace/oroboro-sports/hindsight_work/page_data.json").read(); g=json.dumps(json.load(open("/workspace/oroboro-sports/out/backtests/hindsight-fit/node_graph.json")),separators=(",",":"))
out=t.replace("__DATA__",d.replace("</","<\\/")).replace("__GRAPH__",g.replace("</","<\\/"))
open("/workspace/oroboro-sports/launcher/nodes.html","w").write(out); print(len(out))
