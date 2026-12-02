"""Online 'bins -> jars' learner — SPECULATIVE MODELING ONLY.
Sits on top of the sealed launcher probability (p_launcher). Strictly online/walk-forward: predictions for day D use only state built from outcomes of days < D.
 * BINS are created from data: quantile intervals of every continuous context feature (edges from past rows only), every categorical value,
   and all 2-way conjunctions of a feature subset (+ one 'ALL' calibration bin + team-id bins).
 * Every bin keeps decayed evidence about the residual (y - p_final): sr=sum(y-p), sv=sum p(1-p), half-life 250 days; plus split-half (odd/even game) sums.
 * PROMOTION to JAR: n>=80, |z|=|sr|/sqrt(sv)>=3.5, same sign with |z|>=1.5 in both split halves, |sr/sv|>=0.05.
 * JAR effect (logit units) = posterior mean sr_loo/(sv_loo+30) using leave-one-out residuals (residual of the prediction without this jar), clipped +-0.6; total adjustment clipped +-1.
 * RETIRE (weak jars decay): after >=100 games, decayed |z_loo|<1.0, or z_loo has opposite sign with |z|>2. MERGE: adjacent same-feature interval jars with same sign and similar effect.
 * Prune stale candidate bins (n_eff<3, age>400d)."""
import math, json, collections, itertools, datetime as dt
import numpy as np
HL = 250.0; Z_PROMO = 3.5; N_PROMO = 80; HALF_Z = 1.5; MIN_EFF = 0.05; KAPPA = 30.0; WCLIP = 0.6; ACLIP = 1.0; MAXJ = 60
CONT = ["pb", "msig", "gap", "ptot", "form", "h2h", "rest_d", "rest_h", "rest_a", "hsplit", "sday", "gp_h", "gp_a", "strk_h", "strk_a"]
CAT = ["dow", "hrb", "neutral", "favhome", "season", "known"]
PAIRF = ["pb", "msig", "gap", "ptot", "form", "rest_d", "rest_h", "rest_a", "hsplit", "sday", "strk_h", "strk_a", "dow", "neutral", "favhome"]
EDGE_REFRESH = {"20250101", "20251101", "20261101"}
def lg(p): return math.log(p / (1 - p))
def sg(x): return 1 / (1 + math.exp(-x))
def fmt_cond(c):
    f, a, b = c
    if a == "c": return f"{f}={b}"
    lo = "-inf" if a == -math.inf else f"{a:.3g}"; hi = "+inf" if b == math.inf else f"{b:.3g}"
    return f"{f}∈[{lo},{hi})"
def fmt_key(k): return " & ".join(fmt_cond(c) for c in k)
def holds(c, x):
    f, a, b = c; v = x[f]
    return v == b if a == "c" else (a <= v < b)
class Stat:
    __slots__ = ("n", "ne", "sr", "sv", "so", "vo", "se", "ve", "last", "born", "par", "bits")
    def __init__(s, day): s.n = 0; s.ne = 0.0; s.sr = s.sv = s.so = s.vo = s.se = s.ve = 0.0; s.last = day; s.born = day; s.par = 0; s.bits = 0
    def decay(s, day):
        if day > s.last:
            f = 0.5 ** ((day - s.last) / HL); s.ne *= f; s.sr *= f; s.sv *= f; s.so *= f; s.vo *= f; s.se *= f; s.ve *= f; s.last = day
    def add(s, r, v, day, gi):
        s.bits |= (1 << gi); s.decay(day); s.n += 1; s.ne += 1; s.sr += r; s.sv += v; s.par ^= 1
        if s.par: s.so += r; s.vo += v
        else: s.se += r; s.ve += v
class Jar:
    def __init__(s, jid, conds, day, st, name):
        s.id = jid; s.conds = conds; s.born = day; s.w = 0.0; s.loo = Stat(day); s.n_since = 0; s.name = name
        s.loo.sr, s.loo.sv, s.loo.ne = st.sr, st.sv, st.ne; s.bits = st.bits; s.n0 = st.n; s.merged_from = []
    def match(s, x): return all(holds(c, x) for c in s.conds)
    def set_w(s):
        s.w = max(-WCLIP, min(WCLIP, s.loo.sr / (s.loo.sv + KAPPA)))
class Learner:
    def __init__(s, sport):
        s.sport = sport; s.edges = {f: [] for f in CONT}; s.cands = {}; s.jars = {}; s.events = []; s.jid = 0; s.hist = {f: [] for f in CONT}; s.ivs = {f: [] for f in CONT}
        s.snap = {}; s.gi = 0
    def log(s, day, kind, **kw): s.events.append(dict(day=day, sport=s.sport, event=kind, **kw))
    def refresh_edges(s, day, dstr):
        made = 0
        for f in CONT:
            v = np.array(s.hist[f])
            if len(v) < 300: continue
            q = sorted({float(f"{x:.3g}") for x in np.quantile(v, [.2, .4, .6, .8])}); iqr = max(1e-9, float(np.quantile(v, .75) - np.quantile(v, .25)))
            pts = [-math.inf] + q + [math.inf]
            for a, b in zip(pts[:-1], pts[1:]):
                if any(abs((a if a > -math.inf else -1e9) - (c if c > -math.inf else -1e9)) <= 0.1 * iqr and abs((b if b < math.inf else 1e9) - (d if d < math.inf else 1e9)) <= 0.1 * iqr for c, d in s.ivs[f]): continue
                s.ivs[f].append((a, b)); made += 1
        s.log(day, "bins_created", date=dstr, new_intervals=made, total_intervals=sum(len(v) for v in s.ivs.values()))
    def active_conds(s, x):
        """per-feature list of conditions that this game falls into"""
        out = {}
        for f in CONT:
            out[f] = [(f, a, b) for a, b in s.ivs[f] if a <= x[f] < b]
        for f in CAT: out[f] = [(f, "c", x[f])]
        return out
    def adjust(s, x):
        used = [j for j in s.jars.values() if j.match(x)]
        a = sum(j.w for j in used); return max(-ACLIP, min(ACLIP, a)), used
    def predict(s, pbase, x):
        a, used = s.adjust(x); p = sg(lg(pbase) + a); return min(max(p, 0.01), 0.99), a, used
    def update_day(s, day, dstr, items):
        """items: (x, pbase, y). Called AFTER the day's predictions were sealed."""
        touched = {}
        for x, pbase, y in items:
            gi = s.gi; s.gi += 1
            a, used = s.adjust(x); p = min(max(sg(lg(pbase) + a), 0.01), 0.99); r = y - p; v = p * (1 - p)
            for j in used:
                pl = min(max(sg(lg(p) - j.w), 0.01), 0.99); j.loo.add(y - pl, pl * (1 - pl), day, gi); j.n_since += 1; j.bits |= (1 << gi)
            ac = s.active_conds(x); keys = [()]  # ALL bin
            for f in CONT + CAT:
                for c in ac[f]: keys.append((c,))
            for f in ("th", "ta"): keys.append(((f, "c", x[f]),))
            pf = [f for f in PAIRF]
            for f1, f2 in itertools.combinations(pf, 2):
                for c1 in ac[f1]:
                    for c2 in ac[f2]: keys.append((c1, c2))
            for k in keys:
                st = s.cands.get(k)
                if st is None: st = s.cands[k] = Stat(day)
                st.add(r, v, day, gi); touched[k] = 1
            for f in CONT: s.hist[f].append(x[f])
        # promotion: one per day (highest |z|), skipped if >80% overlap with an existing jar's games
        jar_keys = {j.conds for j in s.jars.values()}; elig = []
        for k in touched:
            st = s.cands[k]; st.decay(day)
            if st.n < N_PROMO or k in jar_keys or len(s.jars) >= MAXJ or st.sv <= 0: continue
            z = st.sr / math.sqrt(st.sv); zo = st.so / math.sqrt(st.vo) if st.vo > 0 else 0; ze = st.se / math.sqrt(st.ve) if st.ve > 0 else 0
            if abs(z) >= Z_PROMO and zo * z > 0 and ze * z > 0 and abs(zo) >= HALF_Z and abs(ze) >= HALF_Z and abs(st.sr / st.sv) >= MIN_EFF: elig.append((abs(z), k, z))
        elig.sort(key=lambda t: (-t[0], repr(t[1]))); skipped = 0
        for _, k, z in elig:
            st = s.cands[k]; red = False
            for j in s.jars.values():
                inter = (st.bits & j.bits).bit_count(); uni = (st.bits | j.bits).bit_count()
                if uni and inter / uni > 0.8: red = True; break
            if red: skipped += 1; continue
            s.jid += 1; j = Jar(s.jid, k, day, st, fmt_key(k) if k else "ALL games (calibration)"); j.set_w(); s.jars[j.id] = j
            s.log(day, "promoted", date=dstr, jar=j.id, definition=j.name, n=st.n, z=round(z, 2), effect_logit=round(j.w, 4), skipped_redundant=skipped); break
        # update weights, retire, merge
        for jid in list(s.jars):
            j = s.jars[jid]; j.loo.decay(day); j.set_w()
            zl = j.loo.sr / math.sqrt(j.loo.sv) if j.loo.sv > 0 else 0
            if j.n_since >= 100 and (abs(zl) < 1.0 or (zl * j.w < 0 and abs(zl) > 2)):
                s.log(day, "retired", date=dstr, jar=j.id, definition=j.name, n=j.n_since, z_loo=round(zl, 2)); del s.jars[jid]
        s.merge(day, dstr)
        if dstr[4:6] != s.snap.get("m") and dstr[6:] <= "07":
            pass
    def merge(s, day, dstr):
        single = [j for j in s.jars.values() if len(j.conds) == 1 and j.conds[0][1] != "c"]
        byf = collections.defaultdict(list)
        for j in single: byf[j.conds[0][0]].append(j)
        for f, js in byf.items():
            js.sort(key=lambda j: j.conds[0][1]); i = 0
            while i < len(js) - 1:
                A, B = js[i], js[i + 1]
                if A.id in s.jars and B.id in s.jars and abs(A.conds[0][2] - B.conds[0][1]) < 1e-9 and A.w * B.w > 0:
                    se = math.sqrt(1 / (A.loo.sv + KAPPA) + 1 / (B.loo.sv + KAPPA))
                    if abs(A.w - B.w) < se:
                        s.jid += 1; st = Stat(day); st.bits = A.bits | B.bits; st.sr = A.loo.sr + B.loo.sr; st.sv = A.loo.sv + B.loo.sv; st.ne = A.loo.ne + B.loo.ne; st.n = A.n0 + B.n0
                        key = ((f, A.conds[0][1], B.conds[0][2]),); M = Jar(s.jid, key, day, st, fmt_key(key)); M.set_w(); M.n_since = A.n_since + B.n_since; M.merged_from = [A.id, B.id]
                        del s.jars[A.id]; del s.jars[B.id]; s.jars[M.id] = M; js[i + 1] = M
                        s.log(day, "merged", date=dstr, jar=M.id, from_jars=[A.id, B.id], definition=M.name, effect_logit=round(M.w, 4))
                i += 1
    def prune(s, day, dstr):
        jk = {j.conds for j in s.jars.values()}; dead = []
        for k, st in s.cands.items():
            st.decay(day)
            if st.ne < 3 and day - st.born > 400 and k not in jk: dead.append(k)
        for k in dead: del s.cands[k]
        if dead: s.log(day, "bins_pruned", date=dstr, pruned=len(dead), remaining=len(s.cands))
    def jar_table(s):
        return sorted([dict(jar=j.id, definition=j.name, born=j.born, games_since_promotion=j.n_since, games_at_promotion=j.n0, effect_logit=round(j.w, 4),
                            effect_pp_at_50pct=round((sg(j.w) - 0.5) * 100, 2), merged_from=j.merged_from) for j in s.jars.values()], key=lambda r: -abs(r["effect_logit"]))
