"""ESPN game summaries: NBA all seasons (player minutes/DNP) + market lines (pickcenter) for held-out NHL/NCAAM games. Benchmark/feature extraction only."""
import os, json, glob, requests, concurrent.futures as cf, time, sys
P={"nba":"basketball/nba","nhl":"hockey/nhl","ncaam":"basketball/mens-college-basketball"}
s=requests.Session()
def ext(d):
    o={"players":{},"odds":[]}
    for t in d.get("boxscore",{}).get("players",[]):
        L=[]
        for st in t.get("statistics",[])[:1]:
            nm=st.get("names",[])
            for x in st.get("athletes",[]):
                mn=None
                if x.get("stats") and "MIN" in nm:
                    try: mn=float(x["stats"][nm.index("MIN")])
                    except Exception: mn=0.0
                L.append([x["athlete"]["id"],1 if x.get("starter") else 0,1 if x.get("didNotPlay") else 0,x.get("reason") or "",mn])
        o["players"][t["team"]["id"]]=L
    for pc in d.get("pickcenter",[]) or []:
        try: o["odds"].append(dict(prov=pc.get("provider",{}).get("name"),spread=pc.get("spread"),hml=pc.get("homeTeamOdds",{}).get("moneyLine"),aml=pc.get("awayTeamOdds",{}).get("moneyLine"),fav_home=pc.get("homeTeamOdds",{}).get("favorite")))
        except Exception: pass
    return o
def get(k,gid):
    f=f"nbabox/{k}_{gid}.json"
    if os.path.exists(f): return
    for a in range(5):
        try:
            r=s.get(f"https://site.api.espn.com/apis/site/v2/sports/{P[k]}/summary?event={gid}",timeout=40)
            if r.status_code==200: json.dump(ext(r.json()),open(f,"w"),separators=(",",":")); return
            if r.status_code==404: return
        except Exception: pass
        time.sleep(1+2*a)
    print("FAIL",k,gid,flush=True)
jobs=[]
for f in sorted(glob.glob("rawc/*.json")):
    k=os.path.basename(f).split("_")[0]; day=f[-13:-5]
    want = k=="nba" or day>="20261101"
    if not want: continue
    for e in json.load(open(f)):
        if e["st"]=="STATUS_FINAL" and e["stype"] in (2,3): jobs.append((k,e["id"]))
print("jobs",len(jobs),flush=True)
with cf.ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv)>1 else 12) as ex:
    fs=[ex.submit(get,*j) for j in jobs]
    for i,x in enumerate(fs):
        x.result()
        if i%1000==0: print(i,time.strftime("%H:%M:%S"),flush=True)
print("done",flush=True)
