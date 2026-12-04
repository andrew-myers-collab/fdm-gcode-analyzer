"""Text, CSV and JSON output."""
import csv
import io
import json
import math


def hms(sec):
    """H:MM:SS, rounded to the nearest second."""
    n = int(math.floor(sec + 0.5))
    return f"{n // 3600}:{n % 3600 // 60:02d}:{n % 60:02d}"


def _time(sec):
    return f"{hms(sec)}  ({sec:.2f} s)"


def summary_text(t, n_layers, findings):
    if t["peak_flow_mm3_s"] is None:
        peak = "n/a"
    else:
        peak = f"{t['peak_flow_mm3_s']:.2f} mm3/s (line {t['peak_flow_line']})"
    rows = [
        ("Moves", str(t["moves"])),
        ("Time (feed-only)", _time(t["time_feed_s"])),
        ("Time (accel)", _time(t["time_accel_s"])),
        ("Filament", f"{t['filament_mm']:.2f} mm  (extruded {t['extruded_mm']:.2f} mm, "
                     f"retracted {t['retracted_mm']:.2f} mm)"),
        ("Volume", f"{t['volume_mm3']:.3f} mm3"),
        ("Mass", f"{t['mass_g']:.3f} g"),
        ("Peak flow", peak),
        ("Retractions", str(t["retractions"])),
        ("Layers", str(n_layers)),
    ]
    lines = [f"{k}  {v}" for k, v in rows]
    lines += [f.text() for f in findings]
    return "\n".join(lines) + "\n"


def _num(v, fmt):
    return "" if v is None else format(v, fmt)


def _label(layer):
    return "pre" if layer.index == 0 else str(layer.index)


def layers_text(preamble, layers, findings, show_pre):
    head = (f"{'Layer':>5}  {'Z mm':>8}  {'Height':>7}  {'Extruded':>9}  "
            f"{'Accel s':>9}  {'Feed s':>9}  {'Peak flow':>9}  {'Retr':>4}")
    out = [head]
    rows = ([preamble] if show_pre else []) + layers
    for r in rows:
        out.append(f"{_label(r):>5}  {_num(r.z, '8.3f'):>8}  {_num(r.height, '7.3f'):>7}  "
                   f"{r.extruded_mm:9.2f}  {r.t_accel_s:9.2f}  {r.t_feed_s:9.2f}  "
                   f"{_num(r.peak_flow, '9.2f'):>9}  {r.retractions:4d}")
    out += [f.text() for f in findings]
    return "\n".join(out) + "\n"


def layers_csv(preamble, layers, show_pre):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["index", "z", "height", "extruded_mm", "t_accel_s",
                "t_feed_s", "peak_flow", "retractions"])
    for r in ([preamble] if show_pre else []) + layers:
        w.writerow([_label(r), _num(r.z, ".4f"), _num(r.height, ".4f"),
                    f"{r.extruded_mm:.4f}", f"{r.t_accel_s:.4f}",
                    f"{r.t_feed_s:.4f}", _num(r.peak_flow, ".4f"), r.retractions])
    return buf.getvalue()


def full_json(t, n_layers, preamble, layers, findings):
    doc = {"totals": dict(t, layers=n_layers),
           "preamble": preamble.as_dict(),
           "layers": [x.as_dict() for x in layers],
           "findings": [f.as_dict() for f in findings]}
    return json.dumps(doc, indent=2) + "\n"
