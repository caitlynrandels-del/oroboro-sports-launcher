"""NHL stats REST bulk per-game goalie + team rows (public api.nhle.com)."""
import requests, json, time
s=requests.Session()
def pull(kind,season):
    rows=[];start=0
    while True:
        u=f"https://api.nhle.com/stats/rest/en/{kind}/summary?isAggregate=false&isGame=true&start={start}&limit=100&sort=%5B%7B%22property%22:%22gameId%22,%22direction%22:%22ASC%22%7D,%7B%22property%22:%22{'playerId' if kind=='goalie' else 'teamId'}%22,%22direction%22:%22ASC%22%7D%5D&cayenneExp=seasonId={season}%20and%20gameTypeId%3E=2"
        for a in range(5):
            try: d=s.get(u,timeout=60).json(); break
            except Exception: time.sleep(2+a)
        rows+=d["data"]; start+=100
        if start>=d["total"]: break
    return rows
for y in range(2015,2027):
    sid=f"{y}{y+1}"
    for kind in ("goalie","team"):
        r=pull(kind,sid); json.dump(r,open(f"nhlapi/{kind}_{sid}.json","w")); print(kind,sid,len(r),flush=True)
