"""Stage 4: the single 2024-25 evaluation (plan 7, 8, 9). `--dry DIR` runs the same code on fake outcomes and writes to DIR; it never reads 2024-25 entries."""
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

import viz_style as v
import wt_core as w
import wt_feat as f
import wt_model as mo

DRY = len(sys.argv) == 3 and sys.argv[1] == "--dry"
OUT, RP = (Path(sys.argv[2]) if DRY else v.DATA), w.ROOT / "results/results.json"
J = json.loads(RP.read_text(encoding="utf-8"))
SEL = J["rq2_selection"]
MP = w.ROOT / "data/processed/models.joblib"
# gates, before any outcome is read
if "rq2_eval" in J:
    sys.exit("2024-25 already scored; refusing to run again")
if hashlib.sha256(MP.read_bytes()).hexdigest() != SEL["models_sha256"]:
    sys.exit("model file does not match the frozen hash")
K, CUT = SEL["k"], SEL["closeness_cut"]
models = joblib.load(MP)
assert K == 10 and (SEL["ann"]["nodes"], SEL["ann"]["alpha"]) == (models["main"]["ANN"].nodes, models["main"]["ANN"].alpha)
for m, c in f.COLS.items():
    assert np.allclose(models["main"][m].m.coef_[0], [SEL["coefficients_standardised"][m][x] for x in c], atol=1e-6)
S0, X0, C, O0 = w.load("2023-12-31")
ref = w.split(S0, "2022-01-01", "2023-12-31", "2024-01-01")
alt = {}
for k in (5, 20):                                           # appendix: the two k not chosen, fitted on 2022-23 only
    alt[k] = mo.Logit(f.COLS["M3"]).fit(f.build(S0, X0, C, O0, ref, k), X0[ref], O0[ref])


def get(keep_no):
    if not DRY:
        return w.load("2025-12-31", keep_no)
    S = w.meta("2025-12-31", keep_no)
    Sp, Xp, _, _ = w.load("2023-12-31", keep_no)
    r = np.random.default_rng(1)
    X = Xp[r.integers(0, len(Xp), len(S))]
    pos = {t: i for i, t in enumerate(Sp.tmdb_id)}
    for i, t in enumerate(S.tmdb_id):
        if t in pos:
            X[i] = Xp[pos[t]]
    return S, X, C, np.array([~np.isin(C, o.split("|")) for o in S.origin])


def boot(D, strata, B=2000):
    """Title bootstrap within half-years; D (titles, columns) -> (B, columns) means. Predictions fixed."""
    r, parts = np.random.default_rng(0), [np.flatnonzero(strata == s) for s in sorted(set(strata))]
    return np.array([D[np.concatenate([r.choice(p, len(p)) for p in parts])].mean(0) for _ in range(B)])


def diff(a, b, strata):
    d = np.asarray(a) - np.asarray(b)
    lo, hi = np.percentile(boot(d[:, None], strata)[:, 0], [2.5, 97.5])
    return dict(diff=float(d.mean()), ci_lo=float(lo), ci_hi=float(hi), n=len(d))


def run(tag, names):
    S, X, _, O = get(tag == "sens")
    ev = np.flatnonzero(S.release.ge("2024-01-01"))
    F = f.build(S, X, C, O, ev, K)
    sc = {"M0": F["base"], **{m: models[tag][m].score(F) for m in names if m != "M0"}}
    half = (S.release.iloc[ev].dt.year.astype(str) + "H" + (S.release.iloc[ev].dt.month.gt(6) + 1).astype(str)).to_numpy()
    return S, X, O, ev, F, sc, half


S, X, O, ev, F, SC, half = run("main", ["M0", "M1", "M2", "M3", "M3a", "ANN"])
Xe, Oe, ids = X[ev] * O[ev], O[ev], S.tmdb_id.to_numpy()[ev]
assert len(ev) == 453
n_ov, n_all = Xe.sum(1), Oe.sum(1)
P = {m: mo.p10(s, Xe, Oe, ids) for m, s in SC.items()}
ceil_, rand_ = np.minimum(n_ov, 10) / 10, n_ov / n_all
ok = (n_ov > 0) & (n_ov < n_all)
auc = {m: float(np.mean([roc_auc_score(Xe[i, Oe[i]], s[i, Oe[i]]) for i in np.flatnonzero(ok)])) for m, s in SC.items()}
lv = boot(np.stack(list(P.values()), 1), half)
metrics = [dict(model=m, p10=float(P[m].mean()), ci_lo=float(np.percentile(lv[:, j], 2.5)), ci_hi=float(np.percentile(lv[:, j], 97.5)), auc=auc[m], n=len(ev)) for j, m in enumerate(P)]
metrics += [dict(model="random", p10=float(rand_.mean()), n=len(ev)), dict(model="ceiling", p10=float(ceil_.mean()), n=len(ev))]
PAIRS = [("M3", "M2"), ("M1", "M0"), ("M2", "M1"), ("M3", "M3a"), ("ANN", "M3"), ("M2", "M0"), ("M3", "M0")]
diffs = {f"{a}-{b}": diff(P[a], P[b], half) | dict(role="main" if (a, b) == ("M3", "M2") else "secondary") for a, b in PAIRS}
d = diffs["M3-M2"]
row = ("use M3" if d["ci_lo"] > 0 and d["diff"] >= .01 else "improvement small, rule M2" if d["ci_lo"] > 0 else "comparables not used for ranking, rule M2" if d["ci_hi"] < 0 else "added value not confirmed, rule M2")
if row == "use M3" and diffs["M3-M0"]["ci_lo"] > 0:
    adopted = "M3"
else:
    adopted = "M2" if diffs["M2-M0"]["ci_lo"] > 0 else "M0"

# RQ3
us = (S.lang.to_numpy()[ev] == "en") & np.array(["US" in o.split("|") for o in S.origin.iloc[ev]])
near = f.closeness(S, ev, K) >= CUT
rule = adopted if adopted != "M0" else "M2"
rq3 = []
for part, g, m in [("language", "us_english", us), ("language", "other", ~us), ("closeness", "near", near), ("closeness", "far", ~near)]:
    for a, b in [(rule, "M0")] + ([("M3", "M2")] if part == "closeness" else []):
        rq3.append(dict(split=part, group=g, comparison=f"{a}-{b}", **diff(P[a][m], P[b][m], half[m])))
cross = {a: {b: int((x & y).sum()) for b, y in (("near", near), ("far", ~near))} for a, x in (("us_english", us), ("other", ~us))}
assert cross == SEL["rq3_group_counts"]

# appendix
app = {}
for k, m in alt.items():
    app[f"k{k}"] = dict(p10=float((p := mo.p10(m.score(f.build(S, X, C, O, ev, k)), Xe, Oe, ids)).mean()), m3_minus_m2=diff(p, P["M2"], half))
Ss, Xs, Os, es, _, SCs, hs = run("sens", ["M0", "M1", "M2", "M3"])
assert len(es) == 530
Xse, Ose, idse = Xs[es] * Os[es], Os[es], Ss.tmdb_id.to_numpy()[es]
Ps = {m: mo.p10(s, Xse, Ose, idse) for m, s in SCs.items()}
app["keep_no"] = dict(n=530, p10={m: float(p.mean()) for m, p in Ps.items()}, m3_minus_m2=diff(Ps["M3"], Ps["M2"], hs))

# cases: fixed rule, plan 9-1
post = pd.read_parquet(w.ROOT / "data/processed/posters.parquet").set_index("tmdb_id").poster_path
pool = np.flatnonzero(~us & (n_ov >= 10) & (n_ov <= 60) & (post.reindex(ids).fillna("") != "").to_numpy())
pool = pool[np.lexsort((ids[pool], -S.release.iloc[ev[pool]].astype("int64").to_numpy(), np.round(P[rule][pool], 12)))]
pick = {q: pool[int(np.floor(q / 100 * (len(pool) - 1) + .5))] for q in (25, 50, 75)}
CA, prep = np.array(C), f.prep(S)
t_rows, r_rows, c_rows, e_rows = [], [], [], []
ROLE = {50: "lead", 75: "good", 25: "weak"}
USED = {"M0": ["base"], "M1": f.COLS["M1"], "M2": f.COLS["M2"], "M3": f.COLS["M3"]}[adopted]
for q, i in pick.items():
    s, name = S.iloc[ev[i]], ROLE[q]
    t_rows.append(dict(role=name, position=q, pool_size=len(pool), tmdb_id=int(ids[i]), name=s["name"], lang=s.lang, origin=s.origin, genres=s.genres, episodes=int(s.s1_episodes),
                       release=str(s.release.date()), overview=s.overview, poster_path=post[ids[i]], poster_file=f"posters/{ids[i]}.jpg", n_overseas=int(n_ov[i]), ceiling_hits=int(ceil_[i] * 10 + .5),
                       selection_model=rule, display_model=adopted, **{f"hits_{m}": int(round(P[m][i] * 10)) for m in P}))
    rk = {}
    for m in SC:
        tie = np.random.default_rng([2026, int(ids[i])]).permutation(93)
        o = [c for c in np.lexsort((tie, -np.round(SC[m][i], 12))) if Oe[i, c]]
        rk[m] = {c: r + 1 for r, c in enumerate(o)}
    for c in np.flatnonzero(Oe[i]):
        r_rows.append(dict(role=name, tmdb_id=int(ids[i]), market=CA[c], region=f.REG_OF[CA[c]], entered=int(Xe[i, c]), **{f"rank_{m}": rk[m][c] for m in rk}))
        if min(rk["M0"][c], rk[adopted][c], rk["M3"][c]) <= 10:
            e_rows.append(dict(role=name, tmdb_id=int(ids[i]), market=CA[c], region=f.REG_OF[CA[c]], display_rank=rk[adopted][c], **{h: float(F[h][i, c]) for h in ("base", "same_lang", "same_region", "h_lang", "h_origin", "h_genre", "h_comp")},
                               used_by_display_model="|".join(USED)))
    H = np.flatnonzero(w.history(S, s.qs))
    j, sim_, parts = f.comparables(prep, ev[i], H, K, True)
    for r in range(3):
        u = S.iloc[j[r]]
        c_rows.append(dict(role=name, target_tmdb_id=int(ids[i]), rank=r + 1, tmdb_id=int(u.tmdb_id), name=u["name"], lang=u.lang, origin=u.origin, genres=u.genres, shared_genres="|".join(sorted(set(u.genres.split("|")) & set(s.genres.split("|")))),
                           release=str(u.release.date()), overview=u.overview, poster_path=post.get(u.tmdb_id, ""), poster_file=f"posters/{u.tmdb_id}.jpg", S=float(sim_[r]), L=float(parts[0, r]), G=float(parts[1, r]), T=float(parts[2, r]),
                           n_overseas=int((X[j[r]] * O[j[r]]).sum()), markets="|".join(CA[(X[j[r]] * O[j[r]]) > 0])))

OUT.mkdir(parents=True, exist_ok=True)
for n, df in dict(rq2_metrics=metrics, rq2_diffs=[dict(comparison=a) | b for a, b in diffs.items()], rq3_groups=rq3, case_titles=t_rows, case_ranks=r_rows, case_comparables=c_rows, case_evidence=e_rows).items():
    pd.DataFrame(df).to_csv(OUT / f"{n}.csv", index=False, encoding="utf-8-sig")
T = pd.DataFrame(dict(tmdb_id=ids, half=half, us_english=us, near=near, n_overseas=n_ov.astype(int), **{f"p10_{m}": P[m] for m in P}))
T.to_csv((OUT if DRY else w.ROOT / "results") / "eval_titles.csv", index=False)
RES = dict(n=453, zero_entry=int((n_ov == 0).sum()), under10=int((n_ov < 10).sum()), mean_rate=float(rand_.mean()), n_auc=int(ok.sum()), metrics=metrics, diffs=diffs, decision_row=row, adopted=adopted,
           rq3=rq3, rq3_cross=cross, appendix=app, case_pool=len(pool),
           cases={ROLE[q]: dict(tmdb_id=int(ids[i]), name=S["name"].iloc[ev[i]]) for q, i in pick.items()})
if DRY:
    (OUT / "dry.json").write_text(json.dumps(RES, indent=1, ensure_ascii=False), encoding="utf-8")
else:
    J["rq2_eval"] = RES
    RP.write_text(json.dumps(J, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: RES[k] for k in ("metrics", "diffs", "decision_row", "adopted", "rq3", "appendix", "cases", "case_pool", "zero_entry", "under10", "n_auc")}, indent=1, ensure_ascii=False))
