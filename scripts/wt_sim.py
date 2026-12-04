"""Content similarity (plan 5-1). Uses no outcomes."""
import numpy as np
import pandas as pd
from scipy.stats import rankdata

import wt_core as w


def embeddings(ids):
    E = pd.read_parquet(w.ROOT / "data/processed/embeddings.parquet").set_index("tmdb_id").drop(columns="text_sha256")
    return E.loc[list(ids)].to_numpy(float)          # empty synopsis = NaN row


def jaccard(a, b):
    return len(a & b) / len(a | b)


def percentile(x):
    """(average rank - 1) / (n - 1) over non-missing values; NaN stays NaN."""
    out, ok = np.full(len(x), np.nan), ~np.isnan(x)
    if ok.sum() == 1:
        out[ok] = 1.0
    elif ok.sum() > 1:
        out[ok] = (rankdata(x[ok].round(9)) - 1) / (ok.sum() - 1)
    return out


def order(score, release, ids):
    """Best first; ties: most recent release, then smaller tmdb_id."""
    return np.lexsort((ids, -release.astype("int64"), -np.round(score, 12)))
