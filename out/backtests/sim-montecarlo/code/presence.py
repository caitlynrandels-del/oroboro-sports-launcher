"""Presence comparison — SPECULATIVE; presence cannot causally affect outcomes. Publishes timestamps/counts only (no message text)."""
import sys, json, glob, re, numpy as np, pandas as pd, datetime as dt
sys.path.insert(0,"/workspace/oroboro-sports/simmc_work"); sys.path.insert(0,"/workspace/oroboro-sports/sim")
from oroboro_engine import OASIS_W, NOVELTY
OUT="/workspace/oroboro-sports/out/backtests/sim-montecarlo/presence"
D=pd.read_pickle("sim_nhl_results.pkl"); D["gid"]=D.gid.astype(str)
# period shares of regulation goals from NHL PBP on box (public)
cnt=np.zeros(3)
for f in glob.glob("/workspace/oroboro-sports/public_data/nhl/pbp/*.json"):
    d=json.load(open(f))
    for p in d["plays"]:
        if p["typeDescKey"]=="goal" and p["periodDescriptor"]["number"] in (1,2,3): cnt[p["periodDescriptor"]["number"]-1]+=1
share=cnt/cnt.sum(); print("period share",share,cnt)
rng=np.random.default_rng(5)
def sim_timeline(lh,la,n=10000):
    """sample regulation goal sequences with times; Oasis S per goal (C fixed .75: ice location unknown pre-game)"""
    h=rng.poisson(lh,n); a=rng.poisson(la,n); S_bins=np.zeros(12); cnt_bins=np.zeros(12); gates={"commit":0,"buffer":0,"recycle":0}
    for i in range(n):
        k=h[i]+a[i]
        if k==0: continue
        per=rng.choice(3,k,p=share); t=np.sort(per*20+rng.random(k)*20); side=np.array([1]*h[i]+[0]*a[i]); rng.shuffle(side)
        lead=0; prev=None
        for j in range(k):
            typ="opener" if j==0 else None; lb=lead; lead+= 1 if side[j] else -1
            if j>0: typ="equalizer" if lead==0 else ("go_ahead" if (lb<=0<lead or lb>=0>lead) else ("extend" if abs(lead)>abs(lb) else "cut"))
            N=NOVELTY[typ]; T=(1/(1+abs(lb)))*(0.5+0.5*min(t[j],60)/60); near=sum(1 for q in range(k) if q!=j and abs(t[q]-t[j])<=5); R=min(1,near/3)
            S=OASIS_W["N"]*N+OASIS_W["T"]*T+OASIS_W["C"]*.75+OASIS_W["R"]*R; b=min(int(t[j]//5),11); S_bins[b]+=S; cnt_bins[b]+=1
            gates["commit" if S>=.65 else "buffer" if S>=.325 else "recycle"]+=1
    return dict(goals_per_game_by_5min=(cnt_bins/n).round(4).tolist(),salience_mass_per_game_by_5min=(S_bins/n).round(4).tolist(),gate_share={g:round(v/max(1,sum(gates.values())),3) for g,v in gates.items()},mean_S=round(float(S_bins.sum()/max(1,cnt_bins.sum())),3))
G={"2026-10-28":dict(gid=None,day="20261028",opp="NJD",final="COL 5-2",goals=[(12.35,"B"),(30.97,"A"),(42.75,"A"),(43.78,"A"),(52.0,"A"),(52.5,"A"),(55.58,"B")],S=[.576,.49,.831,.575,.611,.592,.486]),
   "2026-11-28":dict(gid=None,day="20261128",opp="SJS",final="COL 6-3",goals=[(8.25,"A"),(11.8,"A"),(27.28,"B"),(36.07,"B"),(43.87,"A"),(47.28,"A"),(49.42,"B"),(54.55,"A"),(58.17,"A")],S=[.759,.541,.491,.62,.833,.645,.448,.586,.424])}
R={}
for k,g in G.items():
    r=D[(D.day==g["day"])&((D.ha=="COL")|(D.aa=="COL"))]; assert len(r)==1,(k,len(r)); r=r.iloc[0]
    lh,la=r.lh_wf,r.la_wf  # honest walk-forward (fit on strictly earlier months)
    tl=sim_timeline(lh,la)
    R[k]=dict(game=f"{r.aa} @ {r.ha}",gid=r.gid,final_actual=g["final"],col_won=bool(r.y==1),
      sim_honest=dict(lambda_home=round(float(lh),3),lambda_away=round(float(la),3),p_col_win=round(float(r.wf_p_win),4),p_ot=round(float(r.wf_p_ot),4),p_so=round(float(r.wf_p_so),4),modal_score=f"{int(r.wf_mode_h)}-{int(r.wf_mode_a)} (COL-{r.aa})",modal_prob=round(float(r.wf_mode_p),4),top_scores=json.loads(r.wf_dist),expected_total=round(float(r.wf_exp_h+r.wf_exp_a),2)),
      other_models_p_col_win=dict(honest_launcher=round(float(r.pL),4),max_data_combined=None if np.isnan(r.p_md) else round(float(r.p_md),4),bookmark_full_INSAMPLE=round(float(r.p_hindsight_all),4),elo_maxdata=round(float(r.p_elo_md),4)),
      sim_goal_timeline=tl,actual_goal_minutes=[x[0] for x in g["goals"]],actual_goal_oasis_S=g["S"],actual_mean_S=round(float(np.mean(g["S"])),3))
# Nov 28 message timing (exact stamps from the Pip Window chat; text NOT published)
t=open("/workspace/chat-export/Pip_Window_Full_Chat_redacted.txt").read()
ms=re.findall(r"^CAITLYN \[Nov 28, 2026, (\d+:\d+:\d+ [AP]M) MT\]",t,re.M)
def mins(s):
    x=dt.datetime.strptime(s,"%I:%M:%S %p"); return x.hour*60+x.minute+x.second/60
msg=[mins(s) for s in ms]
P=[(19*60+9,19*60+46),(20*60+5,20*60+44),(21*60+4,21*60+46)]; goals_wall=[]
for (per_i,clk) in [(0,8.25),(0,11.8),(1,7.2833),(1,16.0667),(2,3.8667),(2,7.2833),(2,9.4167),(2,14.55),(2,18.1667)]:
    s,e=P[per_i]; goals_wall.append(s+clk/20*(e-s))
inplay=[m for m in msg if any(s<=m<=e for s,e in P)]; inter=[m for m in msg if 19*60+9<=m<=21*60+46 and m not in inplay]; during=[m for m in msg if 19*60+9<=m<=21*60+46]
game_min=sum(e-s for s,e in P); window=21*60+46-(19*60+9)
def nd(m): return min(abs(m-g) for g in goals_wall)
obs=float(np.mean([nd(m) for m in during])); null=[]
for _ in range(20000):
    ru=rng.uniform(19*60+9,21*60+46,len(during)); null.append(np.mean([nd(m) for m in ru]))
within5=sum(1 for m in during if nd(m)<=5); n5=[sum(1 for m in rng.uniform(19*60+9,21*60+46,len(during)) if nd(m)<=5) for _ in range(20000)]
sj=mins("9:23:12 PM"); 
R["nov28_message_timeline"]=dict(note="Messages are Caitlyn's own turns in the Pip Window chat (exact stamps, MT). Chat topics were mostly GitHub/launcher/redstone work, NOT the game; only timestamps used. Goal wall-clocks are interpolated estimates between official period start/end.",
  messages_total_that_day=len(msg),messages_during_game_window_7_09_to_9_46=len(during),messages_while_play_live=len(inplay),messages_in_intermissions=len(inter),
  share_of_window_that_is_live_play=round(game_min/window,3),share_of_msgs_live=round(len(inplay)/len(during),3),
  mean_minutes_to_nearest_goal_observed=round(obs,2),mean_minutes_to_nearest_goal_uniform_null=round(float(np.mean(null)),2),perm_p_closer_than_null=round(float(np.mean(np.array(null)<=obs)),3),
  msgs_within_5min_of_a_goal=within5,null_mean_within5=round(float(np.mean(n5)),2),perm_p_within5=round(float(np.mean(np.array(n5)>=within5)),3),
  sharks_just_scored_message=dict(stamp="9:23:12 PM MT",nearest_goal="W. Smith (SJS) P3 9:25, est. wall-clock "+f"{int(goals_wall[6]//60)-12}:{int(goals_wall[6]%60):02d}:{int((goals_wall[6]%1)*60):02d} PM MT",delta_minutes=round(sj-goals_wall[6],2),note="message precedes the estimated goal time by about half a minute; the goal wall-clock is itself an estimate (±1 min)"),
  message_minutes_since_puck_drop=[round(m-(19*60+9),1) for m in during])
# attended/watched vs others: model hit rates on the two games vs all other NHL games, for context only
sub=D[((D.ha=="COL")|(D.aa=="COL"))&D.day.isin(["20261028","20261128"])]
cols={"honest_launcher":"pL","max_data":"p_md","bookmark_full_INSAMPLE":"p_hindsight_all","elo_maxdata":"p_elo_md","sim_walkforward":"wf_p_win"}
cmp={}
for n,c in cols.items():
    x=D[D[c].notna()]; hit=((x[c]>.5)==(x.y==1)); s=x.index.isin(sub.index)
    cmp[n]=dict(on_two_games=f"{int(hit[s].sum())}/{int(s.sum())}",rest_of_league=f"{hit[~s].mean():.3f} (n={int((~s).sum())})")
R["models_on_two_presence_games_vs_rest"]=dict(note="n=2 — no statistical power. Presence cannot influence results; both games were COL home wins.",table=cmp)
R["evidence_inventory"]=[
 dict(game="2026-10-28 NJD @ COL (COL 5-2), Ball Arena",evidence="repo docs oroboro-os/docs/Avalanche_Devils_Seating_Nodes_Overlays.md record two seat nodes 'from two ticket orders' (Sec 140 row 12 seat 4; Sec 342 row 6 seat 7) and a Nov 17 'Avalanche 10/28 experience' entry; the Nov 23 chat shows highlights were reviewed. Docs say values are synthetic/derived. No message timestamps from that evening exist in the Pip Window chat.",strength="tickets/seat records only — attendance not independently confirmed; no timing data"),
 dict(game="2026-11-28 SJS @ COL (COL 6-3), Ball Arena",evidence="Pip Window chat: 21 of her turns inside the 7:09-9:46 PM MT game window; 'Sharks just scored. Acknowledged' at 9:23:12 PM MT; she asked at 11:05 PM for the game times to be cross-referenced ('tonight's avalanche game at ball arena').",strength="her activity during the game is documented; whether she was in the arena or watching on a screen is not stated in any file"),
 dict(game="other",evidence="Searched /workspace, oroboro-repos, chat-export (redacted chat), launcher-only-rerun etc. for ball arena/seat/ticket/watching phrases (case, medical and peterson repos excluded). No other games, venues or screen-watching evidence found.",strength="none")]
json.dump(R,open(f"{OUT}/presence_comparison.json","w"),indent=1)
print(json.dumps({k:v for k,v in R.items() if k!="evidence_inventory"},indent=1)[:6000])
