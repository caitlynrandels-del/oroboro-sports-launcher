"""Adds a 'Max-data' node + preset to launcher/nodes.html (hindsight-fit outputs untouched; patched copies built here)."""
import json, numpy as np, pandas as pd
HW = "/workspace/oroboro-sports/hindsight_work"; OUT = "/workspace/oroboro-sports/out/backtests/max-data"
pdx = json.load(open(f"{HW}/page_data.json")); g = json.load(open("/workspace/oroboro-sports/out/backtests/hindsight-fit/node_graph.json"))
hs = pd.read_pickle(f"{HW}/hs_data.pkl").reset_index(drop=True); cur = hs[hs.day >= "20260901"]
D = pd.read_pickle("md_scored.pkl"); D["p_md"] = np.where(D.day >= "20261101", D.p_stack_ho, D.p_stack_wf)
mp = {(s, gid): p for s, gid, p in zip(D.sport, D.gid, D.p_md)}
assert len(cur) == len(pdx["games"])
lmd = []; miss = 0
for (s, gid, pL), row in zip(cur[["sport", "gid", "pL"]].values, pdx["games"]):
    p = mp.get((s, gid))
    if p is None: p = pL; miss += 1
    p = min(max(p, 1e-4), 1 - 1e-4); lmd.append(round(float(np.log(p / (1 - p))), 4))
for row, v in zip(pdx["games"], lmd): row.append(v)
pdx["cols"].append("lmd")
for k in pdx["presets"]: pdx["presets"][k]["w_md"] = 0.0
md = dict(pdx["presets"]["honest"]); md["w_L"] = 0.0; md["w_md"] = 1.0; pdx["presets"]["max_data"] = md
dec = [i for i, r in enumerate(pdx["games"]) if r[pdx["cols"].index("dec1")]]
yi = pdx["cols"].index("y"); P = [1 / (1 + np.exp(-pdx["games"][i][-1])) for i in dec]; Y = [pdx["games"][i][yi] for i in dec]
pdx["ref"]["max_data"] = dict(dec1_hits=int(sum((p >= .5) == (y == 1) for p, y in zip(P, Y))), dec1_brier=round(float(np.mean([(p - y) ** 2 for p, y in zip(P, Y)])), 5), games_without_md=miss)
g["nodes"].append(dict(id="src_md", title="Max-data ensemble (honest)", kind="source", x=10, y=480, params=[], inputs=[], note="Elo+GBM+launcher+jars stack; walk-forward to Oct 31, held-out Nov+Dec 1"))
g["nodes"].append(dict(id="maxdata", title="Max-data", kind="feature", x=10, y=600, params=[dict(k="w_md", label="gain on logit p", min=-1, max=2, step=0.01, kind="lin")], inputs=["src_md"]))
g["edges"] += [dict(src="src_md", dst="maxdata"), dict(src="maxdata", dst="sum")]
for n in g["nodes"]:
    if n["id"] == "sum": n["inputs"].append("maxdata")
g["formula"] = g["formula"].replace("w_L·logit(p_launcher)", "w_L·logit(p_launcher) + w_md·logit(p_maxdata)") if "w_L·logit(p_launcher)" in g["formula"] else g["formula"] + " + w_md·logit(p_maxdata)"
json.dump(g, open(f"{OUT}/node_graph_with_maxdata.json", "w"), indent=1)
t = open(f"{HW}/nodes_template.html").read()
t = t.replace("jars:Q.w_jar*g[C.jar],", "jars:Q.w_jar*g[C.jar],maxdata:(Q.w_md||0)*g[C.lmd],")
t = t.replace("const keys=['prior','strength',", "const keys=['maxdata','prior','strength',")
t = t.replace('<button id="bHonest">Reset to honest</button>', '<button id="bMD">Load max-data (honest, held-out)</button>\n<button id="bHonest">Reset to honest</button>')
t = t.replace("document.getElementById('bOct').onclick=()=>loadPreset('fit_through_oct');", "document.getElementById('bOct').onclick=()=>loadPreset('fit_through_oct');document.getElementById('bMD').onclick=()=>loadPreset('max_data');")
t = t.replace("+'. Data: ESPN public scoreboards;", "+'. Max-data preset reference: '+D.ref.max_data.dec1_hits+'/82, Brier '+D.ref.max_data.dec1_brier.toFixed(4)+' (Python). Data: ESPN public scoreboards;")
assert t.count("maxdata:(Q.w_md") == 1 and "bMD" in t
open("nodes_template_md.html", "w").write(t)
d = json.dumps(pdx, separators=(",", ":")); gs = json.dumps(g, separators=(",", ":"))
out = t.replace("__DATA__", d.replace("</", "<\\/")).replace("__GRAPH__", gs.replace("</", "<\\/"))
open("/workspace/oroboro-sports/launcher/nodes.html", "w").write(out); print(len(out), pdx["ref"]["max_data"])
