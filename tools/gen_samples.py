"""Write the synthetic sample files. Stdlib only, no random numbers."""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "samples")


def fmt(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


def square():
    lines = ["; synthetic 3-layer square, 20 mm sides",
             "G21", "G90", "M82", "G92 E0", "G28",
             "G1 Z0.2 F600", "G1 X10 Y10 F6000"]
    e = 0.0
    for layer in range(3):
        z = 0.2 * (layer + 1)
        if layer:
            e -= 0.8
            lines.append(f"G1 E{fmt(e)} F2100 ; retract")
            lines.append(f"G1 Z{fmt(z)} F600")
            e += 0.8
            lines.append(f"G1 E{fmt(e)} F2100 ; prime")
        lines.append(f"; layer {layer + 1}")
        for x, y in ((30, 10), (30, 30), (10, 30), (10, 10)):
            e += 0.665
            lines.append(f"G1 X{x} Y{y} E{fmt(e)} F1800")
    e -= 0.8
    lines += [f"G1 E{fmt(e)} F2100 ; retract", "G1 Z10 F600", "M84"]
    return lines


DEFECTS = """\
; synthetic file with one planted defect per check
G21
G90
M82
G92 E0
G1 X5 Y5 ; no feed set yet (GCA004)
G1 Z0.2 F1800
G1 X1.2.3 Y5 ; bad number (GCA001)
G2 X10 Y10 I5 J0 ; arc (GCA003)
G1 X10 Y10
G1 X30 Y10 E0.665 F12000 ; flow above limit (GCA006)
G10 ; firmware retract (GCA007)
G1 Z0 F600
G1 X10 Y10 F6000
G1 X30 Y10 E1.33 F1800 ; extrude at Z0 (GCA008)
G1 Z0.2 F600
G1 X250 Y10 E1.995 F1800 ; outside bed (GCA010)
T1 ; tool change (GCA002)
"""

TRAVEL = """\
; synthetic travel-only file (GCA009)
G21
G90
G28
G1 X10 Y10 F6000
G1 X50 Y10
G1 X50 Y50
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    files = {"square.gcode": "\n".join(square()) + "\n",
             "defects.gcode": DEFECTS, "travel_only.gcode": TRAVEL}
    for name, text in files.items():
        with open(os.path.join(OUT, name), "w", encoding="ascii", newline="\n") as fh:
            fh.write(text)


if __name__ == "__main__":
    main()
