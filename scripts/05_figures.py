"""Step 5: figures for the README and data for the video.

  python scripts/05_figures.py

Writes docs/media/*.png and data/output/video/figures.json.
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

LABELS = {"top_sellers": "Top sellers", "greedy_add": "Greedy add", "greedy_drop": "Greedy drop",
          "milp": "MILP (HiGHS)"}


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)


def hero(r, t):
    w, bal = r["winner"], r["balanced"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    for ax, col, title in [(axes[0], "test_complete", "Baskets that leave complete"),
                           (axes[1], "test_served", "Items found on the shelf")]:
        vals = [t.loc[m, col] * 100 for m in ("top_sellers", bal, w)]
        bars = ax.bar(["Top sellers", "Greedy, balanced", "MILP, most baskets"], vals,
                      color=[GREY, ORANGE, BLUE], width=0.6)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.1f}%", ha="center", va="bottom",
                    fontsize=13, weight="bold")
        ax.set_title(title, fontsize=12)
        ax.set_ylim(0, max(vals) * 1.25)
        ax.set_yticks([])
        style(ax)
        ax.spines["left"].set_visible(False)
    fig.suptitle(f"A store with room for {K} products, scored on {r['test_baskets']:,} "
                 "future Instacart baskets", fontsize=12)
    fig.tight_layout()
    fig.savefig(MEDIA / "hero.png", dpi=DPI)
    plt.close(fig)


def frontier(t):
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for fam, color, marker in [("top_sellers", GREY, "s"), ("greedy_add", ORANGE, "o"),
                               ("greedy_drop", "#38a169", "^"), ("milp", BLUE, "D")]:
        d = t[t.family == fam]
        ax.scatter(d.test_served * 100, d.test_complete * 100, c=color, marker=marker, s=60,
                   label=LABELS[fam], zorder=3)
        for name, row in d.iterrows():
            tag = "α=" + name.split("_a")[-1] if fam == "greedy_add" else ""
            ax.annotate(tag, (row.test_served * 100, row.test_complete * 100), fontsize=7,
                        xytext=(4, 3), textcoords="offset points")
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
    depts = sorted(set(s["dept_top"]) | set(s["dept_winner"]),
                   key=lambda d: -(s["dept_top"].get(d, 0) + s["dept_winner"].get(d, 0)))[:10]
    y = np.arange(len(depts))
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    ax.barh(y + 0.2, [s["dept_top"].get(d, 0) for d in depts], 0.4, color=GREY,
            label="Top sellers")
    ax.barh(y - 0.2, [s["dept_winner"].get(d, 0) for d in depts], 0.4, color=BLUE,
            label="Chosen by MILP")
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
        ax.annotate(txt, (row.pool, row.past_complete * 100), fontsize=8, xytext=(0, 8),
                    textcoords="offset points", ha="center")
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
    hero(r, t)
    frontier(t)
    departments(r)
    sizes(r)
    milp_pools(t)

    products = pd.read_csv(RAW / "products.csv").set_index("product_id")["product_name"]
    shelves = read_json(SHELVES)
    w = r["winner"]
    write_json(OUT / "video" / "figures.json", {
        "K": K, "test_baskets": r["test_baskets"], "winner": w,
        "top_complete": t.loc["top_sellers", "test_complete"],
        "winner_complete": t.loc[w, "test_complete"],
        "top_served": t.loc["top_sellers", "test_served"],
        "winner_served": t.loc[w, "test_served"],
        "balanced": r["balanced"],
        "balanced_complete": t.loc[r["balanced"], "test_complete"],
        "balanced_served": t.loc[r["balanced"], "test_served"],
        "bootstrap": r["bootstrap"],
        "shelf_top": [products[p] for p in shelves["top_sellers"]],
        "shelf_winner": [products[p] for p in shelves[w]],
        "added": r["swap"]["added"][:20], "dropped": r["swap"]["dropped"][:20],
    })
    print("figures in", MEDIA)
