"""Reproducible sanity checks and timing benchmark for RoundKit."""

from __future__ import annotations

import platform
import random
import sys
import time
from decimal import Decimal
from fractions import Fraction

from roundkit import round_table_2d, round_vector, verify_table_2d, verify_vector


def _fmt(val: Fraction) -> str:
    if val.denominator == 1:
        return str(val.numerator)
    return f"{float(val):.4g} ({val})"


def run_benchmark() -> None:
    print(f"Python {sys.version.split()[0]} on {platform.system()} {platform.machine()}")
    print()

    # 1. Worked examples
    print("## 1. Worked Examples")
    print()

    # Base-5 privacy rounding
    raw_5 = [[3, 7], [2, 9]]
    res_5 = round_table_2d(raw_5, base=5)
    assert verify_table_2d(raw_5, res_5, base=5)
    print("### Base-5 Privacy Table (`base=5`)")
    print(f"- Input:  `{raw_5}`")
    print(f"- Output: `{[[int(x) for x in r] for r in res_5.values]}`")
    print(f"- Row margins: `{[int(x) for x in res_5.row_margins]}` | Col margins: `{[int(x) for x in res_5.col_margins]}` | Grand total: `{int(res_5.grand_total)}`")
    print(f"- Verified: `{res_5.certificate['valid']}`")
    print()

    # Financial cents
    raw_cents = [[Decimal("10.004"), Decimal("20.006")], [Decimal("5.555"), Decimal("4.435")]]
    res_cents = round_table_2d(raw_cents, base=Decimal("0.01"))
    assert verify_table_2d(raw_cents, res_cents, base="0.01")
    print("### Financial Table (`base=0.01`)")
    print(f"- Input:  `[[10.004, 20.006], [5.555, 4.435]]`")
    print(f"- Output: `{[[str(Decimal(x.numerator) / Decimal(x.denominator)) for x in r] for r in res_cents.values]}`")
    print(f"- Grand total: `{Decimal(res_cents.grand_total.numerator) / Decimal(res_cents.grand_total.denominator):.2f}` | Verified: `{res_cents.certificate['valid']}`")
    print()

    # Pinned 100% breakdown
    raw_pct = [[33.33, 16.67], [25.0, 25.0]]
    res_pct = round_table_2d(raw_pct, base=1, grand_total=100)
    assert verify_table_2d(raw_pct, res_pct, base=1, grand_total=100)
    print("### Pinned 100% Breakdown (`base=1, grand_total=100`)")
    print(f"- Input:  `{raw_pct}`")
    print(f"- Output: `{[[int(x) for x in r] for r in res_pct.values]}`")
    print(f"- Grand total: `{int(res_pct.grand_total)}` | Verified: `{res_pct.certificate['valid']}`")
    print()

    # 1D vector
    raw_vec = ["1.4", "1.4", "1.2"]
    res_vec = round_vector(raw_vec, base=1)
    assert verify_vector(raw_vec, res_vec, base=1)
    print("### 1D Vector (`base=1`)")
    print(f"- Input:  `{raw_vec}` -> Output: `{[int(x) for x in res_vec.values]}` (sum=`{int(res_vec.grand_total)}`, verified=`{res_vec.certificate['valid']}`)")
    print()

    # 2. Scaling / Speed table
    print("## 2. 2D Speed & Certificate Benchmark")
    print()
    print("Random exact-rational tables (`Fraction(0..40, d)` with `d in {2, 4, 5, 10}`), including independent `verify_table_2d` check on every run:")
    print()
    print("| Shape | Trials | Total (ms) | Mean / table (ms) | Certificate failures |")
    print("|---|---:|---:|---:|---:|")

    rng = random.Random(2026)
    configs = [
        (3, 3, 200),
        (5, 5, 100),
        (10, 10, 50),
        (20, 20, 20),
        (30, 30, 10),
    ]
    for rows, cols, trials in configs:
        tables = [
            [[Fraction(rng.randint(0, 40), rng.choice((2, 4, 5, 10))) for _ in range(cols)] for _ in range(rows)]
            for _ in range(trials)
        ]
        failures = 0
        t0 = time.perf_counter()
        for tbl in tables:
            res = round_table_2d(tbl, base=1)
            if not verify_table_2d(tbl, res, base=1):
                failures += 1
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        print(f"| {rows}x{cols} | {trials} | {elapsed_ms:.2f} | {elapsed_ms / trials:.3f} | {failures} |")


if __name__ == "__main__":
    run_benchmark()
