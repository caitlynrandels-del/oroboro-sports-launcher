#!/usr/bin/env python3
"""Daily score / learn / seal pipeline for the Oroboro Sports Launcher.

SPECULATIVE MODELING ONLY. Not betting or financial advice.

Usage:
  python out/daily/daily_run.py [--date YYYY-MM-DD] [--bootstrap]
      [--work-root PATH] [--repo-root PATH] [--skip-learn] [--skip-seal] [--zip]

On a normal morning (date = D, America/Chicago):
  1. Score D-1 finals against the SHA-256 sealed pre-game predictions
     (verify the chain). Skip games that started before sealed_at, and
     games not yet final. Never alter the sealed pre-game file.
  2. Online walk-forward update of the honest launcher and max-data stack
     from D-1 results. Frozen bookmark hindsight-v1 is never refit.
  3. Predict and seal D's NHL / NBA / NCAAM (D1 men's) slate, chained to
     the previous daily seal. Games already started are not sealed.
  4. Update out/daily/TALLY.md and tally.json. If a live.jsonl log exists
     for D-1, score live calibration by game-clock bucket and fold it in.

Bootstrap (--bootstrap), first run on 2026-12-03:
  Seed the tally from the already-scored Dec 2 results (day 0; Dec 2 was
  not pre-sealed). Learn from Dec 2 finals. Seal Dec 3 picks.

Work data (historical ESPN raw, walk-forward pickles, max-data features)
lives under --work-root (default /workspace/oroboro-sports). Published
outputs go under --repo-root/out/daily/.
"""
from __future__ import annotations

import argparse, collections, csv, glob, hashlib, json, math, os, pickle, shutil, sys, time, traceback
import datetime as dt
from zoneinfo import ZoneInfo
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

TZ = ZoneInfo("America/Chicago")
SPORTS = ["nhl", "nba", "ncaam"]
ESPN_PATH = {
    "nhl": ("hockey/nhl", ""),
    "nba": ("basketball/nba", ""),
    "ncaam": ("basketball/mens-college-basketball", "&groups=50"),
}
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
LABEL = "SPECULATIVE MODELING ONLY. Not betting or financial advice."
FIRST = "20241101"
HIST_CHAIN_HEAD = "04f822d3f25f335336475eddd8776f2baec484d843f3fa70838a79a1fa833cba"  # Dec 1 pre-game walk-forward seal
ELO_PRIORS = dict(nhl=(8, 50), nba=(20, 100), ncaam=(24, 100))


def now():
    return dt.datetime.now(TZ)


def ymd(d):
    if isinstance(d, str):
        return d.replace("-", "")[:8]
    return d.strftime("%Y%m%d")


def parse_day(s):
    if isinstance(s, dt.datetime):
        return s.astimezone(TZ).date() if s.tzinfo else s.date()
    if isinstance(s, dt.date):
        return s
    s = str(s).replace("-", "")
    return dt.date(int(s[:4]), int(s[4:6]), int(s[6:8]))


def dord(s):
    s = ymd(s)
    return dt.date(int(s[:4]), int(s[4:6]), int(s[6:8])).toordinal()


def iso_chicago(t=None):
    t = t or now()
    return t.isoformat()


def http_json(url, timeout=40, retries=4):
    last = None
    for a in range(retries):
        try:
            req = Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urlopen(req, timeout=timeout) as r:
                return json.load(r), r.status
        except (HTTPError, URLError, TimeoutError, OSError) as e:
            last = e
            time.sleep(1 + a)
    raise RuntimeError(f"GET failed {url}: {last}")


def logit(p):
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def sig(z):
    return 1 / (1 + np.exp(-np.clip(np.asarray(z, float), -30, 30)))


def ll_arr(p, y):
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    y = np.asarray(y, float)
    return float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())


def met(p, y):
    p = np.asarray(p, float)
    y = np.asarray(y, float)
    m = np.isfinite(p) & np.isfinite(y)
    p, y = p[m], y[m]
    if len(y) == 0:
        return dict(n=0, hits=0, misses=0, acc=None, brier=None, logloss=None)
    hit = (p > .5) == (y > .5)
    return dict(n=int(len(y)), hits=int(hit.sum()), misses=int((~hit).sum()),
                acc=round(float(hit.mean()), 4),
                brier=round(float(((p - y) ** 2).mean()), 4),
                logloss=round(ll_arr(p, y), 4))


def ml2p(m):
    m = float(m)
    return 100 / (m + 100) if m > 0 else -m / (-m + 100)


def month_start(d):
    x = dt.date.fromordinal(int(d))
    return dt.date(x.year, x.month, 1).toordinal()


def dump_json(path, obj, minify=False):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    if minify:
        open(path, "w").write(json.dumps(obj, separators=(",", ":"), default=str))
    else:
        json.dump(obj, open(path, "w"), indent=1, default=str)


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    return sha256_bytes(open(path, "rb").read())


def seal_hash(prev, predictions):
    body = json.dumps(predictions, sort_keys=True, separators=(",", ":"), default=str)
    return sha256_bytes((prev + body).encode()), body


# ---------------- paths / imports ----------------
class Ctx:
    def __init__(self, work, repo):
        self.WORK = os.path.abspath(work)
        self.REPO = os.path.abspath(repo)
        self.DAILY = os.path.join(self.REPO, "out", "daily")
        self.STATE_PUB = os.path.join(self.DAILY, "state")
        self.STATE = os.path.join(self.WORK, "daily_state")
        self.BW = os.path.join(self.WORK, "backtest_work")
        self.MDW = os.path.join(self.WORK, "maxdata_work")
        self.BM = os.path.join(self.WORK, "out", "bookmarks", "hindsight-v1")
        self.HSW = os.path.join(self.WORK, "hindsight_work")
        self.DEC2 = os.path.join(self.WORK, "out", "backtests", "2026-12-02")
        self.DEC2W = os.path.join(self.WORK, "dec2_score")
        os.makedirs(self.DAILY, exist_ok=True)
        os.makedirs(self.STATE_PUB, exist_ok=True)
        os.makedirs(self.STATE, exist_ok=True)
        os.makedirs(os.path.join(self.STATE, "espn"), exist_ok=True)
        os.makedirs(os.path.join(self.STATE, "summaries"), exist_ok=True)

    def day_dir(self, day):
        p = os.path.join(self.DAILY, ymd(day)[:4] + "-" + ymd(day)[4:6] + "-" + ymd(day)[6:8])
        os.makedirs(p, exist_ok=True)
        return p


def setup_imports(C):
    sys.path.insert(0, os.path.join(C.WORK, "sim"))
    sys.path.insert(0, C.BW)
    sys.path.insert(0, os.path.join(C.BM, "code"))
    sys.path.insert(0, C.MDW)


# ---------------- ESPN ----------------
def fetch_scoreboard(sport, day, dest):
    path, extra = ESPN_PATH[sport]
    url = f"https://site.api.espn.com/apis/site/v2/sports/{path}/scoreboard?dates={ymd(day)}&limit=400{extra}"
    data, status = http_json(url)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    json.dump(data, open(dest, "w"))
    return data, status, url


def parse_events(data, day, sport):
    out = []
    for e in data.get("events") or []:
        try:
            c = e["competitions"][0]
            st = e["status"]["type"]
            if e.get("season", {}).get("type") not in (2, 3):
                continue
            h = [x for x in c["competitors"] if x["homeAway"] == "home"][0]
            a = [x for x in c["competitors"] if x["homeAway"] == "away"][0]
            def score(x):
                try:
                    return int(x.get("score"))
                except Exception:
                    return None
            hs, as_ = score(h), score(a)
            v = c.get("venue") or {}
            ad = v.get("address") or {}
            utc = e.get("date") or ""
            rec = dict(
                id=str(e["id"]), sport=sport, day=ymd(day), utc=utc,
                st=st.get("name"), detail=st.get("detail") or "",
                completed=bool(st.get("completed")),
                ha=h["team"].get("abbreviation"), aa=a["team"].get("abbreviation"),
                hn=h["team"].get("displayName"), an=a["team"].get("displayName"),
                home=str(h["team"]["id"]), away=str(a["team"]["id"]),
                hs=hs, as_=as_,
                neutral=bool(c.get("neutralSite", False)),
                conf=bool(c.get("conferenceCompetition", False)),
                stype=e["season"]["type"], year=e["season"]["year"],
                vcity=ad.get("city"), vstate=ad.get("state") or ad.get("country"),
                vid=v.get("id"),
                hconf=h["team"].get("conferenceId"), aconf=a["team"].get("conferenceId"),
                period=e["status"].get("period"), clock=e["status"].get("displayClock"),
            )
            out.append(rec)
        except Exception:
            continue
    return out


def utc_dt(utc):
    s = (utc or "").replace("Z", "+00:00")
    if not s:
        return None
    t = dt.datetime.fromisoformat(s)
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return t


def already_started(utc, at=None):
    t = utc_dt(utc)
    if t is None:
        return False
    return t <= (at or now())


def condense_events(raw_json):
    out = []
    for e in (raw_json.get("events") or []):
        try:
            c = e["competitions"][0]
            st = e["status"]["type"]
            comp = []
            for x in c["competitors"]:
                t = x["team"]
                comp.append(dict(ha=x["homeAway"], id=t["id"], ab=t.get("abbreviation"),
                                 nm=t.get("displayName"), loc=t.get("location"),
                                 conf=t.get("conferenceId"), sc=x.get("score")))
            v = c.get("venue") or {}
            ad = v.get("address") or {}
            out.append(dict(id=e["id"], date=e["date"], st=st["name"], det=st.get("detail"),
                            stype=e["season"]["type"], yr=e["season"]["year"],
                            neu=c.get("neutralSite", False), conf=c.get("conferenceCompetition", False),
                            vid=v.get("id"), vcity=ad.get("city"), vstate=ad.get("state"),
                            vcountry=ad.get("country"), comp=comp))
        except Exception:
            pass
    return out


def fetch_summary(C, sport, gid):
    dest = os.path.join(C.STATE, "summaries", f"{sport}_{gid}.json")
    if os.path.exists(dest):
        try:
            return json.load(open(dest))
        except Exception:
            pass
    path, _ = ESPN_PATH[sport]
    url = f"https://site.api.espn.com/apis/site/v2/sports/{path}/summary?event={gid}"
    try:
        d, _, _ = None, None, None
        d, status = http_json(url)
    except Exception as e:
        print("summary FAIL", sport, gid, e, flush=True)
        return None
    o = {"players": {}, "odds": [], "raw_keys": list(d)[:20]}
    for t in (d.get("boxscore") or {}).get("players") or []:
        L = []
        for st in (t.get("statistics") or [])[:1]:
            nm = st.get("names", [])
            for x in st.get("athletes", []):
                mn = None
                if x.get("stats") and "MIN" in nm:
                    try:
                        mn = float(x["stats"][nm.index("MIN")])
                    except Exception:
                        mn = 0.0
                L.append([x["athlete"]["id"], 1 if x.get("starter") else 0,
                          1 if x.get("didNotPlay") else 0, x.get("reason") or "", mn])
        o["players"][t["team"]["id"]] = L
    for pc in d.get("pickcenter") or []:
        try:
            o["odds"].append(dict(prov=(pc.get("provider") or {}).get("name"),
                                  spread=pc.get("spread"),
                                  hml=(pc.get("homeTeamOdds") or {}).get("moneyLine"),
                                  aml=(pc.get("awayTeamOdds") or {}).get("moneyLine"),
                                  fav_home=(pc.get("homeTeamOdds") or {}).get("favorite")))
        except Exception:
            pass
    json.dump(o, open(dest, "w"), separators=(",", ":"))
    return o


def market_from_odds(odds):
    for o in odds or []:
        if o.get("hml") is not None and o.get("aml") is not None:
            try:
                hm, am = float(o["hml"]), float(o["aml"])
            except Exception:
                continue
            if abs(hm) < 100 or abs(am) < 100:
                continue
            ph, pa = ml2p(hm), ml2p(am)
            if ph + pa <= 0:
                continue
            return ph / (ph + pa)
    return None


def fetch_nhl_starters(day):
    """Return {(abbrev, day): playerId} only when an official starter flag is present. Do not infer."""
    starters = {}
    notes = []
    iso = f"{ymd(day)[:4]}-{ymd(day)[4:6]}-{ymd(day)[6:8]}"
    try:
        sch, status = http_json(f"https://api-web.nhle.com/v1/schedule/{iso}")
    except Exception as e:
        return starters, [f"nhl schedule fetch failed: {e}"]
    games = []
    for wk in sch.get("gameWeek") or []:
        if wk.get("date") == iso:
            games = wk.get("games") or []
            break
    for g in games:
        gid = g.get("id")
        if not gid:
            continue
        try:
            box, _ = http_json(f"https://api-web.nhle.com/v1/gamecenter/{gid}/boxscore")
        except Exception as e:
            notes.append(f"boxscore {gid} failed: {e}")
            continue
        found = 0
        for side in ("awayTeam", "homeTeam", "playerByGameStats"):
            pass
        # official starter: true in boxscore goalies
        pbg = box.get("playerByGameStats") or {}
        for side_key, team in (("awayTeam", box.get("awayTeam") or {}), ("homeTeam", box.get("homeTeam") or {})):
            ab = team.get("abbrev")
            goalies = ((pbg.get(side_key) or {}).get("goalies")
                       or (team.get("goalies") if isinstance(team.get("goalies"), list) else None)
                       or [])
            for gl in goalies or []:
                if gl.get("starter") is True or gl.get("starting") is True:
                    if ab and gl.get("playerId"):
                        starters[(ab, ymd(day))] = gl["playerId"]
                        found += 1
        if not found:
            # also walk any nested starter flags; do not use 'leaders'
            def walk(o, trail=()):
                hits = []
                if isinstance(o, dict):
                    if o.get("starter") is True and o.get("playerId") and "leader" not in json.dumps(trail).lower():
                        hits.append(o)
                    for k, v in o.items():
                        hits += walk(v, trail + (k,))
                elif isinstance(o, list):
                    for i, v in enumerate(o[:30]):
                        hits += walk(v, trail)
                return hits
            # skip leaders/comparison
            trimmed = {k: v for k, v in box.items() if "matchup" not in k.lower() and "leader" not in k.lower()}
            # no starters in FUT boxscores typically
        time.sleep(0.15)
    return starters, notes


# ---------------- bookmark ----------------
def verify_bookmark(C):
    bj = json.load(open(os.path.join(C.BM, "BOOKMARK.json")))
    hash_ok = {}
    for p, h in bj["sha256"].items():
        if p.startswith("out/"):
            fp = os.path.join(C.WORK, p)
            if not os.path.exists(fp):
                fp = os.path.join(C.REPO, p)
            got = sha256_file(fp)
            hash_ok[p] = (got == h)
            if got != h:
                print("HASH MISMATCH", p, got, h, flush=True)
    if not all(hash_ok.values()):
        raise RuntimeError("bookmark hash check failed")
    FP = json.load(open(os.path.join(C.BM, "fitted_params.json")))
    return FP, hash_ok


def elo_and_record(sport, G, stop_day=None):
    """Walk-forward Elo + record. If stop_day is set, games on/after it are predicted but not used to update if they lack real scores."""
    K, H = ELO_PRIORS[sport]
    R, last_year, rec = {}, {}, {}
    prob = np.zeros(len(G))
    recp = np.zeros(len(G))
    order = sorted(range(len(G)), key=lambda k: (G[k]["day"], k))
    i = 0
    while i < len(order):
        j = i
        while j < len(order) and G[order[j]]["day"] == G[order[i]]["day"]:
            j += 1
        upd = []
        for k in order[i:j]:
            g = G[k]
            for t in (g["home"], g["away"]):
                if t not in R:
                    R[t] = 1500.0
                    last_year[t] = g["year"]
                if last_year[t] != g["year"]:
                    R[t] = 1500 + (R[t] - 1500) * (2 / 3)
                    last_year[t] = g["year"]
            dlt = R[g["home"]] - R[g["away"]] + (0 if g["neutral"] else H)
            p = 1 / (1 + 10 ** (-dlt / 400))
            prob[k] = p
            def wp(t, year=g["year"]):
                w, l = rec.get((t, year), (0, 0))
                return (w / (w + l)) if w + l else 0.5
            ph, pa = wp(g["home"]), wp(g["away"])
            recp[k] = 0.75 if ph > pa else (0.25 if ph < pa else 0.5)
            upd.append((k, p))
        day = G[order[i]]["day"]
        for k, p in upd:
            g = G[k]
            if g.get("pending") or (stop_day and g["day"] >= stop_day):
                continue
            if g.get("hs") is None or g.get("as_") is None:
                continue
            hw = g["hs"] > g["as_"]
            for t, w in ((g["home"], hw), (g["away"], not hw)):
                a, b = rec.get((t, g["year"]), (0, 0))
                rec[(t, g["year"])] = (a + w, b + (not w))
            e = (1.0 if hw else 0.0) - p
            R[g["home"]] += K * e
            R[g["away"]] -= K * e
        i = j
    return prob, recp, R


def load_finals(C, sport):
    cwd = os.getcwd()
    try:
        os.chdir(C.BW)
        from load import load
        return load(sport)
    finally:
        os.chdir(cwd)


def games_through(C, sport, last_day):
    G = [g for g in load_finals(C, sport) if g["day"] <= ymd(last_day)]
    # normalize ids to str
    for g in G:
        g["home"] = str(g["home"])
        g["away"] = str(g["away"])
        g["id"] = str(g["id"])
    return G


def upcoming_as_games(events):
    G = []
    for e in events:
        G.append(dict(
            id=str(e["id"]), day=e["day"], utc=e["utc"],
            home=str(e["home"]), away=str(e["away"]),
            ha=e["ha"], aa=e["aa"], hn=e["hn"], an=e["an"],
            hs=e["hs"] if e["hs"] is not None else 0,
            as_=e["as_"] if e["as_"] is not None else 1,
            neutral=bool(e["neutral"]), detail=e.get("detail") or "",
            stype=e["stype"], year=e["year"], pending=True,
            vcity=e.get("vcity"), vstate=e.get("vstate"),
            conf=e.get("conf", False), hconf=e.get("hconf"), aconf=e.get("aconf"),
        ))
    return G


def fit_mask(s, msk, lam):
    import scipy.sparse as sp
    idx = np.where(msk)[0]
    n = s.T
    r = len(idx)
    rows = np.arange(r)
    if r == 0:
        return np.zeros(n), 0.0, 1.0
    X = sp.csr_matrix((np.concatenate([np.ones(r), -np.ones(r), 1 - s.neu[idx]]),
                       (np.concatenate([rows] * 3), np.concatenate([s.hi[idx], s.ai[idx], np.full(r, n)]))),
                      shape=(r, n + 1))
    A = (X.T @ X).toarray()
    A[np.arange(n), np.arange(n)] += lam
    beta = np.linalg.solve(A + 1e-9 * np.eye(n + 1), X.T @ s.m[idx])
    res = s.m[idx] - X @ beta
    return beta[:n], beta[n], float(np.sqrt((res ** 2).mean()))


def comps_unseen(s, unseen_days, n_mean_by_sport, sport):
    from oroboro_engine import NOVELTY
    per = collections.defaultdict(list)
    C4 = np.zeros((s.n, 2, 4))
    for k in range(s.n):
        per[(s.hi[k], s.year[k])].append((k, 0))
        per[(s.ai[k], s.year[k])].append((k, 1))
    for key, lst in per.items():
        lst.sort(key=lambda x: (s.d[x[0]], x[0]))
        wl = 0
        prev = None
        prevm = 0
        dq = collections.deque()
        for i, (k, side) in enumerate(lst):
            m = s.m[k] * (1 if side == 0 else -1)
            res = 1 if m > 0 else -1
            typ = "opener" if prev is None else ("go_ahead" if res != prev else ("extend" if abs(m) > abs(prevm) else "cut"))
            while dq and s.d[k] - dq[0] > 5:
                dq.popleft()
            T = (1 / (1 + abs(wl) / 3.0)) * (0.5 + 0.5 * min(i, 20) / 20)
            C = 1.0 if side == 1 else 0.5
            R = min(1.0, len(dq) / 3.0)
            if int(s.d[k]) in unseen_days:
                N = n_mean_by_sport[sport]
            else:
                N = NOVELTY[typ]
            C4[k, side] = [N, T, C, R]
            dq.append(s.d[k])
            wl += res
            prev = res
            prevm = m
    return C4.mean(axis=1)


def parse_jar_def(defn):
    parts = []
    for chunk in defn.split(" & "):
        chunk = chunk.strip()
        if "=" in chunk and "∈" not in chunk:
            f, v = chunk.split("=", 1)
            val = {"True": True, "False": False}.get(v, v)
            if val not in (True, False):
                try:
                    val = int(v)
                except Exception:
                    try:
                        val = float(v)
                    except Exception:
                        pass
            parts.append((f, "c", val))
        else:
            f, rest = chunk.split("∈", 1)
            rest = rest.strip()
            assert rest.startswith("[") and rest.endswith(")")
            lo, hi = rest[1:-1].split(",", 1)
            def pv(s):
                s = s.strip()
                if s in ("-inf", "-Inf"):
                    return -math.inf
                if s in ("+inf", "inf", "+Inf"):
                    return math.inf
                return float(s)
            parts.append((f.strip(), pv(lo), pv(hi)))
    return parts


def jar_holds(c, x):
    f, a, b = c
    v = x[f]
    return v == b if a == "c" else (a <= v < b)





def jar_table_from_csv(path):
    table = {}
    with open(path) as f:
        for row in csv.DictReader(f):
            table.setdefault(row["sport"].lower(), []).append(
                dict(conds=parse_jar_def(row["definition"]), w=float(row["effect_logit"]),
                     name=row["definition"], jid=row["jar"])
            )
    return table


def jar_adjust(table, sport, x):
    used = [j for j in table.get(sport, []) if all(jar_holds(c, x) for c in j["conds"])]
    a = sum(j["w"] for j in used)
    a = max(-1.0, min(1.0, a))
    return a, used


def jar_context(g, Dt, k, F, last, strk, gp, first_yr, pb, m, tot, sgma, known_t):
    rh = min(7, Dt.d[k] - last[g["home"]]) if g["home"] in last else 7
    ra = min(7, Dt.d[k] - last[g["away"]]) if g["away"] in last else 7
    utc_hr = int((g["utc"] or "00:00:00Z")[11:13]) if len(g.get("utc") or "") >= 13 else 0
    hr = (utc_hr - 5) % 24
    hrb = "day" if hr < 14 else ("aft" if hr < 18 else ("eve" if hr < 20 else "night"))
    dow = dt.date.fromordinal(int(Dt.d[k])).weekday()
    return dict(
        pb=float(pb), msig=float(m / sgma) if sgma else 0.0, gap=float(abs(m) / sgma) if sgma else 0.0,
        ptot=float(tot), form=float(F[k, 0]), h2h=float(F[k, 1]), rest_d=rh - ra, rest_h=rh, rest_a=ra,
        hsplit=float(F[k, 4]), sday=int(Dt.d[k] - first_yr.get(g["year"], Dt.d[k])),
        gp_h=gp[(g["home"], g["year"])], gp_a=gp[(g["away"], g["year"])],
        strk_h=strk.get(g["home"], 0), strk_a=strk.get(g["away"], 0),
        dow=dow, hrb=hrb, neutral=bool(g["neutral"]), favhome=bool(pb >= .5),
        season=g["year"], known=bool(known_t), th=g["home"], ta=g["away"],
    )


def walk_team_state(G, Dt, upto_day=None):
    last, strk, first_yr = {}, {}, {}
    gp = collections.defaultdict(int)
    order = sorted(range(len(G)), key=lambda k: (Dt.d[k], k))
    for k in order:
        if upto_day is not None and Dt.d[k] >= dord(upto_day):
            break
        g = G[k]
        if g.get("pending"):
            break
        h, a, yr = g["home"], g["away"], g["year"]
        first_yr.setdefault(yr, Dt.d[k])
        hw = g["hs"] > g["as_"]
        for t, w in ((h, hw), (a, not hw)):
            s0 = strk.get(t, 0)
            strk[t] = (max(s0, 0) + 1 if w else min(s0, 0) - 1)
            last[t] = Dt.d[k]
            gp[(t, yr)] += 1
    return last, strk, gp, first_yr



def honest_predict(C, sport, target_day, upcoming, N_MEAN, W0, jar_table, expanding_stage2=True):
    """Stage-1 ridge on day < target_day; Stage-2 logistic trained through yesterday
    (expanding window from 2024-11-01). Returns rows for upcoming games."""
    from pipe import Data
    from hs_model import HLS

    hist = games_through(C, sport, parse_day(target_day) - dt.timedelta(days=1))
    G = hist + list(upcoming)
    Dt = Data(G)
    F = Dt.features()
    y = (Dt.m > 0).astype(float)
    D = dord(target_day)
    sel = W0["sel"]
    id_hist = {str(g["id"]): i for i, g in enumerate(W0["G"])}
    n = Dt.n
    ks = [i for i, g in enumerate(G) if g["day"] == ymd(target_day)]

    def stage1(lam, hl, oro):
        M = Dt.fit(D, lam, hl, oro)
        if not ks:
            return dict(p=[], m=[], tot=[], sig=M["sigma"], known=[]), M
        return Dt.pred(M, ks), M

    S1, meta = {}, {}
    for oro, tag in ((True, "oro"), (False, "plain")):
        _, lam, hl = sel[oro]
        S1[tag], M = stage1(lam, hl, oro)
        meta[f"stage1_{tag}"] = dict(lam=float(lam), hl=float(hl), ntrain=int(M["ntrain"]),
                                     hfa=float(M["hfa"]), sigma=float(M["sigma"]))
    _, lam_oro, hl_oro = sel[True]
    MZ = {h: stage1(lam_oro, h, True)[0] for h in HLS}

    mh_all = np.zeros(len(ks)); sh_all = np.ones(len(ks))
    for j, k in enumerate(ks):
        yr = Dt.year[k]
        r, hfa, sg = fit_mask(Dt, (Dt.year == yr) & (Dt.d < D), lam_oro)
        mh_all[j] = r[Dt.hi[k]] - r[Dt.ai[k]] + hfa * (1 - Dt.neu[k])
        sh_all[j] = sg if sg > 0 else 1.0

    try:
        M_today = stage1(lam_oro, hl_oro, True)[1]
        M_yday = Dt.fit(D - 1, lam_oro, hl_oro, True)
        yday = ymd(parse_day(target_day) - dt.timedelta(days=1))
        played = {G[i]["home"] for i, g in enumerate(G) if g["day"] == yday} | {G[i]["away"] for i, g in enumerate(G) if g["day"] == yday}
        deltas = []
        for t in sorted(played):
            if t in Dt.ix:
                i = Dt.ix[t]
                if i < len(M_yday["r"]) and i < len(M_today["r"]):
                    deltas.append(dict(team=t, r_before=round(float(M_yday["r"][i]), 4),
                                       r_after=round(float(M_today["r"][i]), 4),
                                       delta=round(float(M_today["r"][i] - M_yday["r"][i]), 4)))
        meta["rating_deltas"] = sorted(deltas, key=lambda x: -abs(x["delta"]))
        meta["hfa_before"] = float(M_yday["hfa"]); meta["hfa_after"] = float(M_today["hfa"])
    except Exception as e:
        meta["rating_delta_error"] = str(e)

    if not ks:
        return [], meta

    C4 = comps_unseen(Dt, {D}, N_MEAN, sport)
    eP, rP, _ = elo_and_record(sport, G, stop_day=ymd(target_day))

    S1hist = W0["S1"]
    p_out = {}
    for oro, tag in ((True, "oro"), (False, "plain")):
        _, lam, hl = sel[oro]
        Sfull = np.full((n, 5), np.nan)
        for i, g in enumerate(G):
            if g["day"] < ymd(target_day) and str(g["id"]) in id_hist:
                Sfull[i] = S1hist[oro][id_hist[str(g["id"])]]
        missing = [i for i, g in enumerate(G) if g["day"] < ymd(target_day) and not np.isfinite(Sfull[i, 0]) and not g.get("pending")]
        if missing:
            days_miss = sorted({int(Dt.d[i]) for i in missing})
            for Dd in days_miss:
                ks_d = [i for i in missing if int(Dt.d[i]) == Dd]
                Md = Dt.fit(Dd, lam, hl, oro)
                pr = Dt.pred(Md, ks_d)
                Sfull[ks_d] = np.c_[pr["p"], pr["m"], pr["tot"], np.full(len(ks_d), pr["sig"]), pr["known"]]
        p = S1[tag]
        Sfull[ks] = np.c_[p["p"], p["m"], p["tot"], np.full(len(ks), p["sig"]), p["known"]]
        Xall = np.c_[Sfull[:, 1] / Sfull[:, 3], F[:, :5]]
        if expanding_stage2:
            tr = np.where((Dt.d >= dord(FIRST)) & (Dt.d < D) & np.isfinite(Xall).all(1))[0]
        else:
            ms = month_start(D)
            tr = np.where((Dt.d >= dord(FIRST)) & (Dt.d < ms) & np.isfinite(Xall).all(1))[0]
        if len(tr) < 200:
            p2 = S1[tag]["p"]
            meta[f"stage2_{tag}"] = dict(active=False, ntrain=int(len(tr)))
        else:
            sc = StandardScaler().fit(Xall[tr])
            lr = LogisticRegression(C=0.5, max_iter=500).fit(sc.transform(Xall[tr]), y[tr])
            p2 = np.clip(lr.predict_proba(sc.transform(Xall[ks]))[:, 1], .01, .99)
            meta[f"stage2_{tag}"] = dict(active=True, ntrain=int(len(tr)),
                                         intercept=float(lr.intercept_[0]),
                                         coef=[float(c) for c in lr.coef_[0]],
                                         protocol="expanding_through_yesterday" if expanding_stage2 else "monthly")
        p_out[tag] = p2

    last, strk, gp, first_yr = walk_team_state(G, Dt, upto_day=target_day)
    rows = []
    for j, k in enumerate(ks):
        g = G[k]
        pb = float(p_out["oro"][j])
        m = float(S1["oro"]["m"][j]); tot = float(S1["oro"]["tot"][j])
        sgma = float(S1["oro"]["sig"] if np.ndim(S1["oro"]["sig"]) == 0 else S1["oro"]["sig"])
        known_t = bool(S1["oro"]["known"][j])
        xj = jar_context(g, Dt, k, F, last, strk, gp, first_yr, pb, m, tot, sgma, known_t)
        adj, used = jar_adjust(jar_table, sport, xj)
        p_jars = float(np.clip(sig(logit(pb) + adj), .01, .99))
        row = dict(
            sport=sport, gid=str(g["id"]), day=g["day"], utc=g["utc"],
            home=str(g["home"]), away=str(g["away"]), ha=g["ha"], aa=g["aa"],
            hn=g["hn"], an=g["an"], neutral=int(g["neutral"]),
            pL=pb, pPlain=float(p_out["plain"][j]), p_stage1=float(S1["oro"]["p"][j]),
            pEloOld=float(eP[k]), pRec=float(rP[k]),
            pred_margin=m, pred_total=tot,
            pred_home=float((tot + m) / 2), pred_away=float((tot - m) / 2),
            known_teams=known_t, jar=float(adj), pJar=p_jars,
            jars_used="|".join(j["name"] for j in used),
            mh_all=float(mh_all[j] / sh_all[j]), sig_all=float(sh_all[j]),
            form=float(F[k, 0]), h2h=float(F[k, 1]), rest=float(F[k, 2]),
            b2b=float(F[k, 3]), hsplit=float(F[k, 4]),
            N=float(C4[k, 0]), T=float(C4[k, 1]), C=float(C4[k, 2]), R=float(C4[k, 3]),
            p_home_baseline=1.0 if not g["neutral"] else 0.5,
        )
        if not g.get("pending") and g.get("hs") is not None and g.get("as_") is not None and g["hs"] != g["as_"]:
            row["y"] = int(g["hs"] > g["as_"]); row["hs"] = g["hs"]; row["as_"] = g["as_"]
            row["detail"] = g.get("detail") or "Final"
        for h in HLS:
            row[f"mz_{h}"] = float(MZ[h]["m"][j] / MZ[h]["sig"])
            row[f"sig_{h}"] = float(MZ[h]["sig"])
        rows.append(row)
    return rows, meta



def bookmark_forward(C, FP, N_MEAN, df):
    from hs_model import forward, HLS, SPORTS as HS, FEATS
    hs = pd.read_pickle(os.path.join(C.HSW, "hs_data.pkl"))
    FSTATS = {}
    for sp in HS:
        x = hs[hs.sport == sp][FEATS].values.astype(float)
        FSTATS[sp] = (x.mean(0).tolist(), (x.std(0) + 1e-9).tolist())

    class ArrFrozen:
        def __init__(s, df):
            s.n = len(df)
            s.sport = np.array([HS.index(x) for x in df.sport])
            s.y = df["y"].values.astype(float) if "y" in df.columns else np.zeros(len(df))
            s.lpL = np.log(np.clip(df.pL.values, 1e-6, 1 - 1e-6) / np.clip(1 - df.pL.values, 1e-6, 1 - 1e-6))
            s.mz = np.stack([df[f"mz_{h}"].values for h in HLS], 1)
            s.mh = None
            F = np.stack([df[f].values for f in FEATS], 1).astype(float)
            s.fstats = {}
            for si, sp in enumerate(HS):
                m = (df.sport == sp).values
                if not m.any():
                    continue
                mu, sd = FSTATS[sp]
                F[m] = (F[m] - np.array(mu)) / np.array(sd)
                s.fstats[sp] = (mu, sd)
            s.F = F; s.jar = df.jar.values; s.neu = df.neutral.values.astype(float)
            s.C4 = np.stack([df["N"].values, df["T"].values, df["C"].values, df["R"].values], 1)
            teams = list(zip(df.sport, df.home.astype(str))) + list(zip(df.sport, df.away.astype(str)))
            tix = {}
            for t in teams:
                if t not in tix:
                    tix[t] = len(tix)
            s.tix = tix; s.nt = len(tix)
            s.hi = np.array([s.tix[(a, str(b))] for a, b in zip(df.sport, df.home)])
            s.ai = np.array([s.tix[(a, str(b))] for a, b in zip(df.sport, df.away)])

    def offs(A, key):
        off = np.zeros(A.nt)
        for (sp, t), i in A.tix.items():
            off[i] = FP[key].get(f"{sp}:{t}", 0.0)
        return off

    A = ArrFrozen(df)
    A.mh = df.mh_all.values
    return forward(FP["fitted_ALL"], A, offs(A, "team_offsets_ALL"))


def rerun_jars(C, through_day, extra_base):
    """Re-run the online jar Learner through through_day (inclusive)."""
    from jars import Learner, EDGE_REFRESH
    sealed_path = os.path.join(C.WORK, "out/backtests/2026-12-01/sealed_predictions.jsonl")
    base_all = collections.defaultdict(dict)
    with open(sealed_path) as f:
        for line in f:
            r = json.loads(line)
            for p in r["predictions"]:
                base_all[p["sport"]][str(p["game_id"])] = p["p_launcher"]
    for sp, m in extra_base.items():
        base_all[sp].update({str(k): float(v) for k, v in m.items()})

    out_L, tables, new_events = {}, {}, {}
    for sport in SPORTS:
        W = pickle.load(open(os.path.join(C.BW, f"wf_{sport}.pkl"), "rb"))
        from pipe import Data
        G = games_through(C, sport, through_day)
        Dt = Data(G)
        F = Dt.features()
        d = Dt.d
        last, strk, first = {}, {}, {}
        gp = collections.defaultdict(int)
        feats = {}
        order = sorted(range(len(G)), key=lambda k: (d[k], k))
        i = 0
        while i < len(order):
            j = i
            while j < len(order) and d[order[j]] == d[order[i]]:
                j += 1
            day = d[order[i]]
            for k in order[i:j]:
                g = G[k]
                h, a, yr = g["home"], g["away"], g["year"]
                first.setdefault(yr, day)
                gid = str(g["id"])
                pb = base_all[sport].get(gid)
                if pb is None:
                    continue
                idx0 = {str(x["id"]): ii for ii, x in enumerate(W["G"])}
                if gid in idx0:
                    S = W["S1"][True][idx0[gid]]
                    m, tot, sigv, known = S[1], S[2], S[3], S[4]
                    Ff = W["F"][idx0[gid]] if "F" in W else F[k]
                else:
                    m, tot, sigv, known = 0.0, 6.0, 1.0, False
                    Ff = F[k]
                rh = min(7, day - last[h]) if h in last else 7
                ra = min(7, day - last[a]) if a in last else 7
                utc = int((g["utc"] or "00:00:00Z")[11:13]) if len(g.get("utc") or "") >= 13 else 0
                hr = (utc - 5) % 24
                hrb = "day" if hr < 14 else ("aft" if hr < 18 else ("eve" if hr < 20 else "night"))
                dow = dt.date.fromordinal(int(day)).weekday()
                feats[k] = dict(pb=pb, msig=m / sigv if sigv else 0, gap=abs(m) / sigv if sigv else 0, ptot=tot,
                                form=Ff[0], h2h=Ff[1], rest_d=rh - ra, rest_h=rh, rest_a=ra, hsplit=Ff[4],
                                sday=day - first[yr], gp_h=gp[(h, yr)], gp_a=gp[(a, yr)],
                                strk_h=strk.get(h, 0), strk_a=strk.get(a, 0),
                                dow=dow, hrb=hrb, neutral=bool(g["neutral"]), favhome=bool(pb >= .5),
                                season=yr, known=bool(known), th=h, ta=a)
            for k in order[i:j]:
                g = G[k]
                hw = g["hs"] > g["as_"]
                yr = g["year"]
                for t, w in ((g["home"], hw), (g["away"], not hw)):
                    s0 = strk.get(t, 0)
                    strk[t] = (max(s0, 0) + 1 if w else min(s0, 0) - 1)
                    last[t] = day
                    gp[(t, yr)] += 1
            i = j
        L = Learner(sport)
        y = np.array([1.0 if g["hs"] > g["as_"] else 0.0 for g in G])
        days = sorted({int(x) for x in d if x >= dord(FIRST) and x <= dord(through_day)})
        ev_before = 0
        for D in days:
            dstr = dt.date.fromordinal(D).strftime("%Y%m%d")
            ks = [k for k in np.where(d == D)[0] if k in feats]
            if dstr in EDGE_REFRESH:
                L.refresh_edges(D, dstr)
            if dstr[6:] == "01":
                L.prune(D, dstr)
            items = [(feats[k], feats[k]["pb"], float(y[k])) for k in ks]
            if dstr == ymd(through_day):
                ev_before = len(L.events)
            if items:
                L.update_day(D, dstr, items)
        out_L[sport] = L
        tables[sport] = L.jar_table()
        new_events[sport] = L.events[ev_before:]
        print(sport, "jars through", ymd(through_day), "n", len(L.jars), "new_events", len(new_events[sport]), flush=True)
        pickle.dump(L, open(os.path.join(C.STATE, f"learner_{sport}.pkl"), "wb"))
    return out_L, tables, new_events


def table_from_learners(tables):
    out = {}
    for sport, rows in tables.items():
        out[sport] = [dict(conds=parse_jar_def(r["definition"]), w=float(r["effect_logit"]),
                           name=r["definition"], jid=r["jar"]) for r in rows]
    return out



def build_features_with_pending(C, sport, pending, starters=None):
    """Replay max-data feature state on all finals, then emit pending rows without post-game updates."""
    import build_feats as bf
    starters = starters or {}
    cwd = os.getcwd()

    def load_merged(k):
        G = {}
        files = glob.glob(os.path.join(C.MDW, "rawc", f"{k}_*.json")) + glob.glob(os.path.join(C.DEC2W, "rawc", f"{k}_*.json"))
        by = {os.path.basename(f): f for f in files}
        for fn in sorted(by):
            f = by[fn]; day = f[-13:-5]
            try:
                ev = json.load(open(f))
            except Exception:
                continue
            for e in ev:
                if e["st"] != "STATUS_FINAL" or e["stype"] not in (2, 3):
                    continue
                h = [c for c in e["comp"] if c["ha"] == "home"]
                a = [c for c in e["comp"] if c["ha"] == "away"]
                if not h or not a:
                    continue
                h, a = h[0], a[0]
                try:
                    hs, as_ = int(h["sc"]), int(a["sc"])
                except Exception:
                    continue
                if hs == as_:
                    continue
                G[e["id"]] = dict(gid=str(e["id"]), day=day, utc=e["date"], home=str(h["id"]), away=str(a["id"]),
                                  ha=h["ab"], aa=a["ab"], hn=h["nm"], an=a["nm"], hconf=h["conf"], aconf=a["conf"],
                                  hs=hs, as_=as_, neutral=bool(e["neu"]), confgame=bool(e["conf"]),
                                  city=e["vcity"], state=e["vstate"] or e.get("vcountry"), stype=e["stype"], yr=e["yr"],
                                  det=e["det"] or "", pending=False)
        return sorted(G.values(), key=lambda x: (x["utc"], x["gid"]))

    def nba_box_merged(gid):
        for f in (os.path.join(C.DEC2W, "nbabox", f"nba_{gid}.json"),
                  os.path.join(C.MDW, "nbabox", f"nba_{gid}.json"),
                  os.path.join(C.STATE, "summaries", f"nba_{gid}.json")):
            if os.path.exists(f):
                try:
                    return json.load(open(f)).get("players")
                except Exception:
                    return None
        return None

    os.chdir(C.MDW)
    try:
        from geo import CITY, STATE, ALT
        from collections import defaultdict, deque

        def coord(city, st):
            if city in CITY: return CITY[city]
            if st in STATE: return STATE[st]
            return None

        def hav(a, b):
            if a is None or b is None: return np.nan
            la1, lo1 = map(math.radians, a); la2, lo2 = map(math.radians, b)
            x = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
            return 6371 * 2 * math.asin(min(1, math.sqrt(x)))

        ESPN2NHL = bf.ESPN2NHL
        NST, NGL, NTM = {}, {}, {}
        if sport == "nhl":
            for root in (os.path.join(C.MDW, "nhlapi"), os.path.join(C.DEC2W, "nhlapi")):
                if not os.path.isdir(root):
                    continue
                for f in sorted(glob.glob(os.path.join(root, "goalie_*.json"))):
                    if "PREV" in os.path.basename(f):
                        continue
                    for r in json.load(open(f)):
                        key = (r["gameDate"].replace("-", ""), r["teamAbbrev"])
                        NGL.setdefault(key, []).append(r)
                        if r.get("gamesStarted") == 1:
                            NST[key] = r["playerId"]
                for f in sorted(glob.glob(os.path.join(root, "team_*.json"))):
                    if "PREV" in os.path.basename(f):
                        continue
                    rows = json.load(open(f))
                    byg = collections.defaultdict(list)
                    for r in rows:
                        byg[r["gameId"]].append(r)
                    for gid, rs in byg.items():
                        if len(rs) != 2:
                            continue
                        for i in range(2):
                            own = rs[1 - i]["opponentTeamAbbrev"]; r = rs[i]
                            NTM[(r["gameDate"].replace("-", ""), own)] = r
            for (ab, day), pid in starters.items():
                NST[(day, ab)] = pid

        T = collections.defaultdict(lambda: dict(last=None, lastloc=None, n=0, yr=None, w=0, ms=0.0, pf=0.0, pa=0.0,
                                                 hw=0, hn=0, rw=0, rn=0, l10=deque(maxlen=10), days=deque(maxlen=12),
                                                 road=0, sh_for=None, sh_ag=None, pp=None, pk=None,
                                                 starters=deque(maxlen=10), ewmm=None))
        GOAL = collections.defaultdict(lambda: dict(sv=0.0, sa=0.0, rec=deque(maxlen=10), last=None))
        PL = collections.defaultdict(dict)
        homeloc = {}
        games = load_merged(sport)
        pend = []
        for e in pending:
            pend.append(dict(gid=str(e["id"]), day=e["day"], utc=e["utc"], home=str(e["home"]), away=str(e["away"]),
                             ha=e["ha"], aa=e["aa"], hn=e["hn"], an=e["an"], hconf=e.get("hconf"), aconf=e.get("aconf"),
                             hs=None, as_=None, neutral=int(e["neutral"]), confgame=int(e.get("conf") or 0),
                             city=e.get("vcity"), state=e.get("vstate"), stype=e["stype"], yr=e["year"],
                             det=e.get("detail") or "", pending=True))

        def emit(g, pending_flag):
            d = dord(g["day"]); loc = coord(g.get("city"), g.get("state")); alt = ALT.get(g.get("city"), 0)
            hs, as_ = g.get("hs"), g.get("as_")
            yv = None if pending_flag or hs is None or as_ is None else int(hs > as_)
            R = dict(sport=sport, gid=str(g["gid"]), day=g["day"], utc=g["utc"], home=str(g["home"]), away=str(g["away"]),
                     ha=g["ha"], aa=g["aa"], hn=g["hn"], an=g["an"],
                     hs=hs if hs is not None else np.nan, as_=as_ if as_ is not None else np.nan,
                     y=yv if yv is not None else np.nan, neutral=int(g["neutral"]),
                     confgame=int(g.get("confgame") or 0), playoff=int(g["stype"] == 3), yr=g["yr"],
                     ot=int(("OT" in (g.get("det") or "")) or ("SO" in (g.get("det") or ""))) if not pending_flag else 0,
                     alt=alt / 1000.0, city=g.get("city"), state=g.get("state"), pending=int(pending_flag))
            for side, tid in (("h", g["home"]), ("a", g["away"])):
                t = T[tid]
                if t["yr"] != g["yr"]:
                    t.update(yr=g["yr"], n=0, w=0, ms=0.0, pf=0.0, pa=0.0, hw=0, hn=0, rw=0, rn=0, road=0)
                    t["l10"].clear()
                    if t["ewmm"] is not None:
                        t["ewmm"] *= 0.5
                n_ = t["n"]
                R[f"{side}_gp"] = n_
                R[f"{side}_wpct"] = (t["w"] + 1) / (n_ + 2)
                R[f"{side}_mpg"] = t["ms"] / n_ if n_ else 0.0
                R[f"{side}_pf"] = t["pf"] / n_ if n_ else np.nan
                R[f"{side}_pa"] = t["pa"] / n_ if n_ else np.nan
                R[f"{side}_l10"] = float(np.mean(t["l10"])) if t["l10"] else 0.0
                R[f"{side}_ewm"] = t["ewmm"] if t["ewmm"] is not None else 0.0
                R[f"{side}_homewp"] = (t["hw"] + 1) / (t["hn"] + 2)
                R[f"{side}_roadwp"] = (t["rw"] + 1) / (t["rn"] + 2)
                rest = (d - t["last"]) if t["last"] is not None else 10
                R[f"{side}_rest"] = min(rest, 10); R[f"{side}_b2b"] = int(rest == 1)
                R[f"{side}_g4"] = sum(1 for x in t["days"] if d - x <= 4)
                R[f"{side}_g7"] = sum(1 for x in t["days"] if d - x <= 7)
                prev = t["lastloc"] if t["lastloc"] is not None else homeloc.get(tid)
                R[f"{side}_travel"] = hav(prev, loc) / 1000.0 if (prev and loc and rest <= 4) else 0.0
                R[f"{side}_tz"] = ((loc[1] - prev[1]) / 15.0) if (prev and loc and rest <= 4) else 0.0
                R[f"{side}_roadtrip"] = t["road"]
                hl = homeloc.get(tid)
                R[f"{side}_homedist"] = hav(hl, loc) / 1000.0 if (hl and loc) else 0.0
                if sport == "nhl":
                    ab = ESPN2NHL.get(g[side + "a"], g[side + "a"]); key = (g["day"], ab)
                    R[f"{side}_shf"] = t["sh_for"] if t["sh_for"] is not None else 30.0
                    R[f"{side}_sha"] = t["sh_ag"] if t["sh_ag"] is not None else 30.0
                    R[f"{side}_pp"] = t["pp"] if t["pp"] is not None else .2
                    R[f"{side}_pk"] = t["pk"] if t["pk"] is not None else .8
                    sid = NST.get(key)
                    if sid is None:
                        for dd in (-1, 1):
                            k2 = ((dt.date.fromordinal(d + dd)).strftime("%Y%m%d"), ab)
                            if k2 in NST:
                                sid = NST[k2]; key = k2; break
                    R[f"{side}_gknown"] = int(sid is not None)
                    gs = GOAL[sid] if sid is not None else None
                    R[f"{side}_gsv"] = (gs["sv"] + .905 * 600) / (gs["sa"] + 600) if gs else .905
                    R[f"{side}_gsv10"] = (sum(x[0] for x in gs["rec"]) + .905 * 150) / (sum(x[1] for x in gs["rec"]) + 150) if gs else .905
                    R[f"{side}_gshare"] = (sum(1 for x in t["starters"] if x == sid) / len(t["starters"])) if (t["starters"] and sid is not None) else .5
                    R[f"{side}_gb2b"] = int(gs is not None and gs["last"] == d - 1)
                    R[f"_{side}key"] = key; R[f"_{side}sid"] = sid
                if sport == "nba":
                    box = nba_box_merged(g["gid"]); P = PL[tid]; played = set()
                    if box and tid in box:
                        for pid, starter, dnp, reason, mn in box[tid]:
                            if (mn or 0) > 0 and not dnp:
                                played.add(pid)
                    R[f"{side}_boxknown"] = int(bool(box and tid in box))
                    if R[f"{side}_boxknown"]:
                        miss = [m for p, m in P.items() if m >= 12 and p not in played]
                        R[f"{side}_missmin"] = float(sum(miss)); R[f"{side}_missn"] = len(miss)
                        R[f"{side}_misstop"] = float(max(miss) if miss else 0.0)
                        R[f"{side}_rotmin"] = float(sum(m for p, m in P.items() if p in played))
                    else:
                        R[f"{side}_missmin"] = R[f"{side}_missn"] = R[f"{side}_misstop"] = R[f"{side}_rotmin"] = np.nan
                    R[f"_{side}box"] = box.get(tid) if box else None
            return R, loc

        def update(g, R, loc):
            m = g["hs"] - g["as_"]; d = dord(g["day"])
            for side, tid, mm, pf, pa, isH in (("h", g["home"], m, g["hs"], g["as_"], True),
                                               ("a", g["away"], -m, g["as_"], g["hs"], False)):
                t = T[tid]; win = int(mm > 0)
                t["n"] += 1; t["w"] += win; t["ms"] += mm; t["pf"] += pf; t["pa"] += pa; t["l10"].append(mm)
                t["ewmm"] = mm if t["ewmm"] is None else 0.85 * t["ewmm"] + 0.15 * mm
                if isH and not g["neutral"]:
                    t["hw"] += win; t["hn"] += 1; t["road"] = 0
                else:
                    t["rw"] += win; t["rn"] += 1; t["road"] += 1
                t["last"] = d; t["days"].append(d); t["lastloc"] = loc
                if isH and not g["neutral"] and loc:
                    homeloc[tid] = loc if tid not in homeloc else homeloc[tid]
                if sport == "nhl":
                    key, sid = R[f"_{side}key"], R[f"_{side}sid"]
                    tr = NTM.get(key)
                    if tr:
                        a_ = .1
                        t["sh_for"] = tr["shotsForPerGame"] if t["sh_for"] is None else (1 - a_) * t["sh_for"] + a_ * tr["shotsForPerGame"]
                        t["sh_ag"] = tr["shotsAgainstPerGame"] if t["sh_ag"] is None else (1 - a_) * t["sh_ag"] + a_ * tr["shotsAgainstPerGame"]
                        if tr.get("powerPlayPct") is not None:
                            t["pp"] = tr["powerPlayPct"] if t["pp"] is None else .92 * t["pp"] + .08 * tr["powerPlayPct"]
                        if tr.get("penaltyKillPct") is not None:
                            t["pk"] = tr["penaltyKillPct"] if t["pk"] is None else .92 * t["pk"] + .08 * tr["penaltyKillPct"]
                    t["starters"].append(sid)
                    for r in NGL.get(key, []):
                        G_ = GOAL[r["playerId"]]
                        sv, sa = r.get("saves") or 0, r.get("shotsAgainst") or 0
                        G_["sv"] = G_["sv"] * 0.997 + sv; G_["sa"] = G_["sa"] * 0.997 + sa
                        if r.get("gamesStarted") == 1:
                            G_["rec"].append((sv, sa)); G_["last"] = d
                if sport == "nba":
                    box = R.pop(f"_{side}box", None); P = PL[tid]
                    if box:
                        seen = {pid: ((mn or 0.0) if not dnp else 0.0) for pid, starter, dnp, reason, mn in box}
                        for p in list(P):
                            P[p] = 0.8 * P[p] + 0.2 * seen.get(p, 0.0)
                        for p, mn in seen.items():
                            if p not in P:
                                P[p] = 0.2 * mn if mn else 0.0
                        for p in [p for p, v in P.items() if v < 0.5 and p not in seen]:
                            del P[p]

        rows = []
        for g in games:
            R, loc = emit(g, False); rows.append(R); update(g, R, loc)
        pend_rows = []
        for g in pend:
            R, loc = emit(g, True); pend_rows.append(R)
        df = pd.DataFrame(rows + pend_rows)
        df = df[[c for c in df.columns if not c.startswith("_")]]
        df.to_pickle(os.path.join(C.STATE, f"feat_{sport}.pkl"))
        return df
    finally:
        os.chdir(cwd)


def maxdata_predict(C, feat_by_sport, honest_df, target_day):
    import elo_md
    from model_md import feats as md_feats, gbm as md_gbm
    md_all = pd.read_pickle(os.path.join(C.MDW, "md_all.pkl"))
    extra_path = os.path.join(C.STATE, "md_hist_extra.pkl")
    if os.path.exists(extra_path):
        md_all = pd.concat([md_all, pd.read_pickle(extra_path)], ignore_index=True).drop_duplicates(["sport", "gid"], keep="last")
    clog = json.load(open(os.path.join(C.WORK, "out/backtests/max-data/commit_log_maxdata.json")))
    stack_meta, parts = {}, []
    for k in SPORTS:
        feat = feat_by_sport[k].reset_index(drop=True)
        hp = json.load(open(os.path.join(C.MDW, f"hp_{k}.json")))
        feat["p_elo_md"], feat["elo_d"] = elo_md.run(feat, **hp["elo"])
        X = md_feats(feat, k)
        y = feat["y"].values; day = feat["day"].values
        tr = (day < ymd(target_day)) & np.isfinite(y)
        te = day == ymd(target_day)
        if not te.any():  # no games for this sport today (e.g. NBA off-day): nothing to predict, skip fit/predict_proba
            stack_meta[k] = dict(n_today=0, skipped="no games today")
            print(k, "maxdata skipped: no games today", flush=True)
            continue
        mdl = md_gbm(hp["gbm_cfg"]).fit(X[tr], y[tr].astype(int))
        p_gbm = np.full(len(feat), np.nan)
        if te.any():
            p_gbm[te] = mdl.predict_proba(X[te])[:, 1]
        feat["p_gbm_wf"] = p_gbm
        dte = feat[te].copy()
        H = honest_df[honest_df.sport == k][["gid", "pL", "pPlain", "pJar"]].copy()
        H["gid"] = H.gid.astype(str); dte["gid"] = dte.gid.astype(str)
        dte = dte.merge(H, on="gid", how="left")
        hist = md_all[(md_all.sport == k) & (md_all.day < ymd(target_day))]
        Creg = clog.get("stack", {}).get(k, {}).get("stack_C", 0.1)

        def stack_Z(df, gcol):
            return np.column_stack([logit(df[c] if c != "GBM" else df[gcol]) for c in ("pL", "pPlain", "pJar", "p_elo_md", "GBM")])

        lr = LogisticRegression(C=Creg, max_iter=2000).fit(stack_Z(hist, "p_gbm_wf"), hist.y.values.astype(int))
        dte["p_stack"] = lr.predict_proba(stack_Z(dte, "p_gbm_wf"))[:, 1]
        stack_meta[k] = dict(stack_C=Creg,
                             stack_coef=dict(zip(["intercept", "pL", "pPlain", "pJar", "p_elo_md", "GBM"],
                                                 [float(lr.intercept_[0])] + [float(c) for c in lr.coef_[0]])),
                             n_train_stack=int(len(hist)), n_train_gbm=int(tr.sum()), n_today=int(te.sum()))
        parts.append(dte[["sport", "gid", "p_elo_md", "p_gbm_wf", "p_stack"]])
        print(k, "maxdata", stack_meta[k], flush=True)
    return pd.concat(parts, ignore_index=True), stack_meta



def empty_cell():
    return dict(n=0, hits=0, misses=0, acc=None, brier=None, logloss=None, brier_sum=0.0, ll_sum=0.0)


def add_cell(a, b):
    n = a["n"] + b["n"]; hits = a["hits"] + b["hits"]; misses = a["misses"] + b["misses"]
    brier_sum = a.get("brier_sum", (a["brier"] or 0) * a["n"]) + b.get("brier_sum", (b["brier"] or 0) * b["n"])
    ll_sum = a.get("ll_sum", (a["logloss"] or 0) * a["n"]) + b.get("ll_sum", (b["logloss"] or 0) * b["n"])
    return dict(n=n, hits=hits, misses=misses, acc=round(hits / n, 4) if n else None,
                brier=round(brier_sum / n, 4) if n else None, logloss=round(ll_sum / n, 4) if n else None,
                brier_sum=brier_sum, ll_sum=ll_sum)


def metrics_from_games(games, pcol, ycol="y"):
    ps, ys = [], []
    for g in games:
        p, y = g.get(pcol), g.get(ycol)
        if p is None or y is None or (isinstance(p, float) and not math.isfinite(p)):
            continue
        ps.append(p); ys.append(y)
    m = met(ps, ys)
    if m["n"]:
        p = np.clip(np.asarray(ps, float), 1e-6, 1 - 1e-6); y = np.asarray(ys, float)
        m["brier_sum"] = float(((p - y) ** 2).sum())
        m["ll_sum"] = float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).sum())
    return m


def write_tally(C, tally):
    dump_json(os.path.join(C.DAILY, "tally.json"), tally)
    lines = [
        "# Daily tally — SPECULATIVE MODELING ONLY", "",
        "Not betting or financial advice. Cumulative hits / misses / accuracy / Brier for the daily",
        "score-learn-seal loop. The frozen bookmark is a control and is never refit. Market moneylines",
        "are a benchmark only (ESPN pickcenter, vig-removed) and are not a model input.", "",
        f"Updated {tally.get('updated_at_America_Chicago')}.", "", "## Cumulative", "",
        "| slice | n | honest launcher | max-data stack | frozen bookmark | market (benchmark) | home-team baseline |",
        "|---|---|---|---|---|---|---|",
    ]
    def fmt(cell):
        if not cell or not cell.get("n"):
            return "—"
        return f"{cell['hits']}-{cell['misses']} ({cell['acc']}), Brier {cell['brier']}"
    cum = tally["cumulative"]
    for sl in ["all", "nhl", "nba", "ncaam"]:
        c = cum.get(sl, {})
        lines.append("| **{}** | {} | {} | {} | {} | {} | {} |".format(
            sl if sl != "all" else "All", c.get("honest_launcher", {}).get("n") or 0,
            fmt(c.get("honest_launcher")), fmt(c.get("max_data_stack")),
            fmt(c.get("hindsight_v1_frozen")), fmt(c.get("market_moneyline_benchmark")),
            fmt(c.get("home_team_baseline"))))
    lines += ["", "## By day", ""]
    for day in tally.get("days", []):
        lines.append(f"### {day['date']} ({day.get('note') or 'scored against sealed picks'})")
        lines.append("")
        lines.append(f"n={day['n_scored']}" + (f", skipped {day.get('n_skipped', 0)}" if day.get("n_skipped") else ""))
        sl = day["metrics"].get("all", {})
        lines.append(f"- Honest: {fmt(sl.get('honest_launcher'))}")
        lines.append(f"- Max-data: {fmt(sl.get('max_data_stack'))}")
        lines.append(f"- Bookmark: {fmt(sl.get('hindsight_v1_frozen'))}")
        lines.append(f"- Market: {fmt(sl.get('market_moneyline_benchmark'))}")
        lines.append(f"- Home: {fmt(sl.get('home_team_baseline'))}")
        if day.get("live_calibration"):
            lines.append("- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).")
        lines.append("")
    lines.append("Everything here is speculative modeling.")
    open(os.path.join(C.DAILY, "TALLY.md"), "w").write("\n".join(lines) + "\n")


def seed_tally_dec2(C):
    games = list(csv.DictReader(open(os.path.join(C.DEC2, "dec2_2026_games.csv"))))
    rows = []
    for g in games:
        def fnum(x):
            try:
                return float(x) if x not in ("", "None", None) else None
            except Exception:
                return None
        rows.append(dict(
            sport=g["sport"].lower(), gid=g["gid"], y=1 if g["winner"] == g["ha"] else 0,
            p_honest=fnum(g["p_honest"]), p_maxdata=fnum(g["p_maxdata"]),
            p_bookmark=fnum(g["p_bookmark"]), p_market=fnum(g["p_market"]),
            p_home_baseline=0.5 if int(float(g["neutral"] or 0)) else 1.0,
            ha=g["ha"], aa=g["aa"], winner=g["winner"]))
    metrics = {}
    for sl in ("all", "nhl", "nba", "ncaam"):
        sub = rows if sl == "all" else [r for r in rows if r["sport"] == sl]
        metrics[sl] = {
            "honest_launcher": metrics_from_games(sub, "p_honest"),
            "max_data_stack": metrics_from_games(sub, "p_maxdata"),
            "hindsight_v1_frozen": metrics_from_games(sub, "p_bookmark"),
            "market_moneyline_benchmark": metrics_from_games(sub, "p_market"),
            "home_team_baseline": metrics_from_games(sub, "p_home_baseline"),
        }
    day = dict(date="2026-12-02", n_scored=len(rows), n_skipped=0,
               note="Day 0 seed. These 85 games were scored after they ended (out/backtests/2026-12-02); they were not pre-sealed. Included so the running tally has a starting point.",
               by_sport=dict(nhl=3, nba=11, ncaam=71), metrics=metrics, pre_sealed=False)
    tally = dict(label=LABEL, updated_at_America_Chicago=iso_chicago(), timezone="America/Chicago",
                 chain_note="Daily pre-game seal chain starts on 2026-12-03. prev_sha256 of the first daily seal is the Dec 1 historical walk-forward chain head. Dec 2 is day 0 of the tally only.",
                 hist_chain_head=HIST_CHAIN_HEAD, days=[day], cumulative=metrics)
    write_tally(C, tally)
    dump_json(os.path.join(C.day_dir("20261202"), "seed_note.json"), dict(
        label=LABEL, date="2026-12-02", pre_sealed=False,
        source="out/backtests/2026-12-02/dec2_2026_games.csv", n=len(rows), metrics=metrics,
        note="Not a pre-game seal. Tally day 0 only."))
    return tally


def fold_day_into_tally(C, day_rec):
    path = os.path.join(C.DAILY, "tally.json")
    tally = json.load(open(path)) if os.path.exists(path) else dict(label=LABEL, days=[], cumulative={})
    tally["days"] = [d for d in tally.get("days", []) if d["date"] != day_rec["date"]] + [day_rec]
    tally["days"].sort(key=lambda d: d["date"])
    cum = {sl: {} for sl in ("all", "nhl", "nba", "ncaam")}
    keys = ["honest_launcher", "max_data_stack", "hindsight_v1_frozen", "market_moneyline_benchmark", "home_team_baseline"]
    for sl in cum:
        for k in keys:
            cell = empty_cell()
            for d in tally["days"]:
                cell = add_cell(cell, d.get("metrics", {}).get(sl, {}).get(k) or empty_cell())
            cum[sl][k] = cell
    tally["cumulative"] = cum
    tally["updated_at_America_Chicago"] = iso_chicago()
    tally["label"] = LABEL
    write_tally(C, tally)
    return tally


def load_seal_chain(C):
    path = os.path.join(C.DAILY, "seal_chain.json")
    if os.path.exists(path):
        return json.load(open(path))
    return dict(label=LABEL, head=HIST_CHAIN_HEAD,
                genesis_note="prev of first daily seal = Dec 1 historical chain head", log=[])


def verify_seal_file(path, expected_prev):
    d = json.load(open(path))
    h, body = seal_hash(d["prev_sha256"], d["predictions"])
    return d, (h == d["sha256"]), (d["prev_sha256"] == expected_prev), h


def score_live_calibration(ddir, scored_games):
    path = os.path.join(ddir, "live.jsonl")
    if not os.path.exists(path):
        return None
    by_gid = {str(g["gid"]): g for g in scored_games}
    buckets = collections.defaultdict(lambda: dict(p=[], y=[]))
    n_snap = 0
    for line in open(path):
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("type") != "snapshot":
            continue
        for g in rec.get("games") or []:
            st = (g.get("status") or "")
            if st not in ("STATUS_IN_PROGRESS", "in", "in_progress"):
                continue
            yrec = by_gid.get(str(g["gid"]))
            if not yrec or yrec.get("y") is None:
                continue
            frac = g.get("time_remaining_frac")
            if frac is None: b = "unknown"
            elif frac > 0.75: b = "early"
            elif frac > 0.50: b = "mid1"
            elif frac > 0.25: b = "mid2"
            elif frac > 0.05: b = "late"
            else: b = "crunch"
            buckets[b]["p"].append(g["p_live"]); buckets[b]["y"].append(yrec["y"]); n_snap += 1
    out = dict(n_in_progress_snapshots=n_snap, by_bucket={b: met(v["p"], v["y"]) for b, v in buckets.items()})
    dump_json(os.path.join(ddir, "live_calibration.json"), out)
    return out


def score_against_seal(C, day, events_by_sport):
    ddir = C.day_dir(day)
    seal_path = os.path.join(ddir, "sealed.json")
    if not os.path.exists(seal_path):
        return None, "no_seal"
    chain = load_seal_chain(C)
    chain_prev = HIST_CHAIN_HEAD
    for e in chain.get("log", []):
        if e["day"] == ymd(day):
            chain_prev = e.get("prev_sha256", chain_prev)
            break
        chain_prev = e["sha256"]
    d, ok, prev_ok, h = verify_seal_file(seal_path, chain_prev)
    if not ok:
        raise RuntimeError(f"seal hash mismatch for {day}: stored {d['sha256']} recomputed {h}")
    if not prev_ok:
        raise RuntimeError(f"seal prev mismatch for {day}: stored {d['prev_sha256']} expected {chain_prev}")
    sealed_at = dt.datetime.fromisoformat(d["sealed_at_America_Chicago"])
    pred = {str(p["gid"]): p for p in d["predictions"]}
    scored, skipped = [], []
    for sport, evs in events_by_sport.items():
        for e in evs:
            gid = str(e["id"])
            if gid not in pred:
                skipped.append(dict(gid=gid, sport=sport, reason="not_in_seal", st=e["st"], utc=e["utc"]))
                continue
            p = pred[gid]
            start = utc_dt(p.get("utc") or e["utc"])
            if start and start < sealed_at:
                skipped.append(dict(gid=gid, sport=sport, reason="started_before_seal", utc=e["utc"]))
                continue
            if not e.get("completed") or e["st"] != "STATUS_FINAL" or e["hs"] is None or e["as_"] is None or e["hs"] == e["as_"]:
                skipped.append(dict(gid=gid, sport=sport, reason="not_final", st=e["st"]))
                continue
            y = int(e["hs"] > e["as_"])
            rec = dict(p)
            rec.update(y=y, hs=e["hs"], as_=e["as_"], detail=e.get("detail") or "Final",
                       winner=e["ha"] if y else e["aa"],
                       actual=f"{e['aa']} {e['as_']} - {e['ha']} {e['hs']}",
                       hit_honest=bool((p["p_honest"] > .5) == y),
                       hit_maxdata=bool((p["p_maxdata"] > .5) == y),
                       hit_bookmark=bool((p["p_bookmark"] > .5) == y))
            scored.append(rec)
    metrics = {}
    for sl in ("all", "nhl", "nba", "ncaam"):
        sub = scored if sl == "all" else [r for r in scored if r["sport"] == sl]
        metrics[sl] = {
            "honest_launcher": metrics_from_games(sub, "p_honest"),
            "max_data_stack": metrics_from_games(sub, "p_maxdata"),
            "hindsight_v1_frozen": metrics_from_games(sub, "p_bookmark"),
            "market_moneyline_benchmark": metrics_from_games(sub, "p_market"),
            "home_team_baseline": metrics_from_games(sub, "p_home_baseline"),
        }
    live_cal = score_live_calibration(ddir, scored)
    out = dict(label=LABEL, date=f"{ymd(day)[:4]}-{ymd(day)[4:6]}-{ymd(day)[6:8]}",
               scored_at_America_Chicago=iso_chicago(), seal_sha256=d["sha256"],
               seal_hash_ok=ok, seal_prev_ok=prev_ok, n_scored=len(scored), n_skipped=len(skipped),
               skipped=skipped, metrics=metrics, live_calibration=live_cal, games=scored, pre_sealed=True)
    dump_json(os.path.join(ddir, "scored.json"), out)
    if scored:
        pd.DataFrame(scored).to_csv(os.path.join(ddir, "scored.csv"), index=False)
    fold_day_into_tally(C, dict(date=out["date"], n_scored=len(scored), n_skipped=len(skipped),
                                note="Scored against the SHA-256 sealed pre-game file.",
                                by_sport={s: sum(1 for r in scored if r["sport"] == s) for s in SPORTS},
                                metrics=metrics, pre_sealed=True, live_calibration=live_cal, seal_sha256=d["sha256"]))
    return out, "ok"


def update_chain(C, day, sha, prev, n, sealed_at):
    chain = load_seal_chain(C)
    chain["log"] = [e for e in chain.get("log", []) if e["day"] != ymd(day)]
    chain["log"].append(dict(day=ymd(day), n=n, sha256=sha, prev_sha256=prev, sealed_at_America_Chicago=sealed_at))
    chain["log"].sort(key=lambda e: e["day"])
    chain["head"] = chain["log"][-1]["sha256"] if chain["log"] else HIST_CHAIN_HEAD
    chain["updated_at_America_Chicago"] = iso_chicago()
    dump_json(os.path.join(C.DAILY, "seal_chain.json"), chain)
    return chain


SKIP_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip", ".mp4", ".mov"}
SKIP_PARTS = ("sealed_predictions.part", "sealed_jar_predictions.part", "sealed_predictions_maxdata.part")


def make_zip(C, dest="/workspace/exports/oroboro_sports_data.zip"):
    import zipfile
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    rows, tmp = [], dest + ".tmp"
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(C.REPO):
            rel_root = os.path.relpath(root, C.REPO)
            if rel_root.startswith(".git") or "/.git/" in (rel_root + "/"):
                continue
            dirs[:] = [d for d in dirs if d not in (".git", ".venv", "__pycache__")]
            for fn in files:
                if fn in ("live.pid", "live.health.json") or fn.endswith(".pyc"):
                    continue
                if os.path.splitext(fn)[1].lower() in SKIP_EXT or any(p in fn for p in SKIP_PARTS):
                    continue
                path = os.path.join(root, fn); rel = os.path.relpath(path, C.REPO)
                try:
                    data = open(path, "rb").read()
                except Exception:
                    continue
                if fn.endswith(".json"):
                    try:
                        data = json.dumps(json.loads(data), separators=(",", ":"), ensure_ascii=False).encode()
                    except Exception:
                        pass
                z.writestr(rel, data); rows.append((rel, len(data)))
        z.writestr("MANIFEST.tsv", "path\tsize\n" + "\n".join(f"{p}\t{n}" for p, n in sorted(rows)) + "\n")
    shutil.move(tmp, dest)
    print("zip", dest, "files", len(rows), "bytes", os.path.getsize(dest), flush=True)
    return dest, len(rows)



def predict_and_seal(C, day, events_by_sport, jar_table, N_MEAN, FP, learn_meta=None):
    existing = os.path.join(C.day_dir(day), "sealed.json")
    if os.path.exists(existing):
        print("SEAL EXISTS, not overwriting", existing, flush=True)
        return json.load(open(existing))
    t0 = time.time()
    sealed_at_dt = now()
    skipped, keep = [], {s: [] for s in SPORTS}
    for s, evs in events_by_sport.items():
        for e in evs:
            if already_started(e["utc"], sealed_at_dt):
                skipped.append(dict(gid=e["id"], sport=s, reason="started_before_seal", utc=e["utc"], st=e["st"]))
            else:
                keep[s].append(e)
    print("slate keep", {s: len(keep[s]) for s in SPORTS}, "skipped_started", len(skipped), flush=True)
    starters, nhl_notes = fetch_nhl_starters(day)
    print("nhl official starters", len(starters), nhl_notes, flush=True)
    W0 = {s: pickle.load(open(os.path.join(C.BW, f"wf_{s}.pkl"), "rb")) for s in SPORTS}
    honest_rows, honest_meta = [], {}
    for s in SPORTS:
        rows, meta = honest_predict(C, s, day, upcoming_as_games(keep[s]), N_MEAN, W0[s], jar_table, expanding_stage2=True)
        honest_rows.extend(rows); honest_meta[s] = meta
        print(s, "honest rows", len(rows), flush=True)
    H = pd.DataFrame(honest_rows)
    if len(H) == 0:
        raise RuntimeError("no games to seal (all started, or empty slate)")
    H["pA"] = bookmark_forward(C, FP, N_MEAN, H)
    market = {}
    for r in H.itertuples():
        sm = fetch_summary(C, r.sport, r.gid)
        if sm:
            mp = market_from_odds(sm.get("odds"))
            if mp is not None:
                market[(r.sport, str(r.gid))] = mp
    H["p_market"] = [market.get((r.sport, str(r.gid))) for r in H.itertuples()]
    feat = {}
    for s in SPORTS:
        feat[s] = build_features_with_pending(C, s, keep[s], starters=starters)
        npend = int((feat[s]["pending"] == 1).sum()) if "pending" in feat[s].columns else -1
        print(s, "feat", feat[s].shape, "pending", npend, flush=True)
    MD, stack_meta = maxdata_predict(C, feat, H, day)
    H["gid"] = H.gid.astype(str); MD["gid"] = MD.gid.astype(str)
    H = H.merge(MD, on=["sport", "gid"], how="left")
    H["p_md"] = H["p_stack"]
    preds = []
    for r in H.sort_values(["sport", "utc", "gid"]).itertuples():
        def pick(p, ha=r.ha, aa=r.aa):
            return ha if p > .5 else aa
        preds.append(dict(
            sport=r.sport, gid=str(r.gid), day=r.day, utc=r.utc,
            home=r.home, away=r.away, ha=r.ha, aa=r.aa, hn=r.hn, an=r.an,
            matchup=f"{r.aa} @ {r.ha}", neutral=int(r.neutral),
            p_honest=round(float(r.pL), 6), pick_honest=pick(r.pL),
            p_maxdata=round(float(r.p_md), 6), pick_maxdata=pick(r.p_md),
            p_bookmark=round(float(r.pA), 6), pick_bookmark=pick(r.pA),
            p_plain=round(float(r.pPlain), 6), p_jars=round(float(r.pJar), 6),
            p_elo=round(float(r.pEloOld), 6),
            p_elo_md=round(float(r.p_elo_md), 6) if pd.notna(r.p_elo_md) else None,
            p_market=round(float(r.p_market), 6) if pd.notna(r.p_market) else None,
            p_home_baseline=float(r.p_home_baseline),
            pred_score_honest=f"{r.aa} {r.pred_away:.1f} - {r.ha} {r.pred_home:.1f}",
            jars_used=r.jars_used or "", known_teams=bool(r.known_teams),
        ))
    chain = load_seal_chain(C)
    prev = chain.get("head") or HIST_CHAIN_HEAD
    sha, body = seal_hash(prev, preds)
    sealed_at = iso_chicago(sealed_at_dt)
    blob = dict(
        label=LABEL + f" Pre-game sealed predictions for {ymd(day)[:4]}-{ymd(day)[4:6]}-{ymd(day)[6:8]} (America/Chicago / ESPN date {ymd(day)}).",
        day=ymd(day), sealed_at_America_Chicago=sealed_at, n=len(preds),
        n_skipped_already_started=len(skipped), skipped=skipped,
        by_sport={s: sum(1 for p in preds if p["sport"] == s) for s in SPORTS},
        prev_sha256=prev, sha256=sha,
        chain_note="Daily pre-game seal chain. The first daily seal's prev_sha256 is the Dec 1 historical walk-forward chain head. Dec 2 was scored after the fact and is not a pre-game link in this chain. This file is never overwritten after publication; live updates go to live.jsonl.",
        nhl_starter_notes=nhl_notes, nhl_official_starters=len(starters),
        stage2_protocol="expanding window from 2024-11-01 through yesterday (daily-loop; the original backtest used a monthly Stage-2).",
        bookmark="frozen hindsight-v1; weights not refit; mh_all uses 2026-27 results through yesterday only; N is the sport-mean from the frozen training table",
        predictions=preds,
    )
    ddir = C.day_dir(day)
    dump_json(os.path.join(ddir, "sealed.json"), blob)
    pd.DataFrame(preds).to_csv(os.path.join(ddir, "sealed.csv"), index=False)
    dump_json(os.path.join(ddir, "predict_meta.json"), dict(honest=honest_meta, stack=stack_meta, learn=learn_meta, seconds=round(time.time() - t0, 1)))
    update_chain(C, day, sha, prev, len(preds), sealed_at)
    d2, ok, prev_ok, h2 = verify_seal_file(os.path.join(ddir, "sealed.json"), prev)
    assert ok and prev_ok, (ok, prev_ok, h2, sha)
    print("SEALED", ymd(day), "n", len(preds), "by", blob["by_sport"], "sha", sha, "prev", prev, flush=True)
    return blob


def learn_from_day(C, day, N_MEAN):
    """Fold finals of `day` into honest + max-data + jars. Bookmark is not touched."""
    t0 = time.time()
    extra = {s: {} for s in SPORTS}
    ddir = C.day_dir(day)
    seal_path = os.path.join(ddir, "sealed.json")
    scored_csv = os.path.join(C.DEC2, "dec2_2026_games.csv")
    if os.path.exists(seal_path):
        d = json.load(open(seal_path))
        for p in d["predictions"]:
            extra[p["sport"]][str(p["gid"])] = p["p_honest"]
    elif ymd(day) == "20261202" and os.path.exists(scored_csv):
        for g in csv.DictReader(open(scored_csv)):
            extra[g["sport"].lower()][str(g["gid"])] = float(g["p_honest"])
    else:
        raise RuntimeError(f"no pre-game p_honest for {day} (need a seal or the Dec 2 seed table)")

    before_path = os.path.join(C.WORK, "out/backtests/2026-12-01/final_jars_after_Dec1.csv")
    raw = jar_table_from_csv(before_path)
    before_tables = {s: [dict(jid=j["jid"], name=j["name"], w=j["w"]) for j in raw[s]] for s in raw}

    print("re-running jar learner through", ymd(day), flush=True)
    learners, tables, new_events = rerun_jars(C, day, extra)
    rows = [dict(sport=s.upper(), **r) for s, tab in tables.items() for r in tab]
    if rows:
        pd.DataFrame(rows).to_csv(os.path.join(C.STATE_PUB, f"jars_after_{ymd(day)}.csv"), index=False)
    dump_json(os.path.join(C.STATE_PUB, f"jar_events_{ymd(day)}.json"), new_events)
    dump_json(os.path.join(C.STATE_PUB, "jars_latest.json"), tables)

    jar_changes = []
    for s in SPORTS:
        prev = {j["name"]: j for j in before_tables.get(s, [])}
        cur = {j["definition"]: j for j in tables[s]}
        for name, j in cur.items():
            if name in prev:
                dw = float(j["effect_logit"]) - float(prev[name]["w"])
                if abs(dw) >= 1e-4:
                    jar_changes.append(dict(sport=s, definition=name, w_before=float(prev[name]["w"]),
                                            w_after=float(j["effect_logit"]), delta=round(dw, 4)))
            else:
                jar_changes.append(dict(sport=s, definition=name, w_before=None, w_after=float(j["effect_logit"]), event="promoted_or_new"))
        for name in prev:
            if name not in cur:
                jar_changes.append(dict(sport=s, definition=name, w_before=float(prev[name]["w"]), w_after=None, event="retired_or_merged"))

    W0 = {s: pickle.load(open(os.path.join(C.BW, f"wf_{s}.pkl"), "rb")) for s in SPORTS}
    rating_meta = {}
    next_day = ymd(parse_day(day) + dt.timedelta(days=1))
    jar_apply = table_from_learners(tables)
    for s in SPORTS:
        _, meta = honest_predict(C, s, next_day, [], N_MEAN, W0[s], jar_apply, expanding_stage2=True)
        rating_meta[s] = {k: meta[k] for k in meta if k in ("rating_deltas", "hfa_before", "hfa_after", "stage1_oro", "stage2_oro")}

    prev_stack = json.load(open(os.path.join(C.DEC2, "metrics.json"))).get("stack_meta", {})
    if ymd(day) == "20261202":
        internal = os.path.join(C.DEC2W, "dec2_internal.csv")
        if os.path.exists(internal):
            I = pd.read_csv(internal)
            def col(*names):
                for n in names:
                    if n in I.columns:
                        return n
                return None
            pgbm, pelo = col("p_gbm_wf2", "p_gbm_wf", "p_gbm"), col("p_elo_md")
            recs = pd.DataFrame(dict(
                sport=I["sport"], gid=I["gid"].astype(str), day=ymd(day),
                y=I["y"] if "y" in I.columns else (I["hs"] > I["as_"]).astype(int),
                pL=I["pL"], pPlain=I["pPlain"], pJar=I["pJar"],
                p_elo_md=I[pelo] if pelo else np.nan,
                p_gbm_wf=I[pgbm] if pgbm else np.nan,
            ))
            recs = recs[recs.p_gbm_wf.notna() & recs.pL.notna()]
            recs.to_pickle(os.path.join(C.STATE, "md_hist_extra.pkl"))
            recs.to_csv(os.path.join(C.STATE_PUB, f"md_hist_extra_{ymd(day)}.csv"), index=False)
            print("md hist extra", len(recs), flush=True)

    md_all = pd.read_pickle(os.path.join(C.MDW, "md_all.pkl"))
    extra_path = os.path.join(C.STATE, "md_hist_extra.pkl")
    if os.path.exists(extra_path):
        md_all = pd.concat([md_all, pd.read_pickle(extra_path)], ignore_index=True).drop_duplicates(["sport", "gid"], keep="last")
    clog = json.load(open(os.path.join(C.WORK, "out/backtests/max-data/commit_log_maxdata.json")))
    stack_after = {}
    for k in SPORTS:
        hist = md_all[(md_all.sport == k) & (md_all.day < ymd(parse_day(day) + dt.timedelta(days=1)))]
        Creg = clog.get("stack", {}).get(k, {}).get("stack_C", 0.1)
        hist = hist.dropna(subset=["pL", "pPlain", "pJar", "p_elo_md", "p_gbm_wf", "y"])
        def stack_Z(df):
            return np.column_stack([logit(df[c]) for c in ("pL", "pPlain", "pJar", "p_elo_md", "p_gbm_wf")])
        lr = LogisticRegression(C=Creg, max_iter=2000).fit(stack_Z(hist), hist.y.values.astype(int))
        coef = dict(zip(["intercept", "pL", "pPlain", "pJar", "p_elo_md", "GBM"],
                        [float(lr.intercept_[0])] + [float(c) for c in lr.coef_[0]]))
        prevc = (prev_stack.get(k) or {}).get("stack_coef") or {}
        delta = {name: round(coef[name] - float(prevc[name]), 5) if name in prevc else None for name in coef}
        stack_after[k] = dict(stack_C=Creg, stack_coef=coef, stack_coef_delta_vs_dec2=delta, n_train=int(len(hist)))

    learn_log = dict(
        label=LABEL, learned_from=ymd(day), learned_at_America_Chicago=iso_chicago(),
        bookmark="NOT refit (frozen hindsight-v1 control)",
        honest=dict(
            stage1="Ridge team ratings refit on all days < next slate (includes this day's results).",
            stage2="Daily-loop expanding window from 2024-11-01 through this day (original backtest used a monthly Stage-2 trained only through the prior month).",
            rating_deltas=rating_meta),
        jars=dict(
            protocol="Online Learner.update_day after this day's pre-game p_honest and actual results. Promotion/retire/merge rules unchanged (n>=80, |z|>=3.5, ...).",
            n_jars_after={s: len(tables[s]) for s in SPORTS},
            new_events={s: new_events[s] for s in SPORTS},
            weight_changes=jar_changes),
        max_data=dict(
            gbm="Hyperparameters frozen. GBM for the next slate is retrained on day < that slate (includes this day's labels).",
            stack="Stack logistic retrained on walk-forward component predictions for days < next slate, including this day's pre-game components and its result. C frozen from the published max-data run.",
            stack_after=stack_after),
        seconds=round(time.time() - t0, 1),
    )
    dump_json(os.path.join(C.STATE_PUB, f"learn_log_{ymd(day)}.json"), learn_log)
    dump_json(os.path.join(C.STATE_PUB, "learn_log_latest.json"), learn_log)
    print("LEARN", ymd(day), "jar changes", len(jar_changes), "sec", learn_log["seconds"], flush=True)
    return learn_log, table_from_learners(tables)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None, help="America/Chicago calendar date to seal (default: today)")
    ap.add_argument("--bootstrap", action="store_true")
    ap.add_argument("--work-root", default=os.environ.get("OROBORO_WORK", "/workspace/oroboro-sports"))
    ap.add_argument("--repo-root", default=os.environ.get("OROBORO_REPO", os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))))
    ap.add_argument("--skip-learn", action="store_true")
    ap.add_argument("--skip-seal", action="store_true")
    ap.add_argument("--skip-score", action="store_true")
    ap.add_argument("--zip", action="store_true")
    args = ap.parse_args()
    C = Ctx(args.work_root, args.repo_root)
    setup_imports(C)
    day = parse_day(args.date) if args.date else now().date()
    yday = day - dt.timedelta(days=1)
    print("daily_run", "date", day, "yesterday", yday, "now", iso_chicago(), "work", C.WORK, "repo", C.REPO, flush=True)
    FP, hash_ok = verify_bookmark(C)
    print("bookmark hashes ok", flush=True)
    hs = pd.read_pickle(os.path.join(C.HSW, "hs_data.pkl"))
    N_MEAN = hs.groupby("sport")["N"].mean().to_dict()
    learn_meta, jar_table = None, None

    if args.bootstrap:
        print("BOOTSTRAP: seed tally from Dec 2, learn Dec 2, seal", day, flush=True)
        seed_tally_dec2(C)
        if not args.skip_learn:
            learn_meta, jar_table = learn_from_day(C, "20261202", N_MEAN)
        if jar_table is None:
            jar_table = jar_table_from_csv(os.path.join(C.WORK, "out/backtests/2026-12-01/final_jars_after_Dec1.csv"))
        events = {}
        for s in SPORTS:
            dest = os.path.join(C.STATE, "espn", f"{s}_{ymd(day)}.json")
            data, status, url = fetch_scoreboard(s, day, dest)
            events[s] = parse_events(data, day, s)
            print("fetched", s, status, "n", len(events[s]), flush=True)
        if not args.skip_seal:
            predict_and_seal(C, day, events, jar_table, N_MEAN, FP, learn_meta=learn_meta)
    else:
        events_y = {}
        for s in SPORTS:
            dest = os.path.join(C.STATE, "espn", f"{s}_{ymd(yday)}.json")
            data, status, url = fetch_scoreboard(s, yday, dest)
            evs = parse_events(data, yday, s)
            events_y[s] = evs
            finals = [e for e in evs if e.get("completed") and e["st"] == "STATUS_FINAL"]
            if finals:
                raw_dest = os.path.join(C.BW, "raw", f"{s}_{ymd(yday)}.json")
                if not os.path.exists(raw_dest):
                    shutil.copy(dest, raw_dest)
                os.makedirs(os.path.join(C.DEC2W, "rawc"), exist_ok=True)
                json.dump(condense_events(data), open(os.path.join(C.DEC2W, "rawc", f"{s}_{ymd(yday)}.json"), "w"), separators=(",", ":"))
            print("yesterday", s, "n", len(evs), "final", sum(1 for e in evs if e.get("completed")), flush=True)
        if not args.skip_score:
            scored, st = score_against_seal(C, yday, events_y)
            print("score", st, "n", None if not scored else scored.get("n_scored"), flush=True)
            if st == "no_seal":
                print("No sealed file for", yday, "- skip scoring.", flush=True)
        if not args.skip_learn and os.path.exists(os.path.join(C.day_dir(yday), "sealed.json")):
            learn_meta, jar_table = learn_from_day(C, yday, N_MEAN)
        if jar_table is None:
            latest = os.path.join(C.STATE_PUB, "jars_latest.json")
            if os.path.exists(latest):
                jar_table = table_from_learners(json.load(open(latest)))
            else:
                jar_table = jar_table_from_csv(os.path.join(C.WORK, "out/backtests/2026-12-01/final_jars_after_Dec1.csv"))
        events = {}
        for s in SPORTS:
            dest = os.path.join(C.STATE, "espn", f"{s}_{ymd(day)}.json")
            data, status, url = fetch_scoreboard(s, day, dest)
            events[s] = parse_events(data, day, s)
            print("today", s, "n", len(events[s]), flush=True)
        if not args.skip_seal:
            predict_and_seal(C, day, events, jar_table, N_MEAN, FP, learn_meta=learn_meta)

    if args.zip:
        make_zip(C)
    print("done", iso_chicago(), flush=True)


if __name__ == "__main__":
    main()
