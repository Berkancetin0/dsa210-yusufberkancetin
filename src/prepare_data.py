"""
Step 2 — Turn the raw exports into tidy analysis tables.

Inputs
  data/raw/purchases_raw.txt   Steam purchase history (store.steampowered.com/account/history)
                               type: S = purchase for myself, H = gift for someone else, İ = refund
  data/raw/games_raw.txt       Library with total playtime (steamcommunity.com/my/games)
  data/external/*              Output of fetch_external.py

Outputs
  data/processed/purchases.csv one row per game I bought for myself (kept or refunded)
  data/processed/library.csv   every game in my library + how I got it
"""

import json
import re
import difflib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, EXT, PROC = (ROOT / "data" / d for d in ("raw", "external", "processed"))
SNAPSHOT = pd.Timestamp("2026-12-01")  # date the library playtimes were exported

# My Steam account is set to Turkish, so the raw exports are too. The Turkish strings in this file
# match that text: month abbreviations, "saat" = hours, "dakika" = minutes, "İ" / "İade" = refund.
MONTHS = {"oca": 1, "şub": 2, "mar": 3, "nis": 4, "may": 5, "haz": 6,
          "tem": 7, "ağu": 8, "eyl": 9, "eki": 10, "kas": 11, "ara": 12}

# Purchase-history name -> library name (renamed games / edition suffixes)
ALIASES = {
    "H1Z1": "Z1 Battle Royale",
    "Grand Theft Auto V": "Grand Theft Auto V Legacy",
    "Dying Light Enhanced Edition ROW": "Dying Light",
    "PLAYERUNKNOWN'S BATTLEGROUNDS - Worldwide Package": "PUBG: BATTLEGROUNDS",
    "Rainbow Six Siege: Starter Edition (WW)": "Tom Clancy's Rainbow Six Siege",
    "Call of Duty: Black Ops III - Zombies Chronicles Edition (RoW)": "Call of Duty: Black Ops III",
    "Condition Zero": "Counter-Strike: Condition Zero",
    "Sea of Thieves 2026 Edition": "Sea of Thieves",
    "Resident Evil 6 Complete": "Resident Evil 6",
    "HauntChaser": "Haunt Chaser",
    "ARMA 3": "Arma 3",
    "Last Year The Nightmare": "Last Year",
    "Rocket League®": "Rocket League",
}
# Products that are software, not games -> excluded from the game analysis
SOFTWARE = {"Aseprite", "Wallpaper Engine"}
# Test servers / demos / playtests in the library are not real "acquisitions"
NOT_A_GAME = r"Playtest|Test Server|Demo|Beta|Staging|Prologue|Free Sample|Multiplayer Mod"

# Steam seasonal sales (approximate windows, same every year)
SALES = [((6, 20), (7, 12)), ((12, 18), (12, 31)), ((1, 1), (1, 6)), ((11, 20), (12, 3))]


def parse_date(text):
    t = str(text).strip().lower()
    if not t:
        return pd.NaT
    p = t.split()
    return pd.Timestamp(int(p[2]) if len(p) > 2 else SNAPSHOT.year, MONTHS[p[1][:3]], int(p[0]))


def parse_money(text):
    t = str(text)
    if not t:
        return np.nan, None
    cur = "USD" if "$" in t else "TRY"
    num = re.sub(r"[^\d.,]", "", t)
    num = num.replace(".", "").replace(",", ".") if cur == "TRY" else num.replace(",", "")
    return float(num), cur


def parse_hours(text):
    t = str(text)
    if "saat" in t:
        return float(t.split()[0].replace(",", "."))
    if "dakika" in t:
        return float(t.split()[0]) / 60
    return 0.0


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[™®©:'’\-–_.!,]", " ", s.lower())).strip()


def in_sale(d):
    md = (d.month, d.day)
    return any(a <= md <= b for a, b in SALES)


# --------------------------------------------------------------------- loaders
def load_library():
    g = pd.read_csv(RAW / "games_raw.txt", sep="|", dtype=str, keep_default_na=False)
    g["hours"] = g["playtime"].map(parse_hours)
    g["last_played"] = g["last_played"].map(parse_date)
    return g[["appid", "name", "hours", "last_played"]]


def load_transactions():
    lines = (RAW / "purchases_raw.txt").read_text(encoding="utf-8").splitlines()
    recs = [ln.replace(" || ", "\x1f").split("|") for ln in lines if ln.strip()]
    p = pd.DataFrame(recs[1:], columns=recs[0])
    p["items"] = p["items"].str.split("\x1f")
    p["date"] = p["date"].map(parse_date)
    p["discount"] = p["discount_pct"].str.extract(r"(\d+)")[0].astype(float).fillna(0)
    m = p["total"].map(parse_money)
    p["paid"], p["currency"] = m.str[0], m.str[1]
    o = p["original_price"].map(parse_money)
    p["original"] = o.str[0].where(o.str[0].notna(), p["paid"])
    rows = []
    for _, r in p.iterrows():
        items = [i.strip() for i in r["items"] if i.strip()]
        if not items:
            continue  # wallet top-up
        if r["type"] == "İ":
            items = items[:1]  # "<Game> || İade"
        for it in items:
            rows.append({"date": r["date"], "item": it, "type": r["type"],
                         "discount": r["discount"], "currency": r["currency"],
                         "paid": r["paid"] / len(items), "original": r["original"] / len(items),
                         "bundle": len(items) > 1})
    return pd.DataFrame(rows)


def load_meta():
    f = EXT / "store_meta.json"
    meta = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    names = {k.strip(): v for k, v in meta.pop("_name_to_appid", {}).items()}
    rows = []
    for a, m in meta.items():
        if not m.get("ok"):
            rows.append({"appid": a}); continue
        cats, genres = m.get("categories", []), m.get("genres", [])
        multi = any(c in cats for c in ("Multi-player", "Online PvP", "Online Co-op", "Co-op", "PvP"))
        tot, pos = m.get("reviews_total") or 0, m.get("reviews_positive") or 0
        rel = pd.to_datetime(m.get("release_date"), errors="coerce", format="mixed")
        rows.append({
            "appid": a, "store_type": m.get("type"), "is_free": bool(m.get("is_free")),
            "multiplayer": multi, "singleplayer": "Single-player" in cats,
            "genre_action": "Action" in genres, "genre_indie": "Indie" in genres,
            "genre_casual": "Casual" in genres, "genre_rpg": "RPG" in genres,
            "genre_strategy": "Strategy" in genres, "genre_sim": "Simulation" in genres,
            "early_access": "Early Access" in genres,
            "release_date": rel, "metacritic": m.get("metacritic"),
            "reviews_total": tot, "review_score": pos / tot if tot else np.nan,
            "list_price_usd_now": m.get("price_usd_now"),
        })
    return pd.DataFrame(rows), names


# --------------------------------------------------------------------- build
def build():
    PROC.mkdir(parents=True, exist_ok=True)
    lib, tx = load_library(), load_transactions()
    meta, name_to_appid = load_meta()

    fx_f = EXT / "fx_try_usd.csv"
    fx = pd.read_csv(fx_f, parse_dates=["date"]).set_index("date")["usd_per_try"] if fx_f.exists() else None

    def to_usd(v, cur, d):
        if cur == "USD" or pd.isna(v):
            return v
        if fx is None:
            return np.nan
        return v * fx.asof(d)

    # one row per product bought for myself
    out = []
    for item, grp in tx.groupby("item"):
        mine = grp[grp["type"] == "S"].sort_values("date")
        if mine.empty:
            continue
        n_ref = int((grp["type"] == "İ").sum())
        n_bought = len(mine) + int((grp["type"] == "H").sum())
        refunded = n_ref >= n_bought
        row = mine.iloc[-1] if n_ref else mine.iloc[0]  # re-bought after a refund -> last purchase
        out.append({"item": item, "purchase_date": row["date"], "discount_pct": row["discount"],
                    "currency": row["currency"], "paid_local": row["paid"],
                    "paid_usd": to_usd(row["paid"], row["currency"], row["date"]),
                    "original_usd": to_usd(row["original"], row["currency"], row["date"]),
                    "bundle": row["bundle"], "refunded": refunded, "n_refunds": n_ref,
                    "times_bought": len(mine)})
    pur = pd.DataFrame(out)

    # match to library
    lib_keys = {norm(n): i for i, n in lib["name"].items()}
    def match(item):
        k = norm(ALIASES.get(item, item))
        if k in lib_keys:
            return lib_keys[k]
        best = difflib.get_close_matches(k, list(lib_keys), n=1, cutoff=0.85)
        return lib_keys[best[0]] if best else None
    pur["lib_idx"] = pur["item"].map(match)
    pur = pur.merge(lib, left_on="lib_idx", right_index=True, how="left").drop(columns="lib_idx")
    # refunded games are gone from the library -> appid from store search
    pur["appid"] = pur["appid"].fillna(pur["item"].map(name_to_appid))
    pur["kind"] = np.select(
        [pur["item"].isin(SOFTWARE), pur["refunded"], pur["name"].notna()],
        ["software", "game", "game"], default="dlc")
    pur.loc[pur["refunded"], "hours"] = np.nan  # playtime of refunded games is unknown (<2h by Steam rule)

    pur = pur.merge(meta, on="appid", how="left")
    pur["big_sale"] = pur["purchase_date"].map(in_sale)
    pur["years_owned"] = (SNAPSHOT - pur["purchase_date"]).dt.days / 365.25
    pur["game_age_at_purchase"] = (pur["purchase_date"] - pur["release_date"]).dt.days / 365.25
    pur["purchase_year"] = pur["purchase_date"].dt.year
    pur["played_2h"] = pur["hours"] >= 2
    pur = pur.sort_values("purchase_date").reset_index(drop=True)
    pur.to_csv(PROC / "purchases.csv", index=False)

    # whole library + how each game was acquired
    games = pur[pur["kind"] == "game"]
    bought = set(games.loc[~games["refunded"], "appid"].dropna())
    refunded_ids = set(games.loc[games["refunded"], "appid"].dropna())
    L = lib.merge(meta, on="appid", how="left")
    L["acquired"] = np.select(
        [L["appid"].isin(bought), L["appid"].isin(refunded_ids),
         L["name"].str.contains(NOT_A_GAME, case=False),
         L["name"].isin(SOFTWARE), L["is_free"].fillna(False).astype(bool)],
        ["bought", "refunded", "test/demo", "software", "free-to-play"], default="gift/family/other")
    L.to_csv(PROC / "library.csv", index=False)

    kept = pur[(pur["kind"] == "game") & ~pur["refunded"]]
    print(f"purchases.csv: {len(pur)} products | games kept {len(kept)}, "
          f"refunded {int(pur['refunded'].sum())}, dlc {int((pur['kind'] == 'dlc').sum())}, "
          f"software {int((pur['kind'] == 'software').sum())}")
    print(f"  metadata coverage (kept games): {kept['store_type'].notna().mean():.0%} | "
          f"USD price coverage: {kept['paid_usd'].notna().mean():.0%}")
    print("library.csv:", L["acquired"].value_counts().to_dict())


if __name__ == "__main__":
    build()
