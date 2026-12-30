# Picking 200 products: greedy search or integer programming?

**shelfscope** · A personal study by [Claudio Escudero](https://claudioescudero.com) · [Português](README.pt-BR.md)

Greedy selection took **1.7 seconds** to fill **7,492 orders**. HiGHS took 145 seconds to prove that was the best possible count among the 8,000 most popular products. Greedy matched it with access to 38,489 products. On test, greedy filled 4.95% of orders versus 4.96% for the MILP shelf selected on validation.

![Past orders filled after each pick. At 200 products greedy fills 7,492 orders, weighted greedy 6,520 and top sellers 3,912.](docs/media/steps.png)

[Replay all 200 picks, product by product](docs/media/steps.csv) · [Read the algorithms](scripts/03_choose.py)

## Why did bananas come fourth?

Bananas appeared in 22,325 orders, more than any other product. On an empty shelf they could fill only **91** orders. A bag of organic bananas could fill **119**. That's where greedy started.

| Step | Pick | Newly filled orders | Running total |
|---:|---|---:|---:|
| 1 | Bag of Organic Bananas | 119 | 119 |
| 2 | Soda | 111 | 230 |
| 3 | Spring Water | 108 | 338 |
| 4 | Banana | 93 | 431 |

By the fourth round bananas were worth two more orders. **The gain changes after every pick.** In the code, `A` is a sparse matrix with one row per order and one column per product. `missing` tracks how many products each order still needs.

```python
# At α = 0, only orders one product away from completion count.
gain = A.T @ (missing == 1)
gain[chosen] = -1
j = np.lexsort((-popularity, -gain))[0]
```

The multiplication adds up each candidate's gains. I break ties by popularity, stock the winner and update only orders containing it. In the weighted version each candidate earns `α ** (m - 1)` per order missing `m` items. At α = 0.5 the credits are 1, ½, ¼…

## What can MILP see that greedy misses?

Imagine ten orders for bread and cheese and one for coffee alone. With two slots, pure greedy picks coffee first and can no longer fill the ten orders. Mixed-integer linear programming (MILP) chooses the set jointly.

I used a binary variable `x` per product and a variable `y` between 0 and 1 per distinct order. I merged identical orders with weight `w`.

```text
maximize    Σ w[b] · y[b]
subject to  Σ x[j] = 200
            y[b] ≤ x[j]   for every product j in order b
```

One missing product forces `y` to zero. When all products are in stock, maximizing the sum drives `y` to 1. Only `x` needs to be binary.

With the full catalog the solver reached 7,473 orders in ten minutes without proving optimality. With 4,000 candidates it proved 7,491 in 42 seconds. Doubling the catalog added one past order. The 4,000-candidate shelf won validation.

[Solver time and results by catalog size](docs/media/milp_pools.png)

## What happened on held-out orders?

You already stock strawberries. You have one slot left. **Oranges or sparkling water?**

I found these two orders in the Instacart test set. If I go by popularity, I stock the orange. If I count how many orders I can fill in full, I stock the water. To keep both, something else has to go.

![Two orders with strawberries. Top sellers fill the one with the orange, MILP fills the one with water, and the balanced shelf fills both.](docs/media/hero.png)

[Look up a product on all three shelves](docs/media/stock.csv) · [Compare departments](docs/media/departments.png)

## What I lost when I swapped 154 products

I built two 200-product stores from the same 150,608 past orders. In the first I counted how many orders included each product and took the top 200. For the second I used mixed-integer linear programming (MILP). An order earned one point if I stocked everything on the list. One missing item meant zero.

Then I ran **65,605 orders** through both stores. The second store filled **2,502 orders the first one couldn't**. But it lost 760 orders the first could fill. Only 752 worked in both.

| How I chose the 200 | Complete orders | Average share of each list found¹ |
|---|---:|---:|
| Top sellers | 1,512 (2.30%) | 28.76% |
| Most complete orders · MILP | **3,254 (4.96%)** | 19.27% |
| Balanced shelf | 2,697 (4.11%) | 28.16% |

¹ I calculated the fraction of each list in stock, then averaged those fractions. A two-item order counts as much as a twenty-item order.

Organic navel oranges appeared in **1,980** past orders. Sparkling water appeared in **594**. The oranges went out and the water came in. Imagine a ten-item list with three items missing. Adding oranges helps the shopper but earns the store zero points.

For the third store I used greedy with α = 0.5. I filled **1,185 more orders** than the top sellers at a cost of just 0.60 percentage points of average coverage. That's the shelf I'd take to a store trial.

[How big were the orders I could fill?](docs/media/basket_sizes.png) · [Compare coverage across shelves](docs/media/frontier.png)

## What this store measures

I simulated availability. I don't know who would switch brands, how much they would spend or whether they'd come back. A bottle takes up the same slot as a case. Even the best shelf misses something on 95% of the app's orders.

<details>
<summary>Customer split, shelf selection and confidence intervals</summary>

I used the first 25 MB of past orders, sorted by ID. The cutoff can truncate the final order. There are no global dates. I split customers' last labeled orders into validation (65,604) and test (65,605) with seed 7. Time order holds within each customer.

I picked the shelf with the most complete validation orders. After seeing the coverage loss on the first test run, I explored another question: which shelf fills the most orders while losing at most one percentage point of validation coverage? Greedy with α = 0.5 won. With *m* products missing before a pick, each earns α raised to *m − 1*. The last missing item earns 1, the next-to-last earns 0.5.

On test, MILP filled 2.15 times as many orders as top sellers (95% CI 2.05–2.27). I used a paired customer bootstrap with 2,000 resamples. The interval measures variation across customers with the shelves held fixed.

</details>

## Try it on your own baskets

[`scripts/shelfscope.py`](scripts/shelfscope.py) reads any CSV with one row per item and the columns `basket` and `product`:

```bash
python scripts/shelfscope.py my_baskets.csv --k 50                     # greedy, most complete baskets
python scripts/shelfscope.py my_baskets.csv --k 50 --alpha 0.5         # greedy, balanced
python scripts/shelfscope.py my_baskets.csv --k 50 --milp-pool 500     # also the exact MILP
```

```
top_sellers          complete  1.03%   served 16.32%
greedy_add_a0.0      complete  1.94%   served 12.23%
milp                 complete  1.78%   served 12.81%
```

It writes the last shelf to `shelf.csv`. These numbers are in-sample: hold out a later period to check them.


<details>
<summary>Reproduce the study: data, commands and scripts</summary>

## The data

| Dataset | Contents | Used |
|---|---|---|
| **Instacart Online Grocery Shopping 2017**, free copy [`attik/Instacart-Market-Basket-Analysis`](https://huggingface.co/datasets/attik/Instacart-Market-Basket-Analysis), revision `ff7fd35` | 3.4 million orders from 206,000 customers, 50,000 products in 134 aisles and 21 departments | The first 25 MB of `order_products__prior.csv` (150,608 past orders with 38,489 products, sampled by order ID); `order_products__train.csv` (131,209 last orders); `orders.csv`, products, aisles and departments. About 160 MB |

## How to reproduce

Linux or macOS, Python 3.12 and [uv](https://docs.astral.sh/uv/). No GPU. It ran on a 12 GB laptop; the MILP with 8,000 products uses 1.7 GB of RAM.

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r requirements.txt

python scripts/01_fetch.py       # Instacart sample, ~160 MB (~1 min)
python scripts/02_prepare.py     # past, validation and test baskets (5 s)
python scripts/03_choose.py      # every shelf (~14 min; 10 of them in the MILP on all products)
python scripts/04_evaluate.py    # picks on validation, results on test (6 s)
python scripts/05_figures.py     # README images and video data (3 s)
```

Each script has its parameters at the top. `04_evaluate.py` saves every result in `data/output/results.json`.

## Repository layout

Each script is one step and reads only what the previous steps wrote.

| Script | What it does | Algorithms and techniques | Writes |
|---|---|---|---|
| [`01_fetch.py`](scripts/01_fetch.py) | Downloads the Instacart files at a fixed revision. From the 578 MB file of past orders, downloads only the first 25 MB. | HTTP Range request | `data/raw/` |
| [`02_prepare.py`](scripts/02_prepare.py) | Splits the baskets into past (to choose) and each customer's last order (to score), and splits the customers into validation and test. | Temporal holdout, split by customer with a fixed seed | `data/output/past_items.parquet`, `future_items.parquet` |
| [`03_choose.py`](scripts/03_choose.py) | Chooses the 200 products with every method and parameter, using only past baskets. | Top sellers, **greedy forward selection** with α, **greedy backward elimination**, **MILP** solved by **HiGHS** with a pool of the most sold products | `data/output/shelves.json`, `choose_log.json` |
| [`04_evaluate.py`](scripts/04_evaluate.py) | Scores every shelf on validation and test, picks the best and the balanced shelf on validation, and compares what each one keeps. | Complete basket rate, item fill rate, paired bootstrap by customer (2,000 resamples) | `data/output/results.json` |
| [`05_figures.py`](scripts/05_figures.py) | Draws the README images and saves the numbers and product lists for the video. | matplotlib | `docs/media/*.png`, `docs/media/*.csv`, `data/output/video/` |
| [`common.py`](scripts/common.py) | Shared code: paths, shelf size, the basket × product matrix and the score of a shelf. | Sparse matrix (SciPy) | — |
| [`shelfscope.py`](scripts/shelfscope.py) | Command-line tool for your own CSV (see above). | Greedy forward selection, MILP | `shelf.csv` |

`data/` is not in git. Running the scripts rebuilds it.

</details>

## Credits and licenses

- **Code:** © 2026 Claudio Escudero, [CC BY-NC 4.0](LICENSE), non-commercial use only.
- **Data:** *The Instacart Online Grocery Shopping Dataset 2017*, accessed from https://www.instacart.com/datasets/grocery-shopping-2017, through the Hugging Face copy by `attik`; non-commercial use. The data are downloaded from their source, not redistributed.
- **Solver:** [HiGHS](https://highs.dev) (Huangfu and Hall, *Mathematical Programming Computation*, 2018), through `highspy`.
- **Greedy for coverage problems:** Nemhauser, Wolsey and Fisher, *Mathematical Programming*, 1978.
