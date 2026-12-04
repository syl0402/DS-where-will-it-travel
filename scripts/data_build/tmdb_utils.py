"""
Shared helpers for TMDB collection scripts (cached GET, title normalization, season parsing).
The API key is read from the TMDB_API_KEY environment variable (.env locally, Colab Secrets in Colab).
"""
import hashlib
import json
import os
import re
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/raw/tmdb_cache"
BASE = "https://api.themoviedb.org/3"
COUNTRIES = ["KR", "JP", "VN", "US", "FR", "BR"]
NETFLIX_PROVIDER_ID = 8

load_dotenv(ROOT / ".env")
API_KEY = os.environ.get("TMDB_API_KEY", "").strip()
# v4 tokens are long JWTs (start with 'eyJ'); v3 keys are 32 hex chars
USE_BEARER = API_KEY.startswith("eyJ")


def get(path, **params):
    """GET a TMDB endpoint, caching the JSON response on disk."""
    if not API_KEY:
        raise SystemExit("TMDB_API_KEY is not set (.env or environment variable).")
    key = hashlib.md5((path + json.dumps(params, sort_keys=True)).encode()).hexdigest()
    f = CACHE / f"{key}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    headers = {}
    if USE_BEARER:
        headers["Authorization"] = f"Bearer {API_KEY}"
    else:
        params = {**params, "api_key": API_KEY}
    for attempt in range(5):
        try:
            r = requests.get(f"{BASE}{path}", params=params, headers=headers, timeout=15)
        except requests.RequestException:
            time.sleep(2 * (attempt + 1))
            continue
        if r.status_code == 429:
            time.sleep(2 * (attempt + 1))
            continue
        break
    if r.status_code == 404:
        data = {"_not_found": True}
    else:
        r.raise_for_status()
        data = r.json()
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    time.sleep(0.05)
    return data


def normalize(title):
    """Strip season / part labels so the TMDB search uses the base show name."""
    t = re.sub(r":\s*(Season|Part|Limited Series|Volume|Book)\b.*$", "", str(title), flags=re.I)
    return t.strip()


def simplify(s):
    """Lowercase and drop punctuation/spaces for exact-name comparison (handles curly quotes)."""
    return re.sub(r"[\W_]+", "", str(s or "").lower())


SEASON_PATTERNS = [
    r"\bSeason\s+(\d+)",                                   # "Season 2", "Season 2 Part 1"
    r"\b(\d+)(?:st|nd|rd|th)\s+Season",                    # "2nd Season"
    r"\b(?:Part|Class|Series|Chapter|Volume|Book|Collection)\s+(\d+)",  # "Part 2", "Class 2"
    r"^\s*(\d+)\s*$",                                      # "Dr. Romantic 2" -> remainder " 2"
]


def season_number(season_title, show_title=None):
    """Parse a season number from a Netflix season label; default 1.

    Labels vary: "X: Season 2", "X: Part 2", "Weak Hero: Class 2", "Dr. Romantic 2", "N/A".
    "Part N" can be either a real TMDB season (Alchemy of Souls) or a split of one season;
    show_season_row() caps the number at the show's number of seasons to handle the latter.
    """
    s = "" if season_title is None or (isinstance(season_title, float)) else str(season_title)
    if not s or s == "N/A":
        return 1
    rest = s[len(show_title):] if show_title and s.startswith(show_title) else s
    rest = rest.lstrip(": ")
    if re.search(r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d", rest):
        return 1  # dated specials
    for p in SEASON_PATTERNS:
        m = re.search(p, rest, flags=re.I)
        if m:
            return int(m.group(1))
    return 1


def release_style(air_dates):
    n = len(air_dates)
    if n == 0:
        return None
    if n == 1:
        return "all_at_once"
    if n <= 3:
        return "split_parts"
    return "weekly"


def is_korean(r):
    return "KR" in r.get("origin_country", []) or r.get("original_language") == "ko"


def show_season_row(tv_id, sn):
    """Show-level details + one season's episode air dates + current Netflix availability."""
    d = get(f"/tv/{tv_id}", append_to_response="watch/providers")
    label_sn = sn
    n_seasons = d.get("number_of_seasons") or 1
    if sn > n_seasons:  # e.g. "Part 2" of a single TMDB season
        sn = n_seasons
    season = get(f"/tv/{tv_id}/season/{sn}")
    eps = season.get("episodes", []) if not season.get("_not_found") else []
    air_dates = sorted({e["air_date"] for e in eps if e.get("air_date")})
    companies = [c["name"] for c in d.get("production_companies", [])]
    networks = [n["name"] for n in d.get("networks", [])]
    providers = d.get("watch/providers", {}).get("results", {})
    row = {
        "is_korean": is_korean(d) if d.get("id") else None,
        "tmdb_id": tv_id,
        "tmdb_name": d.get("name"),
        "original_name": d.get("original_name"),
        "original_language": d.get("original_language"),
        "origin_country": "|".join(d.get("origin_country", [])),
        "genres": "|".join(g["name"] for g in d.get("genres", [])),
        "show_first_air_date": d.get("first_air_date"),
        "num_seasons": d.get("number_of_seasons"),
        "season_number": sn,
        "label_season_number": label_sn,
        "season_episodes": len(eps),
        "season_first_air_date": air_dates[0] if air_dates else None,
        "season_last_air_date": air_dates[-1] if air_dates else None,
        "season_n_air_dates": len(air_dates),
        "release_style": release_style(air_dates),
        "networks": "|".join(networks),
        "production_companies": "|".join(companies),
        "netflix_original": "Netflix" in networks,
        "netflix_in_companies": any("Netflix" in c for c in companies),
    }
    for c in COUNTRIES:
        flat = providers.get(c, {}).get("flatrate", [])
        row[f"netflix_now_{c}"] = any(p["provider_name"] == "Netflix" for p in flat)
    return row
