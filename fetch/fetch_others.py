import json, os, time, urllib.request
B="/workspace/oroboro-sports/public_data"
def get(url,raw=False,tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 oroboro-sports"}),timeout=90) as r:
                b=r.read(); return b if raw else json.loads(b)
        except Exception as e: err=e; time.sleep(2*(i+1))
    raise err
src={}
# NBA: ESPN Nuggets 2026-27 completed games, summaries (plays with coordinates)
os.makedirs(f"{B}/nba/espn",exist_ok=True)
u="https://site.api.espn.com/apis/site/v2/sports/basketball/nba/teams/den/schedule?season=2027"; d=get(u); json.dump(d,open(f"{B}/nba/den_schedule_2027.json","w"))
done=[e for e in d["events"] if e["competitions"][0]["status"]["type"]["completed"]]
for e in done:
    p=f"{B}/nba/espn/{e['id']}.json"
    if not os.path.exists(p): json.dump(get(f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={e['id']}"),open(p,"w")); time.sleep(.2)
src["nba_den_2026_27"]=dict(url=u,summary_url="https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={id}",completed=len(done))
# NFL pbp 2026 (try) 
for yr in (2026,):
    try:
        b=get(f"https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{yr}.csv.gz",raw=True); open(f"{B}/nfl/play_by_play_{yr}.csv.gz","wb").write(b); src[f"nfl_pbp_{yr}"]=dict(url=f"https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{yr}.csv.gz",bytes=len(b))
    except Exception as e: src[f"nfl_pbp_{yr}"]=dict(error=str(e))
# MLB: statsapi standings 1901-2026
os.makedirs(f"{B}/mlb/standings",exist_ok=True)
for yr in range(1901,2027):
    p=f"{B}/mlb/standings/{yr}.json"
    if not os.path.exists(p): json.dump(get(f"https://statsapi.mlb.com/api/v1/standings?leagueId=103,104&season={yr}&standingsTypes=regularSeason"),open(p,"w")); time.sleep(.1)
src["mlb_standings"]=dict(url="https://statsapi.mlb.com/api/v1/standings?leagueId=103,104&season={yr}&standingsTypes=regularSeason",seasons="1901-2026")
src["mlb_rockies_2026"]=dict(url="https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=115&season=2026&gameType=R&hydrate=linescore")
# Soccer: football-data.co.uk EPL 1993/94-2025/26
os.makedirs(f"{B}/soccer/E0",exist_ok=True); got=[]
for y in range(1993,2026):
    code=f"{y%100:02d}{(y+1)%100:02d}"; p=f"{B}/soccer/E0/{code}.csv"
    if not os.path.exists(p):
        try: open(p,"wb").write(get(f"https://www.football-data.co.uk/mmz4281/{code}/E0.csv",raw=True)); time.sleep(.2)
        except Exception as e: continue
    got.append(code)
src["soccer_epl_history"]=dict(url="https://www.football-data.co.uk/mmz4281/{season}/E0.csv",seasons=len(got))
src["soccer_worldcup_2022"]=dict(url="https://raw.githubusercontent.com/openfootball/worldcup.json/master/2022/worldcup.json")
src["nba_history"]=dict(url="https://raw.githubusercontent.com/fivethirtyeight/data/master/nba-elo/nbaallelo.csv")
src["nfl_games"]=dict(url="https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv")
src["nfl_pbp_2025"]=dict(url="https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_2025.csv.gz")
json.dump(src,open(f"{B}/SOURCES_other.json","w"),indent=1); print(json.dumps(src,indent=1))
