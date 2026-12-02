import json, math
def P(k, label, mn, mx, step, kind="lin"): return dict(k=k, label=label, min=mn, max=mx, step=step, kind=kind)
NODES = [
 dict(id="src_espn", title="ESPN results 2023→Nov 30 2026", kind="source", x=10, y=10, params=[], inputs=[], note="final scores, NHL/NBA/NCAAM"),
 dict(id="src_launch", title="Sealed launcher p (honest)", kind="source", x=10, y=150, params=[], inputs=[], note="walk-forward, SHA-256 sealed"),
 dict(id="src_jars", title="Jar learner (online)", kind="source", x=10, y=260, params=[], inputs=["src_launch"], note="bins→jars adjustments"),
 dict(id="src_hind", title="Hindsight season table", kind="source", x=10, y=370, params=[], inputs=["src_espn"], note="ratings fit on the WHOLE season (knows results)"),
 dict(id="hl", title="Half-life (recency)", kind="param", x=250, y=10, params=[P("log_hl", "half-life days", math.log(45), math.log(1500), 0.01, "log")], inputs=["src_espn"]),
 dict(id="strength", title="Strength rating", kind="feature", x=490, y=10, params=[P("w_str", "gain", -2, 2, 0.01), P("alpha_hind", "hindsight blend α", 0, 1, 0.01)], inputs=["hl", "src_hind"]),
 dict(id="prior", title="Launcher prior", kind="feature", x=250, y=150, params=[P("w_L", "gain on logit p", -1, 2, 0.01)], inputs=["src_launch"]),
 dict(id="jars", title="Jars", kind="feature", x=250, y=260, params=[P("w_jar", "gain", -3, 3, 0.01)], inputs=["src_jars"]),
 dict(id="form", title="Form (last 10)", kind="feature", x=250, y=480, params=[P("w_form", "gain", -1, 1, 0.005)], inputs=["src_espn"]),
 dict(id="h2h", title="Head-to-head", kind="feature", x=250, y=580, params=[P("w_h2h", "gain", -1, 1, 0.005)], inputs=["src_espn"]),
 dict(id="rest", title="Rest days", kind="feature", x=250, y=680, params=[P("w_rest", "gain", -1, 1, 0.005)], inputs=["src_espn"]),
 dict(id="b2b", title="Back-to-back", kind="feature", x=250, y=780, params=[P("w_b2b", "gain", -1, 1, 0.005)], inputs=["src_espn"]),
 dict(id="hsplit", title="Home/away split", kind="feature", x=250, y=880, params=[P("w_hsplit", "gain", -1, 1, 0.005)], inputs=["src_espn"]),
 dict(id="oasis", title="Oasis salience N/T/C/R", kind="param", x=490, y=700, params=[P("wN", "N novelty", 0.01, 0.97, 0.01, "oasis"), P("wT", "T timing", 0.01, 0.97, 0.01, "oasis"), P("wC", "C context", 0.01, 0.97, 0.01, "oasis"), P("wR", "R resonance", 0.01, 0.97, 0.01, "oasis"), P("g_sal", "salience gain", -3, 3, 0.01)], inputs=["src_espn"], note="weights coupled: always sum to 1"),
 dict(id="gate", title="Gate (commit / buffer)", kind="param", x=730, y=700, params=[P("thr_commit", "commit ≥", 0.4, 0.9, 0.005), P("thr_buffer", "buffer ≥", 0.15, 0.6, 0.005), P("m_commit", "commit ×", 0.2, 3, 0.01), P("m_buffer", "buffer ×", 0.2, 3, 0.01), P("m_recycle", "recycle ×", 0.2, 3, 0.01)], inputs=["oasis"], note="thresholds coupled: buffer ≤ commit − 0.05"),
 dict(id="hfa", title="Home advantage", kind="param", x=490, y=300, params=[P("hfa_nhl", "NHL", -1, 1, 0.005), P("hfa_nba", "NBA", -1, 1, 0.005), P("hfa_ncaam", "NCAAM", -1, 1, 0.005)], inputs=[]),
 dict(id="bias", title="Per-sport bias", kind="param", x=490, y=500, params=[P("bias_nhl", "NHL", -1, 1, 0.005), P("bias_nba", "NBA", -1, 1, 0.005), P("bias_ncaam", "NCAAM", -1, 1, 0.005)], inputs=[]),
 dict(id="team", title="Per-team offsets", kind="param", x=490, y=165, params=[P("k_team", "offset scale", 0, 3, 0.01)], inputs=["src_espn"], note="hundreds of fitted team knobs"),
 dict(id="sum", title="Logit sum z", kind="combine", x=730, y=150, params=[], inputs=["strength", "prior", "jars", "form", "h2h", "rest", "b2b", "hsplit", "hfa", "bias", "team"]),
 dict(id="temp", title="Calibration temperature", kind="param", x=730, y=420, params=[P("logT_nhl", "NHL T", -1.5, 1.5, 0.01, "exp"), P("logT_nba", "NBA T", -1.5, 1.5, 0.01, "exp"), P("logT_ncaam", "NCAAM T", -1.5, 1.5, 0.01, "exp")], inputs=[]),
 dict(id="out", title="Win probability", kind="output", x=970, y=250, params=[], inputs=["sum", "gate", "temp"]),
 dict(id="proj", title="Projection (season end)", kind="output", x=970, y=470, params=[P("proj_win", "recency window (games)", 3, 30, 1)], inputs=["out"], note="drives the projection charts"),
]
json.dump(dict(label="hindsight-fit / speculative modeling only; in-sample accuracy is not predictive skill", nodes=NODES,
               edges=[dict(src=i, dst=n["id"]) for n in NODES for i in n["inputs"]],
               formula="p = sigmoid( sal(S)*gate(S)/T_sport * [ w_L*logit(p_launcher) + w_str*((1-α)*strength_walkforward(hl) + α*strength_hindsight) + Σ w_f*feature_f + w_jar*jar + hfa_sport*(1-neutral) + bias_sport + k_team*(off_home-off_away) ] ),  S = Oasis weights · (N,T,C,R)"),
          open("/workspace/oroboro-sports/out/backtests/hindsight-fit/node_graph.json", "w"), indent=1)
print(len(NODES))
