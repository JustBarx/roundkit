from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from math import ceil, floor, isfinite
from typing import Any, Sequence

NumberLike = int | float | str | Decimal | Fraction


@dataclass(frozen=True)
class RoundedResult:
    values: list[Any]
    status: str
    certificate: dict[str, Any]
    row_margins: list[Fraction] | None = None
    col_margins: list[Fraction] | None = None
    grand_total: Fraction | None = None


def _to_fraction(x: NumberLike) -> Fraction:
    if isinstance(x, bool):
        raise TypeError("boolean values are not valid numeric inputs")
    if isinstance(x, Fraction):
        return x
    if isinstance(x, int):
        return Fraction(x)
    if isinstance(x, float):
        if not isfinite(x):
            raise ValueError(f"non-finite float: {x!r}")
        return Fraction(str(x))
    if isinstance(x, Decimal):
        if not x.is_finite():
            raise ValueError(f"non-finite Decimal: {x!r}")
        return Fraction(str(x))
    if isinstance(x, str):
        return Fraction(x.strip())
    raise TypeError(f"unsupported numeric type: {type(x).__name__}")


def _adj_bounds(val: Fraction, base: Fraction) -> tuple[Fraction, Fraction]:
    q = val / base
    return floor(q) * base, ceil(q) * base


def _is_grid_multiple(val: Fraction, base: Fraction) -> bool:
    return (val / base).denominator == 1


def verify_vector(
    values: Sequence[NumberLike],
    result: RoundedResult,
    base: NumberLike = 1,
    total: NumberLike | None = None,
) -> bool:
    """Independent checker for 1D zero-restricted controlled rounding."""
    if result.status != "exact":
        return False
    b = _to_fraction(base)
    xs = [_to_fraction(v) for v in values]
    ys = result.values
    if len(xs) != len(ys):
        return False
    if not all(_is_grid_multiple(y, b) for y in ys):
        return False
    if not all(_adj_bounds(x, b)[0] <= y <= _adj_bounds(x, b)[1] for x, y in zip(xs, ys)):
        return False
    s = sum(ys, Fraction(0))
    if total is not None and s != _to_fraction(total):
        return False
    lo_t, hi_t = _adj_bounds(sum(xs, Fraction(0)), b)
    return lo_t <= s <= hi_t and result.grand_total == s


def verify_table_2d(
    values: Sequence[Sequence[NumberLike]],
    result: RoundedResult,
    base: NumberLike = 1,
    grand_total: NumberLike | None = None,
) -> bool:
    """Independent checker for 2D zero-restricted controlled rounding."""
    if result.status != "exact":
        return False
    b = _to_fraction(base)
    R = len(values)
    C = len(values[0]) if R else 0
    A = [[_to_fraction(v) for v in row] for row in values]
    Y = result.values
    if len(Y) != R or any(len(row) != C for row in Y):
        return False
    for i in range(R):
        for j in range(C):
            lo, hi = _adj_bounds(A[i][j], b)
            if not (_is_grid_multiple(Y[i][j], b) and lo <= Y[i][j] <= hi):
                return False

    r_m = [sum(Y[i], Fraction(0)) for i in range(R)]
    c_m = [sum((Y[i][j] for i in range(R)), Fraction(0)) for j in range(C)]
    g_m = sum(r_m, Fraction(0))

    if result.row_margins != r_m or result.col_margins != c_m or result.grand_total != g_m:
        return False
    if grand_total is not None and g_m != _to_fraction(grand_total):
        return False

    for i in range(R):
        lo, hi = _adj_bounds(sum(A[i], Fraction(0)), b)
        if not (lo <= r_m[i] <= hi):
            return False
    for j in range(C):
        lo, hi = _adj_bounds(sum((A[i][j] for i in range(R)), Fraction(0)), b)
        if not (lo <= c_m[j] <= hi):
            return False
    g_lo, g_hi = _adj_bounds(sum((A[i][j] for i in range(R) for j in range(C)), Fraction(0)), b)
    return g_lo <= g_m <= g_hi


def round_vector(
    values: Sequence[NumberLike],
    total: NumberLike | None = None,
    base: NumberLike = 1,
) -> RoundedResult:
    """Exact 1D zero-restricted controlled rounding via largest remainder."""
    b = _to_fraction(base)
    if b <= 0:
        raise ValueError("base must be positive")
    xs = [_to_fraction(v) for v in values]
    raw_sum = sum(xs, Fraction(0))

    lo_t, hi_t = _adj_bounds(raw_sum, b)
    if total is not None:
        target = _to_fraction(total)
        if not _is_grid_multiple(target, b) or not (lo_t <= target <= hi_t):
            return RoundedResult(values=[], status="infeasible", certificate={"valid": False})
    else:
        target = lo_t if (raw_sum - lo_t) <= (hi_t - raw_sum) else hi_t

    floors = [floor(x / b) for x in xs]
    rems = [(x / b - f, i) for i, (x, f) in enumerate(zip(xs, floors))]
    k = int(target / b) - sum(floors)
    if k < 0 or k > sum(1 for r, _ in rems if r > 0):
        return RoundedResult(values=[], status="infeasible", certificate={"valid": False})

    rems.sort(key=lambda t: (-t[0], t[1]))
    out = [f * b for f in floors]
    for _, idx in rems[:k]:
        out[idx] += b

    res = RoundedResult(
        values=out,
        status="exact",
        grand_total=target,
        certificate={"valid": True, "target": target, "sum": sum(out, Fraction(0))},
    )
    assert verify_vector(xs, res, base=b, total=total)
    return res


def _max_flow(cap: list[list[int]], s: int, t: int) -> int:
    n = len(cap)
    flow = 0
    while True:
        parent = [-1] * n
        parent[s] = s
        q = deque([s])
        while q and parent[t] == -1:
            u = q.popleft()
            for v in range(n):
                if parent[v] == -1 and cap[u][v] > 0:
                    parent[v] = u
                    q.append(v)
        if parent[t] == -1:
            break
        push = cap[parent[t]][t]
        v = parent[t]
        while v != s:
            u = parent[v]
            if cap[u][v] < push:
                push = cap[u][v]
            v = u
        v = t
        while v != s:
            u = parent[v]
            cap[u][v] -= push
            cap[v][u] += push
            v = u
        flow += push
    return flow


def round_table_2d(
    values: Sequence[Sequence[NumberLike]],
    base: NumberLike = 1,
    grand_total: NumberLike | None = None,
) -> RoundedResult:
    """Exact 2D zero-restricted controlled rounding via degree-constrained bipartite flow."""
    b = _to_fraction(base)
    if b <= 0:
        raise ValueError("base must be positive")
    R = len(values)
    C = len(values[0]) if R else 0
    A = [[_to_fraction(v) for v in row] for row in values]
    if any(len(row) != C for row in A):
        raise ValueError("table must be rectangular")

    F = [[floor(A[i][j] / b) for j in range(C)] for i in range(R)]
    frac = [[A[i][j] / b - F[i][j] for j in range(C)] for i in range(R)]
    base_sum = sum(F[i][j] for i in range(R) for j in range(C))

    row_sums = [sum(A[i], Fraction(0)) / b for i in range(R)]
    col_sums = [sum((A[i][j] for i in range(R)), Fraction(0)) / b for j in range(C)]
    grand = sum(row_sums, Fraction(0))

    r_bounds = [(floor(s) - sum(F[i]), ceil(s) - sum(F[i])) for i, s in enumerate(row_sums)]
    c_bounds = [(floor(s) - sum(F[i][j] for i in range(R)), ceil(s) - sum(F[i][j] for i in range(R))) for j, s in enumerate(col_sums)]

    if grand_total is not None:
        gt = _to_fraction(grand_total)
        g_lo, g_hi = _adj_bounds(grand * b, b)
        if not _is_grid_multiple(gt, b) or not (g_lo <= gt <= g_hi):
            return RoundedResult(values=[], status="infeasible", certificate={"valid": False})
        g_targets = [int(gt / b) - base_sum]
    else:
        g_targets = sorted({floor(grand) - base_sum, ceil(grand) - base_sum}, key=lambda k: abs(k - (grand - base_sum)))

    for K in g_targets:
        if K < 0 or K < sum(lo for lo, _ in r_bounds) or K > sum(hi for _, hi in r_bounds):
            continue
        if K < sum(lo for lo, _ in c_bounds) or K > sum(hi for _, hi in c_bounds):
            continue

        # Lower-bound circulation reduced to max-flow on bipartite graph
        # Nodes: 0=S', 1=T', 2=S, 3=T, 4..4+R-1=rows, 4+R..4+R+C-1=cols
        S_p, T_p, S, T = 0, 1, 2, 3
        N = 4 + R + C
        cap = [[0] * N for _ in range(N)]
        bal = [0] * N
        infeasible = False

        def add_edge(u: int, v: int, lo: int, hi: int) -> None:
            nonlocal infeasible
            if hi < lo:
                infeasible = True
                return
            cap[u][v] += hi - lo
            bal[u] -= lo
            bal[v] += lo

        add_edge(T, S, K, K)
        for i in range(R):
            add_edge(S, 4 + i, r_bounds[i][0], r_bounds[i][1])
        for j in range(C):
            add_edge(4 + R + j, T, c_bounds[j][0], c_bounds[j][1])
        for i in range(R):
            for j in range(C):
                if frac[i][j] > 0:
                    add_edge(4 + i, 4 + R + j, 0, 1)

        if infeasible:
            continue

        req = 0
        for u in range(2, N):
            if bal[u] > 0:
                cap[S_p][u] += bal[u]
                req += bal[u]
            elif bal[u] < 0:
                cap[u][T_p] += -bal[u]

        if _max_flow(cap, S_p, T_p) == req:
            out = [[(F[i][j] + (1 if frac[i][j] > 0 and cap[4 + R + j][4 + i] > 0 else 0)) * b for j in range(C)] for i in range(R)]
            r_m = [sum(out[i], Fraction(0)) for i in range(R)]
            c_m = [sum((out[i][j] for i in range(R)), Fraction(0)) for j in range(C)]
            g_m = sum(r_m, Fraction(0))
            res = RoundedResult(
                values=out,
                status="exact",
                row_margins=r_m,
                col_margins=c_m,
                grand_total=g_m,
                certificate={"valid": True, "grand_total": g_m},
            )
            assert verify_table_2d(A, res, base=b, grand_total=grand_total)
            return res

    return RoundedResult(values=[], status="infeasible", certificate={"valid": False})
