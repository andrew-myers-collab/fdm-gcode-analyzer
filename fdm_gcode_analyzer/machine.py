"""Modal state and replay of a G-code file."""
import math
from dataclasses import dataclass, field
from typing import Optional

from .checks import INFO, WARNING, Finding
from .motion import accel_time, feed_only_time
from .parser import parse_line

EPS = 1e-9
INCH = 25.4
SUPPORTED = {"G0", "G1", "G4", "G10", "G11", "G20", "G21", "G28",
             "G90", "G91", "G92", "M82", "M83"}


@dataclass
class Config:
    diameter: float = 1.75
    density: float = 1.24
    accel: float = 1000.0
    default_feed: float = 1500.0
    max_flow: float = 15.0
    bed: tuple = (220.0, 220.0)


@dataclass
class Move:
    line_no: int
    kind: str          # travel, extrude, retract, prime, dwell
    dxyz: float
    de: float
    feed: Optional[float]
    t_feed: float
    t_accel: float
    flow: Optional[float]
    z: float
    x: float = 0.0
    y: float = 0.0


@dataclass
class Result:
    moves: list = field(default_factory=list)
    findings: list = field(default_factory=list)
    g10_marks: list = field(default_factory=list)  # move count at each G10


def filament_area(diameter):
    return math.pi * (diameter / 2.0) ** 2


class Machine:
    def __init__(self, cfg):
        self.cfg = cfg
        self.area = filament_area(cfg.diameter)
        self.x = self.y = self.z = self.e = 0.0
        self.feed = None
        self.abs_xyz = True
        self.abs_e = True
        self.unit = "mm"
        self.res = Result()
        self._warned_feed = False
        self._warned_inch = False

    def _find(self, fid, sev, line, msg):
        self.res.findings.append(Finding(fid, sev, line, msg))

    def feed_line(self, raw, line_no):
        p = parse_line(raw, line_no)
        if p.error:
            self.res.findings.append(p.error)
            return
        if p.empty:
            return
        cmd, a = p.cmd, p.args
        if cmd in ("G0", "G1", "G2", "G3"):
            if cmd in ("G2", "G3"):
                self._find("GCA003", WARNING, line_no,
                           f"arc {cmd} treated as a straight line to its end point")
            self._move(line_no, a)
        elif cmd == "G4":
            self._dwell(line_no, a)
        elif cmd == "G10":
            self.res.g10_marks.append(len(self.res.moves))
            self._find("GCA007", INFO, line_no,
                       "G10 firmware retract; length unknown, counted only")
        elif cmd == "G11":
            pass
        elif cmd == "G20":
            self.unit = "inch"
            if not self._warned_inch:
                self._warned_inch = True
                self._find("GCA005", INFO, line_no, "G20 inch units in use")
        elif cmd == "G21":
            self.unit = "mm"
        elif cmd == "G28":
            axes = [k for k in "XYZ" if k in a] or ["X", "Y", "Z"]
            for k in axes:
                setattr(self, k.lower(), 0.0)
        elif cmd == "G90":
            self.abs_xyz = True
        elif cmd == "G91":
            self.abs_xyz = False
        elif cmd == "G92":
            self._set_position(a)
        elif cmd == "M82":
            self.abs_e = True
        elif cmd == "M83":
            self.abs_e = False
        else:
            self._find("GCA002", WARNING, line_no, f"unsupported command {cmd}; ignored")

    def _scale(self):
        return INCH if self.unit == "inch" else 1.0

    def _set_position(self, a):
        s = self._scale()
        axes = [k for k in "XYZE" if k in a]
        if not axes:
            self.x = self.y = self.z = self.e = 0.0
            return
        for k in axes:
            if a[k] is not None:
                setattr(self, k.lower(), a[k] * s)

    def _dwell(self, line_no, a):
        sec = (a.get("P") or 0.0) / 1000.0 + (a.get("S") or 0.0)
        self.res.moves.append(Move(line_no, "dwell", 0.0, 0.0, None, sec, sec,
                                   None, self.z, self.x, self.y))

    def _target(self, a, axis, cur, absolute, s):
        v = a.get(axis)
        if v is None:
            return cur
        return v * s if absolute else cur + v * s

    def _move(self, line_no, a):
        s = self._scale()
        if a.get("F") is not None:
            self.feed = a["F"] * s
        nx = self._target(a, "X", self.x, self.abs_xyz, s)
        ny = self._target(a, "Y", self.y, self.abs_xyz, s)
        nz = self._target(a, "Z", self.z, self.abs_xyz, s)
        ne = self._target(a, "E", self.e, self.abs_e, s)
        dxyz = math.sqrt((nx - self.x) ** 2 + (ny - self.y) ** 2 + (nz - self.z) ** 2)
        de = ne - self.e
        self.x, self.y, self.z, self.e = nx, ny, nz, ne
        if dxyz <= EPS and abs(de) <= EPS:
            return                      # no motion, no record
        if abs(de) <= EPS:
            de = 0.0
        if dxyz <= EPS:
            dxyz = 0.0
        if de < 0:
            kind = "retract"
        elif de > 0:
            kind = "extrude" if dxyz > 0 else "prime"
        else:
            kind = "travel"
        feed = self.feed
        if feed is None:
            feed = self.cfg.default_feed
            if not self._warned_feed:
                self._warned_feed = True
                self._find("GCA004", WARNING, line_no,
                           f"move with no feed set; using default {feed:g} mm/min")
        t_feed = t_accel = 0.0
        flow = None
        if feed <= 0:
            self._find("GCA011", WARNING, line_no,
                       "feed <= 0 on a move; time 0 and no flow")
        else:
            dist = dxyz if dxyz > 0 else abs(de)
            t_feed = feed_only_time(dist, feed)
            t_accel = accel_time(dist, feed, self.cfg.accel)
            if kind == "extrude":
                flow = de * self.area / t_feed
        self.res.moves.append(Move(line_no, kind, dxyz, de, feed, t_feed,
                                   t_accel, flow, nz, nx, ny))


def replay(lines, cfg):
    m = Machine(cfg)
    for i, raw in enumerate(lines, 1):
        m.feed_line(raw, i)
    return m.res


def totals(res, cfg):
    """Totals for the whole file. Layer count comes from the caller."""
    moves = res.moves
    ext = math.fsum(m.de for m in moves if m.de > 0)
    ret = math.fsum(-m.de for m in moves if m.de < 0)
    filament = ext - ret
    volume = filament * filament_area(cfg.diameter)
    flows = [(m.flow, m.line_no) for m in moves if m.flow is not None]
    peak, peak_line = max(flows, key=lambda f: f[0]) if flows else (None, None)
    return {
        "moves": len(moves),
        "time_feed_s": math.fsum(m.t_feed for m in moves),
        "time_accel_s": math.fsum(m.t_accel for m in moves),
        "extruded_mm": ext,
        "retracted_mm": ret,
        "filament_mm": filament,
        "volume_mm3": volume,
        "mass_g": volume / 1000.0 * cfg.density,
        "peak_flow_mm3_s": peak,
        "peak_flow_line": peak_line,
        "retractions": sum(1 for m in moves if m.kind == "retract") + len(res.g10_marks),
    }
