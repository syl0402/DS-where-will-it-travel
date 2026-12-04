"""One-off: poster paths for display only. Usage: build_posters.py <tmdb_cache_dir> (read only)."""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
want, P = set(pd.read_parquet(ROOT / "data/processed/titles.parquet", columns=["tmdb_id"]).tmdb_id), {}
for f in sorted(Path(sys.argv[1]).glob("*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    if isinstance(d, dict) and d.get("id") in want and "seasons" in d and "translations" in d:
        P[d["id"]] = d.get("poster_path") or ""
D = pd.DataFrame(sorted(P.items()), columns=["tmdb_id", "poster_path"])
D.to_parquet(ROOT / "data/processed/posters.parquet", index=False)
print(len(D), "titles,", int((D.poster_path != "").sum()), "with poster")
