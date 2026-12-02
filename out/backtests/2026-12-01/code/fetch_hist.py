import os, datetime as dt, requests, concurrent.futures as cf, time
S={"nhl":("hockey/nhl","",(10,1),(6,30)),"nba":("basketball/nba","",(10,15),(6,30)),"ncaam":("basketball/mens-college-basketball","&groups=50",(11,1),(4,10))}
os.makedirs("raw",exist_ok=True)
sess=requests.Session()
def get(k,d):
    path,extra,_,_=S[k]; f=f"raw/{k}_{d:%Y%m%d}.json"
    if os.path.exists(f): return
    for a in range(4):
        try:
            r=sess.get(f"https://site.api.espn.com/apis/site/v2/sports/{path}/scoreboard?dates={d:%Y%m%d}&limit=400{extra}",timeout=30)
            if r.status_code==200: open(f,"w").write(r.text); return
        except Exception: pass
        time.sleep(1+a)
    print("FAIL",k,d)
jobs=[]
with cf.ThreadPoolExecutor(10) as ex:
    for k,(p,e,a,b) in S.items():
        for y in (2023,2024,2025):
            d=dt.date(y,*a); end=dt.date(y+1,*b)
            while d<=end: jobs.append(ex.submit(get,k,d)); d+=dt.timedelta(1)
    for j in jobs: j.result()
print("done",len(os.listdir("raw")))
