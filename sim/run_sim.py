#!/usr/bin/env python3
"""
Oroboro Sports Launcher - first NHL run (SPECULATIVE MODELING ONLY).

Glue only. The mechanisms are Caitlyn Randels' own, imported from her cloned repos:
  oroboro-skeletal/skeletal.py   OroboroNexus, OroboroTranscriber, OroboroLevy, ChunkGrid
  oroboro-skeletal/diffusion.py  diffuse_step (her SignalField stencil, D=0.15, decay=0.02)
  oroboro-relay/oroboro-core.js  damped pressure + coherence limit (constants re-expressed here)
  oroboro-redstone-unified/MAPPING.md  Oasis salience S=.30N+.25T+.25C+.20R, commit>=0.65, buffer>=0.325
Data: data/nhl_repo_extract.json (transcribed from her repos; see sources inside).

Stages (her framework): Isolate -> Reduce -> Process -> Delta Reconcile -> Recombine.
Parameters I chose (NOT from her repos) are listed in PARAMS_MINE and flagged in the output.
"""
import json, math, os, sys, csv, copy
import numpy as np

REPOS = os.environ.get("ORO_REPOS", "/workspace/oroboro-repos")
sys.dont_write_bytecode = True
sys.path.insert(0, f"{REPOS}/oroboro-skeletal")
from skeletal import OroboroNexus, OroboroTranscriber, OroboroLevy, ChunkGrid   # her code
from diffusion import diffuse_step, DIFF_A, DECAY_A                              # her code

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = json.load(open(f"{ROOT}/data/nhl_repo_extract.json"))
GAME = DATA["games"][0]

# ---- her constants -------------------------------------------------------
OASIS_W = dict(N=0.30, T=0.25, C=0.25, R=0.20)       # MAPPING.md L42
COMMIT, BUFFER = 0.65, 0.325                         # MAPPING.md L42
RELAY = dict(alpha=0.35, gain=1.0, restLevy=10, pressureLimit=0.5)   # oroboro-core.js L157
LEVY_CRITICAL = 10                                   # oroboro-core.js Levy: critical=10, else 1
AVALANCHE_WEIGHT = GAME["oroboro_os_record"]["weight"]  # 8

# ---- parameters I chose (glue; flagged) ---------------------------------
PARAMS_MINE = dict(
    grid_nx=12, grid_nz=5,                 # ~16-unit cells on the 200x85 domain (her doc says 16x16 slime chunks)
    steps_per_game_minute=3,               # diffusion sub-steps per game minute (her D, decay unchanged)
    game_minutes=60,
    novelty_by_type=dict(opener=1.0, equalizer=0.9, go_ahead=1.0, extend=0.5, cut=0.6),
    tension="(1/(1+|lead_before|)) * (0.5 + 0.5*t/60)",
    coherence="1.0 if goal is at the east end (Sec 140 view cone) else 0.5",
    resonance="min(1, goals_within_5_game_min_of_this_goal / 3)",
    net_x=(11.0, 189.0), net_z=42.5,       # placeholder net positions (east end = x 189)
    seat_cone_S140="east third of mesh (x>=133), weight 1.0",
    seat_cone_S342="whole mesh, uniform weight, reported x0.5 (broader/lower per her doc)",
    wall_to_game="linear map of wall-clock window midpoint inside the official period window; Kadri exact 2:45",
    impulse="amplitude = Oasis salience S x admit, injected at the net cell",
    buffer_admit=0.5,                      # commit admits 1.0*S, buffer admits 0.5*S (held), recycle 0
    sector_minutes=5,                      # Isolate: twelve 5-game-minute sectors
)

grid = ChunkGrid(width=200.0, length=85.0, nx=PARAMS_MINE["grid_nx"], nz=PARAMS_MINE["grid_nz"])
NX, NZ = grid.nx, grid.nz
T = PARAMS_MINE["game_minutes"]
SPM = PARAMS_MINE["steps_per_game_minute"]

def hm(s):  # "6:20" or "6:20 PM" -> minutes
    s = s.replace("PM", "").strip(); h, m = s.split(":"); return int(h) * 60 + int(m)

def window_mid(w): return (hm(w[0]) + hm(w[1])) / 2.0

# -------------------------------------------------------------------------
# 0. Event table: game minute of each goal (estimated) and ice end
# -------------------------------------------------------------------------
PW = GAME["official_period_windows_PT"]
def game_minute(g):
    p = g["period"]; start, end = PW[f"P{p}"]
    s, e = hm(start), hm(end)
    if "exact_period_elapsed" in g:
        mm, ss = g["exact_period_elapsed"].split(":"); return 20 * (p - 1) + int(mm) + int(ss) / 60.0, 0.0
    mid = window_mid(g["wall_window_PT"])
    frac = (mid - s) / (e - s)
    half = (hm(g["wall_window_PT"][1]) - hm(g["wall_window_PT"][0])) / 2.0
    return 20 * (p - 1) + 20 * frac, 20 * half / (e - s)

def avs_attack_east(period): return period in (1, 3)   # Seating doc: Avs shoot toward east end in 1st & 3rd; P2 inferred opposite

def build_events():
    ev = []; prev = (0, 0)
    for g in GAME["goals"]:
        t, unc = game_minute(g)
        col_after, njd_after = g["score_after"][0], g["score_after"][1]
        lead_before = prev[0] - prev[1]
        if g["team"] == "COL":
            lead_after = col_after - njd_after
            end = "east" if avs_attack_east(g["period"]) else "west"
        else:
            lead_after = col_after - njd_after
            end = "west" if avs_attack_east(g["period"]) else "east"   # NJD scores at the end Avs defend
        if g["n"] == 1: typ = "opener"
        elif lead_after == 0: typ = "equalizer"
        elif (lead_before <= 0 < lead_after) or (lead_before >= 0 > lead_after): typ = "go_ahead"
        elif abs(lead_after) > abs(lead_before): typ = "extend"
        else: typ = "cut"
        ev.append(dict(n=g["n"], team=g["team"], scorer=g["scorer"], period=g["period"], t=round(t, 3), t_unc=round(unc, 2),
                       end=end, type=typ, lead_before=lead_before, score_after=g["score_after"], note=g["note"],
                       soundtrack_estimate=g["soundtrack_estimate"]))
        prev = (col_after, njd_after)
    return ev

def oasis(events):
    out = []
    for e in events:
        N = PARAMS_MINE["novelty_by_type"][e["type"]]
        Tn = (1.0 / (1 + abs(e["lead_before"]))) * (0.5 + 0.5 * e["t"] / 60.0)
        C = 1.0 if e["end"] == "east" else 0.5
        near = sum(1 for o in events if o is not e and abs(o["t"] - e["t"]) <= 5.0)
        R = min(1.0, near / 3.0)
        S = OASIS_W["N"] * N + OASIS_W["T"] * Tn + OASIS_W["C"] * C + OASIS_W["R"] * R
        gate = "commit" if S >= COMMIT else ("buffer" if S >= BUFFER else "recycle")
        out.append(dict(e, N=N, T_=Tn, C=C, R=R, S=S, gate=gate))
    return out

def net_cell(end):
    x = PARAMS_MINE["net_x"][1] if end == "east" else PARAMS_MINE["net_x"][0]
    _, ix, iz = grid.locate(x, PARAMS_MINE["net_z"]); return ix, iz

# -------------------------------------------------------------------------
# Field model (Process): 2-D spatial mesh per game minute, her diffuse stencil
# -------------------------------------------------------------------------
def run_field(events, t0=0, t1=T, init=None, diff=DIFF_A, decay=DECAY_A, spm=SPM, gate_min=COMMIT):
    """Return (fields[t] after minute t..., ) fields has shape (t1-t0+1, NZ, NX): fields[0]=init, fields[k]=end of minute t0+k."""
    u = np.zeros((NZ, NX)) if init is None else init.copy()
    fields = [u.copy()]
    for m in range(t0, t1):
        for e in events:
            if m <= e["t"] < m + 1 and e["gate"] != "recycle":
                ix, iz = net_cell(e["end"]); u[iz, ix] += e["S"] * (1.0 if e["gate"] == "commit" else PARAMS_MINE["buffer_admit"])
        for _ in range(spm):
            u = diffuse_step(u, diff=diff, decay=decay)
        fields.append(u.copy())
    return np.array(fields)

xs = (np.arange(NX) + 0.5) * (200.0 / NX)
W140 = np.tile((xs >= 133.0).astype(float), (NZ, 1)); W140 /= W140.sum()
W342 = np.ones((NZ, NX)) / (NZ * NX)

def observables(fields):
    return dict(
        S140=np.array([(f * W140).sum() for f in fields]),
        S342=np.array([0.5 * (f * W342).sum() for f in fields]),
        TOTAL=np.array([f.sum() for f in fields]),
    )

def reduce_state(u, level):
    """State reduction (her getIndependentState idea): what a sector is allowed to carry in from its peer.
    R0 full field | R1 total mass + centroid cell (point mass) | R2 east-half / west-half mass only (spread flat on each half)."""
    if level == "R0": return u.copy()
    tot = u.sum()
    if tot <= 0: return np.zeros_like(u)
    if level == "R1":
        zz, xx = np.indices(u.shape)
        cx = int(round((u * xx).sum() / tot)); cz = int(round((u * zz).sum() / tot))
        r = np.zeros_like(u); r[cz, cx] = tot; return r
    if level == "R2":
        half = NX // 2
        r = np.zeros_like(u)
        e, w = u[:, half:].sum(), u[:, :half].sum()
        r[:, half:] = e / (NZ * (NX - half)); r[:, :half] = w / (NZ * half); return r
    raise ValueError(level)

def damper(events):
    """her damped pressure + coherence limit (oroboro-core.js L157-188), one tick per game minute."""
    p = 0.0; rows = []
    for m in range(T):
        pulse = RELAY["restLevy"]
        for e in events:
            if m <= e["t"] < m + 1:
                pulse += LEVY_CRITICAL if e["gate"] == "commit" else (5 if e["gate"] == "buffer" else 1)
        spike = max(0.0, (pulse - RELAY["restLevy"]) / max(1, RELAY["restLevy"]))
        p = (1 - RELAY["alpha"]) * p + RELAY["alpha"] * RELAY["gain"] * spike
        limit = max(0.05, 0.2 - 0.15 * min(1.0, p / RELAY["pressureLimit"]))
        rows.append(dict(minute=m + 1, pulse=pulse, pressure=p, coherence_limit=limit))
    return rows

# -------------------------------------------------------------------------
def pipeline(events, level, label="baseline", nexus=None, transcriber=None, levy=None):
    """Isolate -> Reduce -> Process -> Delta Reconcile -> Recombine for one reduction level."""
    # 1 ISOLATE: twelve 5-game-minute sectors (period boundaries at 20 and 40 are sector boundaries)
    sm = PARAMS_MINE["sector_minutes"]; sectors = [(a, a + sm) for a in range(0, T, sm)]
    # whole-system reference (the baseline the recombined result must match)
    whole = run_field(events)
    # 2-3 REDUCE + PROCESS each sector independently, carrying only the reduced state of its predecessor
    pieces = []; carry = np.zeros((NZ, NX))
    for si, (a, b) in enumerate(sectors):
        sid = f"sector-{si+1}-min{a}-{b}"
        if nexus is not None:
            nexus.register(sid, dict(joint_count=int(sum(1 for e in events if a <= e["t"] < b)), centroid=None, isolated=False))
            nexus.metrics["isolations"] += 1
        seg = run_field(events, a, b, init=reduce_state(carry, level))
        if nexus is not None: nexus.metrics["deltas"] += 1
        # the carry that the next sector receives is the *true* end state of this sector, reduced by `level`
        carry = seg[-1]
        pieces.append(seg if si == 0 else seg[1:])
    recombined = np.concatenate(pieces, axis=0)
    # 4 DELTA RECONCILE
    ow, orc = observables(whole), observables(recombined)
    d = {k: np.abs(ow[k] - orc[k]) for k in ow}
    rel = {k: float(d[k].max() / max(1e-12, ow[k].max())) for k in ow}
    out = dict(label=label, level=level,
               residual_max={k: float(d[k].max()) for k in d}, residual_rel_of_peak=rel,
               field_residual_max=float(np.abs(whole - recombined).max()),
               whole=ow, recombined=orc, whole_field=whole, recombined_field=recombined)
    if nexus is not None: nexus.metrics["reconciliations"] += 1
    return out

def main():
    nexus, transcriber = OroboroNexus(), OroboroTranscriber()
    levy = OroboroLevy(transcriber)
    nexus.register("experience:avalanche-1028", dict(GAME["oroboro_os_record"], date=GAME["date"]))
    transcriber.ingest("October 28 Avalanche vs Devils - Iron Flame night, EXECUTION_LOOP", source="experience")
    levy.assess("Avalanche 10/28 experience", weight=AVALANCHE_WEIGHT)

    events = oasis(build_events())
    for e in events:
        levy.assess(f"goal {e['n']} {e['scorer']} {e['gate']}", weight=LEVY_CRITICAL if e["gate"] == "commit" else 1, critical=e["gate"] == "commit")
    dmp = damper(events)

    results = {lvl: pipeline(events, lvl, nexus=nexus if lvl == "R1" else None) for lvl in ("R0", "R1", "R2")}
    base = results["R0"]
    whole_f = base["whole_field"]; ow = base["whole"]

    # coherence per reduction level vs her damped limit (limit at the minute of worst residual)
    coh = {}
    for lvl, r in results.items():
        worst = {}
        for k in ("S140", "S342", "TOTAL"):
            dd = np.abs(r["whole"][k] - r["recombined"][k]); m = int(dd.argmax())
            lim = dmp[min(max(m - 1, 0), T - 1)]["coherence_limit"]
            worst[k] = dict(minute=m, residual=float(dd[m]), limit=lim, coherent=bool(dd[m] < lim))
        coh[lvl] = worst

    # Epcot ball toggle (display landmark, zero influence per her doc) -> identical field
    ball_off = run_field(events); ball_on = run_field(events)
    toggle_delta = float(np.abs(ball_off - ball_on).max())

    # What-if: leave one goal out (her redstone-review method: switch an input off, compare)
    whatif = []
    base_obs = observables(whole_f)
    for e in events:
        evs = [x for x in events if x is not e]
        f = run_field(evs); o = observables(f)
        whatif.append(dict(removed=f"#{e['n']} {e['scorer']} ({e['team']}, P{e['period']})",
                           peak_S140=float(o["S140"].max()), peak_S140_minute=int(o["S140"].argmax()),
                           peak_S342=float(o["S342"].max()), peak_S342_minute=int(o["S342"].argmax()),
                           delta_peak_S140=float(o["S140"].max() - base_obs["S140"].max()),
                           final_total=float(o["TOTAL"][-1]), delta_final_total=float(o["TOTAL"][-1] - base_obs["TOTAL"][-1]),
                           field=f))
    # Sweep: diffusion D and sub-steps (her D=0.15 is the default)
    sweep = []
    for D in (0.05, DIFF_A, 0.25):
        for spm in (1, SPM, 6):
            f = run_field(events, diff=D, spm=spm); o = observables(f)
            rr = pipeline_resid_for(events, D, spm)
            sweep.append(dict(D=D, steps_per_min=spm, peak_S140=float(o["S140"].max()), peak_S140_minute=int(o["S140"].argmax()),
                              peak_S342=float(o["S342"].max()), peak_S342_minute=int(o["S342"].argmax()),
                              S140_over_S342_at_peak140=float(o["S140"].max() / max(1e-12, o["S342"][o["S140"].argmax()])),
                              R1_residual_rel=rr))

    # --- outputs ----------------------------------------------------------
    peak140m, peak342m = int(ow["S140"].argmax()), int(ow["S342"].argmax())
    third_start = 40
    summary = dict(
        _label="SPECULATIVE MODELING ONLY. Game facts from Caitlyn's repos; salience inputs and mesh geometry are my glue (see params_mine).",
        game=GAME["id"], params_her=dict(oasis_weights=OASIS_W, commit=COMMIT, buffer=BUFFER, relay_damper=RELAY, levy_critical=LEVY_CRITICAL,
                                         diffusion=dict(D=DIFF_A, decay=DECAY_A), avalanche_weight=AVALANCHE_WEIGHT),
        params_mine=PARAMS_MINE,
        events=[{k: (round(v, 9) if isinstance(v, float) else v) for k, v in e.items()} for e in events],
        gate_counts={g: sum(1 for e in events if e["gate"] == g) for g in ("commit", "buffer", "recycle")},
        peaks=dict(S140=dict(minute=peak140m, value=float(ow["S140"].max())), S342=dict(minute=peak342m, value=float(ow["S342"].max())),
                   S140_peak_in_third_period=bool(peak140m >= third_start), S342_peak_in_third_period=bool(peak342m >= third_start),
                   S140_to_S342_ratio_at_peak=float(ow["S140"].max() / ow["S342"][peak140m])),
        final_minute_60=dict(S140=float(ow["S140"][-1]), S342=float(ow["S342"][-1]), TOTAL=float(ow["TOTAL"][-1])),
        reconcile={lvl: dict(residual_max=r["residual_max"], residual_rel_of_peak=r["residual_rel_of_peak"], field_residual_max=r["field_residual_max"], coherence=coh[lvl]) for lvl, r in results.items()},
        nexus_metrics=nexus.metrics, levy_total=levy.total_weight, chronicle_count=len(transcriber.chronicles),
        epcot_toggle_max_delta=toggle_delta,
        whatif=[{k: v for k, v in w.items() if k != "field"} for w in whatif],
        sweep=sweep, damper=dmp,
    )
    json.dump(summary, open(f"{ROOT}/out/sim_results.json", "w"), indent=1)

    # CSV: per-minute observables + damper
    with open(f"{ROOT}/out/sim_timeseries.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["minute", "S140", "S342", "TOTAL", "R1_S140", "R2_S140", "pulse", "pressure", "coherence_limit"])
        for m in range(T + 1):
            d = dmp[m - 1] if m else dict(pulse="", pressure="", coherence_limit="")
            w.writerow([m, f"{ow['S140'][m]:.6f}", f"{ow['S342'][m]:.6f}", f"{ow['TOTAL'][m]:.6f}",
                        f"{results['R1']['recombined']['S140'][m]:.6f}", f"{results['R2']['recombined']['S140'][m]:.6f}",
                        d["pulse"], (f"{d['pressure']:.6f}" if m else ""), (f"{d['coherence_limit']:.6f}" if m else "")])
    with open(f"{ROOT}/out/goal_table.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["n", "team", "scorer", "period", "game_minute_est", "unc_min", "end", "type", "N", "T", "C", "R", "S", "gate", "score_after"])
        for e in events:
            w.writerow([e["n"], e["team"], e["scorer"], e["period"], f"{e['t']:.2f}", e["t_unc"], e["end"], e["type"], e["N"], f"{e['T_']:.4f}", e["C"], f"{e['R']:.4f}", f"{e['S']:.4f}", e["gate"], "-".join(map(str, e["score_after"]))])

    # compact field data for the HTML (baseline + R1 recombined + leave-one-out)
    def r4(a): return np.round(a, 7).tolist()
    html_data = dict(
        grid=dict(nx=NX, nz=NZ, width=200, length=85),
        events=summary["events"], damper=dmp,
        fields=dict(whole=r4(whole_f), R1=r4(results["R1"]["recombined_field"])),
        obs=dict(S140=r4(ow["S140"]), S342=r4(ow["S342"]), TOTAL=r4(ow["TOTAL"])),
        summary_peaks=summary["peaks"], gate_counts=summary["gate_counts"],
        reconcile=summary["reconcile"], whatif=summary["whatif"], sweep=sweep,
        params_her=summary["params_her"], params_mine=PARAMS_MINE, nexus_metrics=nexus.metrics, levy_total=levy.total_weight,
        game={k: GAME[k] for k in ("id", "date", "venue", "attendance", "weather", "final", "result_text", "seats", "venue_note")},
        landmark=GAME["landmark_node"],
    )
    json.dump(html_data, open(f"{ROOT}/out/ui_data.json", "w"), separators=(",", ":"))
    print(json.dumps({k: summary[k] for k in ("gate_counts", "peaks", "final_minute_60", "nexus_metrics", "levy_total", "epcot_toggle_max_delta")}, indent=1))

def pipeline_resid_for(events, D, spm):
    whole = run_field(events, diff=D, spm=spm)
    sm = PARAMS_MINE["sector_minutes"]; sectors = [(a, a + sm) for a in range(0, T, sm)]; carry = np.zeros((NZ, NX)); pieces = []
    for si, (a, b) in enumerate(sectors):
        seg = run_field(events, a, b, init=reduce_state(carry, "R1"), diff=D, spm=spm); carry = seg[-1]
        pieces.append(seg if si == 0 else seg[1:])
    rec = np.concatenate(pieces, axis=0); o1, o2 = observables(whole), observables(rec)
    return float(np.abs(o1["S140"] - o2["S140"]).max() / max(1e-12, o1["S140"].max()))

if __name__ == "__main__":
    main()
