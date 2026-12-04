"""Command line: summary, layers, check."""
import argparse
import re
import sys
from dataclasses import dataclass

from . import report
from .checks import check_moves, exit_code, sort_findings
from .layers import build_layers
from .machine import Config, replay, totals


@dataclass
class Analysis:
    totals: dict
    n_layers: int
    preamble: object
    layers: list
    findings: list


def analyze(lines, cfg):
    res = replay(lines, cfg)
    pre, layers = build_layers(res.moves, res.g10_marks)
    findings = sort_findings(res.findings + check_moves(res.moves, cfg))
    return Analysis(totals(res, cfg), len(layers), pre, layers, findings)


def _parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("file")
    common.add_argument("--diameter", type=float, default=1.75, metavar="MM")
    common.add_argument("--density", type=float, default=1.24, metavar="G_CM3")
    common.add_argument("--accel", type=float, default=1000.0, metavar="MM_S2")
    common.add_argument("--default-feed", type=float, default=1500.0, metavar="MM_MIN")
    common.add_argument("--max-flow", type=float, default=15.0, metavar="MM3_S")
    common.add_argument("--bed", default="220x220", metavar="XxY")
    p = argparse.ArgumentParser(prog="fdm_gcode_analyzer", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("summary", parents=[common], help="print totals")
    s.add_argument("--format", choices=["text", "json"], default="text")
    s = sub.add_parser("layers", parents=[common], help="print one row per layer")
    s.add_argument("--format", choices=["text", "csv", "json"], default="text")
    sub.add_parser("check", parents=[common], help="print findings only")
    return p


def _config(args, parser):
    m = re.fullmatch(r"(\d+(?:\.\d+)?)[xX](\d+(?:\.\d+)?)", args.bed)
    if not m:
        parser.error("--bed must look like 220x220")
    for name in ("diameter", "density", "accel", "default_feed", "max_flow"):
        if getattr(args, name) <= 0:
            parser.error(f"--{name.replace('_', '-')} must be greater than 0")
    return Config(args.diameter, args.density, args.accel, args.default_feed,
                  args.max_flow, (float(m.group(1)), float(m.group(2))))


def main(argv=None):
    parser = _parser()
    try:
        args = parser.parse_args(argv)
        cfg = _config(args, parser)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    try:
        with open(args.file, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
    except OSError as e:
        print(f"error: cannot read {args.file}: {e.strerror}", file=sys.stderr)
        return 2
    a = analyze(lines, cfg)
    out = sys.stdout.write
    show_pre = bool(a.preamble.t_feed_s or a.preamble.retractions
                    or a.preamble.extruded_mm)
    if args.cmd == "check":
        for f in a.findings:
            out(f.text() + "\n")
        return exit_code(a.findings, warn_code=3)
    if args.format == "json":
        out(report.full_json(a.totals, a.n_layers, a.preamble, a.layers, a.findings))
    elif args.cmd == "summary":
        out(report.summary_text(a.totals, a.n_layers, a.findings))
    elif args.format == "csv":
        out(report.layers_csv(a.preamble, a.layers, show_pre))
        for f in a.findings:
            print(f.text(), file=sys.stderr)
    else:
        out(report.layers_text(a.preamble, a.layers, a.findings, show_pre))
    return exit_code(a.findings)
