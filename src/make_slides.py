"""
Step 4 — Build the short presentation (presentation/slides.pdf) from the figures.

Run after analysis.ipynb has produced figures/. The PDF renders directly on GitHub.
"""

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.backends.backend_pdf import PdfPages

ROOT = Path(__file__).resolve().parents[1]
FIG, OUT = ROOT / "figures", ROOT / "presentation"
W, H = 13.33, 7.5                       # 16:9 inches
INK, MUTED, BLUE, RED = "#1f2933", "#616e7c", "#3b6ea5", "#d1495b"


def slide(pdf, title, bullets=(), image=None, kicker=None, big=None):
    """Title on top, then (big number) + bullets, then the figure across the bottom."""
    fig = plt.figure(figsize=(W, H))
    fig.patch.set_facecolor("white")
    if kicker:
        fig.text(0.06, 0.92, kicker.upper(), fontsize=12, color=BLUE, weight="bold")
    fig.text(0.06, 0.85, title, fontsize=28, color=INK, weight="bold")
    y = 0.76
    if big:
        fig.text(0.06, y, big[0], fontsize=34, color=BLUE, weight="bold", va="top")
        fig.text(0.40, y - 0.015, big[1], fontsize=15, color=MUTED, va="top")
        y -= 0.09
    size, width, step = (14, 110, 0.045) if image else (18, 90, 0.06)
    for b in bullets:
        lines = textwrap.wrap(b, width)
        fig.text(0.06, y, "•  " + "\n    ".join(lines), fontsize=size, color=INK, va="top",
                 linespacing=1.4)
        y -= step * len(lines) + 0.02
    if image:
        img = mpimg.imread(FIG / image)
        top = y - 0.01
        ax = fig.add_axes([0.06, 0.07, 0.88, top - 0.07])
        ax.imshow(img); ax.axis("off")
    fig.text(0.06, 0.03, "DSA 210 · Do I Actually Play the Games I Buy on Sale?", fontsize=9, color=MUTED)
    pdf.savefig(fig); plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    with PdfPages(OUT / "slides.pdf") as pdf:
        # 1 — title
        fig = plt.figure(figsize=(W, H))
        fig.text(0.06, 0.60, "Do I Actually Play the Games\nI Buy on Sale?", fontsize=42, weight="bold", color=INK)
        fig.text(0.06, 0.43, "Nine years of my own Steam purchases, discounts, refunds and playtime",
                 fontsize=18, color=MUTED)
        fig.text(0.06, 0.30, "DSA 210 course project · Yusuf Berkan Çetin", fontsize=14, color=BLUE)
        pdf.savefig(fig); plt.close(fig)

        slide(pdf, "The question", kicker="Motivation", bullets=[
            "Steam sales make \"−80%\" feel like a bargain.",
            "But a game you never play is not a bargain at any price.",
            "I have 9 years of my own purchase history and playtime, so I can test it on myself:",
            "Does a big discount make me buy games I don't actually play?",
        ])
        slide(pdf, "My data", kicker="Data", image="01_overview.png", bullets=[
            "373 Steam transactions, 2017–2026",
            "238 games in my library with total playtime",
            "94 games bought for myself: 71 kept, 23 refunded",
            "Enriched with Steam Store / SteamSpy metadata and ECB exchange rates",
        ])
        slide(pdf, "Deep discounts barely get played", kicker="H1 · supported",
              image="02_discount_vs_playtime.png",
              big=("16.7 h  vs  1.0 h", "median playtime: full price vs 75%+ off"),
              bullets=["Spearman ρ = −0.40, p < 0.001",
                       "1 in 5 games bought at 75%+ off was never launched"])
        slide(pdf, "It's really the discount", kicker="H2 · supported", bullets=[
            "Regression on log playtime with robust standard errors",
            "Controls: time owned, multiplayer, genre, list price, review score, game age",
            "Every +10 points of discount ≈ 20% less play (p < 0.001)",
            "Holds without the 300 h+ games, within multiplayer games, and in both the TRY and USD eras",
        ])
        slide(pdf, "What didn't hold", kicker="H3 & H4 · not supported", bullets=[
            "Seasonal sales: games bought during big sales look less played (3.1 h vs 6.3 h), "
            "but p = 0.19 and the gap disappears once discount is controlled for. It's the discount, not the calendar.",
            "Refunds: 30% of deep-discount buys vs 22% of others, Fisher p = 0.60. "
            "I refund about a quarter of everything, whatever the price.",
        ], image="04_refunds_by_year.png")
        slide(pdf, "Paying makes me play", kicker="H5 · supported", image="05_paid_vs_free.png", bullets=[
            "Bought: median 3.8 h",
            "Free-to-play: 0.6 h",
            "Gifts / family library: 0.7 h",
            "Kruskal-Wallis p < 0.001: consistent with a sunk-cost effect",
        ])
        slide(pdf, "Can I predict it at checkout?", kicker="Machine learning", image="06_ml_features.png", bullets=[
            "Target: purchase turns into ≥ 2 h of play",
            "Random forest ROC-AUC 0.74 vs 0.50 baseline (repeated 5-fold CV)",
            "Strongest signals: popularity, list price, discount",
            "My instinct works for popular full-price games, fails for cheap impulse buys",
        ])
        slide(pdf, "Takeaways", kicker="Conclusion", bullets=[
            "The deeper the discount, the less I play — even after controls.",
            "Calendar sales and refunds are not the story; the discount itself is.",
            "Limits: n = 1, observational data, playtime is a single snapshot.",
            "Personal rule from this project: if it's 75% off and I wasn't planning to buy it, skip it.",
        ])
    print("written", OUT / "slides.pdf")


if __name__ == "__main__":
    main()
