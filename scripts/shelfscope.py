"""Try it on your own baskets: pick the K products that leave the most baskets complete.

  python scripts/shelfscope.py baskets.csv --k 200
  python scripts/shelfscope.py baskets.csv --k 50 --alpha 0.5 --milp-pool 2000 --out shelf.csv

The CSV needs one row per (basket, product), in two columns named `basket` and `product`
(any extra columns are ignored). It prints the share of baskets that would leave complete with
the top sellers, the greedy shelf and, with --milp-pool, the MILP shelf, all on the same baskets.
These are in-sample numbers: hold out a later period to check them, as 04_evaluate.py does.
"""
import argparse
import importlib

import pandas as pd

from common import basket_matrix, score

choose = importlib.import_module("03_choose")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--k", type=int, default=200)
    ap.add_argument("--alpha", type=float, default=0.0,
                    help="0 = most complete baskets; 0.5 = keeps the items served close to top sellers")
    ap.add_argument("--milp-pool", type=int, default=0, help="also solve the MILP on the N most sold")
    ap.add_argument("--time-limit", type=int, default=300)
    ap.add_argument("--out", default="shelf.csv")
    a = ap.parse_args()

    raw = pd.read_csv(a.csv)
    items = pd.DataFrame({"order_id": pd.factorize(raw["basket"])[0],
                          "product_id": raw["product"]}).drop_duplicates()
    shelves = {"top_sellers": choose.top_sellers(items, a.k)}
    A, products, _ = basket_matrix(items)
    shelves[f"greedy_add_a{a.alpha}"] = choose.greedy_add(A, products, a.k, a.alpha)
    if a.milp_pool:
        shelves["milp"], info = choose.milp(items, a.k, a.milp_pool, a.time_limit)
        print("MILP:", info)
    for name, shelf in shelves.items():
        g = score(items, shelf)
        print(f"{name:20s} complete {g['complete'].mean():6.2%}   served {g['served'].mean():6.2%}")
    best = list(shelves)[-1]
    pd.DataFrame({"product": shelves[best]}).to_csv(a.out, index=False)
    print(f"{best} shelf written to {a.out}")
