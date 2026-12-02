import pickle, numpy as np, random, json
from pipe import *
res={}
for sp in ("nhl","nba","ncaam"):
    W=pickle.load(open(f"wf_{sp}.pkl","rb")); G=W["G"]; sel=W["sel"]
    for cut in ("20261201","20260115"):
        rnd=random.Random(1); G2=[]
        for g in G:
            g=dict(g)
            if g["day"]>=cut: g["hs"],g["as_"]=rnd.randint(1,9)*(1 if sp=="nhl" else 10),rnd.randint(1,9)*(1 if sp=="nhl" else 10)+0
            if g["hs"]==g["as_"]: g["hs"]+=1
            G2.append(g)
        Dt=Data(G2); D=dord(cut); ks=np.where(Dt.d==D)[0]
        out={}
        for oro in (True,False):
            _,lam,hl=sel[oro]; M=Dt.fit(D,lam,hl,oro); p=Dt.pred(M,ks)
            ref=W["S1"][oro][ks]; out[oro]=bool(np.allclose(np.c_[p["p"],p["m"],p["tot"]],ref[:,:3],atol=1e-9))
        F=Dt.features(); out["features"]=bool(np.allclose(F[ks],W["F"][ks])); out["gates_prior_equal"]=bool(np.allclose(Dt.sal[Dt.d<D],W["sal"][Dt.d<D]))
        res[f"{sp}@{cut}"]=out; print(sp,cut,out,flush=True)
json.dump(res,open("/workspace/oroboro-sports/out/backtests/2026-12-01/leak_test.json","w"),indent=1)
