"""Step 5: figures for the README and data for the video.

  python scripts/05_figures.py

Writes docs/media/*.png, docs/media/*.csv and data/output/video/figures.json.
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import K, MEDIA, OUT, RAW, RESULTS, SHELVES, read_json, write_json

# --- parameters -------------------------------------------------------------------------------
BLUE, ORANGE, GREY = "#2b6cb0", "#dd6b20", "#a0aec0"
DPI = 160
# -----------------------------------------------------------------------------------------------

LABELS = {
    "top_sellers": "Top sellers",
    "greedy_add": "Greedy add",
    "greedy_drop": "Greedy drop",
    "milp": "MILP (HiGHS)",
}


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)


def trace(r):
    """Replay each prefix, using only past orders. Never score test prefixes."""
    from common import PAST

    items = pd.read_parquet(PAST)
    products = pd.read_csv(RAW / "products.csv").set_index("product_id").product_name
    shelves = read_json(SHELVES)
    methods = ["top_sellers", "greedy_add_a0.0", r["balanced"]]
    rows = []
    for method in methods:
        order = shelves[method]
        rank = {p: i for i, p in enumerate(order, 1)}
        # The last missing product determines the first step at which a basket fits.
        last = items.product_id.map(rank).fillna(K + 1).groupby(items.order_id).max()
        gains = last.value_counts().reindex(range(1, K + 1), fill_value=0)
        total = 0
        for step, product in enumerate(order, 1):
            total += int(gains[step])
            rows.append((method, step, products[product], gains[step], total))
    df = pd.DataFrame(rows, columns=["method", "step", "product", "new_orders", "complete_orders"])
    df.to_csv(MEDIA / "steps.csv", index=False)
    for pt in [False, True]:
        paper, ink = "#fff7e3", "#123e32"
        fig, ax = plt.subplots(figsize=(10, 4.7), facecolor=paper)
        fig.subplots_adjust(left=0.09, right=0.71, bottom=0.17, top=0.81)
        ax.set_facecolor(paper)
        ax.spines[:].set_visible(False)
        ax.tick_params(colors=ink, length=0, pad=8, labelsize=11)
        ax.set(
            xticks=[0, 50, 100, 150, 200],
            xlim=(0, 200),
            ylim=(0, 8000),
            yticks=[0, 2000, 4000, 6000, 8000],
        )
        ax.grid(axis="y", color=ink, alpha=0.17)
        ax.set_xlabel(
            "Produtos na prateleira" if pt else "Products on the shelf", color=ink, fontsize=12
        )
        fig.text(
            0.055,
            0.89,
            "Quantas cestas cada escolha completa?"
            if pt
            else "How many orders does each pick fill?",
            color=ink,
            weight="bold",
            fontsize=20,
        )
        labels = (
            ["Mais vendidos", "Guloso · α = 0", "Guloso · α = 0,5"]
            if pt
            else ["Top sellers", "Greedy · α = 0", "Greedy · α = 0.5"]
        )
        for m, name, c in zip(methods, labels, ["#a43418", ink, "#116ab0"]):
            v = df.loc[df.method == m, "complete_orders"].to_numpy()
            ax.plot(range(K + 1), [0, *v], color=c, lw=3)
            ax.text(
                205, v[-1], f"{name}   {v[-1]}", color=c, fontsize=12, weight="bold", va="center"
            )
        fig.savefig(MEDIA / ("steps-pt.png" if pt else "steps.png"), dpi=DPI)
        plt.close(fig)


def hero(r):
    """Replay two held-out orders against the actual IDs on each shelf."""
    from common import FUTURE, PAST, score
    from matplotlib.patches import Ellipse, Polygon, Rectangle

    shelves = read_json(SHELVES)
    methods = ["top_sellers", r["winner"], r["balanced"]]
    products = pd.read_csv(RAW / "products.csv").set_index("product_id").product_name
    past = pd.read_parquet(PAST).product_id.value_counts()
    test = pd.read_parquet(FUTURE).query("split == 'test'")
    stock = pd.DataFrame(
        {m: products.index.isin(shelves[m]) for m in methods}, index=products.index
    )
    stock = stock.loc[stock.any(axis=1)]
    stock.insert(0, "product", products.loc[stock.index])
    stock.insert(1, "past_orders", past.loc[stock.index])
    stock.sort_values(["past_orders", "product"], ascending=[False, True]).to_csv(
        MEDIA / "stock.csv"
    )
    hits = [score(test, shelves[m]).complete for m in methods]
    print("Complete:", [int(x.sum()) for x in hits], "Both:", int((hits[0] & hits[1]).sum()))
    ink, paper, red = "#133f32", "#fff7e3", "#c83a27"
    for pt in [False, True]:
        fig = plt.figure(figsize=(10, 4.85), facecolor=paper)
        ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 1000), ylim=(485, 0))
        ax.axis("off")

        def text(x, y, s, size, color=ink, **kwargs):
            ax.text(x, y, s, fontsize=size, va="center", color=color, **kwargs)

        def oval(x, y, w, h, color, angle=0):
            ax.add_patch(Ellipse((x, y), w, h, angle=angle, color=color))

        text(
            35,
            42,
            "DUAS COMPRAS   /   200 VAGAS" if pt else "TWO ORDERS   /   200 SLOTS",
            14,
            family="monospace",
            weight="bold",
        )
        text(965, 42, "INSTACART", 13, ha="right", family="monospace")
        columns = [545, 715, 885]
        for x, label in zip(columns, ["Top 200", "MILP", "Equilíbrio" if pt else "Balanced"]):
            text(x, 100, label, 14, ha="center", weight="bold")
        for y in [73, 125, 257, 389]:
            ax.plot([35, 965], [y, y], color=ink, lw=1, ls="--" if y == 257 else "-")
        for i, order in enumerate([1316000, 3068]):
            y = 190 + 132 * i
            ids = test.loc[test.order_id == order, "product_id"]
            assert set(products.loc[ids]) == {
                "Strawberries",
                ["Organic Navel Orange", "Sparkling Water"][i],
            }
            oval(76, y - 5, 58, 48, red)
            ax.add_patch(Polygon([(48, y + 1), (104, y + 1), (76, y + 37)], color=red))
            for dx in [-13, 0, 13]:
                oval(76 + dx, y - 26, 12, 29, ink, dx * 4)
                for dy in [-6, 7]:
                    oval(76 + dx, y + dy, 3, 5, paper)
            if i == 0:
                oval(150, y + 3, 65, 65, "#fa9020")
                oval(162, y - 30, 34, 14, ink, -25)
            else:
                for x0, y0, w, h, c in [
                    (140, -39, 20, 22, "#6ebcca"),
                    (138, -43, 24, 9, ink),
                    (130, -18, 40, 58, "#6ebcca"),
                    (130, -6, 40, 30, ink),
                ]:
                    ax.add_patch(Rectangle((x0, y + y0), w, h, color=c))
                oval(150, y - 16, 39, 20, "#6ebcca")
                for dx, dy in [(-6, 6), (4, 13), (6, 2)]:
                    oval(150 + dx, y + dy, 5, 5, paper)
            text(207, y - 32, f"#{order}", 11, family="monospace")
            text(207, y + 1, "Morangos" if pt else "Strawberries", 16, weight="bold")
            text(
                207,
                y + 29,
                (
                    ["+ laranja orgânica", "+ água com gás"]
                    if pt
                    else ["+ organic orange", "+ sparkling water"]
                )[i],
                14,
            )
            for x, m in zip(columns, methods):
                count = ids.isin(shelves[m]).sum()
                text(x, y, f"{count}/2", 26, ink if count == 2 else red, weight="bold", ha="center")
        text(35, 435, "Cestas completas" if pt else "Complete orders", 18, weight="bold")
        for x, h in zip(columns, hits):
            text(
                x,
                435,
                f"{h.sum():,}".replace(",", "." if pt else ","),
                20,
                weight="bold",
                ha="center",
            )
        fig.savefig(MEDIA / ("hero-pt.png" if pt else "hero.png"), dpi=DPI)
        plt.close(fig)


def frontier(t):
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for fam, color, marker in [
        ("top_sellers", GREY, "s"),
        ("greedy_add", ORANGE, "o"),
        ("greedy_drop", "#38a169", "^"),
        ("milp", BLUE, "D"),
    ]:
        d = t[t.family == fam]
        ax.scatter(
            d.test_served * 100,
            d.test_complete * 100,
            c=color,
            marker=marker,
            s=60,
            label=LABELS[fam],
            zorder=3,
        )
        for name, row in d.iterrows():
            tag = "α=" + name.split("_a")[-1] if fam == "greedy_add" else ""
            ax.annotate(
                tag,
                (row.test_served * 100, row.test_complete * 100),
                fontsize=7,
                xytext=(4, 3),
                textcoords="offset points",
            )
    ax.set_xlabel("Items found on the shelf (%)")
    ax.set_ylabel("Baskets that leave complete (%)")
    ax.set_title("Complete baskets against items served (test)")
    ax.legend(frameon=False)
    style(ax)
    fig.tight_layout()
    fig.savefig(MEDIA / "frontier.png", dpi=DPI)
    plt.close(fig)


def departments(r):
    s = r["swap"]
    depts = sorted(
        set(s["dept_top"]) | set(s["dept_winner"]),
        key=lambda d: (-(s["dept_top"].get(d, 0) + s["dept_winner"].get(d, 0)), d),
    )[:10]
    y = np.arange(len(depts))
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    ax.barh(y + 0.2, [s["dept_top"].get(d, 0) for d in depts], 0.4, color=GREY, label="Top sellers")
    ax.barh(
        y - 0.2,
        [s["dept_winner"].get(d, 0) for d in depts],
        0.4,
        color=BLUE,
        label="Chosen by MILP",
    )
    ax.set_yticks(y, depts)
    ax.invert_yaxis()
    ax.set_xlabel(f"Products out of {K}")
    ax.set_title("What changes on the shelf, by department")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(MEDIA / "departments.png", dpi=DPI)
    plt.close(fig)


def sizes(r):
    mix = r["complete_basket_sizes"]
    top, win = mix["top_sellers"], mix[r["winner"]]
    xs = list(range(1, 11))
    val = lambda d, x: d.get(str(x), 0) if x < 10 else sum(v for k, v in d.items() if int(k) >= 10)
    fig, ax = plt.subplots(figsize=(7.5, 4))
    x = np.arange(len(xs))
    ax.bar(x - 0.2, [val(top, i) for i in xs], 0.4, color=GREY, label="Top sellers")
    ax.bar(x + 0.2, [val(win, i) for i in xs], 0.4, color=BLUE, label="Chosen by MILP")
    ax.set_xticks(x, [str(i) for i in xs[:-1]] + ["10+"])
    ax.set_xlabel("Items in the basket")
    ax.set_ylabel("Complete baskets (test)")
    ax.set_title("Which baskets leave complete")
    ax.legend(frameon=False)
    style(ax)
    fig.tight_layout()
    fig.savefig(MEDIA / "basket_sizes.png", dpi=DPI)
    plt.close(fig)


def milp_pools(t):
    d = t[t.family == "milp"].copy()
    d["pool"] = d["pool"].astype(int)
    d = d.sort_values("pool")
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.plot(d.pool, d.past_complete * 100, "o-", color=BLUE)
    for _, row in d.iterrows():
        txt = f"{row.seconds:.0f} s" + ("" if row.status == "Optimal" else "\nstopped")
        ax.annotate(
            txt,
            (row.pool, row.past_complete * 100),
            fontsize=8,
            xytext=(0, 8),
            textcoords="offset points",
            ha="center",
        )
    g = t.loc["greedy_add_a0.0", "past_complete"] * 100
    ax.axhline(g, color=ORANGE, ls="--", lw=1)
    ax.text(d.pool.min(), g + 0.05, "greedy add, 2 s", color=ORANGE, fontsize=8)
    ax.set_xscale("log")
    ax.set_ylim(top=ax.get_ylim()[1] + 0.25)
    ax.set_xlabel("Products the MILP may pick from (most sold first)")
    ax.set_ylabel("Complete past baskets (%)")
    ax.set_title("MILP: bigger pool, better shelf, until it stops proving")
    style(ax)
    fig.tight_layout()
    fig.savefig(MEDIA / "milp_pools.png", dpi=DPI)
    plt.close(fig)


if __name__ == "__main__":
    MEDIA.mkdir(parents=True, exist_ok=True)
    r = read_json(RESULTS)
    t = pd.DataFrame(r["table"]).set_index("method")
    trace(r)
    hero(r)
    frontier(t)
    departments(r)
    sizes(r)
    milp_pools(t)

    products = pd.read_csv(RAW / "products.csv").set_index("product_id")["product_name"]
    shelves = read_json(SHELVES)
    w = r["winner"]
    write_json(
        OUT / "video" / "figures.json",
        {
            "K": K,
            "test_baskets": r["test_baskets"],
            "winner": w,
            "top_complete": t.loc["top_sellers", "test_complete"],
            "winner_complete": t.loc[w, "test_complete"],
            "top_served": t.loc["top_sellers", "test_served"],
            "winner_served": t.loc[w, "test_served"],
            "balanced": r["balanced"],
            "balanced_complete": t.loc[r["balanced"], "test_complete"],
            "balanced_served": t.loc[r["balanced"], "test_served"],
            "bootstrap": r["bootstrap"],
            "shelf_top": [products[p] for p in shelves["top_sellers"]],
            "shelf_balanced": [products[p] for p in shelves[r["balanced"]]],
            "shelf_winner": [products[p] for p in shelves[w]],
            "added": r["swap"]["added"][:20],
            "dropped": r["swap"]["dropped"][:20],
        },
    )
    print("figures in", MEDIA)
