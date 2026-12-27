"""Run with:  python -m unittest"""

import csv
import math
import unittest
from pathlib import Path

import qwt

DATA = Path(__file__).parent / "data"

# Sizes used in the project, from Keysight ADS LineCalc at 2 GHz.
FEED = qwt.Line(1.85811, 22.9406)
TRANSFORMER = qwt.Line(1.00757, 23.5122)
LOAD = qwt.Line(0.45844, 48.1735)
LOSSLESS = qwt.Board(tan_d=0, sigma=0)


class Impedance(unittest.TestCase):
    def test_transformer_impedance(self):
        self.assertAlmostEqual(qwt.transformer_impedance(50, 100), 70.71, places=2)

    def test_rejects_impossible_loads(self):
        for load in (0, -20):
            with self.assertRaises(ValueError):
                qwt.transformer_impedance(50, load)

    def test_bandwidth_formula(self):
        self.assertAlmostEqual(qwt.fractional_bandwidth(50, 100, 0.1) * 2, 0.734, places=3)
        self.assertEqual(qwt.fractional_bandwidth(50, 50, 0.1), 2.0)


class Microstrip(unittest.TestCase):
    def test_sizes_agree_with_linecalc(self):
        for z, part, ads in ((50, 0.25, FEED), (70.71, 0.25, TRANSFORMER), (100, 0.5, LOAD)):
            with self.subTest(impedance=z):
                line = qwt.design_line(z, part, 2)
                self.assertLess(abs(line.width / ads.width - 1), 0.01)
                self.assertLess(abs(line.length / ads.length - 1), 0.002)

    def test_width_and_impedance_are_inverse(self):
        for z in (30, 50, 75, 120):
            self.assertAlmostEqual(qwt.microstrip(qwt.width_for(z, 2), 2)[0], z, places=6)

    def test_rejects_impossible_impedance(self):
        with self.assertRaises(ValueError):
            qwt.width_for(1000, 2)


class Network(unittest.TestCase):
    def test_without_transformer(self):
        # The half-wave load line repeats the 100 ohm load, so |S11| is near 1/3.
        s11, _ = qwt.simulate([FEED, LOAD], 50, 100, 2)
        self.assertAlmostEqual(abs(s11), 1 / 3, delta=0.01)

    def test_transformer_removes_the_reflection(self):
        s11, _ = qwt.simulate([FEED, TRANSFORMER, LOAD], 50, 100, 2)
        self.assertLess(qwt.db(s11), -45)

    def test_power_is_conserved_without_loss(self):
        for f in (1, 1.5, 2, 2.7):
            s11, s21 = qwt.simulate([FEED, TRANSFORMER, LOAD], 50, 100, f, LOSSLESS)
            self.assertAlmostEqual(abs(s11) ** 2 + abs(s21) ** 2, 1, places=9)

    def test_follows_the_ads_sweep(self):
        with open(DATA / "ads_s11.csv", newline="") as file:
            rows = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(file)]
        self.assertEqual(len(rows), 101)
        for row in rows:
            f = row["freq_GHz"]
            before = qwt.db(qwt.simulate([FEED, LOAD], 50, 100, f)[0])
            self.assertAlmostEqual(before, row["S11_without_dB"], delta=0.15)
            if abs(f - 2) > 0.1:    # in the notch, tiny errors become many dB
                after = qwt.db(qwt.simulate([FEED, TRANSFORMER, LOAD], 50, 100, f)[0])
                self.assertAlmostEqual(after, row["S11_with_dB"], delta=0.5)


class SavedResults(unittest.TestCase):
    def test_cst_file_is_the_lossless_run_quoted_in_the_readme(self):
        with open(DATA / "cst_matched.csv", newline="") as file:
            rows = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(file)]
        at_2 = min(rows, key=lambda row: abs(row["freq_GHz"] - 2))
        self.assertAlmostEqual(at_2["S11_dB"], -22.36, places=2)
        for row in rows:
            power = 10 ** (row["S11_dB"] / 10) + 10 ** (row["S21_dB"] / 10)
            self.assertTrue(math.isclose(power, 1, abs_tol=2e-3))


if __name__ == "__main__":
    unittest.main()
