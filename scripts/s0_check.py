"""Integrity and sample counts only. Prints no outcome of any title or group."""
import numpy as np
import pandas as pd

import wt_core as w

for keep in (True, False):
    S, X, C, O = w.load("2023-12-31", keep_no=keep)
    assert S.tmdb_id.is_unique and set(np.unique(X)) <= {0, 1} and len(C) == 93 and X.shape == O.shape
    assert not set(w.OUTCOME_COLS) & set(S.columns)
    n = {"seed_2021H2": len(w.split(S, "2021-07-01", "2021-12-31")),
         "train_2022": len(w.split(S, "2022-01-01", "2022-12-31", "2023-01-01")),
         "valid_2023": len(w.split(S, "2023-01-01", "2023-12-31", "2024-01-01")),
         "refit_2022_23": len(w.split(S, "2022-01-01", "2023-12-31", "2024-01-01")),
         "late_2023_history_only": int((S.release.ge("2022-01-01") & (S.closed > "2024-01-01")).sum())}
    print("keep_no" if keep else "main", n)
    print("  history per quarter", {str(q.to_period("Q")): int(w.history(S, q).sum()) for q in pd.date_range("2022-01-01", "2024-01-01", freq="QS")})
    i = w.split(S, "2022-01-01", "2023-12-31", "2024-01-01")
    g = S.iloc[i].groupby(["lang", "origin"]).size()
    print("  lang-origin groups >=20 in 2022-23", g[g >= 20].to_dict(), "| empty synopsis", int((S.overview.str.strip() == "").sum()))
    # 2024-25: metadata only, no entries are read
    T = pd.read_parquet(w.ROOT / "data/processed/titles.parquet", columns=["release", "genres", "rep_glob", "lang", "origin"])
    T = T[T.release.between("2024-01-01", "2025-12-31") & (T.genres != "")]
    T = T if keep else T[T.rep_glob.fillna("NA") != "No"]
    us = (T.lang == "en") & T.origin.str.split("|").map(lambda o: "US" in o)
    print("  eval_2024_25", len(T), "US English", int(us.sum()), "other", int((~us).sum()))
print("OK")
