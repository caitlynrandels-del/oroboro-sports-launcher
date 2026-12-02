import json,glob,os
def load(k, types=(2,3)):
    g={}
    for f in sorted(glob.glob(f"raw/{k}_*.json")):
        day=f[-13:-5]
        try: ev=json.load(open(f)).get("events",[])
        except Exception: continue
        for e in ev:
            c=e["competitions"][0]; st=e["status"]["type"]
            if e["season"]["type"] not in types or st["name"]!="STATUS_FINAL": continue
            h=[x for x in c["competitors"] if x["homeAway"]=="home"][0]; a=[x for x in c["competitors"] if x["homeAway"]=="away"][0]
            try: hs=int(h["score"]); as_=int(a["score"])
            except Exception: continue
            g[e["id"]]=dict(id=e["id"],day=day,utc=e["date"],home=h["team"]["id"],away=a["team"]["id"],ha=h["team"]["abbreviation"],aa=a["team"]["abbreviation"],hn=h["team"]["displayName"],an=a["team"]["displayName"],
              hs=hs,as_=as_,neutral=bool(c.get("neutralSite",False)),detail=st.get("detail"),stype=e["season"]["type"],year=e["season"]["year"])
    return sorted(g.values(),key=lambda x:(x["utc"],x["id"]))
if __name__=="__main__":
    from collections import Counter
    for k in ("nhl","nba","ncaam"):
        gs=load(k); print(k,len(gs),Counter(x["year"] for x in gs),Counter(x["stype"] for x in gs),len({x["home"] for x in gs}))
