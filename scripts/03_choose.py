"""Step 3: choose the K products of the shelf with each method, using only the past baskets.

  python scripts/03_choose.py           # all methods (~15 min, most of it in the MILP)
  python scripts/03_choose.py --fast    # skip the MILP

Methods:
  top_sellers         the K most sold products (the baseline every store already uses)
  greedy_add_a{α}     greedy forward selection: add the product with the best marginal gain.
                      Gain = sum of α^(m-1) over baskets containing the product with
                      m missing items, so α = 0 counts only baskets completed right away.
  greedy_drop_p{N}    greedy backward elimination: start from the N most sold products and
                      remove, one at a time, the product whose loss breaks the fewest baskets.
  milp_p{N}           mixed-integer linear programming (MILP), solved with HiGHS, on the N most
                      sold products:
                          max  Σ_b w_b y_b
                          s.t. y_b ≤ x_j      for every product j in basket b
                               Σ_j x_j = K,   x_j ∈ {0,1},  0 ≤ y_b ≤ 1
                      Identical baskets are merged with weight w_b. Only baskets whose items all
                      sit in the pool can ever be complete, so the others are left out.
"""
import sys
import time

import numpy as np
import pandas as pd
import highspy
from scipy import sparse

from common import SEED, K, OUT, PAST, SHELVES, basket_matrix, write_json

# --- parameters -------------------------------------------------------------------------------
ALPHAS = [0.0, 0.1, 0.3, 0.5]
DROP_POOLS = [400, 1000, 2000, 4000]
MILP_POOLS = [400, 1000, 2000, 4000, 8000, 40000]   # 40000 = every product
MILP_TIME_LIMIT = 600      # seconds per MILP
# -----------------------------------------------------------------------------------------------


def top_sellers(items, k):
    return items["product_id"].value_counts().index[:k].to_numpy()


def greedy_add(A, products, k, alpha):
    """Score each remaining product by the baskets it brings closer to completion."""
    A = A.tocsc()  # column j lists the baskets containing product j
    missing = np.asarray(A.sum(axis=1)).ravel()
    popularity = A.getnnz(axis=0)
    chosen = np.zeros(A.shape[1], bool)
    picks = []
    for _ in range(k):
        # With one missing item the credit is 1, even at alpha = 0.
        credit = np.zeros(len(missing))
        open_orders = missing > 0
        credit[open_orders] = alpha ** (missing[open_orders] - 1)
        gain = A.T @ credit
        gain[chosen] = -1
        j = np.lexsort((-popularity, -gain))[0]
        chosen[j] = True
        picks.append(products[j])
        baskets = A.indices[A.indptr[j]:A.indptr[j + 1]]
        missing[baskets] -= 1
    return np.array(picks)


def greedy_drop(items, k, pool_size):
    pool = top_sellers(items, pool_size)
    A, products, _ = basket_matrix(items, pool)
    sizes = items.groupby("order_id").size().sort_index().to_numpy()
    inside = np.asarray(A.sum(axis=1)).ravel() == sizes      # baskets fully in the pool
    A = A[inside].tocsc()
    alive = np.ones(A.shape[0], bool)
    keep = np.ones(A.shape[1], bool)
    popularity = np.arange(A.shape[1])[::-1]                  # pool is sorted by sales
    for _ in range(A.shape[1] - k):
        loss = (A.T @ alive.astype(float))
        loss[~keep] = np.inf
        j = int(np.lexsort((popularity, loss))[0])           # fewest broken, then least sold
        keep[j] = False
        alive[A.indices[A.indptr[j]:A.indptr[j + 1]]] = False
    return products[keep]


def milp(items, k, pool_size, time_limit):
    pool = top_sellers(items, pool_size)
    sets = items.groupby("order_id")["product_id"].apply(lambda s: tuple(sorted(s)))
    pool_set = set(pool)
    sets = sets[sets.map(lambda t: all(p in pool_set for p in t))]
    weights = sets.value_counts()
    col = {p: i for i, p in enumerate(pool)}
    n, m = len(pool), len(weights)
    # rows: y_b - x_j <= 0 for each (b, j), then Σ x_j = K. Columns: x (n) then y (m).
    rows, cols, vals = [], [], []
    r = 0
    for b, basket in enumerate(weights.index):
        for p in basket:
            rows += [r, r]
            cols += [n + b, col[p]]
            vals += [1.0, -1.0]
            r += 1
    rows += [r] * n
    cols += list(range(n))
    vals += [1.0] * n
    A = sparse.csc_matrix((vals, (rows, cols)), shape=(r + 1, n + m))

    lp = highspy.HighsLp()
    lp.num_col_, lp.num_row_ = n + m, r + 1
    lp.col_cost_ = np.concatenate([np.zeros(n), -weights.to_numpy(float)])   # HiGHS minimizes
    lp.col_lower_, lp.col_upper_ = np.zeros(n + m), np.ones(n + m)
    lp.row_lower_ = np.concatenate([np.full(r, -highspy.kHighsInf), [k]])
    lp.row_upper_ = np.concatenate([np.zeros(r), [k]])
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp.a_matrix_.start_, lp.a_matrix_.index_, lp.a_matrix_.value_ = A.indptr, A.indices, A.data
    lp.integrality_ = [highspy.HighsVarType.kInteger] * n + [highspy.HighsVarType.kContinuous] * m
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("time_limit", float(time_limit))
    h.setOptionValue("random_seed", SEED)
    h.passModel(lp)
    t0 = time.time()
    h.run()
    sol = np.asarray(h.getSolution().col_value)
    info = h.getInfo()
    out = {"pool": pool_size, "distinct_baskets": m, "baskets": int(weights.sum()),
           "status": h.modelStatusToString(h.getModelStatus()),
           "objective": -info.objective_function_value, "bound": -info.mip_dual_bound,
           "gap": info.mip_gap, "seconds": round(time.time() - t0, 1)}
    return pool[sol[:n] > 0.5], out


if __name__ == "__main__":
    fast = "--fast" in sys.argv
    items = pd.read_parquet(PAST)
    A, products, _ = basket_matrix(items)
    shelves, log = {}, {}

    shelves["top_sellers"] = top_sellers(items, K)
    for a in ALPHAS:
        t0 = time.time()
        shelves[f"greedy_add_a{a}"] = greedy_add(A, products, K, a)
        log[f"greedy_add_a{a}"] = {"seconds": round(time.time() - t0, 1)}
        print(f"greedy_add α={a}: {log[f'greedy_add_a{a}']['seconds']} s")
    for n in DROP_POOLS:
        t0 = time.time()
        shelves[f"greedy_drop_p{n}"] = greedy_drop(items, K, n)
        log[f"greedy_drop_p{n}"] = {"seconds": round(time.time() - t0, 1)}
        print(f"greedy_drop pool={n}: {log[f'greedy_drop_p{n}']['seconds']} s")
    if not fast:
        for n in MILP_POOLS:
            shelf, info = milp(items, K, n, MILP_TIME_LIMIT)
            shelves[f"milp_p{n}"] = shelf
            log[f"milp_p{n}"] = info
            print(f"milp pool={n}: {info}")

    for name, s in shelves.items():
        assert len(s) == K, (name, len(s))
    write_json(SHELVES, {k: [int(p) for p in v] for k, v in shelves.items()})
    write_json(OUT / "choose_log.json", log)
