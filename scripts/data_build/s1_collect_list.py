"""Stage 1a: chart-independent list of Netflix-network series (TMDB), first aired 2021-07-01..2025-12-31."""
from concurrent.futures import ThreadPoolExecutor
import sys

import pandas as pd

import tmdb_utils as u

LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else None
ids = set()
for y in range(2021, 2026):
    for a, b in [("01-01", "03-31"), ("04-01", "06-30"), ("07-01", "09-30"), ("10-01", "12-31")]:
        if y == 2021 and a < "07":
            continue
        p = 1
        while True:
            r = u.get("/discover/tv", with_networks="213", page=p, include_adult="false",
                      **{"first_air_date.gte": f"{y}-{a}", "first_air_date.lte": f"{y}-{b}"})
            ids |= {x["id"] for x in r["results"]}
            if p >= r["total_pages"]:
                break
            p += 1
ids = sorted(ids)[:LIMIT]
print("series found", len(ids), flush=True)


def detail(i):
    d = u.get(f"/tv/{i}", append_to_response="alternative_titles,translations")
    if d.get("_not_found"):
        return {"tmdb_id": i, "missing": True}
    s1 = next((s for s in d.get("seasons", []) if s.get("season_number") == 1), {})
    en = [t["data"].get("name") for t in d["translations"]["translations"] if t["iso_639_1"] == "en"]
    alias = {d["name"], d["original_name"], *[x for x in en if x],
             *[t["title"] for t in d["alternative_titles"]["results"]],
             *[t["data"]["name"] for t in d["translations"]["translations"] if t["data"].get("name")]}
    return dict(tmdb_id=i, name=d["name"], original_name=d["original_name"], lang=d["original_language"],
                origin="|".join(d.get("origin_country", [])), genres="|".join(g["name"] for g in d["genres"]),
                type=d.get("type"), status=d.get("status"), first_air=d.get("first_air_date"),
                s1_air=s1.get("air_date"), s1_episodes=s1.get("episode_count"),
                networks="|".join(n["name"] for n in d["networks"]), aliases="||".join(sorted(alias)),
                runtime="|".join(map(str, d.get("episode_run_time", []))), missing=False)


with ThreadPoolExecutor(6) as ex:
    rows = []
    for n, r in enumerate(ex.map(detail, ids), 1):
        rows.append(r)
        if n % 200 == 0:
            print(n, flush=True)
out = pd.DataFrame(rows)
out.to_parquet("data/interim/s1_tmdb_list.parquet" if LIMIT is None else "data/interim/s1_tmdb_list_try.parquet")
print(out.shape, out.missing.sum())
