import unittest

from fdm_gcode_analyzer.parser import parse_line


class ParserTests(unittest.TestCase):
    def test_words_and_case(self):
        p = parse_line("g1 x12.5 Y-3 e.5 f1800", 1)
        self.assertEqual(p.cmd, "G1")
        self.assertEqual(p.args, {"X": 12.5, "Y": -3.0, "E": 0.5, "F": 1800.0})

    def test_comments(self):
        p = parse_line("G1 X1 (move here) Y2 ; E9", 1)
        self.assertEqual(p.args, {"X": 1.0, "Y": 2.0})
        self.assertTrue(parse_line("; only a comment", 2).empty)
        self.assertTrue(parse_line("(only a comment)", 3).empty)

    def test_line_number_and_checksum_dropped(self):
        p = parse_line("N123 G1 X5*71", 1)
        self.assertEqual((p.cmd, p.args), ("G1", {"X": 5.0}))
        self.assertTrue(parse_line("N5", 2).empty)

    def test_bad_number_is_gca001(self):
        p = parse_line("G1 X1.2.3 Y5", 7)
        self.assertEqual(p.error.id, "GCA001")
        self.assertEqual(p.error.line, 7)
        self.assertIsNone(p.cmd)

    def test_no_command_letter_is_gca001(self):
        self.assertEqual(parse_line("X10 Y10", 1).error.id, "GCA001")
        self.assertEqual(parse_line("123", 1).error.id, "GCA001")

    def test_empty_line(self):
        for text in ("", "   ", "\t"):
            p = parse_line(text, 1)
            self.assertTrue(p.empty)
            self.assertIsNone(p.error)

    def test_negative_e_and_number_forms(self):
        p = parse_line("G1 E-0.8 X5. Y+.5 F2100", 1)
        self.assertEqual(p.args, {"E": -0.8, "X": 5.0, "Y": 0.5, "F": 2100.0})
        self.assertEqual(parse_line("G01", 1).cmd, "G1")


if __name__ == "__main__":
    unittest.main()
