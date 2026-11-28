"""Isothermal, well-mixed oxygen rehearsal plant with fixed effective conductances.

Work in psia, litres and seconds. At a common constant temperature p*V is
proportional to oxygen mass and supplies a single inventory unit (psi litre).
All dimensions, conductances, relief and instrument response here belong to
this synthetic rehearsal. They are not fitted CSM-107/LM-5 flight parameters.
"""
import math

SCENARIOS = ("sealed", "leaking", "frozen")
DEFAULT_POSITIONS = {
    "tunnel.vent": "LM_CM_DELTA_P",
    "hatch.equalize": "CLOSED",
    "ecs.direct_o2": 0.0,
}

CM_L = 6000.0
TUNNEL_L = 160.0
LM_L = 4500.0
FILL_L_PER_S = 5.3
EQUALIZER_L_PER_S = 12.0
DUMP_L_PER_S = 18.0
VENT_L_PER_S = 3.5
# At 2.5 psia this loses 0.20 psi in 60 s.
LEAK_L_PER_S = -math.log(1.0 - 0.20 / 2.5) * TUNNEL_L / 60.0
PSI_L_PER_LB = 0.45359237 * 8.314462618 * 294.0 / 0.031998 / 6.894757293
MAX_SUPPLY_LB_H = 2.5
FACE_TAU_S = 0.15


def initial_state(scenario):
    """Return private, JSON-serializable state for the specified blind fixture."""
    if scenario not in SCENARIOS:
        raise ValueError("unknown pressure fixture")
    return {
        "scenario": scenario,
        "elapsed_ms": 0,
        "cm": CM_L * 5.5,
        "tunnel": TUNNEL_L * 2.15,
        "lm": LM_L * 4.8,
        "reserve": PSI_L_PER_LB * 4.0,
        "exhaust": 0.0,
        "lm_dump_open": False,
        "cabin_face": 5.5,
        "diff_face": 3.0 if scenario == "frozen" else 3.35,
        "flow_face": 0.0,
    }


def _exchange(left, left_volume, right, right_volume, conductance, dt):
    """Exact mass transferred for one isolated linear-conductance path."""
    inverse_volume = 1 / left_volume + 1 / right_volume
    delta_p = left / left_volume - right / right_volume
    fraction = -math.expm1(-conductance * inverse_volume * dt)
    return delta_p * fraction / inverse_volume


def step(state, positions, dt_ms=50):
    """Advance at fixed controls and return a new, independently owned snapshot."""
    if type(dt_ms) is not int or dt_ms <= 0:
        raise ValueError("dt_ms must be a positive integer")
    manifold = positions["tunnel.vent"]
    bypass = positions["hatch.equalize"]
    opening = positions["ecs.direct_o2"]
    if manifold not in ("LM_PRESS", "LM_CM_DELTA_P", "LM_TUNNEL_VENT", "OFF"):
        raise ValueError("invalid manifold detent")
    if bypass not in ("OPEN", "CLOSED"):
        raise ValueError("invalid equalizer detent")
    if type(opening) not in (int, float) or not 0 <= opening <= 1:
        raise ValueError("invalid oxygen handwheel fraction")

    s = state.copy()
    fill = FILL_L_PER_S if manifold == "LM_PRESS" else 0.0
    if bypass == "OPEN":
        fill += EQUALIZER_L_PER_S
    outlet = VENT_L_PER_S if manifold == "LM_TUNNEL_VENT" else 0.0
    if s["scenario"] == "leaking":
        outlet += LEAK_L_PER_S
    feed_per_second = MAX_SUPPLY_LB_H * opening * PSI_L_PER_LB / 3600

    # Subcycling keeps transport splitting, pressure instrumentation and relief
    # events at the same resolution through accelerated rehearsal and replay.
    remaining = dt_ms
    while remaining:
        sub_ms = min(50, remaining)
        remaining -= sub_ms
        dt = sub_ms / 1000
        supplied = min(s["reserve"], feed_per_second * dt)
        s["reserve"] -= supplied
        s["cm"] += supplied

        to_tunnel = _exchange(s["cm"], CM_L, s["tunnel"], TUNNEL_L, fill, dt)
        s["cm"] -= to_tunnel
        s["tunnel"] += to_tunnel
        # The LM overhead poppet has the docked tunnel on its far side.
        delta = s["lm"] / LM_L - s["tunnel"] / TUNNEL_L
        if s["lm_dump_open"] or delta > 5.4:
            from_lm = _exchange(s["lm"], LM_L, s["tunnel"], TUNNEL_L,
                                DUMP_L_PER_S, dt)
            if not s["lm_dump_open"]:
                # Relief vents only the excess across the cracking differential.
                from_lm *= (delta - 5.4) / delta
            s["lm"] -= from_lm
            s["tunnel"] += from_lm

        exhausted = s["tunnel"] * -math.expm1(-outlet * dt / TUNNEL_L)
        s["tunnel"] -= exhausted
        s["exhaust"] += exhausted

        response = -math.expm1(-dt / FACE_TAU_S)
        cabin_p = s["cm"] / CM_L
        s["cabin_face"] += response * (cabin_p - s["cabin_face"])
        flow = supplied / PSI_L_PER_LB * 3600 / dt
        s["flow_face"] += response * (flow - s["flow_face"])
        if s["scenario"] != "frozen" and manifold in ("LM_CM_DELTA_P", "LM_PRESS"):
            demand = cabin_p - s["tunnel"] / TUNNEL_L if manifold == "LM_CM_DELTA_P" else 0.0
            s["diff_face"] += response * (min(4.0, max(0.0, demand)) - s["diff_face"])
        s["elapsed_ms"] += sub_ms
    return s


def observe(state, positions):
    """Only locally readable control positions and faces; side-effect free."""
    # Deterministic sub-graduation pickup and rounding add <= 0.009 psi on
    # a settled functioning face. A frozen/disconnected needle stays still.
    t = state["elapsed_ms"] / 1000
    cabin = state["cabin_face"] + 0.004 * math.sin(1.7 * t)
    differential = state["diff_face"]
    if state["scenario"] != "frozen" and positions["tunnel.vent"] in ("LM_PRESS", "LM_CM_DELTA_P"):
        differential += 0.004 * math.sin(2.3 * t)
    return {
        "control.position": {k: positions[k] for k in DEFAULT_POSITIONS},
        "cabin.pressure": round(max(0, cabin), 2),
        "tunnel.delta_p": round(min(4.0, max(0.0, differential)), 2),
        "ecs.o2_flow": round(state["flow_face"], 2),
    }
