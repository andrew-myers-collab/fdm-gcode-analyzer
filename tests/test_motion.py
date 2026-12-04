import math
import unittest

from .helpers import moves, run
from fdm_gcode_analyzer.motion import accel_time, feed_only_time


class MotionTests(unittest.TestCase):
    def test_feed_only(self):
        self.assertAlmostEqual(feed_only_time(20, 1800), 20 / 30)

    def test_trapezoid_branch(self):
        # v = 30 mm/s, v^2/a = 0.9 mm, so 20 mm is a trapezoid
        self.assertAlmostEqual(accel_time(20, 1800, 1000), 20 / 30 + 0.03)

    def test_triangle_branch(self):
        self.assertAlmostEqual(accel_time(0.5, 1800, 1000), 2 * math.sqrt(0.5 / 1000))

    def test_boundary_branches_agree(self):
        d = 0.9                                   # D = v^2 / a
        self.assertAlmostEqual(accel_time(d, 1800, 1000), d / 30 + 0.03)
        self.assertAlmostEqual(2 * math.sqrt(d / 1000), d / 30 + 0.03)

    def test_e_only_move_uses_abs_de(self):
        m = moves("G1 E-0.8 F2100")[0]
        self.assertAlmostEqual(m.t_feed, 0.8 / 35)
        self.assertAlmostEqual(m.t_accel, 2 * math.sqrt(0.8 / 1000))

    def test_feed_zero_gca011(self):
        a = run("G1 X10 F0")
        self.assertIn("GCA011", [f.id for f in a.findings])
        m = moves("G1 X10 F0")[0]
        self.assertEqual((m.t_feed, m.t_accel), (0.0, 0.0))

    def test_dwell_in_both_totals(self):
        a = run("G4 P500\nG4 S1")
        self.assertAlmostEqual(a.totals["time_feed_s"], 1.5)
        self.assertAlmostEqual(a.totals["time_accel_s"], 1.5)


if __name__ == "__main__":
    unittest.main()
