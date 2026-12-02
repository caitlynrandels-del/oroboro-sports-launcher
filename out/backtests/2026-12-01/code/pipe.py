"""Retrodiction pipeline — SPECULATIVE MODELING ONLY. All features causal (strictly earlier days)."""
import sys, math, bisect, numpy as np, datetime as dt, scipy.sparse as sp
from collections import defaultdict, deque
sys.path.insert(0, "/workspace/oroboro-sports/sim")
from oroboro_engine import OASIS_W, DEFAULTS, NOVELTY, gate        # her engine constants (imported)
from math import erf, sqrt
def dord(s): return dt.date(int(s[:4]), int(s[4:6]), int(s[6:])).toordinal()
class Data:
    def __init__(s, games):
        s.g = games; s.n = len(games)
        teams = sorted({g["home"] for g in games} | {g["away"] for g in games}); s.ix = {t: i for i, t in enumerate(teams)}; s.T = len(teams)
        s.hi = np.array([s.ix[g["home"]] for g in games]); s.ai = np.array([s.ix[g["away"]] for g in games])
        s.neu = np.array([g["neutral"] for g in games], float); s.d = np.array([dord(g["day"]) for g in games])
        s.m = np.array([g["hs"] - g["as_"] for g in games], float); s.tot = np.array([g["hs"] + g["as_"] for g in games], float)
        s.year = np.array([g["year"] for g in games]); s.sal = s.salience()
    def salience(s):
        """Oasis salience per game: S=.30N+.25T+.25C+.20R (her weights/gate; N/T/C/R definitions = adapter glue, causal: only the team's earlier games).
        N by result-type via her NOVELTY map; T=1/(1+|W-L|/3)*(0.5+0.5*min(i,20)/20); C=1.0 road result/0.5 home; R=min(1,(#team games in prior 5 days)/3).
        game weight = mean of both teams' S -> gate: commit 1.0 | buffer admit(0.5) | recycle 0.25."""
        per = defaultdict(list)
        for k in range(s.n):
            per[(s.hi[k], s.year[k])].append((k, "H")); per[(s.ai[k], s.year[k])].append((k, "A"))
        S = {}; Sv = np.zeros((s.n, 2))
        for key, lst in per.items():
            lst.sort(key=lambda x: (s.d[x[0]], x[0])); wl = 0; prev = None; prevm = 0; dq = deque()
            for i, (k, side) in enumerate(lst):
                m = s.m[k] * (1 if side == "H" else -1); res = 1 if m > 0 else -1
                typ = "opener" if prev is None else ("go_ahead" if res != prev else ("extend" if abs(m) > abs(prevm) else "cut"))
                while dq and s.d[k] - dq[0] > 5: dq.popleft()
                N = NOVELTY[typ]; Tn = (1 / (1 + abs(wl) / 3.0)) * (0.5 + 0.5 * min(i, 20) / 20); C = 1.0 if side == "A" else 0.5; R = min(1.0, len(dq) / 3.0)
                Sv[k, 0 if side == "H" else 1] = OASIS_W["N"] * N + OASIS_W["T"] * Tn + OASIS_W["C"] * C + OASIS_W["R"] * R
                dq.append(s.d[k]); wl += res; prev = res; prevm = m
        sc = Sv.mean(axis=1); gt = [gate(x, DEFAULTS) for x in sc]
        s.gates = gt
        return np.array([1.0 if x == "commit" else (DEFAULTS["admit"] if x == "buffer" else 0.25) for x in gt])
    def fit(s, D, lam, hl, oro=True, minyear=None):
        msk = s.d < D
        if minyear: msk &= s.year >= minyear
        idx = np.where(msk)[0]; n = s.T; r = len(idx)
        w = (s.sal[idx] if oro else np.ones(r)) * (0.5 ** ((D - s.d[idx]) / hl) if hl else np.ones(r))
        rows = np.arange(r)
        X = sp.csr_matrix((np.concatenate([np.ones(r), -np.ones(r), 1 - s.neu[idx]]), (np.concatenate([rows, rows, rows]), np.concatenate([s.hi[idx], s.ai[idx], np.full(r, n)]))), shape=(r, n + 1))
        W = sp.diags(w); A = (X.T @ W @ X).toarray(); A[np.arange(n), np.arange(n)] += lam
        beta = np.linalg.solve(A + 1e-9 * np.eye(n + 1), X.T @ (w * s.m[idx])); res = s.m[idx] - X @ beta
        sigma = math.sqrt((w * res ** 2).sum() / w.sum())
        Z = sp.csr_matrix((np.concatenate([np.ones(r), np.ones(r)]), (np.concatenate([rows, rows]), np.concatenate([s.hi[idx], s.ai[idx]]))), shape=(r, n))
        mu = (w * s.tot[idx]).sum() / w.sum(); B = (Z.T @ W @ Z).toarray() + lam * np.eye(n)
        gam = np.linalg.solve(B, Z.T @ (w * (s.tot[idx] - mu)))
        seen = np.zeros(n, bool); seen[s.hi[idx]] = True; seen[s.ai[idx]] = True
        return dict(r=beta[:n], hfa=beta[n], sigma=sigma, mu=mu, gam=gam, seen=seen, ntrain=r)
    def pred(s, M, ks):
        ks = np.asarray(ks); m = M["r"][s.hi[ks]] - M["r"][s.ai[ks]] + M["hfa"] * (1 - s.neu[ks])
        tot = M["mu"] + M["gam"][s.hi[ks]] + M["gam"][s.ai[ks]]
        p = 0.5 * (1 + np.vectorize(erf)(m / (M["sigma"] * sqrt(2))))
        return dict(m=m, tot=tot, p=np.clip(p, .01, .99), sig=M["sigma"], known=M["seen"][s.hi[ks]] & M["seen"][s.ai[ks]])
    def features(s, rest_cap=5):
        """Causal extra features per game (processed by day; state updated after the day's games are featurized)."""
        F = np.zeros((s.n, 6)); hist = defaultdict(list); h2h = defaultdict(list)  # hist[t] = [(day, margin_for_t, home?)]
        order = sorted(range(s.n), key=lambda k: (s.d[k], k)); i = 0
        while i < len(order):
            j = i
            while j < len(order) and s.d[order[j]] == s.d[order[i]]: j += 1
            day = s.d[order[i]]
            for k in order[i:j]:
                h, a = s.hi[k], s.ai[k]; hh, ha = hist[h], hist[a]
                rest_h = min(rest_cap, day - hh[-1][0]) if hh else rest_cap; rest_a = min(rest_cap, day - ha[-1][0]) if ha else rest_cap
                def form(l): x = [t[1] for t in l[-10:]]; return sum(x) / (len(x) + 3) if x else 0.0   # shrunk mean margin last 10
                def split(l):
                    rec = [t for t in l if day - t[0] <= 400]; H = [t[1] for t in rec if t[2]]; A = [t[1] for t in rec if not t[2]]
                    if not H or not A: return 0.0
                    return 0.5 * (sum(H) / len(H) - sum(A) / len(A)) * (min(len(H), len(A)) / (min(len(H), len(A)) + 8))
                key = (min(h, a), max(h, a)); mt = [(dd, mm if hm == h else -mm) for dd, mm, hm in h2h[key] if day - dd <= 1100]
                h2 = sum(x[1] for x in mt) / (len(mt) + 3) if mt else 0.0
                F[k] = [form(hh) - form(ha), h2, rest_h - rest_a, float(rest_h <= 1) - float(rest_a <= 1), split(hh) + split(ha), (len(mt))]
            for k in order[i:j]:
                h, a = s.hi[k], s.ai[k]; hist[h].append((day, s.m[k], True)); hist[a].append((day, -s.m[k], False)); h2h[(min(h, a), max(h, a))].append((day, s.m[k], h))
            i = j
        return F
