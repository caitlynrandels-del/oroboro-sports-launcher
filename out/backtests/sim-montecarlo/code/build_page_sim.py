import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "/workspace/oroboro-sports/maxdata_work"); import os; os.chdir("/workspace/oroboro-sports/maxdata_work")
import build_page_md as B
pdx, g, t = B.pdx, B.g, B.t
S = pd.read_pickle("/workspace/oroboro-sports/simmc_work/sim_nhl_results.pkl"); S["gid"] = S.gid.astype(str)
S["p_sim"] = np.where(S.day >= "20261101", S.ho_p_win, S.wf_p_win); sp = dict(zip(S.gid, S.p_sim))
hs = pd.read_pickle("/workspace/oroboro-sports/hindsight_work/hs_data.pkl").reset_index(drop=True); cur = hs[hs.day >= "20260901"]
cols = pdx["cols"]; li = cols.index("lmd"); n = 0
for (s, gid), row in zip(cur[["sport", "gid"]].values, pdx["games"]):
    p = sp.get(str(gid)) if s == "nhl" else None
    if p is None or np.isnan(p): v = row[li]
    else: p = min(max(float(p), 1e-4, ), 1 - 1e-4); v = round(float(np.log(p / (1 - p))), 4); n += 1
    row.append(v)
cols.append("lsim")
for k in pdx["presets"]: pdx["presets"][k]["w_sim"] = 0.0
sim = dict(pdx["presets"]["honest"]); sim["w_L"] = 0.0; sim["w_sim"] = 1.0; pdx["presets"]["simulator"] = sim
dec = [i for i, r in enumerate(pdx["games"]) if r[cols.index("dec1")]]; yi = cols.index("y")
P = [1 / (1 + np.exp(-pdx["games"][i][-1])) for i in dec]; Y = [pdx["games"][i][yi] for i in dec]
pdx["ref"]["simulator"] = dict(dec1_hits=int(sum((p >= .5) == (y == 1) for p, y in zip(P, Y))), dec1_brier=round(float(np.mean([(p - y) ** 2 for p, y in zip(P, Y)])), 5), nhl_games_with_sim=n)
g["nodes"] += [dict(id="src_sim", title="NHL Monte Carlo simulator (honest)", kind="source", x=10, y=720, params=[], inputs=[], note="10,000 sims/game; NHL only (other sports fall back to max-data). Walk-forward; Nov+ fit through Oct 31"),
               dict(id="simnode", title="Simulator", kind="feature", x=10, y=860, params=[dict(k="w_sim", label="gain on logit p", min=-1, max=2, step=0.01, kind="lin")], inputs=["src_sim"])]
g["edges"] += [dict(src="src_sim", dst="simnode"), dict(src="simnode", dst="sum")]
for nd in g["nodes"]:
    if nd["id"] == "sum": nd["inputs"].append("simnode")
t = t.replace("maxdata:(Q.w_md||0)*g[C.lmd],", "maxdata:(Q.w_md||0)*g[C.lmd],simnode:(Q.w_sim||0)*g[C.lsim],")
t = t.replace("const keys=['maxdata',", "const keys=['simnode','maxdata',")
t = t.replace('<button id="bHonest">', '<button id="bSim">Load simulator (NHL, honest)</button>\n<button id="bHonest">')
t = t.replace("document.getElementById('bMD').onclick=()=>loadPreset('max_data');", "document.getElementById('bMD').onclick=()=>loadPreset('max_data');document.getElementById('bSim').onclick=()=>loadPreset('simulator');")
t = t.replace("+' (Python). Data:", "+' (Python). Simulator preset reference: '+D.ref.simulator.dec1_hits+'/82, Brier '+D.ref.simulator.dec1_brier.toFixed(4)+'. Data:")
assert "bSim" in t and "simnode:(Q.w_sim" in t and "Simulator preset reference" in t
d = json.dumps(pdx, separators=(",", ":")); gs = json.dumps(g, separators=(",", ":"))
out = t.replace("__DATA__", d.replace("</", "<\\/")).replace("__GRAPH__", gs.replace("</", "<\\/"))
open("/workspace/oroboro-sports/launcher/nodes.html", "w").write(out); json.dump(g, open("/workspace/oroboro-sports/out/backtests/sim-montecarlo/node_graph_with_simulator.json", "w"), indent=1)
print(len(out), pdx["ref"]["simulator"])
