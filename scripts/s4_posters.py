"""Download the posters used on slides (TMDB image CDN, no key). Existing files are kept."""
import pandas as pd
import requests

import viz_style as v
import wt_core as w

D = w.ROOT / "figures/posters"
D.mkdir(exist_ok=True)
L = [pd.read_csv(v.DATA / f"{n}.csv")[["tmdb_id", "poster_path"]] for n in ("case_titles", "case_comparables", "lead_titles", "lead_comparables")]
r = pd.read_csv(v.DATA / "rq1_poster_case.csv")
L.append(r[r["rank"] <= 3][["tmdb_id", "poster_path"]])
allp = pd.read_parquet(w.ROOT / "data/processed/posters.parquet")
L.append(allp[allp.tmdb_id.isin([210905, 226907])])         # Physical: 100, Siren (slide 5)
P = pd.concat(L).dropna().drop_duplicates("tmdb_id")
for t, p in P.itertuples(index=False):
    f = D / f"{t}.jpg"
    if not f.exists():
        x = requests.get(f"https://image.tmdb.org/t/p/w342{p}", timeout=30)
        x.raise_for_status()
        assert x.headers["content-type"].startswith("image/")
        f.write_bytes(x.content)
print(len(P), "posters", len(list(D.glob("*.jpg"))), "files")
