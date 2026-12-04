"""Small lookup tables for slides: market names and sample sizes. No outcome is aggregated."""
import pandas as pd

import viz_style as v
import wt_core as w

N = pd.read_parquet(w.ROOT / "data/interim/netflix_tv_country.parquet", columns=["country_iso2", "country_name"]).drop_duplicates()
reg = {c: r for r, s in w.REGION.items() for c in s.split()}
N = N[N.country_iso2.isin(w.markets())].sort_values("country_iso2")
assert len(N) == 93 and N.country_iso2.is_unique
N.assign(region=N.country_iso2.map(reg)).rename(columns=dict(country_iso2="market", country_name="name")).to_csv(v.DATA / "market_names.csv", index=False, encoding="utf-8-sig")
S, T = w.meta("2023-12-31"), w.meta("2025-12-31")
cut = [("History only, released 2021H2", "2021-07-01", "2021-12-31", None, S), ("Validation training, released 2022", "2022-01-01", "2022-12-31", "2023-01-01", S), ("Validation, released 2023", "2023-01-01", "2023-12-31", "2024-01-01", S),
       ("Final training, released 2022-23", "2022-01-01", "2023-12-31", "2024-01-01", S), ("Evaluation, released 2024-25", "2024-01-01", "2025-12-31", None, T)]
D = pd.DataFrame([(a, b, c, len(w.split(x, b, c, k))) for a, b, c, k, x in cut], columns=["set", "from", "to", "n_titles"])
D.to_csv(v.DATA / "sample_timeline.csv", index=False, encoding="utf-8-sig")
print(D.to_string())
