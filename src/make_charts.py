"""Build the README and case-study charts in docs/images/.

Historical figures are read from data/processed/. Valuation and returns figures
are copied from the two workbooks in models/ (sheet names noted beside each
constant), so the charts show exactly what the models report.

Requires matplotlib (the data pipeline itself needs only the standard library).
Run: python src/make_charts.py
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"

BLUE = "#257de0"
ORANGE = "#f47230"
GREY = "#b8b8b8"
INK = "#191919"
INK_2 = "#666666"
GRID = "#e6e6e6"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "text.color": INK,
        "axes.labelcolor": INK_2,
        "axes.edgecolor": GRID,
        "xtick.color": INK_2,
        "ytick.color": INK_2,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.dpi": 100,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.25,
    }
)

# models/shilchar_operating_and_valuation_model.xlsx
DCF_BASE_ROLLED = 772.26  # Reverse DCF: rolled Analyst Base operating EV
DCF_GRID_LOW, DCF_GRID_HIGH = 606.56, 1006.25  # DCF sensitivity: WACC 13.1-17.1%, g 2-4%
EXIT_10X, EXIT_16X = 1514.61, 2294.20  # DCF sensitivity: FY31 EBITDA exit-multiple cross-check
MARKET_EV = 3889.41  # Reverse DCF: dated cash-only market EV proxy, 17 Nov 2026

# models/shilchar_minority_returns_model.xlsx
QUOTE = 3402.35  # Entry: 17 Nov 2026 close
ENTRY_PRICE = QUOTE * 1.15  # assumed 15% premium
CASES = ["Bear", "Analyst Base", "Bull"]
IRR = [-0.230, -0.074, 0.124]  # Exit: gross IRR
MAX_ENTRY = [383.47, 1037.58, 2805.88]  # MaxEntry: price for a 20% gross IRR


def read_csv(path):
    with open(ROOT / path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def short(name):
    return name.replace(" Ltd", "").replace("Technologies", "Tech.")


def funnel():
    stages = [
        ("Discovery list", 39),
        ("Source-backed FY22–FY26 financials", 29),
        ("Eligible for scoring", 26),
        ("Size-qualified acquisition pool", 16),
        ("Diligence shortlist", 3),
        ("Valued and underwritten", 1),
    ]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for i, (label, n) in enumerate(stages):
        colour = BLUE if i == len(stages) - 1 else GREY
        ax.barh(i, n, color=colour, height=0.62)
        ax.text(n + 0.6, i, f"{n}", va="center", fontweight="bold")
        ax.text(-0.8, i, label, va="center", ha="right", color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 44)
    ax.set_yticks([])
    ax.set_xticks([])
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.set_title("From 39 companies to one investment test", loc="left", fontsize=13, fontweight="bold", x=-0.62)
    fig.savefig(OUT / "funnel.png")
    plt.close(fig)


def screens():
    rows = [r for r in read_csv("data/processed/financial_screening_baseline.csv") if r["acquisition_pool"] == "TRUE"]
    highlight = {"Shilchar Technologies Ltd", "Indo Tech Transformers Ltd", "Dynamic Cables Ltd"}
    fig, ax = plt.subplots(figsize=(8, 5.2))
    for r in rows:
        x, y = float(r["screen_a_score"]), float(r["screen_b_score"])
        name = r["company_name"]
        on_list = name in highlight
        ax.scatter(x, y, s=70 if on_list else 45, color=BLUE if on_list else GREY,
                   edgecolor="white", linewidth=1.5, zorder=3)
        if on_list:
            ax.annotate(short(name), (x, y), xytext=(8, 4), textcoords="offset points", fontweight="bold")
        elif name == "Marsons Ltd":
            ax.annotate("Marsons: #2 on growth, but from a\n₹6.5 cr FY24 revenue base; cash lags",
                        (x, y), xytext=(-12, 26), textcoords="offset points", ha="right",
                        color=INK_2, fontsize=9.5,
                        arrowprops={"arrowstyle": "-", "color": INK_2, "lw": 0.8})
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.grid(color=GRID, lw=0.8, zorder=0)
    ax.set_xlabel("Screen A: growth and operating profitability (0–100)")
    ax.set_ylabel("Screen B: cash and capital efficiency (0–100)")
    ax.set_title("Acquisition pool, 16 companies: shortlist in blue", loc="left", fontsize=13, fontweight="bold")
    fig.savefig(OUT / "screening.png")
    plt.close(fig)


def valuation_gap():
    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    rows = [
        ("DCF, WACC/growth grid", DCF_GRID_LOW, DCF_GRID_HIGH, GREY),
        ("Exit-multiple cross-check, 10–16×", EXIT_10X, EXIT_16X, GREY),
        ("Market-implied EV, 17 Nov 2026", MARKET_EV, MARKET_EV, ORANGE),
    ]
    for i, (label, lo, hi, colour) in enumerate(rows):
        if lo == hi:
            ax.barh(i, hi, color=colour, height=0.5)
            ax.text(hi + 40, i, f"₹{hi:,.0f} cr", va="center", fontweight="bold")
        else:
            ax.barh(i, hi - lo, left=lo, color=colour, height=0.5)
            ax.text(hi + 40, i, f"₹{lo:,.0f}–{hi:,.0f} cr", va="center")
        ax.text(-60, i, label, va="center", ha="right")
    ax.plot([DCF_BASE_ROLLED] * 2, [-0.3, 0.3], color=BLUE, lw=3)
    ax.text(DCF_BASE_ROLLED + 30, 0.42, f"Analyst Base ₹{DCF_BASE_ROLLED:,.0f} cr", ha="left", va="center", color=BLUE,
            fontweight="bold", fontsize=10)
    ax.invert_yaxis()
    ax.set_xlim(0, 4700)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Operating enterprise value, INR crore")
    ax.set_title("Shilchar: the market price sits far above any defensible value", loc="left",
                 fontsize=13, fontweight="bold", x=-0.5)
    ax.text(-0.5, -0.32,
             "To justify the market EV with one input changed: WACC of 5.7%, or perpetual growth of 13.4%,\n"
             "or about 70 extra points of sales growth every year FY28–FY31.",
             color=INK_2, fontsize=10, transform=ax.transAxes, va="top")
    fig.savefig(OUT / "valuation_gap.png")
    plt.close(fig)


def entry_price():
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    xs = range(len(CASES))
    ax.bar(xs, MAX_ENTRY, color=BLUE, width=0.5)
    for x, price, irr in zip(xs, MAX_ENTRY, IRR):
        ax.text(x, price + 70, f"₹{price:,.0f}", ha="center", fontweight="bold")
    ax.axhline(ENTRY_PRICE, color=ORANGE, lw=2)
    ax.text(2.33, ENTRY_PRICE + 70, f"Modelled entry ₹{ENTRY_PRICE:,.0f}\n(close + 15% premium)",
            ha="right", va="bottom", color=INK, fontsize=10)
    ax.set_xticks(list(xs), [f"{c}\nIRR at entry: {i:+.1%}".replace("-", "−") for c, i in zip(CASES, IRR)])
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_ylim(0, 4800)
    ax.set_ylabel("INR per share")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_title("Highest entry price that still earns a 20% gross IRR", loc="left", fontsize=13, fontweight="bold")
    fig.savefig(OUT / "entry_price.png")
    plt.close(fig)


def shilchar_history():
    rows = [r for r in read_csv("data/processed/company_financial_metrics.csv")
            if r["company_name"] == "Shilchar Technologies Ltd"]
    years = [r["financial_year"] for r in rows]
    revenue = [float(r["revenue"]) for r in rows]
    margin = [float(r["ebitda_margin"]) * 100 for r in rows]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.6))
    a1.bar(years, revenue, color=BLUE, width=0.55)
    for y, v in zip(years, revenue):
        a1.text(y, v + 12, f"{v:,.0f}", ha="center", fontsize=9.5)
    a1.set_title("Revenue, INR crore", loc="left", fontweight="bold")
    a2.plot(years, margin, color=BLUE, lw=2, marker="o", ms=7, mec="white", mew=1.5)
    for y, v in zip(years, margin):
        a2.text(y, v + 1.4, f"{v:.1f}%", ha="center", fontsize=9.5)
    a2.set_ylim(0, 36)
    a2.set_title("Operating EBITDA margin", loc="left", fontweight="bold")
    for ax in (a1, a2):
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
    fig.suptitle("Shilchar Technologies, FY22–FY26 (standalone)", x=0.06, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "shilchar_history.png")
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    funnel()
    screens()
    valuation_gap()
    entry_price()
    shilchar_history()
    print(f"Charts written to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
