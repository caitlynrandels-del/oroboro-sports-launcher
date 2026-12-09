#!/usr/bin/env python3
"""Full-stat in-game features for the Oroboro live poller.

SPECULATIVE MODELING ONLY. Not betting or financial advice.

* Fetches the ESPN summary (boxscore team statistics + play-by-play) for each
  live game, for every sport in the slate (NHL, NBA, NCAAM).
* Merges optional ad-hoc stats from out/daily/<day>/adhoc.json (private, gitignored).
  The feed wins when it already has a stat; ad-hoc fills only what the feed lacks,
  unless an entry sets "override": true. Every value is tagged with its source.
* Fits feature weights walk-forward from real completed-game history only
  (never invented). A stat with too little history is reported as
  "observed, not yet weighted" and gets no weight.

z = logit(p_sealed) + b_margin * margin/sqrt(t+0.02) + sum_i b_i * x_i
"""
from __future__ import annotations
import json, math, os, glob, datetime as dt

LABEL = "SPECULATIVE MODELING ONLY. Not betting or financial advice."
MIN_GAMES_TO_WEIGHT = 60   # a stat needs this many completed games of history to get a weight

NHL_FEATS = ["shot_diff", "missed_diff", "blocked_diff", "hit_diff", "giveaway_diff",
             "takeaway_diff", "faceoff_diff", "pim_diff", "ppg_diff", "pp_state"]
BB_FEATS = ["fg_pct_diff", "three_pct_diff", "ft_pct_diff", "reb_diff", "tov_diff", "foul_diff", "poss"]
FEATS = {"nhl": NHL_FEATS, "nba": BB_FEATS, "ncaam": BB_FEATS}


def _f(x):
    try:
        if x is None or x == "":
            return None
        return float(x)
    except Exception:
        return None


def logit(p):
    p = min(max(float(p), 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def sig(z):
    z = max(-30, min(30, float(z)))
    return 1 / (1 + math.exp(-z))


def mmss(s):
    try:
        if ":" not in str(s):
            return int(float(s))
        mm, ss = str(s).split(":")[:2]
        return int(mm) * 60 + int(float(ss))
    except Exception:
        return None


# ----------------------------------------------------------------------------
# live: ESPN summary parsing
# ----------------------------------------------------------------------------
def _box_stats(summary):
    """{'home': {name: value}, 'away': {...}} from boxscore.teams[].statistics."""
    out = {"home": {}, "away": {}}
    for t in (summary.get("boxscore") or {}).get("teams") or []:
        side = t.get("homeAway")
        if side not in out:
            continue
        for s in t.get("statistics") or []:
            name = s.get("name")
            val = s.get("displayValue")
            if name and "-" in name and isinstance(val, str) and "-" in val:
                # e.g. fieldGoalsMade-fieldGoalsAttempted '31-82'
                a, b = name.split("-")
                m, att = val.split("-")[:2]
                out[side][a] = _f(m)
                out[side][b] = _f(att)
            elif name:
                out[side][name] = _f(val)
    return out


def _team_ids(summary):
    ids = {}
    try:
        for c in summary["header"]["competitions"][0]["competitors"]:
            ids[c["homeAway"]] = str(c["id"])
    except Exception:
        pass
    return ids


def parse_summary(sport, summary):
    """Return dict(stats=<home/away raw stats>, derived=<from plays>, goal_events=[...], note=...)."""
    box = _box_stats(summary)
    ids = _team_ids(summary)
    inv = {v: k for k, v in ids.items()}
    plays = summary.get("plays") or []
    derived = {"home": {}, "away": {}}
    events = []
    pp_state, pp_note = 0, None
    if sport == "nhl":
        miss = {"home": 0, "away": 0}
        for p in plays:
            ab = ((p.get("type") or {}).get("abbreviation") or "")
            side = inv.get(str((p.get("team") or {}).get("id")))
            if ab == "shot-missed" and side:
                miss[side] += 1
            if p.get("scoringPlay"):
                per = (p.get("period") or {}).get("number")
                events.append(dict(period=per, clock_elapsed=(p.get("clock") or {}).get("displayValue"),
                                   team=side, text=p.get("text"),
                                   home_score=p.get("homeScore"), away_score=p.get("awayScore"),
                                   strength=((p.get("strength") or {}).get("abbreviation"))))
        derived["home"]["missedShots"], derived["away"]["missedShots"] = miss["home"], miss["away"]
        for p in reversed(plays):
            side = inv.get(str((p.get("team") or {}).get("id")))
            st = ((p.get("strength") or {}).get("abbreviation"))
            if side and st:
                if st == "power-play":
                    pp_state = 1 if side == "home" else -1
                elif st == "short-handed":
                    pp_state = -1 if side == "home" else 1
                else:
                    pp_state = 0
                pp_note = f"last team play strength={st}"
                break
    else:
        # basketball: running tallies from the play-by-play (same definition as the training history);
        # ESPN box-score values are kept under box_<name> for display.
        try:
            import harvest_bb_history as HB
            c = HB.live_features(summary)
            for side in ("home", "away"):
                t = c[side]
                derived[side] = dict(fieldGoalsMade=t["fgm"], fieldGoalsAttempted=t["fga"],
                                     threePointFieldGoalsMade=t["m3"], threePointFieldGoalsAttempted=t["a3"],
                                     freeThrowsMade=t["ftm"], freeThrowsAttempted=t["fta"],
                                     totalRebounds=t["reb"], totalTurnovers=t["tov"], fouls=t["foul"])
                box[side] = {("box_" + k): v for k, v in box[side].items()}
        except Exception as e:
            pp_note = f"basketball tally failed: {e}"
    stats = {}
    for side in ("home", "away"):
        d = dict(box[side])
        d.update(derived[side])
        stats[side] = d
    # last play summary (for display)
    last = plays[-1] if plays else {}
    return dict(stats=stats, goal_events=events, pp_state=pp_state, pp_note=pp_note,
                n_plays=len(plays),
                last_play=dict(text=last.get("text"), period=(last.get("period") or {}).get("number"),
                               clock=(last.get("clock") or {}).get("displayValue")))


# ----------------------------------------------------------------------------
# ad-hoc override file
# ----------------------------------------------------------------------------
def load_adhoc(repo, day_hyphen):
    path = os.path.join(repo, "out", "daily", day_hyphen, "adhoc.json")
    if not os.path.exists(path):
        return {}
    try:
        d = json.load(open(path))
        return d if isinstance(d, dict) else {}
    except Exception as e:
        return {"_error": str(e)}


def merge_adhoc(parsed, adhoc_entry):
    """Merge ad-hoc stats into parsed['stats']. Returns (stats, source_map, adhoc_note)."""
    stats = {s: dict(parsed["stats"].get(s, {})) for s in ("home", "away")}
    src = {s: {k: "feed" for k, v in stats[s].items() if v is not None} for s in stats}
    note = None
    if adhoc_entry:
        override = bool(adhoc_entry.get("override"))
        # free-text source/note stay in the private adhoc.json; the (publishable) snapshot gets only asof + which fields
        note = dict(source="adhoc", asof=adhoc_entry.get("asof"), override=override)
        for side in ("home", "away"):
            for k, v in (adhoc_entry.get(side) or {}).items():
                v = _f(v)
                if v is None:
                    continue
                if stats[side].get(k) is None or override:
                    stats[side][k] = v
                    src[side][k] = "adhoc"
        if adhoc_entry.get("pp_state") is not None and parsed.get("pp_state") is None:
            pass
    return stats, src, note


# ----------------------------------------------------------------------------
# feature construction from merged stats
# ----------------------------------------------------------------------------
def _diff(h, a, k):
    x, y = h.get(k), a.get(k)
    if x is None or y is None:
        return None
    return x - y


def _pct(m, a):
    if m is None or a is None or a <= 0:
        return None
    return m / a


def features_from_stats(sport, stats, pp_state=None, poss=None):
    h, a = stats["home"], stats["away"]
    if sport == "nhl":
        f = dict(
            shot_diff=_diff(h, a, "shotsTotal"),
            missed_diff=_diff(h, a, "missedShots"),
            blocked_diff=_diff(h, a, "blockedShots"),
            hit_diff=_diff(h, a, "hits"),
            giveaway_diff=_diff(h, a, "giveaways"),
            takeaway_diff=_diff(h, a, "takeaways"),
            faceoff_diff=_diff(h, a, "faceoffsWon"),
            pim_diff=_diff(h, a, "penaltyMinutes"),
            ppg_diff=_diff(h, a, "powerPlayGoals"),
            pp_state=pp_state,
        )
        return f
    def pc(side, m, att, min_att):
        # same rule as the training history: neutral until both teams have enough attempts
        return None if (side.get(att) is None or side.get(att) < min_att) else side.get(m) / side.get(att)
    def d2(x, y):
        return None if x is None or y is None else x - y
    def gap(m, att, min_att):
        x, y = pc(h, m, att, min_att), pc(a, m, att, min_att)
        if h.get(att) is None or a.get(att) is None:
            return None
        return 0.0 if (x is None or y is None) else x - y
    return dict(
        fg_pct_diff=gap("fieldGoalsMade", "fieldGoalsAttempted", 10),
        three_pct_diff=gap("threePointFieldGoalsMade", "threePointFieldGoalsAttempted", 8),
        ft_pct_diff=gap("freeThrowsMade", "freeThrowsAttempted", 6),
        reb_diff=_diff(h, a, "totalRebounds"),
        tov_diff=_diff(h, a, "totalTurnovers"),
        foul_diff=_diff(h, a, "fouls"),
        poss=poss,
    )


def apply_model(p0, margin, t_frac, feats, model):
    """z = logit(p0) + b_margin*margin/sqrt(t+.02) + sum b_i x_i over weighted features.

    Returns (p, used{name: (value, weight, contribution_logit)}, unweighted_observed{name: value}).
    """
    z = logit(p0) + float(model["b_margin"]) * float(margin) / math.sqrt(float(t_frac) + 0.02)
    used, unweighted = {}, {}
    w = model.get("weights") or {}
    for k, v in feats.items():
        if v is None:
            continue
        if k in w:
            c = w[k] * v
            z += c
            used[k] = dict(value=round(v, 4), weight=round(w[k], 6), logit_contrib=round(c, 4))
        else:
            unweighted[k] = round(v, 4)
    return sig(z), used, unweighted


# ----------------------------------------------------------------------------
# training: NHL (NHL api play-by-play, real history in work-root/public_data/nhl/pbp)
# ----------------------------------------------------------------------------
def nhl_game_rows(d, step=120):
    """Snapshot rows for one completed NHL api-web play-by-play game (regulation only)."""
    rows = []
    plays = d.get("plays") or []
    ht, at = d.get("homeTeam") or {}, d.get("awayTeam") or {}
    hid, aid = ht.get("id"), at.get("id")
    hs_f, as_f = ht.get("score"), at.get("score")
    if len(plays) < 40 or hid is None or hs_f is None or as_f is None or hs_f == as_f:
        return rows
    if d.get("gameState") not in ("OFF", "FINAL"):
        return rows
    y = 1 if hs_f > as_f else 0
    date = (d.get("gameDate") or "").replace("-", "")
    c = dict(hs=0, as_=0, shot=0, miss=0, blk=0, hit=0, give=0, take=0, fo=0, pim=0, ppg=0)  # all home - away
    pp = 0
    next_snap = step
    def emit(frac):
        rows.append(dict(date=date, y=y, gid=d.get("id"), margin=c["hs"] - c["as_"],
                         frac=max(min(frac, 1.0), 0.0),
                         f=dict(shot_diff=c["shot"], missed_diff=c["miss"], blocked_diff=c["blk"],
                                hit_diff=c["hit"], giveaway_diff=c["give"], takeaway_diff=c["take"],
                                faceoff_diff=c["fo"], pim_diff=c["pim"], ppg_diff=c["ppg"], pp_state=pp)))
    for pl in plays:
        pd_ = pl.get("periodDescriptor") or {}
        per, ptype = pd_.get("number") or 1, pd_.get("periodType") or "REG"
        if ptype != "REG" or per > 3:
            break
        el = mmss(pl.get("timeInPeriod"))
        if el is None:
            continue
        t_el = (per - 1) * 1200 + el
        while next_snap <= t_el and next_snap < 3600:
            emit(1 - next_snap / 3600.0)
            next_snap += step
        typ = pl.get("typeDescKey") or ""
        det = pl.get("details") or {}
        own = det.get("eventOwnerTeamId")
        sgn = 1 if own == hid else (-1 if own == aid else 0)
        sit = str(pl.get("situationCode") or "")
        adv = 0
        if len(sit) == 4 and sit.isdigit():
            ag, ask, hsk, hg = [int(ch) for ch in sit]   # away goalie, away skaters, home skaters, home goalie
            if ag == 1 and hg == 1 and ask != hsk:
                adv = 1 if hsk > ask else -1
            pp = adv
        if typ == "goal":
            if sgn == 1: c["hs"] += 1
            elif sgn == -1: c["as_"] += 1
            c["shot"] += sgn
            if sgn != 0 and adv == sgn:
                c["ppg"] += sgn
            emit(1 - t_el / 3600.0)
        elif typ == "shot-on-goal": c["shot"] += sgn
        elif typ == "missed-shot": c["miss"] += sgn
        elif typ == "blocked-shot": c["blk"] -= sgn   # event owner = shooter; blocker is the other team
        elif typ == "hit": c["hit"] += sgn
        elif typ == "giveaway": c["give"] += sgn
        elif typ == "takeaway": c["take"] += sgn
        elif typ == "faceoff": c["fo"] += sgn
        elif typ == "penalty":
            c["pim"] += sgn * (det.get("duration") or 0)
    return rows


def nhl_history_rows(work_root, step=120):
    """Rows from the cached NHL play-by-play files plus any harvested rows (public_data/bb_hist/nhl_api.jsonl)."""
    pbp_dir = os.path.join(work_root, "public_data", "nhl", "pbp")
    rows, seen = [], set()
    games = 0
    for fn in sorted(os.listdir(pbp_dir)) if os.path.isdir(pbp_dir) else []:
        if not fn.endswith(".json"):
            continue
        try:
            d = json.load(open(os.path.join(pbp_dir, fn)))
        except Exception:
            continue
        r = nhl_game_rows(d, step)
        if r:
            rows += r
            seen.add(str(d.get("id")))
            games += 1
    extra = os.path.join(work_root, "public_data", "bb_hist", "nhl_api.jsonl")
    if os.path.exists(extra):
        for l in open(extra):
            if l.strip():
                r = json.loads(l)
                if str(r["gid"]) in seen:
                    continue
                rows.append(r)
    games = len({str(r["gid"]) for r in rows})
    return rows, games


def _design(rows, feats):
    import numpy as np
    X = np.array([[r["margin"] / math.sqrt(r["frac"] + 0.02)] + [float(r["f"][k]) for k in feats] for r in rows], float)
    y = np.array([r["y"] for r in rows], int)
    return X, y


def _fit(X, y, C):
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1.0
    lr = LogisticRegression(C=C, max_iter=2000)
    lr.fit((X - mu) / sd, y)
    coef = lr.coef_[0] / sd
    return coef, float(lr.intercept_[0] - (lr.coef_[0] * mu / sd).sum())


def _logloss(X, y, coef, b0):
    import numpy as np
    z = X @ coef + b0
    p = 1 / (1 + np.exp(-np.clip(z, -30, 30)))
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())


def fit_ext(rows, feats, today, label="nhl"):
    """Walk-forward ridge-logistic fit. Returns model dict (never invents values)."""
    import numpy as np
    rows = [r for r in rows if r["date"] < today]
    rows.sort(key=lambda r: (r["date"], str(r["gid"])))
    gids = []
    for r in rows:
        if not gids or gids[-1] != r["gid"]:
            gids.append(r["gid"])
    n_games = len(gids)
    if n_games < MIN_GAMES_TO_WEIGHT:
        return None
    gindex = {g: i for i, g in enumerate(gids)}
    gi = np.array([gindex[r["gid"]] for r in rows])
    # expanding-window walk-forward: first 50% of games = initial train, then blocks of 10 games
    start = max(MIN_GAMES_TO_WEIGHT, n_games // 2)
    blk = max(10, (n_games - start) // 12)   # ~12 walk-forward test blocks
    blocks = list(range(start, n_games, blk))
    def walk(fs, C):
        tot, n = 0.0, 0
        Xall, yall = _design(rows, fs)
        for b in blocks:
            tr, te = gi < b, (gi >= b) & (gi < b + blk)
            if te.sum() == 0:
                continue
            coef, b0 = _fit(Xall[tr], yall[tr], C)
            tot += _logloss(Xall[te], yall[te], coef, b0) * te.sum(); n += te.sum()
        return tot / n
    base = walk([], 1.0)
    cand = {C: walk(feats, C) for C in (0.003, 0.01, 0.03, 0.1, 0.3, 1.0)}
    bestC = min(cand, key=cand.get)
    full = cand[bestC]
    # per-feature walk-forward lift (drop-one) at bestC
    drop = {}
    for k in feats:
        drop[k] = walk([x for x in feats if x != k], bestC) - full   # positive => feature helped
    # Stage 2: keep only stats that showed out-of-sample lift (drop-one walk-forward logloss lift > 0);
    # the rest are "observed, not yet weighted" (no demonstrated lift on this history).
    keep = [k for k in feats if drop[k] > 0]
    cand2 = {C: walk(keep, C) for C in (0.01, 0.03, 0.1, 0.3, 1.0)} if keep else {}
    bestC2 = min(cand2, key=cand2.get) if cand2 else bestC
    full2 = cand2[bestC2] if cand2 else base
    X, y = _design(rows, keep)
    coef, b0 = _fit(X, y, bestC2)
    Xf, _ = _design(rows, feats)
    coef_all, _b = _fit(Xf, y, bestC)
    rng = np.random.default_rng(7)
    boots = []
    for _ in range(60):
        pick = rng.integers(0, n_games, n_games)
        idx = np.concatenate([np.where(gi == g)[0] for g in pick])
        cb, _ = _fit(X[idx], y[idx], bestC2)
        boots.append(cb)
    boots = np.array(boots)
    lo, hi = np.percentile(boots, 5, axis=0), np.percentile(boots, 95, axis=0)
    weights, detail = {}, {}
    for i, k in enumerate(keep):
        w = float(coef[i + 1])
        weights[k] = w
        detail[k] = dict(status="weighted", weight=round(w, 6), boot90_lo=round(float(lo[i + 1]), 6),
                         boot90_hi=round(float(hi[i + 1]), 6),
                         walkforward_logloss_lift_if_kept=round(drop[k], 6),
                         n_games_trained=n_games, n_snapshots=len(rows))
    for k in feats:
        if k not in weights:
            detail[k] = dict(status="observed_not_yet_weighted",
                             reason="no out-of-sample lift over score+clock in walk-forward on this history",
                             walkforward_logloss_lift_if_kept=round(drop[k], 6),
                             would_be_weight_if_forced=round(float(coef_all[feats.index(k) + 1]), 6),
                             n_games_trained=n_games, n_snapshots=len(rows))
    return dict(method="pbp_walkforward_ext", sport=label, b_margin=float(coef[0]),
                sd_equiv=round(1.0 / coef[0], 4) if coef[0] > 0 else None,
                intercept_ignored=round(b0, 5), ridge_C=bestC2,
                walkforward=dict(first_test_game_index=start, n_games=n_games,
                                 logloss_margin_only=round(base, 5),
                                 logloss_all_features=round(full, 5),
                                 logloss_selected_features=round(full2, 5),
                                 logloss_by_C_all=({str(k): round(v, 5) for k, v in cand.items()})),
                weights=weights, feature_detail=detail, n_games=n_games, n_snapshots=len(rows),
                trained_on_games_dated_before=today,
                note="Standardized ridge-logistic; intercept not applied so the sealed pre-game logit stays the intercept. "
                     "Weights learned from completed-game history only; stats with no out-of-sample lift are observed but unweighted. "
                     "Selection uses the same walk-forward, so out-of-sample numbers are slightly optimistic. " + LABEL)


# ----------------------------------------------------------------------------
# glue used by live_run.py
# ----------------------------------------------------------------------------
SUMMARY_PATH = {"nhl": "hockey/nhl", "nba": "basketball/nba", "ncaam": "basketball/mens-college-basketball"}


def live_full_stats(sport, gid, adhoc_entry, model, http_json, poss=None):
    url = f"https://site.api.espn.com/apis/site/v2/sports/{SUMMARY_PATH[sport]}/summary?event={gid}"
    summary, _ = http_json(url, timeout=25, retries=2)
    parsed = parse_summary(sport, summary)
    stats, src, note = merge_adhoc(parsed, adhoc_entry)
    pp_state = parsed.get("pp_state")
    if sport == "nhl" and adhoc_entry and adhoc_entry.get("pp_state") is not None and not parsed.get("pp_note"):
        pp_state = int(adhoc_entry["pp_state"])
    feats = features_from_stats(sport, stats, pp_state=pp_state, poss=poss)
    # which feature inputs came from adhoc
    adhoc_used = sorted({f"{s}.{k}" for s in src for k, v in src[s].items() if v == "adhoc"})
    return dict(stats=stats, features=feats, source=src, adhoc=dict(note, fields_used=adhoc_used) if note else None,
                goal_events=parsed["goal_events"], pp_state=pp_state, pp_note=parsed.get("pp_note"),
                last_play=parsed["last_play"], n_plays=parsed["n_plays"])


def build_ext_models(work_root, today):
    models, notes = {}, {}
    try:
        rows, ng = nhl_history_rows(work_root)
        m = fit_ext(rows, NHL_FEATS, today, "nhl")
        if m:
            models["nhl"] = m
        else:
            notes["nhl"] = f"only {ng} games of history; need {MIN_GAMES_TO_WEIGHT}"
    except Exception as e:
        notes["nhl"] = repr(e)
    for sp in ("nba", "ncaam"):
        try:
            m = fit_basketball(work_root, sp, today)
            if m:
                models[sp] = m
            else:
                notes[sp] = "not enough completed-game history to weight any stat"
        except Exception as e:
            notes[sp] = repr(e)
    return dict(label=LABEL, trained_on_games_dated_before=today, models=models, notes=notes)


def fit_basketball(work_root, sport, today):
    path = os.path.join(work_root, "public_data", "bb_hist", f"{sport}.jsonl")
    if not os.path.exists(path):
        return None
    rows = [json.loads(l) for l in open(path) if l.strip()]
    feats = [k for k in BB_FEATS if k != "poss"]   # possession has no history -> observed, not weighted
    m = fit_ext(rows, feats, today, sport)
    if m:
        m["history_source"] = "ESPN completed-game play-by-play rebuilt into running tallies (harvest_bb_history.py)"
    return m
