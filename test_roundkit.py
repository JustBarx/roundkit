import itertools
import random
import unittest
from decimal import Decimal
from fractions import Fraction
from math import ceil, floor

from roundkit import round_table_2d, round_vector, verify_table_2d, verify_vector


def _brute_force_2d_exists(table, base, grand_total=None):
    b = Fraction(str(base))
    R, C = len(table), len(table[0])
    A = [[Fraction(str(v)) for v in row] for row in table]
    choices = []
    for i in range(R):
        for j in range(C):
            q = A[i][j] / b
            lo, hi = floor(q) * b, ceil(q) * b
            choices.append([lo] if lo == hi else [lo, hi])
    r_bounds = [(floor(sum(A[i]) / b) * b, ceil(sum(A[i]) / b) * b) for i in range(R)]
    c_bounds = [(floor(sum(A[i][j] for i in range(R)) / b) * b, ceil(sum(A[i][j] for i in range(R)) / b) * b) for j in range(C)]
    g_lo = floor(sum(A[i][j] for i in range(R) for j in range(C)) / b) * b
    g_hi = ceil(sum(A[i][j] for i in range(R) for j in range(C)) / b) * b

    for prod in itertools.product(*choices):
        Y = [list(prod[i * C:(i + 1) * C]) for i in range(R)]
        if any(not (r_bounds[i][0] <= sum(Y[i]) <= r_bounds[i][1]) for i in range(R)):
            continue
        if any(not (c_bounds[j][0] <= sum(Y[i][j] for i in range(R)) <= c_bounds[j][1]) for j in range(C)):
            continue
        g = sum(sum(row) for row in Y)
        if not (g_lo <= g <= g_hi):
            continue
        if grand_total is not None and g != Fraction(str(grand_total)):
            continue
        return True
    return False


class TestRoundKit(unittest.TestCase):
    def test_vector_rounding_and_infeasible(self):
        res = round_vector(["1.4", "1.4", "1.2"], base=1)
        self.assertTrue(verify_vector(["1.4", "1.4", "1.2"], res, base=1))
        self.assertEqual(sum(res.values), Fraction(4))

        bad = round_vector([1, 2], total=4, base=1)
        self.assertEqual(bad.status, "infeasible")

    def test_base5_privacy_example(self):
        res = round_table_2d([[3, 7], [2, 9]], base=5)
        self.assertTrue(verify_table_2d([[3, 7], [2, 9]], res, base=5))
        self.assertEqual(res.grand_total, Fraction(20))

    def test_financial_cents_and_decimal(self):
        table = [[Decimal("10.004"), Decimal("20.006")], [Decimal("5.555"), Decimal("4.435")]]
        res = round_table_2d(table, base=Decimal("0.01"))
        self.assertTrue(verify_table_2d(table, res, base="0.01"))
        self.assertEqual(res.grand_total, Decimal("40.00"))

    def test_percentage_breakdown_pinned_100(self):
        table = [[33.33, 16.67], [25.0, 25.0]]
        res = round_table_2d(table, base=1, grand_total=100)
        self.assertTrue(verify_table_2d(table, res, base=1, grand_total=100))

    def test_negative_zero_empty_and_1d_shapes(self):
        for tbl in ([], [[]], [[1.4, -2.6]], [[1.4], [-2.6]], [[-3, -7], [-2, -9]]):
            b = 5 if tbl == [[-3, -7], [-2, -9]] else 1
            res = round_table_2d(tbl, base=b)
            self.assertTrue(verify_table_2d(tbl, res, base=b))

    def test_non_finite_and_bool_rejected(self):
        with self.assertRaises(ValueError):
            round_table_2d([[float("nan"), 1.0]])
        with self.assertRaises(ValueError):
            round_vector([Decimal("Inf"), 1])
        with self.assertRaises(TypeError):
            round_vector([True, 1])

    def test_random_tables_and_bruteforce_oracle(self):
        rng = random.Random(42)
        denoms = [2, 4, 5, 10]
        shapes = [(2, 2), (2, 3), (3, 3)]
        for _ in range(300):
            r, c = rng.choice(shapes)
            d = rng.choice(denoms)
            table = [[Fraction(rng.randint(-10, 20), d) for _ in range(c)] for _ in range(r)]
            res = round_table_2d(table, base=1)
            self.assertTrue(verify_table_2d(table, res, base=1))

        # Brute-force cross-check on 2x2 and 2x3 including pinned grand totals
        for _ in range(60):
            r, c = rng.choice([(2, 2), (2, 3)])
            table = [[Fraction(rng.randint(0, 12), 4) for _ in range(c)] for _ in range(r)]
            raw = sum(sum(row) for row in table)
            for gt in (floor(raw), ceil(raw)):
                res = round_table_2d(table, base=1, grand_total=gt)
                exists = _brute_force_2d_exists(table, 1, grand_total=gt)
                self.assertEqual(res.status == "exact", exists)
                if exists:
                    self.assertTrue(verify_table_2d(table, res, base=1, grand_total=gt))


if __name__ == "__main__":
    unittest.main()
