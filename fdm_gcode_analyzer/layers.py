"""Group moves into layers from the Z of extrude moves."""
import math
from dataclasses import dataclass
from typing import Optional

Z_TOL = 1e-6


@dataclass
class Layer:
    index: int                    # 0 is the preamble
    z: Optional[float]
    height: Optional[float]
    extruded_mm: float
    t_accel_s: float
    t_feed_s: float
    peak_flow: Optional[float]
    retractions: int

    def as_dict(self):
        return dict(self.__dict__)


def build_layers(moves, g10_marks):
    """Return (preamble, layers). A G10 joins the layer in progress."""
    group = []                    # group id per move; 0 is the preamble
    zs = [None]                   # z per group id
    cur = None
    for m in moves:
        if m.kind == "extrude" and (cur is None or abs(m.z - cur) > Z_TOL):
            cur = m.z
            zs.append(m.z)
        group.append(len(zs) - 1 if cur is not None else 0)
    n = len(zs)
    g10 = [0] * n
    for pos in g10_marks:
        g10[group[pos - 1] if pos > 0 else 0] += 1
    out = []
    for g in range(n):
        ms = [m for m, gi in zip(moves, group) if gi == g]
        flows = [m.flow for m in ms if m.flow is not None]
        height = None
        if g > 0:
            height = zs[g] - (zs[g - 1] if g > 1 else 0.0)
        out.append(Layer(
            g, zs[g], height,
            math.fsum(m.de for m in ms if m.de > 0),
            math.fsum(m.t_accel for m in ms),
            math.fsum(m.t_feed for m in ms),
            max(flows) if flows else None,
            sum(1 for m in ms if m.kind == "retract") + g10[g]))
    return out[0], out[1:]
