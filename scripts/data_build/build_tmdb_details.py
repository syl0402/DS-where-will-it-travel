"""One-off: compact TMDB details for the title list. Usage: build_tmdb_details.py <tmdb_cache_dir>. Post-release fields (votes, popularity) are left out."""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
T = pd.read_parquet(ROOT / "data/processed/titles.parquet", columns=["tmdb_id"])
want, rows = set(T.tmdb_id), {}
for f in Path(sys.argv[1]).glob("*.json"):
    d = json.loads(f.read_text(encoding="utf-8"))
    if not (isinstance(d, dict) and d.get("id") in want and "seasons" in d and "translations" in d):
        continue
    s1 = next((s for s in d["seasons"] if s.get("season_number") == 1), {})
    rows[d["id"]] = dict(
        tmdb_id=d["id"], overview=d.get("overview") or "", type=d.get("type"), s1_episodes=s1.get("episode_count"),
        production_companies="|".join(c["name"] for c in d.get("production_companies", [])),
        production_countries="|".join(c["iso_3166_1"] for c in d.get("production_countries", [])),
        spoken_languages="|".join(c["iso_639_1"] for c in d.get("spoken_languages", [])),
        created_by="|".join(c["name"] for c in d.get("created_by", [])),
        last_episode_runtime=(d.get("last_episode_to_air") or {}).get("runtime"))
D = pd.DataFrame(rows.values()).sort_values("tmdb_id")
D.to_parquet(ROOT / "data/processed/tmdb_details.parquet", index=False)
print(len(T), "titles,", len(D), "details")
