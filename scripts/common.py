"""Shared paths and helpers for the shelfscope scripts.

The question: a small store only has room for K products. Which K products let the most
baskets leave complete, with every item the customer wanted?

A basket is *complete* for a shelf S when every product in it is in S. The objective is

    complete(S) = number of baskets b with b ⊆ S

This is a maximum-coverage problem over a hypergraph (each basket is a hyperedge), and it is
NP-hard. It is not submodular either: a product is often worth nothing alone and a lot together
with its partners, so the greedy guarantee of submodular optimization does not hold.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "instacart"
OUT = ROOT / "data" / "output"
MEDIA = ROOT / "docs" / "media"

PAST = OUT / "past_items.parquet"        # (basket, product) rows used to choose the shelf
FUTURE = OUT / "future_items.parquet"    # (basket, product, split) rows used to score it
SHELVES = OUT / "shelves.json"           # product ids chosen by each method
RESULTS = OUT / "results.json"

K = 200          # shelf size: the number of products the store can hold
SEED = 7


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=_plain))


def read_json(path):
    return json.loads(Path(path).read_text())


def _plain(x):
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.floating):
        return float(x)
    raise TypeError(type(x))


def basket_matrix(items, products=None):
    """Sparse basket x product matrix (1 = the basket holds the product).

    Returns the matrix, the product ids for the columns and the basket ids for the rows."""
    if products is None:
        products = np.sort(items["product_id"].unique())
    col = pd.Index(products)
    keep = items[items["product_id"].isin(col)]
    baskets = np.sort(items["order_id"].unique())
    row = pd.Index(baskets)
    m = sparse.csr_matrix(
        (np.ones(len(keep), dtype=np.int32),
         (row.get_indexer(keep["order_id"]), col.get_indexer(keep["product_id"]))),
        shape=(len(baskets), len(products)))
    return m, np.asarray(products), baskets


def score(items, shelf):
    """Per-basket outcome for a shelf: complete (all items on the shelf) and share of items served."""
    on = items["product_id"].isin(set(shelf))
    g = on.groupby(items["order_id"]).agg(["all", "mean"])
    g.columns = ["complete", "served"]
    return g
