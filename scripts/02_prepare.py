"""Step 2: split the baskets into past (to choose the shelf) and future (to score it).

  python scripts/02_prepare.py

Past: the sample of each customer's earlier orders (Instacart "prior").
Future: each customer's last order (Instacart "train"), which comes after all of their prior
orders. It is a temporal holdout: no method sees it while choosing.

The future baskets are split by customer into validation (to pick methods and parameters) and
test (reported once, never used for a choice).
"""
import numpy as np
import pandas as pd

from common import FUTURE, OUT, PAST, RAW, SEED, write_json

# --- parameters -------------------------------------------------------------------------------
VAL_SHARE = 0.5   # share of future customers in validation; the rest is test
# -----------------------------------------------------------------------------------------------

if __name__ == "__main__":
    past = pd.read_csv(RAW / "order_products__prior_head.csv", usecols=["order_id", "product_id"])
    future = pd.read_csv(RAW / "order_products__train.csv", usecols=["order_id", "product_id"])
    orders = pd.read_csv(RAW / "orders.csv", usecols=["order_id", "user_id"])

    users = orders.set_index("order_id")["user_id"]
    future_users = np.sort(users.loc[future["order_id"].unique()].unique())
    rng = np.random.default_rng(SEED)
    val_users = set(rng.choice(future_users, int(len(future_users) * VAL_SHARE), replace=False))
    future["user_id"] = users.loc[future["order_id"]].to_numpy()
    future["split"] = np.where(future["user_id"].isin(val_users), "val", "test")

    OUT.mkdir(parents=True, exist_ok=True)
    past.to_parquet(PAST, index=False)
    future.to_parquet(FUTURE, index=False)

    stats = {
        "past_baskets": past["order_id"].nunique(),
        "past_rows": len(past),
        "past_products": past["product_id"].nunique(),
        "val_baskets": future.loc[future.split == "val", "order_id"].nunique(),
        "test_baskets": future.loc[future.split == "test", "order_id"].nunique(),
        "median_basket_size": float(past.groupby("order_id").size().median()),
    }
    write_json(OUT / "prepare.json", stats)
    print(stats)
