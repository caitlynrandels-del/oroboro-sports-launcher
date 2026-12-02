"""Canonical counterparts for Oroboro launcher / framework pseudocode.

Speculative modeling only. Formulas and stage names are taken from the
sports-launcher, world-model runtime, and the Oroboro repos it draws on.
"""
from __future__ import annotations

import math
from typing import Any, Iterable, Mapping, MutableMapping, Sequence

# ----- constants (MAPPING.md / engine_sports.js / oroboro_engine.py) -----
WORLD_MODEL = {
    "input": "physical_interaction",
    "output": "environmental_response",
    "observer": "user",
    "state": "continuous",
    "relationships": "dynamic",
    "memory": "persistent",
}
STAGES = ("isolate", "reduce", "process", "reconcile", "recombine")

OASIS_W = {"N": 0.30, "T": 0.25, "C": 0.25, "R": 0.20}
OASIS_W_STRESSED = {"N": 0.50, "T": 0.25, "C": 0.10, "R": 0.20}  # when 1-H > 0.8
COMMIT = 0.65
BUFFER = 0.325
ADMIT = 0.5
RELAY = {"alpha": 0.35, "gain": 1.0, "restLevy": 10, "pressureLimit": 0.5}
NOV = {"opener": 1.0, "equalizer": 0.9, "go_ahead": 1.0, "extend": 0.5, "cut": 0.6}


def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return a if x < a else b if x > b else x


# ----- Oasis salience + gates (MAPPING.md L42; launcher/engine_sports.js) -----
def oasis_weights(H: float | None = None) -> dict[str, float]:
    """Return the Oasis weight set. Switches to .5/.25/.1/.2 when 1-H > 0.8."""
    if H is not None and (1.0 - H) > 0.8:
        return dict(OASIS_W_STRESSED)
    return dict(OASIS_W)


def oasis_salience(
    N: float,
    T: float,
    C: float,
    R: float,
    H: float | None = None,
) -> float:
    """S = .30N + .25T + .25C + .20R (stressed set when homeostasis is low)."""
    w = oasis_weights(H)
    return w["N"] * N + w["T"] * T + w["C"] * C + w["R"] * R


# alias used in docs
oasis = oasis_salience


def gate_thresholds(pressure: float = 0.0, commit: float = COMMIT, buffer: float | None = None) -> tuple[float, float]:
    """Threshold breathes with pressure: commit' = commit + 0.25*pressure; buffer at half.

    When pressure is 0, buffer defaults to 0.325 (half of 0.65).
    """
    c = commit + 0.25 * pressure
    b = (c / 2.0) if buffer is None or pressure else (buffer if buffer is not None else BUFFER)
    if pressure:
        b = c / 2.0
    return c, b


def gate(S: float, pressure: float = 0.0, commit: float = COMMIT, buffer: float = BUFFER) -> str:
    """Commit if S >= 0.65; buffer if S >= 0.325; else recycle (plus pressure breathing)."""
    c, b = gate_thresholds(pressure, commit, buffer)
    if S >= c:
        return "commit"
    if S >= b:
        return "buffer"
    return "recycle"


gateOf = gate  # engine_sports.js name


def admit_weight(g: str, admit: float = ADMIT, recycle: float = 0.0) -> float:
    """commit admits 1.0, buffer admits 0.5 (held), recycle 0 (JS engine) or 0.25 (pipe.py)."""
    if g == "commit":
        return 1.0
    if g == "buffer":
        return admit
    return recycle


def classify_event(index: int, lead_before: float, lead_after: float) -> str:
    """Goal/event novelty class used by the launcher JS port (opener/equalizer/...)."""
    if index == 0:
        return "opener"
    if lead_after == 0:
        return "equalizer"
    if (lead_before <= 0 < lead_after) or (lead_before >= 0 > lead_after):
        return "go_ahead"
    if abs(lead_after) > abs(lead_before):
        return "extend"
    return "cut"


def oasis_from_event(
    ev: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    *,
    unit: float = 1.0,
    Treg: float = 20.0,
    res_k: float = 1.0,
    res_window: float = 5.0,
    H: float | None = None,
) -> tuple[float, str]:
    """Launcher JS Oasis scoring for one scored event (engine_sports.js)."""
    N = NOV.get(str(ev.get("jtype") or "opener"), 1.0)
    t = float(ev.get("t") or 0.0)
    jlb = float(ev.get("jlb") or 0.0)
    Tn = (1.0 / (1.0 + abs(jlb) / max(unit, 1e-9))) * (0.5 + 0.5 * min(t, Treg) / max(Treg, 1e-9))
    near = sum(1 for o in events if o is not ev and abs(float(o.get("t") or 0) - t) <= res_window)
    R = min(1.0, near / max(3.0 * res_k, 1e-9))
    C = float(ev.get("C") or 0.0)
    S = oasis_salience(N, Tn, C, R, H=H)
    return S, gate(S)


# ----- PrinciplesGate / AdaptOrDie (MAPPING.md L43) -----
def accept_human_pain(pain: float) -> float:
    """AcceptHumanPain: > 0.99 → 0.9."""
    return 0.9 if pain > 0.99 else pain


def reroute_frustration(f: float) -> float:
    """RerouteFrustration: f > 0.6 → +0.3 f."""
    return f + 0.3 * f if f > 0.6 else f


def internal_diagnostic_first(decision: str, H: float) -> str:
    """InternalDiagnosticFirst: H < 0.3 turns commit into buffer."""
    if H < 0.3 and decision == "commit":
        return "buffer"
    return decision


def adapt_or_die(failures_at_niche: int, threshold: int = 2) -> bool:
    """AdaptOrDie: 2 failures at the same niche force a re-seat."""
    return failures_at_niche >= threshold


def principles_gate(S: float, *, H: float = 1.0, pain: float = 0.0, frustration: float = 0.0, pressure: float = 0.0) -> dict[str, Any]:
    """Compose PrinciplesGate adjustments around the Oasis decision."""
    pain_adj = accept_human_pain(pain)
    fr_adj = reroute_frustration(frustration)
    decision = gate(S, pressure=pressure)
    decision = internal_diagnostic_first(decision, H)
    return {
        "S": S,
        "gate": decision,
        "pain": pain_adj,
        "frustration": fr_adj,
        "H": H,
    }


# ----- Relay damper (oroboro_engine.py / engine_sports.js) -----
def damper_step(
    pressure: float,
    pulse: float,
    *,
    alpha: float = RELAY["alpha"],
    gain: float = RELAY["gain"],
    rest_levy: float = RELAY["restLevy"],
    pressure_limit: float = RELAY["pressureLimit"],
) -> dict[str, float]:
    """One damper tick: EMA pressure and a shrinking coherence limit."""
    spike = max(0.0, (pulse - rest_levy) / max(1.0, rest_levy))
    pr = (1.0 - alpha) * pressure + alpha * gain * spike
    limit = max(0.05, 0.20 - 0.15 * min(1.0, pr / max(pressure_limit, 1e-9)))
    return {"pressure": pr, "limit": limit, "spike": spike}


def damper(events: Sequence[Mapping[str, Any]], T: int | None = None) -> list[dict[str, float]]:
    """Minute-by-minute damper series matching the launcher JS port."""
    if T is None:
        T = int(max((float(e.get("t") or 0) for e in events), default=0)) + 1
    pr = 0.0
    rows = []
    for m in range(T):
        pulse = RELAY["restLevy"]
        for e in events:
            t = float(e.get("t") or 0)
            if m <= t < m + 1:
                g = e.get("gate") or gate(float(e.get("S") or 0))
                pulse += 10 if g == "commit" else (5 if g == "buffer" else 1)
        step = damper_step(pr, pulse)
        pr = step["pressure"]
        rows.append(step)
    return rows


# ----- field reduce / diffuse (engine_sports.js reduceR1 / step) -----
def diffuse_step(u: Sequence[float], nx: int, nz: int, D: float = 0.15, decay: float = 0.02) -> list[float]:
    """One 4-neighbor diffusion step (ChunkGrid.diffuse_step JS port)."""
    n = nx * nz
    out = [0.0] * n
    for z in range(nz):
        for x in range(nx):
            i = z * nx + x
            up = u[max(z - 1, 0) * nx + x]
            dn = u[min(z + 1, nz - 1) * nx + x]
            lf = u[z * nx + max(x - 1, 0)]
            rt = u[z * nx + min(x + 1, nx - 1)]
            out[i] = u[i] * (1 - decay - D) + (up + dn + lf + rt) / 4.0 * D
    return out


def reduce_state(u: Sequence[float], nx: int, nz: int, level: str = "R1") -> list[float]:
    """R1: collapse the field to total mass at the mass-weighted centroid."""
    n = nx * nz
    tot = sum(u)
    r = [0.0] * n
    if tot <= 0:
        return r
    if level in ("R0", "none"):
        return list(u)
    sx = sz = 0.0
    for z in range(nz):
        for x in range(nx):
            v = u[z * nx + x]
            sx += v * x
            sz += v * z
    ix = int(round(sx / tot))
    iz = int(round(sz / tot))
    ix = max(0, min(nx - 1, ix))
    iz = max(0, min(nz - 1, iz))
    r[iz * nx + ix] = tot
    return r


reduceR1 = reduce_state


# ----- math for the node-graph formula -----
def logit(p: float, eps: float = 1e-9) -> float:
    p = clamp(p, eps, 1 - eps)
    return math.log(p / (1 - p))


def sigmoid(z: float) -> float:
    if z >= 0:
        e = math.exp(-z)
        return 1.0 / (1.0 + e)
    e = math.exp(z)
    return e / (1.0 + e)


def hindsight_p(
    p_launcher: float,
    *,
    weights: Mapping[str, float] | None = None,
    strength_walkforward: float = 0.0,
    strength_hindsight: float = 0.0,
    features: Mapping[str, float] | None = None,
    jar: float = 0.0,
    hfa: float = 0.0,
    bias: float = 0.0,
    team_offset: float = 0.0,
    S: float = 0.5,
    T_sport: float = 1.0,
    pressure: float = 0.0,
    sal_S: float | None = None,
    gate_S: float | None = None,
) -> float:
    """p = sigmoid( sal(S)*gate(S)/T_sport * [w_L*logit(p_launcher) + ...] ).

    From out/backtests/hindsight-fit/node_graph.json (speculative, in-sample).
    sal(S) defaults to S; gate(S) defaults to the admit weight of the Oasis gate.
    """
    w = dict(weights or {})
    w_L = float(w.get("w_L", 1.0))
    w_str = float(w.get("w_str", 0.0))
    alpha = float(w.get("alpha_hind", 0.0))
    w_jar = float(w.get("w_jar", 0.0))
    z = w_L * logit(p_launcher)
    z += w_str * ((1.0 - alpha) * strength_walkforward + alpha * strength_hindsight)
    if features:
        for name, val in features.items():
            z += float(w.get(name, w.get("w_" + name, 0.0))) * float(val)
    z += w_jar * jar + hfa + bias + float(w.get("k_team", 0.0)) * team_offset
    sal = S if sal_S is None else sal_S
    g = admit_weight(gate(S, pressure=pressure)) if gate_S is None else gate_S
    scale = (sal * g) / max(T_sport, 1e-9)
    return sigmoid(scale * z)


# ----- Oroboro pipeline stages -----
def isolate(inp: Any) -> dict[str, Any]:
    """Isolate: take this frame's / this game's inputs only."""
    if inp is None:
        return {"kind": "end", "items": []}
    if isinstance(inp, Mapping) and inp.get("kind") == "batch":
        items = list(inp.get("items") or inp.get("events") or [])
    elif isinstance(inp, Mapping):
        items = [dict(inp)]
    elif isinstance(inp, (list, tuple)):
        items = [x if isinstance(x, Mapping) else {"value": x} for x in inp]
    else:
        items = [{"value": inp, "kind": "stdin"}]
    return {"kind": "isolated", "stage": "isolate", "items": items, "n": len(items)}


def reduce(isolated: Mapping[str, Any], context: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Reduce: collapse isolated inputs to a compact record / per-node deltas."""
    context = context or {}
    items = list(isolated.get("items") or [])
    compact = []
    for it in items:
        if not isinstance(it, Mapping):
            compact.append({"value": it})
            continue
        rec = {k: it[k] for k in it if k in {
            "sport", "day", "home", "away", "matchup", "p_launcher", "p_elo",
            "p_record", "p_plain", "pred_home", "pred_away", "pred_score",
            "home_score", "away_score", "y", "actual", "winner", "result",
            "pick", "gate", "source", "home_name", "away_name", "value",
            "kind", "N", "T", "C", "R", "H", "S", "text", "line",
        } or not str(k).startswith("_")}
        compact.append(rec)
    return {
        "kind": "reduced",
        "stage": "reduce",
        "items": compact,
        "n": len(compact),
        "heuristics_present": bool((context.get("heuristics") or {})),
    }


def process_stage(reduced: Mapping[str, Any], context: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Process: apply Oasis / jars / node weights / launcher p to the reduced record."""
    context = context or {}
    heur = context.get("heuristics") or {}
    weights = heur.get("node_weights") or {}
    jars = heur.get("jars") or []
    out_items = []
    for it in reduced.get("items") or []:
        rec = dict(it)
        # oasis if components present
        if all(k in rec for k in ("N", "T", "C", "R")):
            S = oasis_salience(float(rec["N"]), float(rec["T"]), float(rec["C"]), float(rec["R"]),
                               H=rec.get("H"))
            rec["S"] = S
            rec["gate"] = rec.get("gate") or gate(S)
        p = rec.get("p_launcher")
        if p is not None:
            p = float(p)
            rec["p_launcher"] = p
            rec["p"] = hindsight_p(p, weights=weights, S=float(rec.get("S") or 0.5),
                                   jar=_jar_effect(rec, jars))
            rec["pick_model"] = _pick_from_p(rec)
        out_items.append(rec)
    return {"kind": "processed", "stage": "process", "items": out_items, "n": len(out_items)}


def _jar_effect(rec: Mapping[str, Any], jars: Sequence[Mapping[str, Any]]) -> float:
    sport = str(rec.get("sport") or "").upper()
    # Without rest/hsplit features we cannot evaluate jar predicates faithfully.
    # Expose the mean effect of jars for this sport as a compact prior (heuristic).
    eff = [float(j.get("effect_logit") or 0) for j in jars if str(j.get("sport") or "").upper() == sport]
    if not eff:
        return 0.0
    return sum(eff) / len(eff)


def _pick_from_p(rec: Mapping[str, Any]) -> str | None:
    p = rec.get("p") if rec.get("p") is not None else rec.get("p_launcher")
    if p is None:
        return rec.get("pick")
    home, away = rec.get("home"), rec.get("away")
    return (home if float(p) >= 0.5 else away) or rec.get("pick")


def reconcile(processed: Mapping[str, Any], context: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Reconcile: compare prediction to the observed final; residual + correctness."""
    context = context or {}
    items = []
    for it in processed.get("items") or []:
        rec = dict(it)
        actual_winner = rec.get("winner")
        y = rec.get("y")
        if actual_winner is None and y is not None:
            actual_winner = rec.get("home") if int(y) == 1 else rec.get("away")
            rec["winner"] = actual_winner
        pick = rec.get("pick_model") or rec.get("pick")
        if pick is not None and actual_winner is not None:
            rec["correct"] = str(pick).upper() == str(actual_winner).upper()
        elif y is not None and rec.get("p") is not None:
            rec["correct"] = (float(rec["p"]) >= 0.5) == (int(y) == 1)
        if rec.get("p") is not None and y is not None:
            rec["residual"] = float(y) - float(rec["p"])
        rec["stage"] = "reconcile"
        items.append(rec)
    return {"kind": "reconciled", "stage": "reconcile", "items": items, "n": len(items)}


def recombine(reconciled: Mapping[str, Any], context: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Recombine: derive the environmental / loop output for this observation."""
    context = context or {}
    items = list(reconciled.get("items") or [])
    n = len(items)
    n_scored = sum(1 for it in items if it.get("correct") is not None)
    n_ok = sum(1 for it in items if it.get("correct") is True)
    primary = items[0] if items else {}
    out = {
        "kind": primary.get("kind") or ("game" if primary.get("sport") else "observation"),
        "stage": "recombine",
        "label": "speculative modeling only",
        "item": primary,
        "items": items,
        "n": n,
        "n_scored": n_scored,
        "n_correct": n_ok,
        "acc": (n_ok / n_scored) if n_scored else None,
        "world_model": dict(WORLD_MODEL),
        "observer": WORLD_MODEL["observer"],
    }
    return out


def pipeline(inp: Any, context: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Isolate → Reduce → Process → Reconcile → Recombine."""
    context = context or {}
    return recombine(reconcile(process_stage(reduce(isolate(inp), context), context), context), context)


tick_pipeline = pipeline  # world-model "one Oroboro pipeline pass per tick"


# ----- WORLD_MODEL runtime (world/world-model.js), compact Python port -----
class World:
    """Continuous world-model state with the five-stage tick, memory, and consolidation."""

    def __init__(self, rng=None):
        self._rng = rng or (lambda: 0.5)
        self.reset()

    def reset(self) -> "World":
        seed = [
            ("pace", "tempo", 0.5), ("tempo", "tempo", 0.52),
            ("shoot", "offense", 0.5), ("def", "defense", 0.5),
            ("goalie", "goalie", 0.5), ("pp", "special", 0.5),
            ("fatigue", "load", 0.3), ("home", "home", 0.55),
            ("sal_a", "salience", 0.5), ("sal_b", "salience", 0.5),
            ("damp_a", "damper", 0.4), ("damp_b", "damper", 0.42),
            ("luck", "luck", 0.5), ("momentum", "momentum", 0.5),
        ]
        self.nodes = [
            {"id": i, "label": i, "role": r, "src": [], "v": v, "rest": v, "pin": False, "alias": []}
            for i, r, v in seed
        ]
        n = len(self.nodes)
        self.W = [[0.0] * n for _ in range(n)]
        def c(a, b, w):
            i, j = self.idx(a), self.idx(b)
            self.W[i][j] = self.W[j][i] = w
        c("pace", "fatigue", 0.4); c("pace", "shoot", 0.3); c("shoot", "goalie", -0.2)
        c("def", "shoot", -0.25); c("fatigue", "def", -0.2); c("momentum", "shoot", 0.3)
        c("luck", "momentum", 0.3); c("home", "momentum", 0.2); c("pp", "shoot", 0.3)
        c("sal_a", "momentum", 0.2); c("tempo", "pace", 0.5); c("sal_a", "sal_b", 0.5)
        c("damp_a", "damp_b", 0.5)
        self.jars: dict[str, dict[str, Any]] = {}
        self.bookmarks: list[dict[str, Any]] = []
        self.history: list[dict[str, Any]] = []
        self.pending: list[dict[str, Any]] = []
        self.consolidations: list[dict[str, Any]] = []
        self.undo_stack: list[str] = []
        self.t = 0.0
        self.tick_n = 0
        self.stage = "idle"
        self.out: dict[str, Any] = {}
        self.recombine_env()
        return self

    def idx(self, id_: str) -> int:
        for i, n in enumerate(self.nodes):
            if n["id"] == id_ or id_ in n["alias"]:
                return i
        return -1

    def node(self, id_: str) -> dict[str, Any] | None:
        i = self.idx(id_)
        return self.nodes[i] if i >= 0 else None

    def node_by(self, role: str) -> dict[str, Any] | None:
        for n in self.nodes:
            if n["role"] == role:
                return n
        return None

    def input(self, ev: Mapping[str, Any]) -> "World":
        ev = dict(ev)
        self.pending.append(ev)
        self.history.append({"t": self.t, "k": ev.get("type"), "id": ev.get("id"), "d": ev.get("d") or 0})
        if len(self.history) > 500:
            self.history = self.history[-500:]
        return self

    def drag(self, id_: str, d: float) -> "World":
        return self.input({"type": "drag", "id": id_, "d": d})

    def set_tilt(self, beta: float = 0.0, gamma: float = 0.0) -> "World":
        self.tilt = {"x": clamp(gamma / 45.0, -1, 1), "y": clamp(beta / 45.0, -1, 1)}
        return self

    def shake(self, mag: float = 1.0) -> "World":
        return self.input({"type": "shake", "d": mag})

    def longpress(self, id_: str) -> "World":
        return self.input({"type": "longpress", "id": id_})

    def sal(self, i: int | None = None) -> float:
        a = self.node_by("salience")
        return 0.5 + (a["v"] if a else 0.5)

    def get(self, role: str) -> float:
        s = c = 0.0
        for n in self.nodes:
            if n["role"] == role:
                s += n["v"]; c += 1
        return s / c if c else 0.5

    def tick(self, dt: float = 1 / 60) -> dict[str, Any]:
        """One Isolate → Reduce → Process → Reconcile → Recombine pass."""
        self.stage = "isolate"
        evs = self.pending
        self.pending = []
        self.stage = "reduce"
        delta: dict[str, float] = {}
        touched: list[int] = []
        for e in evs:
            typ = e.get("type")
            if typ == "drag":
                delta[e["id"]] = delta.get(e["id"], 0.0) + float(e.get("d") or 0)
            elif typ == "longpress":
                n = self.node(e.get("id"))
                if n:
                    n["pin"] = not n["pin"]
                    self.bookmark(("pin " if n["pin"] else "unpin ") + n["id"])
        self.stage = "process"
        for id_, d in delta.items():
            i = self.idx(id_)
            if i < 0:
                continue
            n = self.nodes[i]
            if not n["pin"]:
                n["v"] = clamp(n["v"] + d)
                touched.append(i)
            for j, m in enumerate(self.nodes):
                if j != i and not m["pin"] and self.W[i][j]:
                    m["v"] = clamp(m["v"] + d * self.W[i][j] * self.sal(i))
        self.stage = "reconcile"
        dmp = clamp((self.node("damp_a") or {"v": 0.4})["v"], 0.05, 0.95)
        k = 1.0 - math.exp(-dt * (0.15 + dmp * 0.6))
        for n in self.nodes:
            if n["pin"]:
                continue
            n["v"] += (n["rest"] - n["v"]) * k
        self.learn(touched, delta)
        self.stage = "recombine"
        self.recombine_env(dt)
        self.t += dt
        self.tick_n += 1
        self.stage = "idle"
        return self.out

    def learn(self, touched: Sequence[int], delta: Mapping[str, float]) -> None:
        """Hebbian: nodes dragged together strengthen coupling; jars accrue by role tags."""
        ids = list(delta)
        lr = 0.15
        for a in range(len(ids)):
            for b in range(a + 1, len(ids)):
                i, j = self.idx(ids[a]), self.idx(ids[b])
                if i < 0 or j < 0 or i == j:
                    continue
                w = self.W[i][j] + lr * math.copysign(
                    min(1.0, abs(delta[ids[a]] * delta[ids[b]]) * 50),
                    delta[ids[a]] * delta[ids[b]],
                )
                w = clamp(w, -1, 1)
                self.W[i][j] = self.W[j][i] = w
        if touched:
            roles = sorted(self.nodes[i]["role"] for i in touched)
            key = "+".join(roles) + ":" + ("fav" if (self.out.get("winP") or 0) > 0.5 else "dog")
            j = self.jars.setdefault(key, {"n": 0, "sum": 0.0, "tags": roles})
            j["n"] += 1
            j["sum"] += float(self.out.get("winP") or 0)

    def model(self) -> dict[str, float]:
        pace, off, deff = self.get("tempo"), self.get("offense"), self.get("defense")
        gk, pp, fat = self.get("goalie"), self.get("special"), self.get("load")
        home, mom, luck = self.get("home"), self.get("momentum"), self.get("luck")
        base = 2.9 * (0.7 + 0.6 * pace)
        xh = base * (0.6 + 0.8 * off) * (1.15 - 0.5 * deff) * (1.12 - 0.45 * gk)
        xh *= (1 + 0.2 * (pp - 0.5)) * (1 - 0.25 * (fat - 0.3)) * (1 + 0.1 * (home - 0.5) + 0.1 * (mom - 0.5))
        xa = base * (0.6 + 0.8 * (1 - off * 0.6)) * (1.15 - 0.5 * (1 - deff * 0.5)) * (1.12 - 0.45 * (1 - gk * 0.5))
        xa *= (1 + 0.15 * (fat - 0.3))
        return {"xh": xh, "xa": xa, "spread": 0.5 + (luck - 0.5) * 0.6}

    def win_prob(self, xh: float, xa: float) -> float:
        w = t = 0.0
        # Poisson 0..10 like the JS port
        def pois_pmf(l, k):
            p = math.exp(-l)
            for i in range(1, k + 1):
                p *= l / i
            return p
        for h in range(11):
            ph = pois_pmf(xh, h)
            for a in range(11):
                p = ph * pois_pmf(xa, a)
                if h > a:
                    w += p
                elif h == a:
                    t += p
        return w + t * (xh / (xh + xa) if (xh + xa) else 0.5)

    def recombine_env(self, dt: float = 1 / 60) -> dict[str, Any]:
        m = self.model()
        wp = self.win_prob(m["xh"], m["xa"])
        self.out = {"xh": m["xh"], "xa": m["xa"], "winP": wp, "world_model": dict(WORLD_MODEL)}
        return self.out

    # recombine is the env method; pipeline.recombine is the stage function
    def snapshot(self) -> dict[str, Any]:
        return {
            "v": 2,
            "world_model": dict(WORLD_MODEL),
            "nodes": [{k: n[k] for k in ("id", "label", "role", "src", "v", "rest", "pin", "alias")} for n in self.nodes],
            "W": [row[:] for row in self.W],
            "jars": dict(self.jars),
            "bookmarks": list(self.bookmarks),
            "history": self.history[-200:],
            "consolidations": list(self.consolidations),
            "undo": list(self.undo_stack[-5:]),
            "t": self.t,
        }

    def restore(self, d: Mapping[str, Any]) -> "World":
        if not d or not d.get("nodes") or not d.get("W"):
            raise ValueError("bad snapshot")
        self.nodes = [dict(x) for x in d["nodes"]]
        self.W = [list(r) for r in d["W"]]
        self.jars = dict(d.get("jars") or {})
        self.bookmarks = list(d.get("bookmarks") or [])
        self.history = list(d.get("history") or [])
        self.consolidations = list(d.get("consolidations") or [])
        self.undo_stack = list(d.get("undo") or [])
        self.t = float(d.get("t") or 0)
        self.recombine_env()
        return self

    def export_json(self) -> str:
        import json
        return json.dumps(self.snapshot())

    def import_json(self, s: str) -> "World":
        import json
        return self.restore(json.loads(s))

    def bookmark(self, label: str = "bookmark") -> dict[str, Any]:
        b = {
            "label": label,
            "t": round(self.t, 2),
            "values": [n["v"] for n in self.nodes],
            "ids": [n["id"] for n in self.nodes],
            "winP": self.out.get("winP"),
        }
        self.bookmarks.append(b)
        if len(self.bookmarks) > 50:
            self.bookmarks = self.bookmarks[-50:]
        return b

    def recall(self, i: int) -> bool:
        if i < 0 or i >= len(self.bookmarks):
            return False
        b = self.bookmarks[i]
        for id_, val in zip(b["ids"], b["values"]):
            n = self.node(id_)
            if n:
                n["v"] = val
        self.recombine_env()
        return True

    def _core(self) -> dict[str, Any]:
        return {"nodes": self.nodes, "W": self.W, "jars": self.jars, "consolidations": self.consolidations}

    def recognize(self, value_tol: float = 0.12, couple_tol: float = 0.6) -> dict[str, Any]:
        """Flag same-role nodes whose values and coupling patterns match (world-model.js)."""
        found_nodes = []
        by_role: dict[str, list[int]] = {}
        for i, n in enumerate(self.nodes):
            by_role.setdefault(n["role"], []).append(i)
        for role, idxs in by_role.items():
            for a in range(len(idxs)):
                for b in range(a + 1, len(idxs)):
                    i, j = idxs[a], idxs[b]
                    vd = abs(self.nodes[i]["v"] - self.nodes[j]["v"])
                    # coupling cosine skipping the pair itself
                    va = [self.W[i][k] for k in range(len(self.nodes)) if k not in (i, j)]
                    vb = [self.W[j][k] for k in range(len(self.nodes)) if k not in (i, j)]
                    cs = _cosine(va, vb)
                    if vd <= value_tol and cs >= couple_tol:
                        found_nodes.append({
                            "a": self.nodes[i]["id"], "b": self.nodes[j]["id"],
                            "role": role, "valueDist": vd, "couplingCos": cs,
                        })
        found_jars = []
        tagmap: dict[tuple, list[str]] = {}
        for k, j in self.jars.items():
            tagmap.setdefault(tuple(j.get("tags") or []), []).append(k)
        for tags, ks in tagmap.items():
            if len(ks) > 1:
                found_jars.append({"tags": list(tags), "jars": ks})
        return {"nodes": found_nodes, "jars": found_jars}

    def consolidate(self, value_tol: float = 0.12, couple_tol: float = 0.6) -> dict[str, Any]:
        import json
        rec = self.recognize(value_tol, couple_tol)
        if not rec["nodes"] and not rec["jars"]:
            return {"merged": [], "undo": False}
        self.undo_stack.append(json.dumps(self.snapshot(), default=list))
        done = []
        folded = set()
        for p in rec["nodes"]:
            if p["b"] in folded:
                continue
            A, B = self.node(p["a"]), self.node(p["b"])
            if not A or not B:
                continue
            B["alias"] = list(B.get("alias") or [])
            A["alias"] = list(A.get("alias") or []) + [B["id"]] + list(B.get("alias") or [])
            A["v"] = (A["v"] + B["v"]) / 2.0
            folded.add(B["id"])
            e = {"kind": "node", "kept": A["id"], "folded": B["id"], "role": A["role"],
                 "why": f"same role; value distance {p['valueDist']}, coupling cosine {p['couplingCos']}"}
            self.consolidations.append(e)
            done.append(e)
        # drop folded nodes (compact)
        if folded:
            keep = [n for n in self.nodes if n["id"] not in folded]
            old_idx = {n["id"]: i for i, n in enumerate(self.nodes)}
            new_W = [[0.0] * len(keep) for _ in range(len(keep))]
            for i, a in enumerate(keep):
                for j, b in enumerate(keep):
                    new_W[i][j] = self.W[old_idx[a["id"]]][old_idx[b["id"]]]
            self.nodes, self.W = keep, new_W
        for g in rec["jars"]:
            ks = g["jars"]
            keep, *rest = ks
            for k in rest:
                if k in self.jars:
                    self.jars[keep]["n"] = self.jars[keep].get("n", 0) + self.jars[k].get("n", 0)
                    self.jars[keep]["sum"] = self.jars[keep].get("sum", 0) + self.jars[k].get("sum", 0)
                    del self.jars[k]
            e = {"kind": "jar", "kept": keep, "folded": rest, "why": f"same tag set {g['tags']}"}
            self.consolidations.append(e)
            done.append(e)
        self.recombine_env()
        return {"merged": done, "undo": True}

    def undo(self) -> bool:
        import json
        if not self.undo_stack:
            return False
        s = self.undo_stack.pop()
        self.restore(json.loads(s))
        return True


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    d = x = y = 0.0
    for i in range(min(len(a), len(b))):
        d += a[i] * b[i]
        x += a[i] * a[i]
        y += b[i] * b[i]
    if x and y:
        return d / math.sqrt(x * y)
    return 1.0 if x == y else 0.0


# snapshot/restore aliases used by MATCH.md
def snapshot(world: World) -> dict[str, Any]:
    return world.snapshot()


def restore(world: World, data: Mapping[str, Any]) -> World:
    return world.restore(data)


def physical_input(world: World, ev: Mapping[str, Any]) -> World:
    return world.input(ev)


def environmental_response(world: World) -> dict[str, Any]:
    return dict(world.out)


def persist_memory(world: World) -> str:
    return world.export_json()


def load_memory(world: World, blob: str) -> World:
    return world.import_json(blob)
