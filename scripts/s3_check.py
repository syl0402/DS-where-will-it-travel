"""Stage 3 gate, before any real fit: leakage, naive recomputation, and a fake-outcome run."""
import numpy as np
import pandas as pd

import wt_core as w
import wt_feat as f
import wt_model as mo

S, X, C, O = w.load("2023-12-31")
tr = w.split(S, "2022-01-01", "2022-12-31", "2023-01-01")
va = w.split(S, "2023-01-01", "2023-12-31", "2024-01-01")
ref = w.split(S, "2022-01-01", "2023-12-31", "2024-01-01")
assert (len(tr), len(va), len(ref)) == (253, 203, 502) and not set(tr) & set(va)
assert not set(w.OUTCOME_COLS) & set(S.columns)
rng = np.random.default_rng(0)
for k in (5, 10, 20):
    F0 = f.build(S, X, C, O, ref, k)
    assert all(np.isfinite(a).all() for a in F0.values())
    for q in sorted(S.qs.iloc[ref].unique()):               # scramble everything not closed by q, including targets
        X2, fut = X.copy(), ~w.history(S, q)
        X2[fut] = rng.integers(0, 2, X2[fut].shape)
        sub = ref[(S.qs.iloc[ref] == q).to_numpy()]
        F1, pos = f.build(S, X2, C, O, sub, k), np.flatnonzero((S.qs.iloc[ref] == q).to_numpy())
        assert all(np.array_equal(F1[n], F0[n][pos]) for n in F0), q
    print("k", k, "future outcomes do not move any feature")
F = f.build(S, X, C, O, ref, 10)
X3 = X.copy()
X3[(S.lang == "ko").to_numpy() & w.history(S, pd.Timestamp("2023-01-01"))] = 1   # positive control: the past must move features
assert not np.array_equal(f.build(S, X3, C, O, ref, 10)["h_lang"], F["h_lang"])
E = pd.read_parquet(w.ROOT / "data/processed/embeddings.parquet").set_index("tmdb_id").drop(columns="text_sha256")
for a in rng.choice(len(ref), 12, replace=False):           # naive pandas recomputation
    t = S.iloc[ref[a]]
    H = S[S.closed <= t.qs]
    hs = [o.split("|") for o in H.origin]
    Xh, Oh = X[H.index], O[H.index]
    for c in rng.choice(93, 4, replace=False):
        ov = Oh[:, c]
        b = Xh[ov, c].mean()
        sm = lambda mk: (Xh[ov & mk, c].sum() + 5 * b) / ((ov & mk).sum() + 5)
        assert np.isclose(F["base"][a, c], b) and np.isclose(F["h_lang"][a, c], sm((H.lang == t.lang).to_numpy()))
        assert np.isclose(F["h_origin"][a, c], sm(np.array([bool(set(o) & set(t.origin.split("|"))) for o in hs])))
        tg = [g for g in w.GN if set(g.split("|")) & set(t.genres.split("|"))]
        gv = [sm(np.array([bool(set(g.split("|")) & set(x.split("|"))) for x in H.genres])) for g in tg]
        assert np.isclose(F["h_genre"][a, c], np.mean(gv) if gv else b)
        L = np.array([.5 * (l == t.lang) + .5 * bool(set(o) & set(t.origin.split("|"))) for l, o in zip(H.lang, hs)])
        G = np.array([len(set(x.split("|")) & set(t.genres.split("|"))) / len(set(x.split("|")) | set(t.genres.split("|"))) for x in H.genres])
        T = pd.Series(E.loc[H.tmdb_id].to_numpy() @ E.loc[t.tmdb_id].to_numpy()).round(9)
        T = ((T.rank() - 1) / (T.notna().sum() - 1)).to_numpy()
        s = pd.DataFrame(dict(L=L, G=G, T=T)).mean(axis=1).to_numpy()
        z = pd.DataFrame(dict(s=s.round(12), r=H.release.to_numpy(), i=H.tmdb_id.to_numpy())).sort_values(["s", "r", "i"], ascending=[False, False, True]).index[:10]
        wt = 10 * s[z] / s[z].sum()
        assert np.isclose(F["h_comp"][a, c], ((wt * Xh[z, c] * ov[z]).sum() + 5 * b) / ((wt * ov[z]).sum() + 5))
        s = (L + G) / 2                                     # M3a: synopsis left out, comparables chosen again
        z = pd.DataFrame(dict(s=s.round(12), r=H.release.to_numpy(), i=H.tmdb_id.to_numpy())).sort_values(["s", "r", "i"], ascending=[False, False, True]).index[:10]
        wt = 10 * s[z] / s[z].sum()
        assert np.isclose(F["h_comp_a"][a, c], ((wt * Xh[z, c] * ov[z]).sum() + 5 * b) / ((wt * ov[z]).sum() + 5))
print("naive recomputation matches")
res = []
for r in range(5):                                          # fake outcomes: rows shuffled across titles
    Xf = X[rng.permutation(len(X))]
    A, B = f.build(S, Xf, C, O, tr, 10), f.build(S, Xf, C, O, va, 10)
    ids = S.tmdb_id.iloc[va]
    sc = {"M0": B["base"], **{m: mo.Logit(c).fit(A, Xf[tr], O[tr]).score(B) for m, c in f.COLS.items()}}
    res.append({m: mo.p10(s, Xf[va], O[va], ids).mean() for m, s in sc.items()} | {"random": ((Xf[va] * O[va]).sum(1) / O[va].sum(1)).mean()})
R = pd.DataFrame(res)
print("fake outcomes P@10\n", R.round(3).to_string(), "\nmean M3-M0", round((R.M3 - R.M0).mean(), 4), "M3-M2", round((R.M3 - R.M2).mean(), 4))
an = mo.Ann(f.COLS["M3"], 8, 1).fit(A, Xf[tr], O[tr])
print("ANN fake run", round(mo.p10(an.score(B), Xf[va], O[va], ids).mean(), 3))
# additive logit: title-level variables must not change the order within a title
m = mo.Logit(f.COLS["M2"]).fit(A, Xf[tr], O[tr])
B2 = dict(B, log_ep=B["log_ep"] + 3, w_genre=B["w_genre"] * 2)
assert np.array_equal(mo.top10(m.score(B), O[va], ids), mo.top10(m.score(B2), O[va], ids))
print("OK")
