import json, os, sys, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(__file__))
from oroboro_engine import Engine, classify, oasis, gate, OroboroNexus, OroboroTranscriber, OroboroLevy
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PD = os.path.join(ROOT, "public_data"); OUT = os.path.join(ROOT, "out", "v2")
def r9(v): return float(f"{v:.9g}") if isinstance(v, float) else v
def run_games(sport, spec_base, games, params=None):
    """games: list of dict(meta, events, T). Returns list with summaries. Uses her Nexus/Transcriber/Levy for bookkeeping."""
    nexus = OroboroNexus(); tr = OroboroTranscriber(); levy = OroboroLevy(tr); res = []
    for g in games:
        spec = dict(spec_base, T=g["T"]); ev = sorted(g["events"], key=lambda e: e["t"])
        for e in ev:  # round inputs once so the JS port sees bit-identical doubles
            for k in ("t", "x", "z", "C", "amp"): e[k] = r9(float(e[k]))
        classify(ev); oasis(ev, spec); eng = Engine(spec, params)
        out = eng.run(ev, nexus)
        for e in ev:
            levy.assess(f'{sport} {g["meta"]["id"]} {e.get("label","")}', critical=(gate(e["S"], eng.p) == "commit"))
        nexus.metrics["deltas"] += len(ev)
        s = {k: (r9(v) if isinstance(v, float) else v) for k, v in out["summary"].items()}
        evs = [dict(t=r9(float(e["t"])), x=r9(float(e["x"])), z=r9(float(e["z"])), team=e["team"], value=e["value"], amp=r9(float(e["amp"])),
                    C=e["C"], S=r9(e["S"]), N=e["N"], Tn=r9(e["T_"]), R=r9(e["R"]), type=e["type"], sa=e["score_after"], label=e.get("label", "")) for e in ev]
        res.append(dict(meta=g["meta"], T=g["T"], events=evs, summary=s,
                        series=dict(E=[round(float(v), 7) for v in out["obs"]["E"]], RE=[round(float(v), 7) for v in out["robs"]["E"]])))
    return res, dict(nexus=nexus.metrics, levy_total=levy.total_weight, transcribed=len(tr.chronicles))
def dump(name, obj):
    os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, name)
    json.dump(obj, open(p, "w"), separators=(",", ":")); return p
