import unittest

from .helpers import moves
from fdm_gcode_analyzer.machine import Config, Machine


def state(text):
    m = Machine(Config())
    for i, line in enumerate(text.splitlines(), 1):
        m.feed_line(line, i)
    return m


class MachineTests(unittest.TestCase):
    def test_g90_g91_axes(self):
        m = state("G1 X10 Y10 F1000\nG91\nG1 X5 Y-2\nG90\nG1 X20")
        self.assertEqual((m.x, m.y), (20.0, 8.0))

    def test_m82_m83_extruder(self):
        m = state("M82\nG1 E5 F100\nG1 E7\nM83\nG1 E1\nG1 E1")
        self.assertEqual(m.e, 9.0)

    def test_g91_leaves_e_mode(self):
        m = state("G91\nG1 E2 F100\nG1 E2")
        self.assertTrue(m.abs_e)
        self.assertEqual(m.e, 2.0)

    def test_g92_named_axes(self):
        m = state("G1 X10 Y10 E3 F1000\nG92 E0 X1")
        self.assertEqual((m.x, m.y, m.e), (1.0, 10.0, 0.0))

    def test_g92_bare_zeroes_all(self):
        m = state("G1 X10 Y10 Z2 E3 F1000\nG92")
        self.assertEqual((m.x, m.y, m.z, m.e), (0.0, 0.0, 0.0, 0.0))

    def test_g28_zeroes_xyz_only(self):
        m = state("G1 X10 Y10 Z2 E3 F1000\nG28")
        self.assertEqual((m.x, m.y, m.z, m.e), (0.0, 0.0, 0.0, 3.0))
        m = state("G1 X10 Y10 Z2 F1000\nG28 X Z")
        self.assertEqual((m.x, m.y, m.z), (0.0, 10.0, 0.0))

    def test_feed_is_modal(self):
        ms = moves("G1 X10 F600\nG1 X20\nG1 X30 F1200")
        self.assertEqual([m.feed for m in ms], [600.0, 600.0, 1200.0])

    def test_g4_p_and_s(self):
        ms = moves("G4 P250\nG4 S2")
        self.assertEqual([m.kind for m in ms], ["dwell", "dwell"])
        self.assertEqual([m.t_feed for m in ms], [0.25, 2.0])

    def test_move_classes_and_inches(self):
        ms = moves("G1 X10 F600\nG1 X20 E1\nG1 E0.2\nG1 E-1\nG1 X30 E-1.5\nG1 X40")
        self.assertEqual([m.kind for m in ms],
                         ["travel", "extrude", "retract", "retract", "retract", "travel"])
        ms = moves("G1 X10 F600\nG1 X20 E1\nG1 E1.5\nG1 X30 E1.5")
        self.assertEqual([m.kind for m in ms], ["travel", "extrude", "prime", "travel"])
        m = moves("G20\nG1 X1 F60")[0]          # 1 inch at 60 in/min
        self.assertAlmostEqual(m.dxyz, 25.4)
        self.assertAlmostEqual(m.feed, 1524.0)


if __name__ == "__main__":
    unittest.main()
