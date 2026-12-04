import unittest

from .helpers import read_sample, run
from fdm_gcode_analyzer.cli import analyze
from fdm_gcode_analyzer.machine import Config

TWO = ("G1 X0 Y0 F6000\nG1 Z0.2\nG1 X10 E0.4 F1800\n"
       "G1 E-0.5 F2100\nG1 Z0.7\nG1 X20 Y5\nG1 Z0.4\nG1 E0.4\n"
       "G1 X30 E0.8\nG1 Z0.8\nG1 X40 E1.2\n")


class LayerTests(unittest.TestCase):
    def test_zhop_does_not_start_layer(self):
        a = run(TWO)
        self.assertEqual([round(l.z, 3) for l in a.layers], [0.2, 0.4, 0.8])

    def test_preamble_row(self):
        a = run(TWO)
        self.assertEqual(a.preamble.index, 0)
        self.assertGreater(a.preamble.t_accel_s, 0)
        self.assertEqual(a.preamble.extruded_mm, 0)

    def test_layer_heights(self):
        a = run(TWO)
        self.assertAlmostEqual(a.layers[0].height, 0.2)
        self.assertAlmostEqual(a.layers[1].height, 0.2)
        self.assertAlmostEqual(a.layers[2].height, 0.4)

    def test_layer_times_sum_to_total(self):
        a = analyze(read_sample("square.gcode"), Config())
        acc = a.preamble.t_accel_s + sum(l.t_accel_s for l in a.layers)
        fd = a.preamble.t_feed_s + sum(l.t_feed_s for l in a.layers)
        self.assertAlmostEqual(acc, a.totals["time_accel_s"])
        self.assertAlmostEqual(fd, a.totals["time_feed_s"])
        self.assertEqual(sum(l.retractions for l in a.layers) + a.preamble.retractions,
                         a.totals["retractions"])


if __name__ == "__main__":
    unittest.main()
