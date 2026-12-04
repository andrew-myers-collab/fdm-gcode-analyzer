import os

from fdm_gcode_analyzer.cli import analyze
from fdm_gcode_analyzer.machine import Config, replay

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def sample(name):
    return os.path.join(ROOT, "samples", name)


def read_sample(name):
    with open(sample(name), encoding="utf-8") as fh:   # text mode: CRLF safe
        return fh.read().splitlines()


def run(text, **kw):
    return analyze(text.splitlines(), Config(**kw))


def moves(text, **kw):
    return replay(text.splitlines(), Config(**kw)).moves


def ids(analysis):
    return [f.id for f in analysis.findings]
