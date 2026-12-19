# Do I Actually Play the Games I Buy on Sale?
**DSA 210 course project** · Yusuf Berkan Çetin

> 🚧 **Status: data collection done, analysis in progress.** Results will be added here.

## Progress
- [x] Project proposal
- [x] Data collection & preparation — [`src/`](src/), cleaned tables in [`data/processed/`](data/processed/)
- [ ] Exploratory analysis & hypothesis tests
- [ ] Machine learning & final report

## Motivation
Steam sales are designed to make "−80%" feel like a bargain. But a game you never play is not a bargain at any
price. I have been buying games on Steam since 2017, so I have nine years of my own purchase history and playtime.
This project uses that record to test a simple question on myself:

**Does a big discount make me buy games I don't actually play?**

## Data
All core data belongs to me and already exists; nothing is collected during the semester.

| Source | Contents | How it is obtained |
|---|---|---|
| Steam purchase history | ~370 transactions (2017–2026): date, game, discount %, price paid, refunds, gifts | `store.steampowered.com/account/history` |
| Steam library | ~240 games with total playtime and last-played date | `steamcommunity.com/my/games` |
| *Enrichment:* Steam Store API + SteamSpy | genre, single/multiplayer, release date, review counts | public APIs |
| *Enrichment:* ECB exchange rates | daily TRY→USD (Steam priced Turkey in TRY until late 2023) | frankfurter.app |

**Privacy:** raw exports stay local and are never committed. Only cleaned tables without account or payment
details will be published.

## Hypotheses
| | Hypothesis |
|---|---|
| **H1** | The deeper the discount, the less I play the game. |
| **H2** | H1 still holds after controlling for how long I've owned the game, genre, multiplayer, price and quality. |
| **H3** | Games bought during Steam's seasonal sales are played less than games bought at other times. |
| **H4** | Deep-discount purchases are refunded more often. |
| **H5** | Games I paid for are played more than games I got for free (sunk-cost effect). |

## Planned methods
- **Exploratory analysis:** playtime distributions, purchases and refunds over time
- **Hypothesis tests:** Spearman correlation, Mann-Whitney U, Kruskal-Wallis, Fisher's exact test
- **Regression:** OLS on log playtime with robust standard errors to control for confounders
- **Machine learning:** predict, using only information known at checkout, whether a purchase turns into ≥ 2 hours
  of play (logistic regression and random forest, cross-validated)

## Known challenges
- **Confounding:** expensive games are often long multiplayer games, so price, genre and time owned must be
  controlled for.
- **Currency change:** Steam switched Turkey from TRY to USD in 2023, so the discount percentage (currency-free) is
  the main variable and TRY prices are converted with historical exchange rates.
- **n = 1:** results describe my own behaviour, not gamers in general.

## Planned repository structure
```
├── analysis.ipynb      # tests, regressions, ML, figures
├── src/                # data collection and preparation scripts
├── data/
│   ├── raw/            # my raw Steam exports (not published)
│   ├── external/       # public metadata + exchange rates
│   └── processed/      # cleaned analysis tables
└── figures/
```
