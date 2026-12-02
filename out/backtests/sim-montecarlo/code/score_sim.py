import json, numpy as np, pandas as pd
OUT="/workspace/oroboro-sports/out/backtests/sim-montecarlo"
D=pd.read_pickle("sim_nhl_results.pkl")
def met(p,y):
    p=np.asarray(p,float);y=np.asarray(y,float);k=~np.isnan(p);p=np.clip(p[k],1e-6,1-1e-6);y=y[k]
    if len(y)==0:return dict(n=0)
    return dict(n=int(len(y)),acc=round(float(((p>.5)==(y>.5)).mean()),4),brier=round(float(((p-y)**2).mean()),4),logloss=round(float(-(y*np.log(p)+(1-y)*np.log(1-p)).mean()),4))
D["y"]=D.y.astype(int)
D["sim_wf"]=D.wf_p_win; D["sim_ho"]=D.ho_p_win; D["sim_bk_insample"]=D.bk_p_win; D["sim_bkOct_unseen"]=D.bo_p_win
M={}
sl={"dec1_2026":D.day=="20261201","heldout_nov2026_dec1":D.day>="20261101","walkforward_nov2024_oct2026":D.day<"20261101","all_nov2024_dec1_2026":D.day>="0"}
mods={"sim_walkforward(honest)":"sim_wf","sim_fit_through_Oct31 (honest, unseen only Nov+)":"sim_ho","sim_bookmark_preset (IN-SAMPLE)":"sim_bk_insample","sim_bookmark_Oct31 preset":"sim_bkOct_unseen","honest_launcher":"pL","max_data_combined":"p_md","bookmark_full (IN-SAMPLE)":"p_hindsight_all","bookmark_Oct31":"p_hindsight_oct","elo_maxdata":"p_elo_md"}
for s,m in sl.items():
    x=D[m]; M[s]={}
    # same-game subset: rows where all of the compared columns exist
    for n,c in mods.items():
        xx=x[x[c].notna()] if True else x; M[s][n]=met(xx[c],xx.y)
    M[s]["ceiling_estimate"]=dict(acc=0.645,note="Weissbock-Inkpen style luck/skill ceiling re-estimated on our NHL data (~64.5%); published ~62%")
# exact score
def exact(x,pre,tag):
    h,a=x[pre+"_mode_h"],x[pre+"_mode_a"]; return dict(n=int(len(x)),mode_exact_hit=round(float(((h==x.hs)&(a==x.as_)).mean()),4),mean_modal_prob=round(float(x[pre+"_mode_p"].mean()),4) if pre+"_mode_p" in x else None,
        winner_right_given_score=round(float(((h>a)==(x.hs>x.as_)).mean()),4),
        baseline_always_3_2_home=round(float(((x.hs==3)&(x.as_==2)).mean()),4),baseline_best_fixed_score=None)
E={}
for s,m in sl.items():
    x=D[m&D.wf_mode_h.notna()]
    sc=pd.crosstab(x.hs,x.as_); bf=sc.stack().idxmax()
    E[s]=dict(walkforward=exact(x,"wf",""),best_fixed_score=dict(score=[int(bf[0]),int(bf[1])],hit=round(float(((x.hs==bf[0])&(x.as_==bf[1])).mean()),4)),
      mean_total_sim=round(float((x.wf_exp_h+x.wf_exp_a).mean()),3),mean_total_actual=round(float((x.hs+x.as_).mean()),3),
      ot_so_rate_sim=round(float((x.wf_p_ot+x.wf_p_so).mean()),3),ot_so_rate_actual=round(float(x.ot.mean()),3))
    if (m&D.ho_mode_h.notna()).any():
        xo=D[m&D.ho_mode_h.notna()]; E[s]["heldout_fit_through_Oct31"]=exact(xo,"ho","")
    xb=D[m&D.bk_mode_h.notna()]; E[s]["bookmark_insample"]=exact(xb,"bk","")
# zones for sim
Z={}
for nm,c,un in (("sim_walkforward","sim_wf",D.day>="20261101"),("sim_fit_through_Oct31","sim_ho",D.day>="20261101"),("sim_bookmark_IN_SAMPLE","sim_bk_insample",D.day>="99")):
    x=D[D[c].notna()]; conf=np.maximum(x[c],1-x[c]); hit=(x[c]>.5)==(x.y==1); u=un[x.index]; rows=[]
    for t in [round(v,2) for v in np.arange(.5,.95,.01)]:
        k=conf>=t; rows.append(dict(t=t,n=int(k.sum()),miss=int((~hit[k]).sum()),n_unseen=int((k&u).sum()),miss_unseen=int((~hit[k&u]).sum())))
    z=next((r for r in rows if r["miss"]==0 and r["n"]>0),None); Z[nm]=dict(zero_miss=z,table=[r for r in rows if r["t"] in (.6,.65,.7,.75,.8,.85)],max_conf=round(float(conf.max()),3))
json.dump(dict(label="Monte Carlo NHL simulator, 10,000 sims/game — speculative modeling only. Bookmark presets use the hindsight-v1 win probability (full-history one has seen every game: in-sample).",metrics=M,exact_score=E,zones=Z),open(f"{OUT}/metrics.json","w"),indent=1)
d1=D[D.day=="20261201"]
d1[["gid","ha","aa","hs","as_","wf_p_win","wf_p_ot","wf_p_so","wf_mode_h","wf_mode_a","wf_mode_p","wf_dist","ho_p_win","ho_mode_h","ho_mode_a","bk_p_win","bk_mode_h","bk_mode_a","pL","p_md","p_hindsight_all","p_hindsight_oct","p_elo_md"]].round(4).to_csv(f"{OUT}/dec1_2026_sim.csv",index=False)
cols=["gid","day","ha","aa","hs","as_","y","lh_wf","la_wf","wf_p_win","wf_p_ot","wf_p_so","wf_mode_h","wf_mode_a","wf_mode_p","ho_p_win","ho_mode_h","ho_mode_a","bk_p_win","pL","p_md","p_hindsight_all","p_elo_md"]
D[cols].round(4).to_csv(f"{OUT}/sim_all_nhl_games.csv",index=False)
for s in M:
    print(s); [print("  ",n,(v.get("n"),v.get("acc"),v.get("brier"),v.get("logloss"))) for n,v in M[s].items()]
print(json.dumps(E,indent=0)[:3500]); print(json.dumps({k:v["zero_miss"] for k,v in Z.items()}))
