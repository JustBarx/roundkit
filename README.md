# RoundKit

*AI-assisted with Gemini 4 Hydrogen.*

Exact zero-restricted controlled rounding for 1D vectors and 2D tables in pure Python (`fractions.Fraction`) with machine-checkable certificates.

Round numbers to whole units, `$0.01`, or multiples of `5` while guaranteeing every cell stays on an adjacent grid point and **every row, column, and grand total still adds up**.

> Read [`USES.txt`](USES.txt) before adopting to see when you need this (and when you don't).

---

## Quickstart

Zero external dependencies (Python 3.10+ standard library only). Copy `roundkit.py` or clone the repo:

```python
from roundkit import round_table_2d, round_vector, verify_table_2d

# 2D base-5 controlled rounding (e.g. privacy/small-count tables)
res = round_table_2d([[3, 7], [2, 9]], base=5)
print(res.values)       # [[Fraction(5, 1), Fraction(5, 1)], [Fraction(0, 1), Fraction(10, 1)]]
print(res.row_margins)  # [Fraction(10, 1), Fraction(10, 1)]
print(res.col_margins)  # [Fraction(5, 1), Fraction(15, 1)]
print(res.grand_total)  # Fraction(20, 1)
assert verify_table_2d([[3, 7], [2, 9]], res, base=5)

# Pin an exact grand total (e.g. 100% breakdown)
pct = round_table_2d([[33.33, 16.67], [25.0, 25.0]], base=1, grand_total=100)

# 1D vector rounding
vec = round_vector(["1.4", "1.4", "1.2"], base=1)
```

---

## Problem Classes & Use Cases

A zero-dependency primitive replacing ad-hoc rounding or heavy MILP solvers wherever 1D/2D additive totals must hold exactly:

- **1D & 2D controlled rounding / matrix rounding:** Bipartite circulation / max-flow with exact integer feasibility and grand-total pinning.
- **Discrete allocation & apportionment:** Largest-remainder (1D) and 2D budget, seat, server, or inventory allocation across two dimensions simultaneously.
- **Financial & tax table reconciliation:** Exact cent (`0.01`) or unit rounding with matching row, column, and grand totals.
- **Percentage breakdowns:** Pinning `grand_total=100` across 2D tables without `+/- 1%` drift.
- **Statistical disclosure control:** Zero-restricted base-5 or base-10 cell rounding preserving published margins.
- **Certificate-carrying math:** Exact `Fraction` arithmetic plus independent `verify_vector` / `verify_table_2d` verification.

---

## What Each File Is For

| File | Purpose |
|---|---|
| [`roundkit.py`](roundkit.py) | Core 1D (`round_vector`) & 2D (`round_table_2d`) exact solvers + independent verifiers (`verify_vector`, `verify_table_2d`). |
| [`test_roundkit.py`](test_roundkit.py) | Unit tests, edge cases, and brute-force oracle cross-checks. |
| [`test_bench.py`](test_bench.py) | Reproducible worked-example and timing script. |
| [`BENCH.md`](BENCH.md) | Recorded worked examples, speed table, and verification summary. |
| [`HOW_IT_WORKS.md`](HOW_IT_WORKS.md) | The math: grid bounds, grand-total pinning, bipartite circulation, and why 3D+ is NP-hard. |
| [`USES.txt`](USES.txt) | Plain-English guide on when to use RoundKit (and when not to). |
| [`LICENSE`](LICENSE) | Apache License 2.0. |

---

## Running Tests & Benchmarks

```bash
python -m unittest discover -v
python test_bench.py
```

---

## Support

[pls gib moni](gib_moni.md)
