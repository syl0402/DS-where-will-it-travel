"""Features for M0-M3, M3a, ANN (plan 5-1, 6). Every value for a title uses only titles closed by its release quarter's first day."""
import numpy as np

import wt_core as w
import wt_sim as sim

M = 5
COLS = {"M1": ["base", "same_lang", "same_region", "h_lang", "h_origin", "w_lang"]}
COLS["M2"] = COLS["M1"] + ["h_genre", "w_genre", "log_ep"]
COLS["M3"] = COLS["M2"] + ["h_comp", "w_comp"]
COLS["M3a"] = COLS["M2"] + ["h_comp_a", "w_comp_a"]
BINARY = {"same_lang", "same_region"}
GSETS = [set(g.split("|")) for g in w.GN]
REG_OF = {c: r for r, s in w.REGION.items() for c in s.split()}


def prep(S):
    return dict(lang=S.lang.to_numpy(), org=[set(o.split("|")) for o in S.origin], gen=[set(g.split("|")) for g in S.genres],
                V=sim.embeddings(S.tmdb_id), rel=S.release.to_numpy(), ids=S.tmdb_id.to_numpy())


def similarity(p, i, cand, use_T):
    """Mean of L, G (and T when both synopses exist) for target i against candidate rows; returns S and its parts."""
    L = np.array([.5 * (p["lang"][j] == p["lang"][i]) + .5 * bool(p["org"][j] & p["org"][i]) for j in cand])
    G = np.array([sim.jaccard(p["gen"][i], p["gen"][j]) for j in cand])
    T = sim.percentile(p["V"][cand] @ p["V"][i])
    parts = np.stack([L, G, T if use_T else np.full(len(cand), np.nan)])
    return np.nanmean(parts, 0), parts


def comparables(p, i, cand, k, use_T):
    s, parts = similarity(p, i, cand, use_T)
    o = sim.order(s, p["rel"][cand], p["ids"][cand])[:k]
    return cand[o], s[o], parts[:, o]


def closeness(S, idx, k):
    """Mean S of the k comparables; metadata only."""
    p = prep(S)
    return np.array([comparables(p, i, np.flatnonzero(w.history(S, S.qs[i])), k, True)[1].mean() for i in idx])


def comp_rate(X, O, base, j, s, k):
    if s.sum() == 0:
        return base
    wt = k * s / s.sum()                                   # normalised over all k first, not again after dropping home cells
    ov = O[j]
    return ((wt[:, None] * X[j] * ov).sum(0) + M * base) / ((wt[:, None] * ov).sum(0) + M)


def build(S, X, C, O, idx, k):
    """dict name -> (len(idx), 93) array."""
    n, c, C = len(idx), len(C), np.array(C)
    F = {f: np.zeros((n, c)) for f in COLS["M3"] + ["h_comp_a", "w_comp_a"]}
    p, creg = prep(S), np.array([REG_OF[x] for x in C])
    XO = X * O
    for q in sorted(S.qs.iloc[idx].unique()):
        H = np.flatnonzero(w.history(S, q))
        base = XO[H].sum(0) / O[H].sum(0)

        def rate(rows):
            return (XO[rows].sum(0) + M * base) / (O[rows].sum(0) + M)
        gen = {g: rate(H[[bool(p["gen"][j] & GSETS[g]) for j in H]]) for g in range(len(GSETS))}
        for a in np.flatnonzero((S.qs.iloc[idx] == q).to_numpy()):
            i = idx[a]
            F["base"][a] = base
            F["same_lang"][a] = np.isin(C, w.MAIN.get(p["lang"][i], "").split())
            F["same_region"][a] = np.isin(creg, [REG_OF[o] for o in p["org"][i] if o in REG_OF])
            F["h_lang"][a] = rate(H[p["lang"][H] == p["lang"][i]])
            F["h_origin"][a] = rate(H[[bool(p["org"][j] & p["org"][i]) for j in H]])
            gs = [gen[g] for g in range(len(GSETS)) if p["gen"][i] & GSETS[g]]
            F["h_genre"][a] = np.mean(gs, 0) if gs else base
            F["log_ep"][a] = np.log1p(S.s1_episodes.iloc[i])
            F["w_lang"][a], F["w_genre"][a] = F["h_lang"][a].mean(), F["h_genre"][a].mean()
            for name, t in (("comp", True), ("comp_a", False)):
                j, s, _ = comparables(p, i, H, k, t)
                F["h_" + name][a] = comp_rate(X, O, base, j, s, k)
                F["w_" + name][a] = F["h_" + name][a].mean()
    return F
