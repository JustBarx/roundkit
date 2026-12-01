# How RoundKit Works (The Math)

RoundKit solves **zero-restricted controlled rounding** in exact rational arithmetic (`fractions.Fraction`), avoiding floating-point drift.

---

## 1. The Problem

Given a base $b > 0$ (e.g. `1`, `0.01`, or `5`) and an input number $x$, its adjacent grid points are:

$$\lfloor x / b \rfloor \cdot b \quad \text{and} \quad \lceil x / b \rceil \cdot b$$

- **Zero-restricted rule:** If $x$ is already an exact multiple of $b$ (including `0`), $\lfloor x/b \rfloor = \lceil x/b \rceil$, so it **must stay fixed**.
- **Controlled rule:** Every output cell, every row sum, every column sum, and the grand total must each stay within their own adjacent grid bounds **and** add up consistently:

$$\sum_j y_{ij} = \text{row\_margin}_i, \qquad \sum_i y_{ij} = \text{col\_margin}_j, \qquad \sum_{i,j} y_{ij} = \text{grand\_total}$$

---

## 2. Why Simple Cell Rounding Breaks Totals

If you round each cell independently, rounding errors accumulate:

```text
Input (base = 5):     Independent round:
  3   7   | 10          5   5   | 10   (row OK)
  2   9   | 11          0  10   | 10   (row OK)
  ------  + --          ------  + --
  5  16   | 21          5  15   | 20   (all margins valid!)
```

Wait—for `[[3, 7], [2, 9]]`, ordinary rounding to nearest (`5, 5` and `0, 10`) happens to work, whereas rounding `3->5, 7->5, 2->5, 9->10` gives col 1 = `10` (violating col 1's bound `[5, 5]`) and grand total `25` (violating `[20, 25]`? `25` is valid for `21`, but col 1 broke). Worse, on larger tables, independent rounding routinely violates row/column bounds by $\pm k \cdot b$.

---

## 3. How 1D (`round_vector`) Works

Divide every element by $b$:

$$x_i / b = F_i + f_i, \qquad F_i = \lfloor x_i / b \rfloor,\quad f_i \in [0, 1)$$

Pick an admissible grand total $T \in \{\lfloor S/b \rfloor, \lceil S/b \rceil\}$ (where $S = \sum x_i$). Then exactly:

$$K = T - \sum_i F_i$$

items with $f_i > 0$ must round up by $+b$. Sorting by largest fractional remainder $f_i$ (largest-remainder / Hamilton method) assigns those $K$ round-ups in $O(n \log n)$ time.

---

## 4. How 2D (`round_table_2d`) Works — Bipartite Circulation

Normalize every cell by $b$:

$$a_{ij} / b = F_{ij} + f_{ij}, \qquad F_{ij} = \lfloor a_{ij} / b \rfloor,\quad f_{ij} \in [0, 1)$$

We choose a binary decision $z_{ij} \in \{0, 1\}$ for each cell (with $z_{ij} = 0$ forced whenever $f_{ij} = 0$):

1. **Row bounds:** For each row $i$, the number of upward roundings $\sum_j z_{ij}$ must lie in:
   $$[\lfloor R_i \rfloor - \sum_j F_{ij},\ \lceil R_i \rceil - \sum_j F_{ij}]$$
   where $R_i = \sum_j a_{ij}/b$.
2. **Column bounds:** Symmetrically for each column $j$.
3. **Grand-total pinning (crucial!):** Independently valid row and column bounds do **not** guarantee that $\sum_{i,j} z_{ij}$ hits an allowed grand-total target $K$. RoundKit explicitly pins the circulation flow $T \to S$ to $K \in \{\lfloor G \rfloor - \sum F_{ij},\ \lceil G \rceil - \sum F_{ij}\}$ (trying the closer target first, or the user's `grand_total`).

This is a **degree-constrained bipartite circulation with lower and upper edge bounds**, reduced to standard max-flow (Edmonds–Karp in pure Python). By the integrality theorem of network flows, a feasible fractional flow guarantees an exact integer solution $z_{ij} \in \{0, 1\}$ in polynomial time.

---

## 5. Why 2D Is Fast While 3D+ Is Hard

- **1D & 2D:** Totally unimodular constraint matrices $\implies$ exact polynomial-time solution via sorting / network flow, and 2D zero-restricted rounding is **always feasible** when margins are left free within their adjacent bounds.
- **3D+ tables:** Adding a 3rd dimension breaks total unimodularity. Feasibility in 3D is **NP-complete** and some 3D tables have **no solution at all**. That's why RoundKit keeps the core focused on exact 1D and 2D.

---

## 6. Independent Certificate Verification

Every `RoundedResult` is checked (and can be re-checked anytime with `verify_vector` / `verify_table_2d`) for:
1. Exact grid membership (`y % base == 0`).
2. Cell adjacency (`floor(x/base)*base <= y <= ceil(x/base)*base`, which also locks exact multiples).
3. Exact additive row sums, column sums, and grand total.
4. Margin adjacency on every row, column, and grand total.
