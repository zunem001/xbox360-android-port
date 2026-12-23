"""Synthetic edge cases for windowbench. No Android device required."""
import tempfile
import unittest
from pathlib import Path
from windowbench import fixed_window, pace


class Windows(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.trace = Path(tmp.name)/"test.csv"
        self.trace.write_text("present_ns,segment\n900000000,0\n1000000000,0\n"
                              "1500000000,0\n2000000000,0\n3000000000,0\n"
                              "5000000000,0\n5500000000,1\n",encoding="utf-8")

    def test_inclusive_left_exclusive_right(self):
        result = fixed_window(self.trace,1,4,1)
        self.assertEqual(result["presents_per_second"],[2,1,1,0])
        self.assertEqual(result["fixed_fps"],1.0)
        self.assertEqual(result["longest_run_at_target_s"],3)
        self.assertEqual(result["seconds_at_target"],3)

    def test_reject_unbracketed_or_gapped_trace(self):
        with self.assertRaises(ValueError):
            fixed_window(self.trace,1,5)
        self.trace.write_text(self.trace.read_text().replace("5000000000,0","5000000000,1"))
        with self.assertRaises(ValueError):
            fixed_window(self.trace,1,4)

    def test_one_empty_second(self):
        result = fixed_window(self.trace,4,1)
        self.assertEqual(result["fixed_fps"],0)
        self.assertIsNone(result["intervals"])
        self.assertEqual(result["largest_gap_in_window"], {
            "ms": 1000, "start_ns": 3000000000, "end_ns": 5000000000, "crosses_edge": True})

    def test_device_clock_and_edge_gap(self):
        result = fixed_window(self.trace,1,3)
        self.assertEqual(result["intervals"]["worst_start_ns"], 2000000000)
        self.assertEqual(result["intervals"]["worst_end_ns"], 3000000000)
        self.assertEqual(result["intervals"]["worst_at_s"], 1.0)
        self.trace.write_text("present_ns\n900000000\n1100000000\n1300000000\n"
                              "1400000000\n2500000000\n",encoding="utf-8")
        result = fixed_window(self.trace,1,1)
        self.assertEqual(result["largest_gap_in_window"]["ms"], 600)
        self.assertTrue(result["largest_gap_in_window"]["crosses_edge"])
        self.assertEqual(result["intervals"]["worst_ms"], 200)

    def test_pace(self):
        self.assertAlmostEqual(pace(120,60,240,60)["relative_pace"],0.5)
        with self.assertRaises(ValueError):
            pace(1,0,1,1)


if __name__=="__main__":
    unittest.main()
