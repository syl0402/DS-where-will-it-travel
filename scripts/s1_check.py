"""Stage 1 integrity: embeddings match the titles; no entries used."""
import hashlib

import numpy as np
import pandas as pd

import s1_embed
import wt_core as w

T, E = s1_embed.texts(), pd.read_parquet(s1_embed.OUT)
V = E.filter(regex=r"^e\d+$").to_numpy()
assert (T.tmdb_id.values == E.tmdb_id.values).all() and E.tmdb_id.is_unique and V.shape == (1267, 384)
assert [hashlib.sha256(t.encode()).hexdigest() for t in T.overview] == E.text_sha256.tolist()
empty = (T.overview == "").values
assert (np.isnan(V).all(1) == empty).all() and not np.isnan(V[~empty]).any() and empty.sum() == 7
assert np.allclose(np.linalg.norm(V[~empty], axis=1), 1, atol=1e-5)
S, X, C, O = w.load("2023-12-31", keep_no=True)
assert S.tmdb_id.isin(E.tmdb_id).all()
dup = T[~empty].overview.duplicated(keep=False)
print("OK", V.shape, "empty", int(empty.sum()), "identical synopses", int(dup.sum()))
D = pd.read_parquet(w.ROOT / "data/processed/titles.parquet", columns=["tmdb_id", "name", "lang"]).set_index("tmdb_id")
for q in ["All of Us Are Dead", "The Glory", "Wednesday"]:       # sanity look, metadata only, within releases up to 2023
    hit = [k for k, x in enumerate(E.tmdb_id) if D.name[x] == q]
    if hit:
        pool = [k for k in range(len(T)) if T.release[k] <= pd.Timestamp("2023-12-31") and not empty[k] and k != hit[0]]
        s = V[pool] @ V[hit[0]]
        print(q, [(D.name[E.tmdb_id[pool[k]]], round(float(s[k]), 2)) for k in np.argsort(-s)[:5]])
