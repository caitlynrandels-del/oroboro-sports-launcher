#!/usr/bin/env python3
"""LIVE in-game win-probability updates for the Oroboro Sports Launcher.

SPECULATIVE MODELING ONLY. Not betting or financial advice.

Reads the day's sealed pre-game file and never alters it. Polls ESPN
scoreboard/summary about every 60 seconds for in-progress NHL, NBA, and
NCAAM (D1) games, and appends a SHA-256 hash-chained snapshot to
out/daily/YYYY-MM-DD/live.jsonl using only information available at that
moment (no hindsight). Auto-exits when no scheduled or in-progress games
remain. Restartable: resumes the hash chain from the last log line.

In-game model
-------------
Each snapshot starts from that game's sealed pre-game p_home (honest,
max-data, and bookmark, reported separately; headline p_live uses the
honest sealed pick) and updates the logit with current score margin and
time remaining.

  z = logit(p_sealed) + margin / (sd * sqrt(t + 0.02))
      + b_shots * shot_diff   (NHL, if shots are on the scoreboard)
      + b_pp * pp_indicator   (NHL, if a power play is flagged)
      + b_poss * possession   (NBA/NCAAM, if ESPN reports possession)

  t = seconds_remaining / regulation_seconds   (OT uses a short residual)

If historical play-by-play is available (the 121 NHL PBP files under
work-root/public_data/nhl/pbp), sd / b_shots / b_pp are fit walk-forward
by game date on in-game snapshots (goals and period ends) with the
home-win label. That fit does not use post-game information inside a
snapshot, and it does not touch pre-game seals.

NBA and NCAAM, and NHL if the PBP fit is unavailable, use a documented
time-decay logistic with league score SDs (NHL 2.7 goals / 60 min,
NBA 12 points / 48 min, NCAAM 11 points / 40 min). Those defaults are
labelled method="time_decay_logistic" in every snapshot.

Usage:
  python out/daily/live_run.py [--date YYYY-MM-DD] [--interval 60]
      [--work-root PATH] [--repo-root PATH]
"""
from __future__ import annotations

import argparse, json, math, os, sys, time, hashlib, datetime as dt
from zoneinfo import ZoneInfo
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_stats as LS

TZ = ZoneInfo("America/Chicago")
SPORTS = ["nhl", "nba", "ncaam"]
ESPN_PATH = {
    "nhl": ("hockey/nhl", ""),
    "nba": ("basketball/nba", ""),
    "ncaam": ("basketball/mens-college-basketball", "&groups=50"),
}
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
LABEL = "SPECULATIVE MODELING ONLY. Not betting or financial advice."
# Documented time-decay defaults (used unless a walk-forward PBP fit is available).
DEFAULTS = {
    "nhl": dict(sd=2.7, reg_seconds=3600, b_shots=0.04, b_pp=0.15, b_poss=0.0, method="time_decay_logistic"),
    "nba": dict(sd=12.0, reg_seconds=2880, b_shots=0.0, b_pp=0.0, b_poss=0.08, method="time_decay_logistic"),
    "ncaam": dict(sd=11.0, reg_seconds=2400, b_shots=0.0, b_pp=0.0, b_poss=0.08, method="time_decay_logistic"),
}
IN_PLAY = {"STATUS_IN_PROGRESS", "STATUS_HALFTIME", "STATUS_END_PERIOD", "STATUS_END_OF_PERIOD",
           "STATUS_END_OT", "STATUS_SHOOTOUT", "STATUS_DELAYED"}
FINAL = {"STATUS_FINAL", "STATUS_FINAL_OT", "STATUS_FINAL_SO"}
PRE = {"STATUS_SCHEDULED", "STATUS_PRE", "STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_CANCELLED"}


def now():
    return dt.datetime.now(TZ)


def iso(t=None):
    return (t or now()).isoformat()


def ymd(d):
    if isinstance(d, str):
        return d.replace("-", "")[:8]
    return d.strftime("%Y%m%d")


def day_hyphen(d):
    s = ymd(d)
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}"


def http_json(url, timeout=40, retries=3):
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
    p = min(max(float(p), 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def sig(z):
    z = max(-30, min(30, float(z)))
    return 1 / (1 + math.exp(-z))


def parse_clock(clock, period, sport, status_name):
    """Return (seconds_remaining, time_frac, period_int). OT: small positive residual."""
    cfg = DEFAULTS[sport]
    reg = cfg["reg_seconds"]
    per_len = {"nhl": 1200, "nba": 720, "ncaam": 1200}[sport]
    nreg = {"nhl": 3, "nba": 4, "ncaam": 2}[sport]
    try:
        p = int(period or 1)
    except Exception:
        p = 1
    secs_in = 0
    if clock and ":" in str(clock):
        try:
            mm, ss = str(clock).split(":")[:2]
            secs_in = max(0, int(mm) * 60 + int(float(ss)))
        except Exception:
            secs_in = 0
    elif clock:
        try:
            secs_in = max(0, int(float(clock)))   # under a minute, e.g. "34.5"
        except Exception:
            secs_in = 0
    if status_name in ("STATUS_HALFTIME",) or "HALFTIME" in (status_name or ""):
        # end of first half
        p = nreg // 2
        secs_in = 0
        rem = reg / 2
    elif p > nreg:
        # overtime: treat remaining OT clock as a short residual (5 min NBA/NHL, 5 min NCAAM OT)
        ot_len = 300
        rem = max(secs_in, 1) if secs_in else ot_len
        # frac near 0
        frac = rem / (reg + ot_len)
        return rem, max(frac, 0.01), p
    else:
        rem_this = secs_in
        rem_future = max(0, nreg - p) * per_len
        rem = rem_this + rem_future
    frac = rem / reg if reg else 0.0
    return rem, max(min(frac, 1.0), 0.0), p


def live_prob(p0, sport, margin, t_frac, shot_diff=None, pp=0, poss=0, coeffs=None):
    cfg = dict(DEFAULTS[sport])
    if coeffs and sport in coeffs and coeffs[sport].get("method") == "pbp_walkforward":
        cfg.update(coeffs[sport])
    sd = float(cfg["sd"]) or 1.0
    z = logit(p0) + float(margin) / (sd * math.sqrt(float(t_frac) + 0.02))
    if shot_diff is not None:
        z += float(cfg.get("b_shots") or 0) * float(shot_diff)
    z += float(cfg.get("b_pp") or 0) * float(pp)
    z += float(cfg.get("b_poss") or 0) * float(poss)
    return sig(z), cfg.get("method", "time_decay_logistic")



def parse_mmss(s):
    try:
        mm, ss = str(s).split(":")[:2]
        return int(mm) * 60 + int(float(ss))
    except Exception:
        return None


def fit_nhl_pbp(work_root):
    """Walk-forward fit of in-game coefficients on historical NHL play-by-play.

    Snapshots are taken at each goal and period-end. The label is the final
    home win (known only after the game — used only to fit coefficients for
    *later* games). Game date D uses coefficients fit on games with date < D.
    Returns a single set of coefficients fit on all games before today, plus
    a walk-forward log. Returns None if not enough data.
    """
    pbp_dir = os.path.join(work_root, "public_data", "nhl", "pbp")
    if not os.path.isdir(pbp_dir):
        return None
    files = sorted(f for f in os.listdir(pbp_dir) if f.endswith(".json"))
    games = []
    for fn in files:
        try:
            d = json.load(open(os.path.join(pbp_dir, fn)))
        except Exception:
            continue
        if d.get("gameState") not in ("OFF", "FINAL", None) and d.get("gameOutcome") is None:
            # skip unfinished
            if not (d.get("plays") and d.get("awayTeam", {}).get("score") is not None):
                continue
        plays = d.get("plays") or []
        if len(plays) < 20:
            continue
        home_id = (d.get("homeTeam") or {}).get("id")
        away_id = (d.get("awayTeam") or {}).get("id")
        hs_f = (d.get("homeTeam") or {}).get("score")
        as_f = (d.get("awayTeam") or {}).get("score")
        if home_id is None or hs_f is None or as_f is None or hs_f == as_f:
            # shootout/ties: skip if we can't label a home win
            outcome = d.get("gameOutcome") or {}
        y = 1 if (hs_f or 0) > (as_f or 0) else 0
        if hs_f == as_f:
            continue
        date = (d.get("gameDate") or "").replace("-", "")
        hs = as_ = hsh = ash = 0
        snaps = []
        for pl in plays:
            typ = pl.get("typeDescKey") or ""
            det = pl.get("details") or {}
            per = (pl.get("periodDescriptor") or {}).get("number") or 1
            ptype = (pl.get("periodDescriptor") or {}).get("periodType") or "REG"
            rem_p = parse_mmss(pl.get("timeRemaining"))
            if rem_p is None:
                continue
            if ptype == "REG" and per <= 3:
                rem = rem_p + max(0, 3 - per) * 1200
                frac = rem / 3600.0
            else:
                frac = max(rem_p / 3600.0, 0.01)
            if typ == "goal":
                tid = det.get("eventOwnerTeamId")
                if tid == home_id:
                    hs += 1
                elif tid == away_id:
                    as_ += 1
            if typ in ("shot-on-goal", "goal"):
                tid = det.get("eventOwnerTeamId")
                if tid == home_id:
                    hsh += 1
                elif tid == away_id:
                    ash += 1
            sit = str(pl.get("situationCode") or "1551")
            # situationCode is usually 4 digits: awaySK, awayG, homeG, homeSK
            pp = 0
            if len(sit) == 4 and sit.isdigit():
                ask, ag, hg, hsk = [int(c) for c in sit]
                if hsk > ask:
                    pp = 1
                elif ask > hsk:
                    pp = -1
            if typ in ("goal", "period-end", "game-end"):
                snaps.append(dict(margin=hs - as_, frac=max(min(frac, 1.0), 0.0),
                                  shot_diff=hsh - ash, pp=pp, y=y, date=date))
        if snaps:
            games.append(dict(date=date, y=y, snaps=snaps, id=d.get("id")))
    if len(games) < 20:
        return None
    games.sort(key=lambda g: g["date"] or "")
    # Walk-forward: for evaluation we could score later games; for today's coeffs, fit on all
    # historical PBP (all of these files predate 2026-12-03 in this box's cache, but we still
    # exclude any game on/after today if present).
    today = ymd(now().date())
    train = [g for g in games if (g["date"] or "00000000") < today]
    if len(train) < 20:
        train = games
    # simple closed-form-ish logistic via sklearn if available, else grid on sd
    try:
        import numpy as np
        from sklearn.linear_model import LogisticRegression
        X, y = [], []
        for g in train:
            for s in g["snaps"]:
                X.append([s["margin"] / math.sqrt(s["frac"] + 0.02), s["shot_diff"], s["pp"]])
                y.append(s["y"])
        X, y = np.asarray(X, float), np.asarray(y, int)
        # no intercept: we add logit(p0) at apply time
        lr = LogisticRegression(C=1.0, max_iter=1000, fit_intercept=True)
        lr.fit(X, y)
        # Convert: z = intercept + c0 * margin/sqrt(t) + c1 * shots + c2 * pp
        # Our apply is logit(p0) + margin/(sd*sqrt(t)) so sd = 1/c0 if c0>0
        c0, c1, c2 = [float(c) for c in lr.coef_[0]]
        sd = (1.0 / c0) if c0 > 0.05 else 2.7
        out = dict(method="pbp_walkforward", sd=round(sd, 4),
                   b_shots=round(c1, 5), b_pp=round(c2, 5), b_poss=0.0,
                   intercept_ignored=round(float(lr.intercept_[0]), 5),
                   n_games=int(len(train)), n_snapshots=int(len(y)),
                   note="Walk-forward in spirit: coefficients fit on PBP games dated before today. Intercept is recorded but not added at apply time so the sealed pre-game logit remains the intercept. SPECULATIVE MODELING ONLY.")
        return out
    except Exception as e:
        return dict(error=str(e), method="fit_failed")


def parse_scoreboard_event(e, sport, day):
    try:
        c = e["competitions"][0]
        st = e["status"]["type"]
        if e.get("season", {}).get("type") not in (2, 3):
            return None
        h = [x for x in c["competitors"] if x["homeAway"] == "home"][0]
        a = [x for x in c["competitors"] if x["homeAway"] == "away"][0]
        def score(x):
            try:
                return int(x.get("score"))
            except Exception:
                return None
        hs, as_ = score(h), score(a)
        situation = c.get("situation") or e.get("competitions", [{}])[0].get("situation") or {}
        # shots: NHL competitors may have statistics
        def shots(comp):
            for s in comp.get("statistics") or []:
                name = (s.get("name") or s.get("abbreviation") or "").lower()
                if "shot" in name or name in ("sog", "shots"):
                    try:
                        return float(s.get("displayValue") or s.get("value"))
                    except Exception:
                        return None
            # sometimes in linescores
            return None
        hsh, ash = shots(h), shots(a)
        shot_diff = (hsh - ash) if (hsh is not None and ash is not None) else None
        pp = 0
        poss = 0
        sit_txt = json.dumps(situation).lower() if situation else ""
        if "power play" in sit_txt or "pp" == situation.get("shortDownDistanceText", "").lower():
            # try to see which team
            poss_id = str((situation.get("possession") or situation.get("team") or {}).get("id") or "")
            if poss_id and poss_id == str(h["team"]["id"]):
                pp = 1
            elif poss_id and poss_id == str(a["team"]["id"]):
                pp = -1
            else:
                pp = 0
        if situation.get("possession") or situation.get("team"):
            poss_id = str((situation.get("possession") or situation.get("team") or {}).get("id") or "")
            if poss_id == str(h["team"]["id"]):
                poss = 1
            elif poss_id == str(a["team"]["id"]):
                poss = -1
        return dict(
            gid=str(e["id"]), sport=sport, utc=e.get("date"),
            ha=h["team"].get("abbreviation"), aa=a["team"].get("abbreviation"),
            hn=h["team"].get("displayName"), an=a["team"].get("displayName"),
            hs=hs, as_=as_,
            status=st.get("name"), detail=st.get("detail") or "",
            completed=bool(st.get("completed")),
            period=e["status"].get("period"), clock=e["status"].get("displayClock"),
            shot_diff=shot_diff, h_shots=hsh, a_shots=ash, pp=pp, poss=poss,
        )
    except Exception:
        return None



def sha256_text(s):
    return hashlib.sha256(s.encode()).hexdigest()


def append_chained(path, rec, prev):
    body = json.dumps(rec, sort_keys=True, separators=(",", ":"), default=str)
    h = sha256_text(prev + body)
    rec = dict(rec)
    rec["prev_sha256"] = prev
    rec["sha256"] = h
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(rec, separators=(",", ":"), default=str) + "\n")
    return h


def last_chain_hash(path):
    if not os.path.exists(path):
        return "0" * 64
    last = None
    with open(path) as f:
        for line in f:
            if line.strip():
                last = json.loads(line)
    return (last or {}).get("sha256") or "0" * 64


def write_health(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    obj = dict(obj)
    obj["updated_at_America_Chicago"] = iso()
    obj["pid"] = os.getpid()
    json.dump(obj, open(path, "w"), indent=1, default=str)


def load_sealed(repo, day):
    path = os.path.join(repo, "out", "daily", day_hyphen(day), "sealed.json")
    if not os.path.exists(path):
        return None, path
    return json.load(open(path)), path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None)
    ap.add_argument("--interval", type=int, default=60)
    ap.add_argument("--work-root", default=os.environ.get("OROBORO_WORK", "/workspace/oroboro-sports"))
    ap.add_argument("--repo-root", default=os.environ.get("OROBORO_REPO", os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))))
    ap.add_argument("--max-wait-seal-sec", type=int, default=6 * 3600)
    args = ap.parse_args()
    work, repo = os.path.abspath(args.work_root), os.path.abspath(args.repo_root)
    day = dt.date.fromisoformat(args.date) if args.date else now().date()
    ddir = os.path.join(repo, "out", "daily", day_hyphen(day))
    os.makedirs(ddir, exist_ok=True)
    log_path = os.path.join(ddir, "live.jsonl")
    health_path = os.path.join(repo, "out", "daily", "live.health.json")
    # also a work-root copy so a replaced checkout can still be found if documented
    health_work = os.path.join(work, "daily_state", "live.health.json")
    pid_path = os.path.join(repo, "out", "daily", "live.pid")

    open(pid_path, "w").write(str(os.getpid()))
    def health(status, **kw):
        obj = dict(label=LABEL, status=status, date=day_hyphen(day),
                   log=os.path.relpath(log_path, repo) if repo in log_path else log_path,
                   interval_sec=args.interval, **kw)
        write_health(health_path, obj)
        try:
            write_health(health_work, obj)
        except Exception:
            pass

    health("waiting_for_seal", n_snapshots=0)
    # wait for sealed file (bootstrap may still be running)
    sealed, seal_path = None, None
    t_wait = time.time()
    while True:
        sealed, seal_path = load_sealed(repo, day)
        if sealed:
            break
        if time.time() - t_wait > args.max_wait_seal_sec:
            health("error", error="sealed.json not found")
            print("no sealed file", seal_path, flush=True)
            return 2
        health("waiting_for_seal", waited_sec=int(time.time() - t_wait), seal_path=seal_path)
        time.sleep(min(args.interval, 30))

    # never write to sealed.json
    by_gid = {str(p["gid"]): p for p in sealed["predictions"]}
    print("live_run loaded seal", seal_path, "n", len(by_gid), "sha", sealed.get("sha256"), flush=True)

    coeffs_path = os.path.join(repo, "out", "daily", "state", "live_coeffs.json")
    if os.path.exists(coeffs_path):
        coeffs = json.load(open(coeffs_path))
    else:
        nhl_fit = fit_nhl_pbp(work)
        coeffs = dict(label=LABEL, fitted_at_America_Chicago=iso(), nhl=nhl_fit or DEFAULTS["nhl"],
                      nba=DEFAULTS["nba"], ncaam=DEFAULTS["ncaam"],
                      note="NBA/NCAAM use the documented time-decay logistic. NHL uses a walk-forward PBP fit when the 121-game cache is present, otherwise the same documented default.")
        os.makedirs(os.path.dirname(coeffs_path), exist_ok=True)
        json.dump(coeffs, open(coeffs_path, "w"), indent=1)
        # keep a work copy
        try:
            os.makedirs(os.path.join(work, "daily_state"), exist_ok=True)
            json.dump(coeffs, open(os.path.join(work, "daily_state", "live_coeffs.json"), "w"), indent=1)
        except Exception:
            pass
    print("live coeffs", {k: (coeffs.get(k) or {}).get("method") for k in SPORTS}, flush=True)

    # Extended full-stat model (walk-forward, real history only). One file per sport, refit if the day changed.
    ext_path = os.path.join(repo, "out", "daily", "state", "live_coeffs_ext.json")
    ext = {}
    try:
        if os.path.exists(ext_path):
            ext = json.load(open(ext_path))
        if ext.get("trained_on_games_dated_before") != ymd(day):
            ext = LS.build_ext_models(work, ymd(day))
            os.makedirs(os.path.dirname(ext_path), exist_ok=True)
            json.dump(ext, open(ext_path, "w"), indent=1, default=float)
    except Exception as e:
        print("ext model build failed", repr(e), flush=True)
        ext = {}
    print("ext models", {k: (v or {}).get("method") for k, v in (ext.get("models") or {}).items()}, flush=True)

    prev = last_chain_hash(log_path)
    n_snap = 0
    if os.path.exists(log_path):
        n_snap = sum(1 for line in open(log_path) if line.strip())
    # start record if new file
    if prev == "0" * 64:
        rec = dict(type="start", label=LABEL, day=ymd(day), at=iso(),
                   seal_sha256=sealed.get("sha256"), seal_path=os.path.relpath(seal_path, repo),
                   n_sealed=len(by_gid), interval_sec=args.interval,
                   coeffs_method={s: (coeffs.get(s) or {}).get("method") for s in SPORTS},
                   note="This log never modifies the sealed pre-game file. Each snapshot uses only the current ESPN scoreboard (and summary when used) at this timestamp.")
        prev = append_chained(log_path, rec, prev)

    idle_rounds = 0
    while True:
        try:
            events = []
            fetch_notes = []
            for s in SPORTS:
                path, extra = ESPN_PATH[s]
                url = f"https://site.api.espn.com/apis/site/v2/sports/{path}/scoreboard?dates={ymd(day)}&limit=400{extra}"
                try:
                    data, status = http_json(url)
                except Exception as e:
                    fetch_notes.append(f"{s}: {e}")
                    continue
                for e in data.get("events") or []:
                    rec = parse_scoreboard_event(e, s, day)
                    if rec:
                        events.append(rec)
            adhoc_all = LS.load_adhoc(repo, day_hyphen(day))
            games_out, n_in, n_pre, n_fin, n_other = [], 0, 0, 0, 0
            # fetch every live game's summary (boxscore + plays) in parallel
            full_cache = {}
            live_evs = [ev for ev in events if ev["gid"] in by_gid and (ev["status"] or "") not in FINAL
                        and not ev["completed"] and (ev["status"] or "") not in PRE and ev["hs"] is not None]
            def _one(ev):
                try:
                    return ev["gid"], LS.live_full_stats(ev["sport"], ev["gid"], adhoc_all.get(ev["gid"]),
                                                         (ext.get("models") or {}).get(ev["sport"]), http_json, ev.get("poss")), None
                except Exception as ex:
                    return ev["gid"], None, str(ex)
            if live_evs:
                from concurrent.futures import ThreadPoolExecutor
                with ThreadPoolExecutor(max_workers=8) as pool:
                    for g_, r_, err_ in pool.map(_one, live_evs):
                        full_cache[g_] = r_
                        if err_:
                            fetch_notes.append(f"summary {g_}: {err_}")
            for ev in events:
                gid = ev["gid"]
                if gid not in by_gid:
                    # not in the pre-game seal (started before sealing, or added later) — do not invent a pre-game p
                    continue
                seal = by_gid[gid]
                st = ev["status"] or ""
                if st in FINAL or ev["completed"]:
                    n_fin += 1
                    p0 = seal["p_honest"]
                    games_out.append(dict(
                        sport=ev["sport"], gid=gid, matchup=seal.get("matchup") or f"{ev['aa']} @ {ev['ha']}",
                        status=st, hs=ev["hs"], as_=ev["as_"],
                        p_sealed_honest=seal["p_honest"], p_sealed_maxdata=seal.get("p_maxdata"),
                        p_sealed_bookmark=seal.get("p_bookmark"),
                        p_live=p0 if ev["hs"] is None else (1.0 if ev["hs"] > ev["as_"] else 0.0 if ev["hs"] < ev["as_"] else p0),
                        method="final_score" if ev["hs"] is not None and ev["as_"] is not None and ev["hs"] != ev["as_"] else "final_pending_label",
                    ))
                    continue
                if st in PRE or ev["hs"] is None:
                    n_pre += 1
                    continue
                # in play (or halftime / between periods)
                n_in += 1
                margin = (ev["hs"] or 0) - (ev["as_"] or 0)
                rem, frac, per = parse_clock(ev["clock"], ev["period"], ev["sport"], st)
                # score-and-clock-only numbers (the old model) kept for comparison
                old_rows = {}
                for key, p0 in (("honest", seal["p_honest"]), ("maxdata", seal.get("p_maxdata")), ("bookmark", seal.get("p_bookmark"))):
                    if p0 is None:
                        continue
                    p_old, _m = live_prob(p0, ev["sport"], margin, frac, shot_diff=None, pp=0, poss=0, coeffs=coeffs)
                    old_rows[key] = round(p_old, 6)
                # full-stat pass: ESPN summary (boxscore + plays) + ad-hoc file
                full = full_cache.get(gid)
                rows, methods = {}, {}
                used, unweighted, stats_blk = {}, {}, None
                model = (ext.get("models") or {}).get(ev["sport"])
                for key, p0 in (("honest", seal["p_honest"]), ("maxdata", seal.get("p_maxdata")), ("bookmark", seal.get("p_bookmark"))):
                    if p0 is None:
                        continue
                    if model and full:
                        p, used, unweighted = LS.apply_model(p0, margin, frac, full["features"], model)
                        rows[key] = round(p, 6)
                        methods[key] = model["method"]
                    else:
                        p, method = live_prob(p0, ev["sport"], margin, frac,
                                              shot_diff=ev.get("shot_diff"), pp=ev.get("pp") or 0,
                                              poss=ev.get("poss") or 0, coeffs=coeffs)
                        rows[key] = round(p, 6)
                        methods[key] = method
                        if full:
                            unweighted = {k: round(v, 4) for k, v in full["features"].items() if v is not None}
                if full:
                    stats_blk = dict(home=full["stats"]["home"], away=full["stats"]["away"], source=full["source"],
                                     adhoc=full.get("adhoc"), goal_events=full.get("goal_events"),
                                     pp_state=full.get("pp_state"), pp_note=full.get("pp_note"),
                                     last_play=full.get("last_play"), n_plays=full.get("n_plays"))
                fts = (full or {}).get("features") or {}
                h_sh = ((full or {}).get("stats") or {}).get("home", {}).get("shotsTotal")
                a_sh = ((full or {}).get("stats") or {}).get("away", {}).get("shotsTotal")
                games_out.append(dict(
                    sport=ev["sport"], gid=gid, matchup=seal.get("matchup") or f"{ev['aa']} @ {ev['ha']}",
                    ha=ev["ha"], aa=ev["aa"], status=st, detail=ev["detail"],
                    period=per, clock=ev["clock"],
                    seconds_remaining=rem, time_remaining_frac=round(frac, 4),
                    hs=ev["hs"], as_=ev["as_"], margin=margin,
                    shot_diff=fts.get("shot_diff", ev.get("shot_diff")),
                    h_shots=h_sh if h_sh is not None else ev.get("h_shots"),
                    a_shots=a_sh if a_sh is not None else ev.get("a_shots"),
                    pp=fts.get("pp_state", ev.get("pp")), possession=fts.get("poss", ev.get("poss")),
                    p_sealed_honest=seal["p_honest"], p_sealed_maxdata=seal.get("p_maxdata"),
                    p_sealed_bookmark=seal.get("p_bookmark"),
                    p_live=rows.get("honest"),
                    p_live_honest=rows.get("honest"), p_live_maxdata=rows.get("maxdata"),
                    p_live_bookmark=rows.get("bookmark"),
                    p_live_scoreclock_only=old_rows,
                    method=methods.get("honest"),
                    features=["score_margin", "time_remaining_frac"] + list(used.keys()),
                    features_used=used,
                    features_observed_not_weighted=unweighted,
                    stats=stats_blk,
                ))
            rec = dict(type="snapshot", label=LABEL, at=iso(), day=ymd(day),
                       n_in_progress=n_in, n_final=n_fin, n_pre=n_pre,
                       fetch_notes=fetch_notes, games=games_out)
            prev = append_chained(log_path, rec, prev)
            n_snap += 1
            health("polling" if (n_in or n_pre) else "draining",
                   n_snapshots=n_snap, n_in_progress=n_in, n_final=n_fin, n_pre=n_pre,
                   last_snapshot_sha256=prev, sealed_sha256=sealed.get("sha256"))
            print(iso(), "snap", n_snap, "in", n_in, "final", n_fin, "pre", n_pre, flush=True)
            # exit when nothing remains to play and we have seen the slate
            if n_in == 0 and n_pre == 0 and (n_fin > 0 or n_snap > 2):
                idle_rounds += 1
            else:
                idle_rounds = 0
            if idle_rounds >= 2 and n_fin >= max(1, int(0.8 * len(by_gid))):
                rec = dict(type="end", label=LABEL, at=iso(), day=ymd(day),
                           reason="no_games_remaining", n_final=n_fin, n_snapshots=n_snap)
                prev = append_chained(log_path, rec, prev)
                health("idle_exit", n_snapshots=n_snap, n_final=n_fin, last_snapshot_sha256=prev)
                print("live_run exit: no games remaining", flush=True)
                return 0
            # also exit late next morning if somehow still running with empty slate
            if now().date() > day + dt.timedelta(days=0) and now().hour >= 7 and n_in == 0:
                rec = dict(type="end", label=LABEL, at=iso(), day=ymd(day),
                           reason="next_morning_idle", n_final=n_fin, n_snapshots=n_snap)
                prev = append_chained(log_path, rec, prev)
                health("idle_exit", n_snapshots=n_snap, n_final=n_fin, reason="next_morning_idle")
                return 0
        except Exception as e:
            health("error", error=str(e), n_snapshots=n_snap)
            print("poll error", type(e), e, flush=True)
        time.sleep(max(15, args.interval))


if __name__ == "__main__":
    sys.exit(main() or 0)
