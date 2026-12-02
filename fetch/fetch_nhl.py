import json, os, time, urllib.request, urllib.parse
OUT="/workspace/oroboro-sports/public_data/nhl"; os.makedirs(f"{OUT}/pbp",exist_ok=True)
def get(url,tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"oroboro-sports/0.1"}),timeout=60) as r: return json.load(r)
        except Exception as e: time.sleep(2*(i+1)); err=e
    raise err
def paged(base, exp, sort):
    rows=[];start=0
    while True:
        q=f"{base}?isAggregate={'true' if 'skater' in base or 'goalie' in base else 'false'}&isGame=false&start={start}&limit=100&sort={urllib.parse.quote(json.dumps(sort))}&cayenneExp={urllib.parse.quote(exp)}"
        d=get(q); rows+=d["data"]; start+=100
        if start>=d["total"]: return rows,q
src={}
tr,q=paged("https://api.nhle.com/stats/rest/en/team/summary","gameTypeId=2 and seasonId>=19171918 and seasonId<=20262027",[{"property":"seasonId","direction":"ASC"},{"property":"teamId","direction":"ASC"}])
json.dump(tr,open(f"{OUT}/team_seasons.json","w")); src["team_seasons"]=dict(url=q,rows=len(tr))
sr,q=paged("https://api.nhle.com/stats/rest/en/skater/summary","gameTypeId=2 and seasonId>=19171918 and seasonId<=20262027",[{"property":"points","direction":"DESC"},{"property":"playerId","direction":"ASC"}])
json.dump(sr,open(f"{OUT}/skaters_career.json","w")); src["skaters_career"]=dict(url=q,rows=len(sr))
gr,q=paged("https://api.nhle.com/stats/rest/en/goalie/summary","gameTypeId=2 and seasonId>=19171918 and seasonId<=20262027",[{"property":"wins","direction":"DESC"},{"property":"playerId","direction":"ASC"}])
json.dump(gr,open(f"{OUT}/goalies_career.json","w")); src["goalies_career"]=dict(url=q,rows=len(gr))
games=[]
for s in ("20252026","20262027"):
    u=f"https://api-web.nhle.com/v1/club-schedule-season/COL/{s}"; d=get(u); json.dump(d,open(f"{OUT}/col_schedule_{s}.json","w"))
    done=[g for g in d["games"] if g["gameState"] in ("OFF","FINAL") and g["gameType"] in (2,3)]
    src[f"col_schedule_{s}"]=dict(url=u,rows=len(d["games"]),completed=len(done)); games+=done
n=0
for g in games:
    p=f"{OUT}/pbp/{g['id']}.json"
    if not os.path.exists(p):
        json.dump(get(f"https://api-web.nhle.com/v1/gamecenter/{g['id']}/play-by-play"),open(p,"w")); n+=1; time.sleep(.15)
src["col_pbp"]=dict(url="https://api-web.nhle.com/v1/gamecenter/{gameId}/play-by-play",games=len(games))
json.dump(src,open(f"{OUT}/SOURCES.json","w"),indent=1); print(json.dumps(src,indent=1))
