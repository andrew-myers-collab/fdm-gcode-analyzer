import contextlib
import io
import json
import unittest

from .helpers import sample
from fdm_gcode_analyzer.cli import main


def run_cli(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def test_demo_values_match_reference(self):
        code, out, _ = run_cli("summary", sample("square.gcode"), "--format", "json")
        t = json.loads(out)["totals"]
        self.assertEqual(code, 0)
        self.assertEqual(t["moves"], 22)
        self.assertAlmostEqual(t["time_feed_s"], 9.2557, places=4)
        self.assertAlmostEqual(t["time_accel_s"], 9.9243, places=4)
        self.assertAlmostEqual(t["extruded_mm"], 9.58, places=4)
        self.assertAlmostEqual(t["retracted_mm"], 2.40, places=4)
        self.assertAlmostEqual(t["filament_mm"], 7.18, places=4)
        self.assertAlmostEqual(t["volume_mm3"], 17.270, places=3)
        self.assertAlmostEqual(t["mass_g"], 0.0214, places=4)
        self.assertAlmostEqual(t["peak_flow_mm3_s"], 2.399, places=3)
        self.assertEqual((t["retractions"], t["layers"]), (3, 3))
        d = json.loads(out)
        self.assertAlmostEqual(d["layers"][0]["t_accel_s"], 2.9298, places=4)
        self.assertAlmostEqual(d["layers"][2]["t_accel_s"], 3.7932, places=4)
        self.assertAlmostEqual(d["preamble"]["t_accel_s"], 0.2714, places=4)

    def test_text_summary_and_exit_0(self):
        code, out, _ = run_cli("summary", sample("square.gcode"))
        self.assertEqual(code, 0)
        for text in ("Time (accel)  0:00:10  (9.92 s)", "Filament  7.18 mm",
                     "Mass  0.021 g", "Peak flow  2.40 mm3/s (line ",
                     "Retractions  3", "Layers  3", "GCA002 warning line 32"):
            self.assertIn(text, out)

    def test_exit_codes(self):
        self.assertEqual(run_cli("summary", sample("defects.gcode"))[0], 1)
        code, out, _ = run_cli("check", sample("defects.gcode"))
        self.assertEqual(code, 1)
        self.assertIn("GCA006 warning line 11: flow 16.00 mm3/s > 15.00", out)
        self.assertEqual(run_cli("check", sample("square.gcode"))[0], 3)
        self.assertEqual(run_cli("summary", "no_such_file.gcode")[0], 2)
        self.assertEqual(run_cli("summary", sample("square.gcode"), "--bed", "x")[0], 2)
        self.assertEqual(run_cli("summary")[0], 2)

    def test_layers_csv_header(self):
        code, out, _ = run_cli("layers", sample("square.gcode"), "--format", "csv")
        rows = out.splitlines()
        self.assertEqual(code, 0)
        self.assertEqual(rows[0], "index,z,height,extruded_mm,t_accel_s,"
                                  "t_feed_s,peak_flow,retractions")
        self.assertEqual(len(rows), 5)       # header, preamble, 3 layers
        self.assertTrue(rows[1].startswith("pre,"))


if __name__ == "__main__":
    unittest.main()
