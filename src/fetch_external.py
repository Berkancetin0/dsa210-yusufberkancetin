"""
Step 1 — Fetch public enrichment data (no personal data is sent).

  * For every game in my library and every game I refunded:
    Steam Store metadata (genres, single/multi-player, release date, Metacritic, F2P flag)
    + SteamSpy review counts and user tags
    -> data/external/store_meta.json
  * Daily TRY->USD exchange rates (ECB, via frankfurter.app) for converting
    pre-2023 Turkish-lira prices into USD
    -> data/external/fx_try_usd.csv

Results are cached, so the script can be re-run safely.
"""

import json
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW, EXT = ROOT / "data" / "raw", ROOT / "data" / "external"
STORE = "https://store.steampowered.com"
HEADERS = {"User-Agent": "dsa210-course-project (python-requests)"}
SLEEP = 1.6  # Store API allows roughly 200 requests / 5 min

# Store search failed or returned the wrong app for these refunded games -> checked by hand
MANUAL_APPIDS = {
    "7 Days to Die": "251570",
    "Battlefield 4": "1238860",
    "Islanders": "1046030",
    "Last Year The Nightmare": "1195460",
    "Resident Evil 5": "21690",
}


def get(url, params, tries=4):
    for i in range(tries):
        r = requests.get(url, params=params, headers=HEADERS, timeout=30)
        if r.status_code == 429:
            time.sleep(60 * (i + 1))
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"rate limited: {url} {params}")


def app_details(appid: str) -> dict:
    data = get(f"{STORE}/api/appdetails", {"appids": appid, "cc": "us", "l": "english"})
    d = (data or {}).get(str(appid), {})
    if not d.get("success"):
        return {"appid": appid, "ok": False}
    x = d["data"]
    cats = [c["description"] for c in x.get("categories", [])]
    # Review counts + user tags from SteamSpy (Steam's own review endpoint no longer serves JSON)
    try:
        spy = get("https://steamspy.com/api.php", {"request": "appdetails", "appid": appid})
    except Exception:
        spy = {}
    pos, neg = spy.get("positive") or 0, spy.get("negative") or 0
    qs = {"total_reviews": pos + neg, "total_positive": pos}
    tags = list((spy.get("tags") or {}).keys())[:10] if isinstance(spy.get("tags"), dict) else []
    return {
        "appid": appid, "ok": True, "store_name": x.get("name"), "type": x.get("type"),
        "is_free": x.get("is_free"),
        "genres": [g["description"] for g in x.get("genres", [])],
        "categories": cats,
        "release_date": x.get("release_date", {}).get("date"),
        "metacritic": (x.get("metacritic") or {}).get("score"),
        "price_usd_now": ((x.get("price_overview") or {}).get("initial") or 0) / 100 or None,
        "reviews_total": qs.get("total_reviews"),
        "reviews_positive": qs.get("total_positive"),
        "tags": tags,
    }


def search_appid(name: str):
    res = get(f"{STORE}/api/storesearch/", {"term": name, "cc": "us", "l": "english"})
    items = (res or {}).get("items", [])
    return str(items[0]["id"]) if items else None


def main():
    EXT.mkdir(parents=True, exist_ok=True)
    cache_f = EXT / "store_meta.json"
    cache = json.loads(cache_f.read_text(encoding="utf-8")) if cache_f.exists() else {}

    lib = pd.read_csv(RAW / "games_raw.txt", sep="|", dtype=str, keep_default_na=False)
    appids = list(lib["appid"])

    # Refunded games are no longer in the library -> look their appid up by name
    # ("İ" marks a refund, from Turkish "İade": the raw exports are in Turkish)
    refunded = sorted({ln.split("|")[1].split(" || ")[0].strip()
                       for ln in (RAW / "purchases_raw.txt").read_text(encoding="utf-8").splitlines()[1:]
                       if "|İ|" in ln})
    name_map = {k.strip(): v for k, v in cache.get("_name_to_appid", {}).items()}
    for n in refunded:
        manual = next((a for k, a in MANUAL_APPIDS.items() if n.startswith(k)), None)
        if manual:
            name_map[n] = manual
        elif n not in name_map:
            name_map[n] = search_appid(n)
            time.sleep(SLEEP)
    cache["_name_to_appid"] = name_map
    appids += [a for a in name_map.values() if a]

    todo = [a for a in dict.fromkeys(appids) if a not in cache]
    print(f"{len(todo)} apps to fetch ({len(cache)} cached)")
    for i, a in enumerate(todo, 1):
        try:
            cache[a] = app_details(a)
        except Exception as e:  # keep going; failed apps are retried next run
            print("  failed", a, e)
        time.sleep(SLEEP)
        if i % 20 == 0:
            cache_f.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  {i}/{len(todo)}")
    cache_f.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")

    fx_f = EXT / "fx_try_usd.csv"
    if not fx_f.exists():
        fx = get("https://api.frankfurter.app/2017-01-01..2023-12-31", {"from": "TRY", "to": "USD"})
        pd.Series({d: v["USD"] for d, v in fx["rates"].items()}, name="usd_per_try") \
            .rename_axis("date").to_csv(fx_f)
    print("done")


if __name__ == "__main__":
    main()
