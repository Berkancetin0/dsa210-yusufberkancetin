# Do I Actually Play the Games I Buy on Sale?
**DSA 210 course project** · Yusuf Berkan Çetin · a 9-year analysis of my own Steam purchases, discounts, refunds and playtime

> **TL;DR** — Games I bought at **full price** I played a median of **16.7 hours**.
> Games I bought at **75%+ off** I played a median of **1 hour**, and 1 in 5 of them I never launched.
> The effect survives controls for how long I've owned the game, genre, price and quality:
> **every extra 10 points of discount ≈ 20% less play.**

📊 **[Slides (PDF)](presentation/slides.pdf)** · 📓 **[Full analysis notebook](analysis.ipynb)**

![Playtime by discount group](figures/02_discount_vs_playtime.png)

---

## Why this project?
Steam sales are designed to make "−80%" feel like a bargain. But a game you never play is not a bargain at any
price. I have nine years of my own purchase history and playtime, so I can test this on myself instead of guessing:
**does a big discount make me buy games I don't actually want?**

## Data: all of it is mine
| Source | What it contains | How I got it |
|---|---|---|
| Steam purchase history | 373 transactions (2017–2026): date, game, discount %, price paid, refunds, gifts | `store.steampowered.com/account/history` |
| Steam library | 238 games with total playtime and last-played date | `steamcommunity.com/my/games` |
| *Enrichment:* Steam Store + SteamSpy | genre, single/multiplayer, release date, review counts and score, F2P flag | public APIs ([`src/fetch_external.py`](src/fetch_external.py)) |
| *Enrichment:* ECB exchange rates | daily TRY→USD (Steam priced Turkey in TRY until late 2023) | frankfurter.app |

After cleaning: **94 games I bought for myself** (71 kept, 23 refunded). 10 DLCs and 2 software tools are excluded.

## Hypotheses & results
| | Hypothesis | Test | Result |
|---|---|---|---|
| **H1** | Deeper discount → less playtime | Spearman, Kruskal-Wallis, Mann-Whitney | ✅ **Supported.** ρ = −0.40, p < 0.001. Full price median 16.7 h vs. 75%+ off 1.0 h (p < 0.001) |
| **H2** | H1 holds after controlling for confounders | OLS on log(1+hours), HC3 robust SE | ✅ **Supported.** −0.23 per +10 pp discount (p < 0.001) with time owned, genre, multiplayer, list price, review score and game age as controls (n = 64 with complete metadata, R² = 0.53) |
| **H3** | Buying during seasonal sales → less play | Mann-Whitney + OLS | ❌ **Not supported.** Median 3.1 h vs 6.3 h, but p = 0.19, and the gap vanishes once discount is controlled for. *It's the discount, not the calendar.* |
| **H4** | Deep discounts get refunded more | Fisher's exact test | ❌ **Not supported.** 30% vs 22% refund rate, p = 0.60. I refund 24% of all game purchases regardless of discount. |
| **H5** | Paid games are played more than free ones (sunk cost) | Kruskal-Wallis, Mann-Whitney | ✅ **Supported.** Bought: median 3.8 h · free-to-play: 0.6 h · gifts/family library: 0.7 h (p < 0.001) |

**Robustness (H1):** the negative relationship holds without the "forever games" (>300 h), within multiplayer games
only, and separately in the TRY era (ρ = −0.49) and the USD era (ρ = −0.36).

## Can I predict at checkout whether I'll actually play a game?
Target: the purchase turned into **≥ 2 hours** of play. Refunded games count as *no*, because Steam only refunds games
played for less than 2 h. Only features known at purchase time are used. Evaluation: repeated stratified 5-fold
cross-validation (100 folds), n = 94.

| Model | ROC-AUC | Balanced accuracy |
|---|---|---|
| Baseline (majority class) | 0.50 | 0.50 |
| Logistic regression, discount only | 0.60 ± 0.11 | 0.56 |
| Logistic regression, all features | 0.64 ± 0.12 | 0.60 |
| **Random forest, all features** | **0.74 ± 0.10** | **0.65** |

![Feature importance](figures/06_ml_features.png)

The strongest signals are **how popular the game is** (review count), **its list price** (expensive games get played)
and **the discount** (deep discounts don't). In plain words: *my "will I play it?" instinct works for popular,
full-priced games and fails for cheap impulse buys.*

## More figures
| | |
|---|---|
| ![Overview](figures/01_overview.png) | ![Paid vs free](figures/05_paid_vs_free.png) |
| ![Refunds](figures/04_refunds_by_year.png) | |

## Limitations
- **n = 1.** This describes my behaviour, not gamers in general.
- **Observational data.** The controls cover the obvious confounders, but not everything (for example, friends asking
  me to buy a game for a weekend session).
- **Playtime is a snapshot.** Steam only reports total hours. Recent purchases have had less time to accumulate hours;
  `years_owned` is controlled for in the regression, and `purchase_year` in the ML model partly reflects this too.
- **Game metadata is current, not historical.** Review counts and scores were fetched in 2026, not on the day I
  bought each game. A game that became popular after I bought it carries that later popularity, which slightly
  flatters the ML model, whose strongest feature is review count.
- **Seasonal-sale windows are approximate** (the same calendar windows every year).
- **Small sample for ML.** Scores vary by ±0.10 across folds, so the model is a sanity check, not a product.

## Reproduce
```bash
pip install -r requirements.txt
python src/fetch_external.py      # public metadata + FX rates -> data/external/
python src/prepare_data.py        # raw exports -> data/processed/
jupyter nbconvert --to notebook --execute --inplace analysis.ipynb   # tests, ML, figures/
python src/make_slides.py         # figures -> presentation/slides.pdf
```
`data/raw/` (my personal Steam exports) is not published, so the first two steps need your own exports. The
notebook runs on the published `data/processed/` tables.

## Repository structure
```
├── analysis.ipynb          # all tests, regressions, ML, figures
├── presentation/
│   └── slides.pdf          # 9-slide summary
├── src/
│   ├── fetch_external.py   # Steam Store / SteamSpy metadata, exchange rates
│   ├── prepare_data.py     # parse raw exports, match purchases to library, build features
│   └── make_slides.py      # build the slide deck from figures/
├── data/
│   ├── raw/                # my raw Steam exports (NOT published, .gitignore)
│   ├── external/           # public metadata + FX rates
│   └── processed/          # cleaned tables used by the notebook
└── figures/
```

**Privacy:** the raw exports stay local. The published `data/processed/` tables contain only game names, dates,
prices, discounts and playtime, with no account IDs or payment details.
