"""Split one G-code line into a command and its numeric words."""
import re
from dataclasses import dataclass, field
from typing import Optional

from .checks import ERROR, Finding

_WORD = re.compile(r"([A-Za-z])\s*([^A-Za-z\s]*)")
_NUM = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)$")
_PAREN = re.compile(r"\([^)]*\)?")


@dataclass
class Parsed:
    line_no: int
    cmd: Optional[str] = None          # for example "G1" or "M82"
    args: dict = field(default_factory=dict)  # letter -> float or None
    error: Optional[Finding] = None
    empty: bool = False


def strip_line(raw):
    """Remove comments, the checksum, and outer space."""
    text = raw.split(";", 1)[0]
    text = _PAREN.sub("", text)       # an unclosed "(" runs to line end
    return text.split("*", 1)[0].strip()


def _error(line_no, message):
    return Finding("GCA001", ERROR, line_no, message + "; line skipped")


def parse_line(raw, line_no):
    p = Parsed(line_no)
    text = strip_line(raw)
    if not text:
        p.empty = True
        return p
    words = [(a.upper(), b) for a, b in _WORD.findall(text)]
    if words and words[0][0] == "N":
        words = words[1:]             # drop the line number
        if not words:
            p.empty = True
            return p
    cmd_i = next((i for i, w in enumerate(words) if w[0] in "GMT"), None)
    if cmd_i is None:
        p.error = _error(line_no, "no command letter")
        return p
    letter, val = words[cmd_i]
    if not _NUM.match(val):
        p.error = _error(line_no, f"bad number in word '{letter}{val}'")
        return p
    num = float(val)
    p.cmd = f"{letter}{int(num)}" if num == int(num) else f"{letter}{num:g}"
    for i, (letter, val) in enumerate(words):
        if i == cmd_i:
            continue
        if val == "" and p.cmd == "G28":
            p.args[letter] = None     # G28 axes carry no value
        elif _NUM.match(val):
            p.args[letter] = float(val)
        else:
            p.cmd = None
            p.error = _error(line_no, f"bad number in word '{letter}{val}'")
            return p
    return p
