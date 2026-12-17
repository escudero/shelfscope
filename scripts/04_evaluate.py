"""Step 4: score every shelf on the future baskets. Pick on validation, report on test.

  python scripts/04_evaluate.py

For each shelf and each future basket:
  complete   every item of the basket is on the shelf (the main number)
  served     share of the basket's items that are on the shelf (item fill rate)

The best method is the one with the most complete baskets on validation. Its test number, the
top sellers' test number and the paired difference get a 95% CI from a bootstrap by customer
(each future basket belongs to a different customer).
"""
import numpy as np
import pandas as pd

from common import (FUTURE, K, OUT, PAST, RAW, RESULTS, SEED, SHELVES, read_json, score,
                    write_json)

# --- parameters -------------------------------------------------------------------------------
N_BOOT = 2000
BASELINE = "top_sellers"
SERVED_SLACK = 0.01   # balanced pick: lose at most 1 point of items served on validation
# -----------------------------------------------------------------------------------------------


def family(name):
    return name.rsplit("_", 1)[0] if name != BASELINE else BASELINE


if __name__ == "__main__":
    shelves = read_json(SHELVES)
    log = read_json(OUT / "choose_log.json")
    past = pd.read_parquet(PAST)
    future = pd.read_parquet(FUTURE)
    splits = {s: future[future.split == s] for s in ("val", "test")}
    products = pd.read_csv(RAW / "products.csv").set_index("product_id")
    departments = pd.read_csv(RAW / "departments.csv").set_index("department_id")["department"]

    table, per_basket = [], {}
    for name, shelf in shelves.items():
        row = {"method": name, "family": family(name), **log.get(name, {})}
        p = score(past, shelf)
        row["past_complete"] = p["complete"].mean()
        for s, items in splits.items():
            g = score(items, shelf)
            row[f"{s}_complete"] = g["complete"].mean()
            row[f"{s}_served"] = g["served"].mean()
            if s == "test":
                per_basket[name] = g
        row["shared_with_top"] = len(set(shelf) & set(shelves[BASELINE]))
        table.append(row)
    table = pd.DataFrame(table)

    # best variant of each family and the overall winner, all picked on validation
    best = table.loc[table.groupby("family")["val_complete"].idxmax()].sort_values("val_complete")
    winner = best.iloc[-1]["method"]
    # balanced pick: the most complete baskets among shelves that serve almost as many items
    base_val = table.set_index("method").loc[BASELINE, "val_served"]
    ok = table[(table.val_served >= base_val - SERVED_SLACK) & (table.method != BASELINE)]
    balanced = ok.loc[ok["val_complete"].idxmax(), "method"]

    rng = np.random.default_rng(SEED)
    base, win = per_basket[BASELINE], per_basket[winner]
    n = len(base)
    idx = rng.integers(0, n, (N_BOOT, n))
    b_c, w_c = base["complete"].to_numpy(float), win["complete"].to_numpy(float)
    b_s, w_s = base["served"].to_numpy(float), win["served"].to_numpy(float)
    ci = lambda a: [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
    bal = per_basket[balanced]
    l_c, l_s = bal["complete"].to_numpy(float), bal["served"].to_numpy(float)
    boot = {
        "balanced_complete": ci(l_c[idx].mean(1)),
        "balanced_ratio_complete": ci(l_c[idx].mean(1) / b_c[idx].mean(1)),
        "balanced_diff_served": ci((l_s - b_s)[idx].mean(1)),
        "top_complete": ci(b_c[idx].mean(1)),
        "winner_complete": ci(w_c[idx].mean(1)),
        "diff_complete": ci((w_c - b_c)[idx].mean(1)),
        "ratio_complete": ci(w_c[idx].mean(1) / b_c[idx].mean(1)),
        "diff_served": ci((w_s - b_s)[idx].mean(1)),
    }

    # what the winner keeps and what it swaps in, by department
    def by_dept(shelf):
        d = products.loc[shelf, "department_id"].map(departments)
        return d.value_counts().to_dict()
    in_only = [p for p in shelves[winner] if p not in set(shelves[BASELINE])]
    out_only = [p for p in shelves[BASELINE] if p not in set(shelves[winner])]
    sales = past["product_id"].value_counts()
    swap = {
        "added": [{"product": products.loc[p, "product_name"], "past_sales": int(sales.get(p, 0))}
                  for p in sorted(in_only, key=lambda p: -sales.get(p, 0))],
        "dropped": [{"product": products.loc[p, "product_name"], "past_sales": int(sales.get(p, 0))}
                    for p in sorted(out_only, key=lambda p: -sales.get(p, 0))],
        "dept_top": by_dept(shelves[BASELINE]),
        "dept_winner": by_dept(shelves[winner]),
    }

    # the baskets that leave complete: how big they are
    sizes = splits["test"].groupby("order_id").size()
    size_mix = {name: sizes[per_basket[name]["complete"]].value_counts().sort_index().to_dict()
                for name in (BASELINE, winner)}

    n_test = len(base)
    results = {
        "K": K, "winner": winner, "balanced": balanced, "test_baskets": n_test,
        "table": table.round(5).to_dict("records"),
        "best_per_family": best[["method", "val_complete", "test_complete", "test_served"]]
        .round(5).to_dict("records"),
        "bootstrap": boot, "swap": swap, "complete_basket_sizes": size_mix,
    }
    write_json(RESULTS, results)

    cols = ["method", "past_complete", "val_complete", "val_served", "test_complete", "test_served",
            "shared_with_top"]
    print(table[cols].round(4).to_string(index=False))
    t = table.set_index("method")
    print(f"\nwinner on validation: {winner}")
    print(f"test complete: top sellers {t.loc[BASELINE, 'test_complete']:.2%} "
          f"{boot['top_complete']}, winner {t.loc[winner, 'test_complete']:.2%} "
          f"{boot['winner_complete']}")
    print(f"balanced: {balanced} complete {t.loc[balanced, 'test_complete']:.2%} "
          f"served {t.loc[balanced, 'test_served']:.2%} {boot['balanced_ratio_complete']} "
          f"{boot['balanced_diff_served']}")
    print(f"ratio {boot['ratio_complete']}, diff served {boot['diff_served']}")
