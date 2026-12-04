"""Stage 4: feature builder for M1-M3 (plan 9.2-9.4). History = titles closed (8 chart weeks + 7 days) by the quarter's first day."""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

LG = ["en", "es", "ja", "ko", "pt", "hi"]
GN = ["Drama", "Documentary", "Comedy", "Crime", "Reality", "Animation", "Sci-Fi & Fantasy", "Mystery", "Action & Adventure", "Kids|Family"]
# main language(s) of each market, fixed by general knowledge (no outcomes used)
MAIN = {"en": "AU BS CA GB IE JM KE MU MT NZ NG SG TT US ZA IN PK LK PH", "es": "AR BO CL CO CR DO EC SV GT HN MX NI PA PY PE ES UY VE",
        "pt": "BR PT", "fr": "FR BE CH GP LU MQ NC RE CA", "de": "AT DE CH LU", "it": "IT CH", "nl": "NL BE", "ja": "JP", "ko": "KR",
        "hi": "IN", "ar": "AE BH EG JO KW LB MA OM QA SA", "tr": "TR", "pl": "PL", "sv": "SE", "da": "DK", "no": "NO", "nb": "NO", "fi": "FI",
        "zh": "TW HK SG", "cn": "HK", "th": "TH", "id": "ID", "ms": "MY", "vi": "VN", "tl": "PH", "el": "GR CY", "he": "IL", "hu": "HU", "cs": "CZ",
        "ro": "RO", "uk": "UA", "bn": "BD", "ur": "PK", "ta": "LK", "is": "IS", "zu": "ZA", "af": "ZA", "sk": "SK", "bg": "BG", "hr": "HR", "sr": "RS",
        "sl": "SI", "lt": "LT", "lv": "LV", "et": "EE", "sw": "KE"}
REGION = {"LatAm": "AR BO BR CL CO CR DO EC SV GT HN MX NI PA PY PE UY VE BS JM TT GP MQ", "NorthAm": "US CA",
          "Europe": "AT BE BG HR CY CZ DK EE FI FR DE GR HU IS IE IT LV LT LU MT NL NO PL PT RO RS SK SI ES SE CH UA GB",
          "MENA": "AE BH EG IL JO KW LB MA OM QA SA TR", "SAsia": "BD IN LK MV PK", "EAsia": "HK ID JP KR MY PH SG TH TW VN CN",
          "SSA": "KE MU NG ZA RE", "Oceania": "AU NZ NC"}


def load(max_release):
    S = pd.read_parquet("data/processed/sample_b.parquet")
    S = S[(S.release <= max_release) & (S.genres != "")].reset_index(drop=True)  # 7 titles without genre dropped (decision 2026-12-03)
    E = pd.read_parquet("data/processed/entries_b.parquet")
    E = E[E.tmdb_id.isin(S.tmdb_id)]
    ch = pd.read_parquet("data/interim/netflix_tv_country.parquet", columns=["country_iso2", "week"])
    C = sorted(set(ch[ch.week <= "2021-12-26"].country_iso2) - {"RU"})
    X = E.assign(v=1).pivot_table(index="tmdb_id", columns="country_iso2", values="v", fill_value=0).reindex(index=S.tmdb_id, columns=C, fill_value=0).to_numpy(float)
    S["closed"] = S.w1 + pd.Timedelta(days=7 * 7 + 7)
    S["qs"] = S.release.dt.to_period("Q").dt.start_time
    G = np.stack([S.genres.str.contains(g, regex="|" in g).to_numpy() for g in GN], 1).astype(float)
    return S, X, C, G


def clusters(X, S, G, rows, m=10, k=6):
    lang = S.lang.where(S.lang.isin(LG), "other").to_numpy()
    masks = [lang == l for l in LG + ["other"]] + [G[:, j] > 0 for j in range(len(GN))]
    base = X[rows].mean(0)
    P = np.stack([(X[rows & z].sum(0) + m * base) / ((rows & z).sum() + m) for z in masks], 1)
    P = (P - P.mean(0)) / np.where(P.std(0) > 0, P.std(0), 1)
    return KMeans(k, n_init=20, random_state=0).fit(P).labels_


def build(S, X, C, G, idx, m, fixed_cluster_from=None):
    """Return dict of (n_titles, 93) arrays for titles idx; fixed_cluster_from: date after which clusters stop updating."""
    n, c = len(idx), len(C)
    F = {k: np.zeros((n, c)) for k in ["base_c", "w_lang", "w_gen", "c_lang", "c_gen", "k_lang", "k_gen", "home", "same_lang", "same_region"]}
    lang = S.lang.to_numpy()
    ml = {l: np.isin(C, v.split()) for l, v in MAIN.items()}
    reg = {x: r for r, v in REGION.items() for x in v.split()}
    creg = np.array([reg.get(x, "?") for x in C])
    assert "?" not in creg, [x for x in C if x not in reg]
    for q in sorted(S.qs.iloc[idx].unique()):
        H = (S.closed <= q).to_numpy()
        # leakage guard: nothing from this quarter or later can be in the history
        assert S.release[H].max() < q and H.sum() > 50
        cq = min(q, fixed_cluster_from) if fixed_cluster_from is not None else q
        lab = clusters(X, S, G, (S.closed <= cq).to_numpy())
        same = (lab[:, None] == lab[None, :]).astype(float)
        np.fill_diagonal(same, 0)
        small = np.bincount(lab)[lab] < 5
        same[small] = 1 - np.eye(c)[small]
        W = same / same.sum(1, keepdims=True)
        base = X[H].mean(0)
        bw, bk = base.mean(), W @ base
        def rates(sel):
            k, s = sel.sum(), X[sel].sum(0)
            return (s.mean() + m * bw) / (k + m), (s + m * base) / (k + m), (W @ s + m * bk) / (k + m)
        gr = [rates(H & (G[:, j] > 0)) for j in range(len(GN))]
        cache = {}
        for p in np.flatnonzero((S.qs.iloc[idx] == q).to_numpy()):
            i = idx[p]
            if lang[i] not in cache:
                cache[lang[i]] = rates(H & (lang == lang[i]))
            lw, lc, lk = cache[lang[i]]
            js = np.flatnonzero(G[i])
            g = [gr[j] for j in js] if len(js) else [(bw, base, bk)]
            F["base_c"][p], F["w_lang"][p], F["c_lang"][p], F["k_lang"][p] = base, lw, lc, lk
            F["w_gen"][p], F["c_gen"][p], F["k_gen"][p] = np.mean([x[0] for x in g]), np.mean([x[1] for x in g], 0), np.mean([x[2] for x in g], 0)
            org = S.origin.iloc[i].split("|")
            F["home"][p] = np.isin(C, org)
            F["same_lang"][p] = ml.get(lang[i], np.zeros(c, bool))
            F["same_region"][p] = np.isin(creg, [reg[o] for o in org if o in reg])
    return F


def design(S, G, idx, F, blocks):
    """Stack rows title-major; returns X matrix and names."""
    n, c = F["base_c"].shape
    t = S.iloc[idx]
    cols, names = [], []
    def add(v, nm):
        cols.append(np.repeat(v, c) if v.ndim == 1 else v.ravel())
        names.append(nm)
    for l in LG:
        add((t.lang == l).to_numpy(float), f"lang_{l}")
    for j, g in enumerate(GN):
        add(G[idx, j], f"gen_{g}")
    for k in (2, 3, 4):
        add((t.release.dt.quarter == k).to_numpy(float), f"Q{k}")
    for k in ["home", "same_lang", "same_region", "base_c", "w_lang", "w_gen"] if "noregion" not in blocks else ["home", "same_lang", "base_c", "w_lang", "w_gen"]:
        add(F[k], k)
    if "M2" in blocks:
        add(F["c_lang"], "c_lang"); add(F["c_gen"], "c_gen")
    if "M3" in blocks:
        add(F["k_lang"], "k_lang"); add(F["k_gen"], "k_gen")
    if "region" in blocks:
        add(F["same_region"], "same_region")
    if "origin" in blocks:
        for o in ["US", "GB"]:
            add(t.origin.str.contains(o).to_numpy(float), f"origin_{o}")
    if "weekday" in blocks:
        for d in (2, 3, 4):
            add((t.release.dt.dayofweek == d).to_numpy(float), f"dow_{d}")
    if "episodes" in blocks:
        add(np.log1p(t.s1_episodes.to_numpy(float)), "log_eps")
    if "compete" in blocks:
        cnt = S.groupby("w1").size()
        add(t.w1.map(cnt).to_numpy(float), "n_same_week")
    return np.stack(cols, 1), names
