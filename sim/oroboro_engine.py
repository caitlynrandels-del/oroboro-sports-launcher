#!/usr/bin/env python3
"""
Generic Oroboro game engine (glue) — SPECULATIVE MODELING ONLY.
Same mechanisms as sim/run_sim.py, generalised to any sport's scoring timeline:
  her ChunkGrid.locate (oroboro-skeletal/skeletal.py), her diffuse_step (oroboro-skeletal/diffusion.py),
  her Oasis gate (oroboro-redstone-unified/MAPPING.md), her Relay damper (oroboro-relay/oroboro-core.js),
  her OroboroNexus/Transcriber/Levy for bookkeeping.
The JS port in src/main.js (ENGINE section) mirrors this file exactly; parity is checked in-page and by tests/test_parity.js.
"""
import os, sys, math
import numpy as np
REPOS = os.environ.get("ORO_REPOS", "/workspace/oroboro-repos")
sys.dont_write_bytecode = True
sys.path.insert(0, f"{REPOS}/oroboro-skeletal")
from skeletal import ChunkGrid, OroboroNexus, OroboroTranscriber, OroboroLevy   # her code
from diffusion import diffuse_step, DIFF_A, DECAY_A                              # her code

OASIS_W = dict(N=0.30, T=0.25, C=0.25, R=0.20); COMMIT, BUFFER = 0.65, 0.325
RELAY = dict(alpha=0.35, gain=1.0, restLevy=10, pressureLimit=0.5)
NOVELTY = dict(opener=1.0, equalizer=0.9, go_ahead=1.0, extend=0.5, cut=0.6)
DEFAULTS = dict(D=DIFF_A, decay=DECAY_A, spm=3, commit=COMMIT, buffer=BUFFER, admit=0.5, sector=5, level="R1")

def classify(events):
    """events sorted by t, each with team 'A' (team of interest / east) or 'B', and value (points). Adds lead_before, type."""
    a = b = 0
    for i, e in enumerate(events):
        lb = a - b
        if e["team"] == "A": a += e["value"]
        else: b += e["value"]
        la = a - b
        if i == 0: typ = "opener"
        elif la == 0: typ = "equalizer"
        elif (lb <= 0 < la) or (lb >= 0 > la): typ = "go_ahead"
        elif abs(la) > abs(lb): typ = "extend"
        else: typ = "cut"
        e.update(lead_before=lb, type=typ, score_after=[a, b])
    return events

def oasis(events, spec):
    """S = .30N + .25T + .25C + .20R (her weights). T, C, R definitions are my glue (see spec)."""
    Treg, unit, k, win = spec["Treg"], spec["unit"], spec["res_k"], spec["res_window"]
    for e in events:
        N = NOVELTY[e["type"]]
        Tn = (1.0 / (1 + abs(e["lead_before"]) / unit)) * (0.5 + 0.5 * min(e["t"], Treg) / Treg)
        C = e["C"]
        near = sum(1 for o in events if o is not e and abs(o["t"] - e["t"]) <= win)
        R = min(1.0, near / (3.0 * k))
        S = OASIS_W["N"] * N + OASIS_W["T"] * Tn + OASIS_W["C"] * C + OASIS_W["R"] * R
        e.update(N=N, T_=Tn, R=R, S=S)
    return events

def gate(S, p): return "commit" if S >= p["commit"] else ("buffer" if S >= p["buffer"] else "recycle")

class Engine:
    def __init__(self, spec, params=None):
        self.spec = spec; self.p = dict(DEFAULTS, **(params or {}))
        self.grid = ChunkGrid(width=float(spec["W"]), length=float(spec["L"]), nx=spec["nx"], nz=spec["nz"])
        nx, nz = spec["nx"], spec["nz"]; xs = (np.arange(nx) + 0.5) * (spec["W"] / nx)
        w = np.tile((xs >= spec["W"] * 2.0 / 3.0).astype(float), (nz, 1)); self.wE = w / w.sum()
    def cell(self, e):
        _, ix, iz = self.grid.locate(e["x"], e["z"]); return ix, iz
    def run_field(self, events, t0=0, t1=None, init=None):
        s, p = self.spec, self.p; T = s["T"] if t1 is None else t1
        u = np.zeros((s["nz"], s["nx"])) if init is None else init.copy(); out = [u.copy()]
        for m in range(t0, T):
            for e in events:
                if m <= e["t"] < m + 1:
                    g = gate(e["S"], p)
                    if g != "recycle":
                        ix, iz = self.cell(e); u[iz, ix] += e["S"] * e["amp"] * (1.0 if g == "commit" else p["admit"])
            for _ in range(p["spm"]): u = diffuse_step(u, diff=p["D"], decay=p["decay"])
            out.append(u.copy())
        return np.array(out)
    def obs(self, F):
        n = self.spec["nx"] * self.spec["nz"]
        return dict(E=np.array([(f * self.wE).sum() for f in F]), ALL=np.array([0.5 * f.sum() / n for f in F]), TOTAL=np.array([f.sum() for f in F]))
    def reduce_state(self, u, level):
        if level == "R0": return u.copy()
        tot = u.sum(); r = np.zeros_like(u)
        if tot <= 0: return r
        nz, nx = u.shape
        if level == "R1":
            zz, xx = np.indices(u.shape); cx = int(round((u * xx).sum() / tot)); cz = int(round((u * zz).sum() / tot)); r[cz, cx] = tot; return r
        half = nx // 2; e, w = u[:, half:].sum(), u[:, :half].sum()
        r[:, half:] = e / (nz * (nx - half)); r[:, :half] = w / (nz * half); return r
    def reduced(self, events):
        T, sm = self.spec["T"], self.p["sector"]; carry = np.zeros((self.spec["nz"], self.spec["nx"])); pieces = []
        for i, a in enumerate(range(0, T, sm)):
            seg = self.run_field(events, a, min(a + sm, T), init=self.reduce_state(carry, self.p["level"])); carry = seg[-1]
            pieces.append(seg if i == 0 else seg[1:])
        return np.concatenate(pieces, axis=0)
    def damper(self, events):
        pr = 0.0; rows = []
        for m in range(self.spec["T"]):
            pulse = RELAY["restLevy"]
            for e in events:
                if m <= e["t"] < m + 1:
                    g = gate(e["S"], self.p); pulse += 10 if g == "commit" else (5 if g == "buffer" else 1)
            spike = max(0.0, (pulse - RELAY["restLevy"]) / max(1, RELAY["restLevy"]))
            pr = (1 - RELAY["alpha"]) * pr + RELAY["alpha"] * RELAY["gain"] * spike
            rows.append(dict(pressure=pr, limit=max(0.05, 0.2 - 0.15 * min(1.0, pr / RELAY["pressureLimit"]))))
        return rows
    def run(self, events, nexus=None):
        F = self.run_field(events); o = self.obs(F); RF = self.reduced(events); ro = self.obs(RF); dm = self.damper(events)
        d = np.abs(o["E"] - ro["E"]); wm = int(d.argmax()); worst = float(d[wm]); lim = dm[min(max(wm - 1, 0), self.spec["T"] - 1)]["limit"]
        pk = float(o["E"].max())
        if nexus is not None:
            nexus.metrics["isolations"] += len(range(0, self.spec["T"], self.p["sector"])); nexus.metrics["reconciliations"] += 1
        return dict(F=F, RF=RF, obs=o, robs=ro, damper=dm,
                    summary=dict(peakE=pk, peakE_min=int(o["E"].argmax()), peakALL=float(o["ALL"].max()), finalTOTAL=float(o["TOTAL"][-1]),
                                 worst=worst, worst_min=wm, limit=lim, coherent=bool(worst < lim), rel=worst / max(1e-12, pk),
                                 gates={g: sum(1 for e in events if gate(e["S"], self.p) == g) for g in ("commit", "buffer", "recycle")}))
