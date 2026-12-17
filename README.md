# shelfscope: a store with room for 200 products. Which 200?

🌐 **English** · [Português (Brasil)](README.pt-BR.md)

A small neighborhood store only has room for 200 products. The obvious choice is the 200 top sellers. I wanted to see if an optimizer finds a different 200 that lets more customers leave with **everything** they came for. I chose the shelf with the past orders of 150,608 Instacart baskets and scored it on 65,605 later orders that no method saw.

> A personal study by **Claudio Escudero** ([claudioescudero.com](https://claudioescudero.com) · [linkedin.com/in/claudioescudero](https://www.linkedin.com/in/claudioescudero/)). It is not a product or a library.

<p align="center"><img src="docs/media/hero.png" width="820" alt="Two bar charts. Baskets that leave complete: top sellers 2.3%, greedy balanced 4.1%, MILP 5.0%. Items found on the shelf: top sellers 28.8%, greedy balanced 28.2%, MILP 19.3%"></p>
<sub>Test set: the last order of 65,605 Instacart customers, after every order used to choose the shelf.</sub>

## In short

- ✅ **The optimizer doubles the complete baskets.** With the 200 top sellers, 2.3% of future baskets leave complete. With the 200 chosen by **MILP**, 5.0%: 2.15× [95% CI 2.05–2.27].
- ✅ **A balanced shelf gets most of the gain for free.** The greedy shelf with α = 0.5 completes 4.1% of baskets (1.79× [1.72–1.86]) and serves 28.2% of all items, against 28.8% for the top sellers.
- ❌ **The best shelf for complete baskets serves fewer items.** The MILP shelf keeps only 46 of the 200 top sellers. It drops organic onions, garlic and lemons, and the share of items found falls from 28.8% to 19.3%.
- ✅ **The simple greedy is as good as the exact solver.** Greedy forward selection takes 2 s and completes as many past baskets as the proven optimum (7,492). On test: 4.95% against 4.96% for the MILP, which takes 42 s.
- ❌ **The MILP on all 38,489 products did not finish.** After 10 minutes HiGHS still had no useful bound. Restricting it to the 4,000 most sold products solved it to proven optimum in 42 s.
- ❌ **Most complete baskets are small.** 1,314 of the 3,254 complete test baskets have one item. A weekly shop with 30 items almost never fits in 200 products.

### Terms

| Term | Meaning |
|---|---|
| basket | One Instacart order: the set of products in it |
| shelf | The 200 products the store holds |
| complete basket | Every product in the basket is on the shelf |
| items served | Share of the basket's products that are on the shelf (item fill rate) |
| top sellers | The baseline: the 200 products in the most past baskets |
| greedy forward selection | Start empty and add, one at a time, the product with the best gain |
| greedy backward elimination | Start from the N top sellers and remove, one at a time, the product whose loss breaks the fewest baskets |
| MILP | Mixed-integer linear programming: an exact model of the problem, solved by HiGHS |
| pool | The N most sold products that the MILP and the backward elimination may pick from |
| α (alpha) | Weight the greedy gives to baskets that are almost complete (see below) |
| past / validation / test | Past orders choose the shelf. The last order of half the customers (validation) picks the method and its parameters. The other half (test) is used once, for the numbers here |

## How it works

```mermaid
flowchart LR
    D["Instacart<br/>orders"] --> P["Past baskets<br/>150,608"]
    D --> F["Last order of<br/>each customer"]
    P --> S["Choose 200 products<br/>top sellers / greedy / MILP"]
    F --> V["Validation<br/>pick method and α"]
    F --> T["Test<br/>complete baskets"]
    S --> V --> T
```

1. **Download** a sample of Instacart: 150,608 past orders and the last order of 131,209 customers.
2. **Split.** Past orders choose the shelf. Each customer's last order comes after all their past orders, so it works as a temporal holdout. Customers are split in half, with a fixed seed: validation and test.
3. **Choose 200 products** with each method, using only the past orders.
4. **Score** every shelf on validation, pick the best, and report it once on test, with a bootstrap by customer for the 95% CI.

## The problem, and why it is hard

A basket is complete only if **all** its products are on the shelf. So the goal is:

> choose 200 products to maximize the number of past baskets fully inside them.

This is a maximum-coverage problem on a hypergraph: each basket is a hyperedge that links its products, and it only counts if all of them are chosen. It is NP-hard. It is not submodular either: a product can be worth nothing alone and a lot together with its partners. So the usual guarantee of greedy algorithms for coverage problems does not apply here.

**MILP model.** One binary variable x per product (on the shelf or not) and one y per distinct basket (complete or not). Identical baskets are merged with a weight w.

```
max  Σ_b  w_b · y_b
s.t. y_b ≤ x_j      for every product j in basket b
     Σ_j  x_j = 200
     x_j ∈ {0, 1},   0 ≤ y_b ≤ 1
```

Only baskets whose products all sit in the pool can ever be complete, so the others are left out. With a pool of 4,000 products, that is 39,382 distinct baskets and HiGHS proves the optimum in 42 s.

**Greedy forward selection.** At each step, the gain of a product is the number of baskets it completes right now, plus α^(m−1) for each basket it brings to m missing products. With α = 0, only baskets completed right away count. With higher α, products that help many baskets get closer, like milk, also count.

**Greedy backward elimination.** Start from the N top sellers, where every basket inside the pool is complete. Remove, one at a time, the product whose removal breaks the fewest complete baskets.

## Results

Each method with every parameter I tried. Validation picks; test is shown for reference.

| Method | Complete, validation | Served, validation | Complete, test | Served, test | Shared with top sellers | Time (s) |
|---|---|---|---|---|---|---|
| top sellers | 2.40% | 28.9% | 2.31% | 28.8% | 200 | — |
| greedy add, α = 0 | 4.92% | 19.4% | 4.95% | 19.3% | 46 | 1.7 |
| greedy add, α = 0.1 | 4.83% | 21.4% | 4.83% | 21.4% | 58 | 1.8 |
| greedy add, α = 0.3 | 4.62% | 24.8% | 4.54% | 24.7% | 85 | 1.8 |
| **greedy add, α = 0.5** (balanced) | 4.20% | 28.3% | **4.11%** | **28.2%** | 124 | 1.7 |
| greedy drop, pool 400 | 2.92% | 28.8% | 2.83% | 28.7% | 157 | 0.1 |
| greedy drop, pool 1,000 | 3.82% | 27.8% | 3.84% | 27.7% | 121 | 0.1 |
| greedy drop, pool 2,000 | 4.63% | 24.4% | 4.56% | 24.3% | 84 | 0.4 |
| greedy drop, pool 4,000 | 4.89% | 20.1% | 4.89% | 20.0% | 51 | 1.3 |
| MILP, pool 400 | 2.93% | 28.7% | 2.84% | 28.6% | 155 | 0.5 |
| MILP, pool 1,000 | 3.80% | 27.7% | 3.83% | 27.6% | 119 | 3.1 |
| MILP, pool 2,000 | 4.63% | 24.1% | 4.56% | 24.0% | 82 | 9.5 |
| **MILP, pool 4,000** (most baskets) | **4.96%** | 19.4% | **4.96%** | 19.3% | 46 | 42 |
| MILP, pool 8,000 | 4.92% | 19.4% | 4.95% | 19.3% | 46 | 145 |
| MILP, all products | 4.89% | 19.4% | 4.91% | 19.3% | 45 | 603, stopped |

Two picks, both on validation:

- **Most complete baskets:** the MILP with a pool of 4,000.
- **Balanced:** the most complete baskets among the shelves that lose at most 1 point of items served. That is the greedy with α = 0.5.

| On test, against top sellers | Complete baskets | Items served |
|---|---|---|
| Top sellers | 2.31% [2.19–2.42] | 28.8% |
| Greedy, balanced | 4.11% [3.96–4.26], 1.79× [1.72–1.86] | 28.2%, −0.6 points [−0.7 to −0.5] |
| MILP, most baskets | 4.96% [4.79–5.12], 2.15× [2.05–2.27] | 19.3%, −9.5 points [−9.7 to −9.3] |

The intervals come from a **bootstrap by customer** (2,000 resamples, paired). Each test basket belongs to a different customer.

<p align="center"><img src="docs/media/frontier.png" width="640" alt="Scatter plot of complete baskets against items served on test. Top sellers sit at the bottom right (28.8% served, 2.3% complete). Greedy add with α from 0.5 to 0 moves up and left, up to 5.0% complete and 19.3% served. MILP and greedy drop sit on the same curve"></p>

Every method falls on the same curve: more complete baskets cost items served. α moves the greedy along that curve.

### What changes on the shelf

<p align="center"><img src="docs/media/departments.png" width="640" alt="Horizontal bars by department, top sellers against MILP: produce 109 to 69, dairy eggs 48 to 25, beverages 15 to 29, snacks 1 to 35"></p>

The top sellers are mostly produce and dairy. These products are in many baskets, but always next to other products, so they rarely complete a basket alone. The MILP swaps 154 of them. Out go organic yellow onion, garlic, zucchini and lemons. In come sparkling mineral water, 2% milk, salsa, tortilla chips, trail mix and cookies: products that are often the whole order, or that come with a few partners also on the shelf.

<p align="center"><img src="docs/media/basket_sizes.png" width="640" alt="Bars of complete test baskets by size. Top sellers: 803 with one item, 353 with two, 172 with three. MILP: 1,314 with one item, 776 with two, 471 with three, and more at every size"></p>

The MILP shelf completes more baskets at every size, not only the single-item ones.

### The MILP and the pool size

<p align="center"><img src="docs/media/milp_pools.png" width="640" alt="Line chart: complete past baskets by MILP pool size. 3.2% with 400 products, 4.1% with 1,000, 4.7% with 2,000, 5.0% with 4,000 and 8,000, slightly less with all products, where the solver stopped at the 10-minute limit. Greedy add reaches 5.0% in 2 seconds"></p>

A bigger pool gives a better shelf up to 4,000 products. With 8,000 the past objective only grows by one basket (7,491 to 7,492). With all 38,489 products, HiGHS hit the 10-minute limit with a shelf slightly worse than the pool of 4,000 and no useful bound. The greedy forward selection completes 7,492 past baskets in 2 seconds: the same as the proven optimum with a pool of 8,000, and one more than the pool of 4,000.

## What went wrong along the way

| Problem | What I did |
|---|---|
| PuLP 4 changed its variable API, and my first MILP crashed on `LpVariable(cat=...)` | Built the model directly with `highspy`, the HiGHS Python API, as a sparse matrix |
| The MILP on all 38,489 products stopped at the 10-minute limit with a bound of 150,608 baskets (every basket), so it could not prove anything | Restricted it to a pool of the most sold products. With 4,000 it is proven optimal in 42 s, and 8,000 adds only one basket |
| The shelf with the most complete baskets drops staples like onions and garlic, and items served fall from 28.8% to 19.3% | Added the α weight to the greedy and a balanced pick on validation: at most 1 point of items served lost |
| With α = 0, the greedy starts with many ties (no product completes a basket alone yet, except single-item ones) | Broke ties by the number of baskets with the product |
| The theory gives no guarantee for the greedy here, since the problem is not submodular | Compared it with the proven MILP optimum: both complete 7,492 past baskets |
| A small pool hides the gain: the MILP with 400 products is only 0.5 points above the top sellers | Tested pools from 400 to all products on validation |
| Complete baskets are rare with any shelf: 2% to 5% | Kept the number. Instacart sells 50,000 products and its average order has 10 of them; a real neighborhood store has fewer products and smaller baskets |

## The data

| Dataset | Contents | Used |
|---|---|---|
| **Instacart Online Grocery Shopping 2017**, free copy [`attik/Instacart-Market-Basket-Analysis`](https://huggingface.co/datasets/attik/Instacart-Market-Basket-Analysis), revision `ff7fd35` | 3.4 million orders from 206,000 customers, 50,000 products in 134 aisles and 21 departments | The first 25 MB of `order_products__prior.csv` (150,608 past orders with 38,489 products, a random sample because order ids are not in time order); `order_products__train.csv` (131,209 last orders); `orders.csv`, products, aisles and departments. About 160 MB |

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

`python scripts/03_choose.py --fast` skips the MILP and runs in 10 s. Each script has its parameters at the top. `04_evaluate.py` saves every result in `data/output/results.json`.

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

## Repository layout

Each script is one step and reads only what the previous steps wrote.

| Script | What it does | Algorithms and techniques | Writes |
|---|---|---|---|
| [`01_fetch.py`](scripts/01_fetch.py) | Downloads the Instacart files at a fixed revision. From the 578 MB file of past orders, downloads only the first 25 MB. | HTTP Range request | `data/raw/` |
| [`02_prepare.py`](scripts/02_prepare.py) | Splits the baskets into past (to choose) and each customer's last order (to score), and splits the customers into validation and test. | Temporal holdout, split by customer with a fixed seed | `data/output/past_items.parquet`, `future_items.parquet` |
| [`03_choose.py`](scripts/03_choose.py) | Chooses the 200 products with every method and parameter, using only past baskets. | Top sellers, **greedy forward selection** with α, **greedy backward elimination**, **MILP** solved by **HiGHS** with a pool of the most sold products | `data/output/shelves.json`, `choose_log.json` |
| [`04_evaluate.py`](scripts/04_evaluate.py) | Scores every shelf on validation and test, picks the best and the balanced shelf on validation, and compares what each one keeps. | Complete basket rate, item fill rate, paired bootstrap by customer (2,000 resamples) | `data/output/results.json` |
| [`05_figures.py`](scripts/05_figures.py) | Draws the README images and saves the numbers and product lists for the video. | matplotlib | `docs/media/*.png`, `data/output/video/` |
| [`common.py`](scripts/common.py) | Shared code: paths, shelf size, the basket × product matrix and the score of a shelf. | Sparse matrix (SciPy) | — |
| [`shelfscope.py`](scripts/shelfscope.py) | Command-line tool for your own CSV (see above). | Greedy forward selection, MILP | `shelf.csv` |

`data/` is not in git. Running the scripts rebuilds it.

## Limitations

- **Instacart is online grocery.** Its catalog has 50,000 products and its customers order across many aisles. A neighborhood store has other customers and smaller baskets.
- **"Complete" is all or nothing.** A customer who finds 9 of 10 products may still buy them. The items-served number covers that side.
- **No quantities, prices, margins or shelf space.** Every product counts as one slot and every basket as one.
- **No substitutes.** If one brand of milk is missing, the customer may take another. The model counts the basket as incomplete.
- **A sample:** the first 25 MB of past orders plus each customer's last order, with no dates.
- **The MILP on all products was not solved to optimum.** The best proven shelf uses a pool of the 4,000 most sold products.

## Credits and licenses

- **Code:** © 2026 Claudio Escudero, [CC BY-NC 4.0](LICENSE), non-commercial use only.
- **Data:** *The Instacart Online Grocery Shopping Dataset 2017*, accessed from https://www.instacart.com/datasets/grocery-shopping-2017, through the Hugging Face copy by `attik`; non-commercial use. The data are downloaded from their source, not redistributed.
- **Solver:** [HiGHS](https://highs.dev) (Huangfu and Hall, *Mathematical Programming Computation*, 2018), through `highspy`.
- **Greedy for coverage problems:** Nemhauser, Wolsey and Fisher, *Mathematical Programming*, 1978.
- **Related studies:** [basketlore](https://github.com/escudero/basketlore), which uses the same Instacart sample for "bought together" rules, and [zerocast](https://github.com/escudero/zerocast), the other half of the same LinkedIn vote: forecasting Walmart sales with models that never saw them.
