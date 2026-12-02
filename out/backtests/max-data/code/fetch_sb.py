"""Fetch ESPN scoreboards 2015-16..2022-23 seasons, condensed (speculative modeling only). Existing 2023+ raw reused."""
import os, json, datetime as dt, requests, concurrent.futures as cf, time, glob
S={"nhl":("hockey/nhl","",(10,1),(6,30)),"nba":("basketball/nba","",(10,1),(6,30)),"ncaam":("basketball/mens-college-basketball","&groups=50",(11,1),(4,10))}
sess=requests.Session()
def condense(txt):
    out=[]
    for e in json.loads(txt).get("events",[]):
        try:
            c=e["competitions"][0]; st=e["status"]["type"]
            comp=[]
            for x in c["competitors"]:
                t=x["team"]; comp.append(dict(ha=x["homeAway"],id=t["id"],ab=t.get("abbreviation"),nm=t.get("displayName"),loc=t.get("location"),conf=t.get("conferenceId"),sc=x.get("score")))
            v=c.get("venue") or {}; ad=v.get("address") or {}
            out.append(dict(id=e["id"],date=e["date"],st=st["name"],det=st.get("detail"),stype=e["season"]["type"],yr=e["season"]["year"],neu=c.get("neutralSite",False),conf=c.get("conferenceCompetition",False),
                vid=v.get("id"),vcity=ad.get("city"),vstate=ad.get("state"),vcountry=ad.get("country"),comp=comp))
        except Exception: pass
    return out
def get(k,d):
    f=f"rawc/{k}_{d:%Y%m%d}.json"
    if os.path.exists(f): return
    old=f"../backtest_work/raw/{k}_{d:%Y%m%d}.json"
    if os.path.exists(old): json.dump(condense(open(old).read()),open(f,"w"),separators=(",",":")); return
    path,extra,_,_=S[k]
    for a in range(5):
        try:
            r=sess.get(f"https://site.api.espn.com/apis/site/v2/sports/{path}/scoreboard?dates={d:%Y%m%d}&limit=500{extra}",timeout=40)
            if r.status_code==200: json.dump(condense(r.text),open(f,"w"),separators=(",",":")); return
        except Exception: pass
        time.sleep(1+2*a)
    print("FAIL",k,d,flush=True)
jobs=[]
with cf.ThreadPoolExecutor(12) as ex:
    for k,(p,e,a,b) in S.items():
        for y in range(2015,2027):
            d=dt.date(y,*a); end=min(dt.date(y+1,*b),dt.date(2026,12,1))
            while d<=end: jobs.append(ex.submit(get,k,d)); d+=dt.timedelta(1)
    for i,j in enumerate(jobs):
        j.result()
        if i%500==0: print(i,len(jobs),time.strftime("%H:%M:%S"),flush=True)
print("done",len(os.listdir("rawc")),flush=True)
