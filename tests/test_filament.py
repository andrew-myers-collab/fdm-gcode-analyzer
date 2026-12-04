import math
import unittest

from .helpers import run
from fdm_gcode_analyzer.machine import filament_area

SIDE = "G1 X0 Y0 F6000\nG1 Z0.2\nG1 X20 E0.665 F1800\n"


class FilamentTests(unittest.TestCase):
    def test_area_for_two_diameters(self):
        self.assertAlmostEqual(filament_area(1.75), 2.40528, places=4)
        self.assertAlmostEqual(filament_area(2.85), math.pi * 1.425 ** 2)

    def test_filament_is_extruded_minus_retracted(self):
        a = run(SIDE + "G1 E0.465 F2100\n")
        t = a.totals
        self.assertAlmostEqual(t["extruded_mm"], 0.665)
        self.assertAlmostEqual(t["retracted_mm"], 0.2)
        self.assertAlmostEqual(t["filament_mm"], 0.465)

    def test_mass_for_density(self):
        t = run(SIDE).totals
        vol = 0.665 * filament_area(1.75)
        self.assertAlmostEqual(t["volume_mm3"], vol)
        self.assertAlmostEqual(t["mass_g"], vol / 1000 * 1.24)
        t2 = run(SIDE, density=1.0).totals
        self.assertAlmostEqual(t2["mass_g"], vol / 1000)

    def test_flow_of_one_side(self):
        t = run(SIDE).totals
        self.assertAlmostEqual(t["peak_flow_mm3_s"], 2.399, places=3)

    def test_peak_flow_line_number(self):
        text = SIDE + "G1 X40 E1.0 F1800\nG1 X60 E1.4 F3000\n"
        t = run(text).totals
        self.assertEqual(t["peak_flow_line"], 5)   # 0.4 mm over 20 mm at 50 mm/s


if __name__ == "__main__":
    unittest.main()
