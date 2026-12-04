import unittest

from .helpers import ids, read_sample, run
from fdm_gcode_analyzer.cli import analyze
from fdm_gcode_analyzer.machine import Config

FAST = "G1 X0 Y0 Z0.2 F6000\nG1 X20 E0.665 F12000\nG1 X0 E1.33\n"


class CheckTests(unittest.TestCase):
    def test_every_planted_id_fires(self):
        a = analyze(read_sample("defects.gcode"), Config())
        found = set(ids(a))
        for fid in ("GCA001", "GCA002", "GCA003", "GCA004",
                    "GCA006", "GCA007", "GCA008", "GCA010"):
            self.assertIn(fid, found)

    def test_gca009_on_travel_only(self):
        a = analyze(read_sample("travel_only.gcode"), Config())
        self.assertIn("GCA009", ids(a))

    def test_gca006_fires_per_move(self):
        self.assertEqual(ids(run(FAST)).count("GCA006"), 2)

    def test_gca004_fires_once(self):
        self.assertEqual(ids(run("G1 X1\nG1 X2\nG1 X3 F600")).count("GCA004"), 1)

    def test_gca005_and_unsupported_and_max_flow_option(self):
        a = run("G20\nG1 X1 Y1 Z0.01 F600\nG1 X2 E0.01\nM104 S200")
        self.assertIn("GCA005", ids(a))
        self.assertIn("GCA002", ids(a))
        self.assertNotIn("GCA006", ids(run(FAST, max_flow=100)))


if __name__ == "__main__":
    unittest.main()
