"""Findings and the checks that need the whole move list."""
from dataclasses import dataclass
from typing import Optional

ERROR, WARNING, INFO = "error", "warning", "info"


@dataclass
class Finding:
    id: str
    severity: str
    line: Optional[int]
    message: str

    def text(self):
        if self.line is None:
            return f"{self.id} {self.severity}: {self.message}"
        return f"{self.id} {self.severity} line {self.line}: {self.message}"

    def as_dict(self):
        return {"id": self.id, "severity": self.severity,
                "line": self.line, "message": self.message}


def check_moves(moves, cfg):
    """Return GCA006, GCA008, GCA009 and GCA010 findings."""
    out = []
    bx, by = cfg.bed
    n_extrude = 0
    for m in moves:
        if m.kind != "extrude":
            continue
        n_extrude += 1
        if m.flow is not None and m.flow > cfg.max_flow:
            out.append(Finding("GCA006", WARNING, m.line_no,
                               f"flow {m.flow:.2f} mm3/s > {cfg.max_flow:.2f}"))
        if m.z <= 0:
            out.append(Finding("GCA008", WARNING, m.line_no,
                               f"extrude move at z {m.z:.3f} mm (z <= 0)"))
        if m.x < 0 or m.x > bx or m.y < 0 or m.y > by:
            out.append(Finding("GCA010", WARNING, m.line_no,
                               f"extrude ends at X{m.x:.2f} Y{m.y:.2f}, "
                               f"outside bed {bx:g}x{by:g}"))
    if n_extrude == 0:
        out.append(Finding("GCA009", ERROR, None, "file has no extrude moves"))
    return out


def sort_findings(findings):
    """Order by line number; findings without a line go last."""
    return sorted(findings, key=lambda f: (f.line is None, f.line or 0))


def exit_code(findings, warn_code=0):
    """1 for any error, else warn_code for any warning, else 0."""
    if any(f.severity == ERROR for f in findings):
        return 1
    if any(f.severity == WARNING for f in findings):
        return warn_code
    return 0
