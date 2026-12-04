"""Stage 2: RQ1 (plan 5-2). Within one language-country group, do titles close in content have similar entry patterns? 2022-23 only."""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import viz_style as v
import wt_core as w
import wt_sim as sim

v.apply_style()
S, X, C, O = w.load("2023-12-31")
idx = w.split(S, "2022-01-01", "2023-12-31", "2024-01-01")
S, X, O = S.iloc[idx].reset_index(drop=True), X[idx], O[idx]
assert len(S) == 502
NX = np.where(O, X, np.nan)
Z = NX - np.nanmean(NX, 0)
n_ov, all_ov = np.nansum(NX, 1), O.sum(1)
ok = (n_ov > 0) & (n_ov < all_ov)
V = sim.embeddings(S.tmdb_id)
G = [set(g.split("|")) for g in S.genres]
rel, ids = S.release.to_numpy(), S.tmdb_id.to_numpy()
TOP, METHODS = 5, ["G", "G+T"]


def scores(i, cand):
    g = np.array([sim.jaccard(G[i], G[j]) for j in cand])
    t = sim.percentile(V[cand] @ V[i])
    return {"G": g, "G+T": np.where(np.isnan(t), g, (g + np.where(np.isnan(t), 0, t)) / 2)}


def corr(i, j):
    m = O[i] & O[j]
    return np.corrcoef(Z[i, m], Z[j, m])[0, 1]


sizes = S.groupby(["lang", "origin"]).size()
groups = [k for k, n in sizes.sort_values(ascending=False).items() if n >= 20]
rows, info, check = [], {}, []
rng = np.random.default_rng(1)
for lang, org in groups:
    mem = np.flatnonzero((S.lang == lang) & (S.origin == org))
    e = mem[ok[mem]]
    info[f"{lang}-{org}"] = dict(n_group=len(mem), n_used=len(e), excluded_zero=int((n_ov[mem] == 0).sum()), excluded_all=int((n_ov[mem] == all_ov[mem]).sum()))
    K = np.array([[np.nan if a == b else corr(a, b) for b in e] for a in e])
    for a, i in enumerate(e):
        oth = np.delete(np.arange(len(e)), a)
        c = K[a, oth]
        for m, s in scores(i, e[oth]).items():
            o = sim.order(s, rel[e[oth]], ids[e[oth]])
            rows.append((f"{lang}-{org}", ids[i], m, c[o[:TOP]].mean(), c[o[TOP:]].mean()))
        p = rng.permutation(len(oth))                 # code check: a random "top 5" should give about 0
        check.append(c[p[:TOP]].mean() - c[p[TOP:]].mean())
D = pd.DataFrame(rows, columns=["group", "tmdb_id", "method", "top5_corr", "rest_corr"])
D["diff"] = D.top5_corr - D.rest_corr
assert D["diff"].notna().all()


def ci(d):                                            # titles resampled within groups; pairs and market means fixed
    parts = [x.to_numpy() for _, x in d.groupby("group")["diff"]]
    r = np.random.default_rng(0)
    b = np.array([np.concatenate([r.choice(p, len(p)) for p in parts]).mean() for _ in range(2000)])
    return np.percentile(b, [2.5, 97.5])


out = []
for m in METHODS:
    d = D[D.method == m]
    for g, x in [("overall", d)] + [(g, d[d.group == g]) for g in info]:
        lo, hi = ci(x)
        out.append((g, m, len(x), x.top5_corr.mean(), x.rest_corr.mean(), x["diff"].mean(), lo, hi))
R = pd.DataFrame(out, columns=["group", "method", "n", "top5_corr", "rest_corr", "diff", "ci_lo", "ci_hi"])
R = R.merge(pd.DataFrame(info).T.rename_axis("group").reset_index()[["group", "n_group", "excluded_zero", "excluded_all"]], how="left")
v.DATA.mkdir(parents=True, exist_ok=True)
R.to_csv(v.DATA / "rq1_groups.csv", index=False, encoding="utf-8-sig")

# poster case: ko-KR target whose G and G+T top 5 differ most (all 2022-23 ko-KR titles; chosen without outcomes)
ko = np.flatnonzero((S.lang == "ko") & (S.origin == "KR"))
best = []
for i in ko:
    cand = ko[ko != i]
    tops = {m: cand[sim.order(s, rel[cand], ids[cand])[:TOP]] for m, s in scores(i, cand).items()}
    best.append((-len(set(tops["G+T"]) - set(tops["G"])), -S.release[i].value, ids[i], i, tops))
nd, _, _, i, tops = min(best, key=lambda b: b[:3])
case, rec = [], lambda k: (int(ids[k]), S.name[k], S.genres[k], str(S.release[k].date()), S.overview[k], int(n_ov[k]), "|".join(np.array(C)[O[k] & (X[k] == 1)]))
case.append(("target", "", 0) + rec(i) + (np.nan, np.nan))
for m in METHODS:
    cand = ko[ko != i]
    t = dict(zip(cand, sim.percentile(V[cand] @ V[i])))
    for k, j in enumerate(tops[m], 1):
        case.append(("comparable", m, k) + rec(j) + (sim.jaccard(G[i], G[j]), t[j]))
P = pd.DataFrame(case, columns=["role", "method", "rank", "tmdb_id", "name", "genres", "release", "overview", "n_overseas", "markets", "G", "T"])
P = P.merge(pd.read_parquet(w.ROOT / "data/processed/posters.parquet"), on="tmdb_id", how="left", validate="m:1")   # TMDB path, display only
P["poster_file"] = [f"posters/{t}.jpg" if p else "" for t, p in zip(P.tmdb_id, P.poster_path.fillna(""))]
P.to_csv(v.DATA / "rq1_poster_case.csv", index=False, encoding="utf-8-sig")

names = {"en-US": "US English", "en-GB": "UK English", "ko-KR": "Korean", "es-ES": "Spanish (Spain)", "ja-JP": "Japanese", "hi-IN": "Hindi (India)"}
fig, ax = plt.subplots(figsize=(11, 6))
gs = ["overall"] + list(info)
for m, col, dy in [("G+T", v.ACCENT, -.14), ("G", v.SUPPORT, .14)]:
    x = R[R.method == m].set_index("group").loc[gs]
    y = np.arange(len(gs)) + dy
    ax.hlines(y, x.ci_lo, x.ci_hi, color=col, lw=2)
    ax.plot(x["diff"], y, "o", color=col, ms=9, label="Genre + synopsis" if m == "G+T" else "Genre only")
ax.axvline(0, color=v.MUTED, lw=1)
n = R[R.method == "G"].set_index("group").n
ax.set_yticks(range(len(gs)), [f"{'All groups' if g == 'overall' else names[g]} (n={n[g]})" for g in gs])
ax.invert_yaxis()
ax.set_xlabel("Entry-pattern correlation: 5 closest titles minus the rest\n(descriptive 95% intervals, pairs and market means held fixed)")
ax.legend(frameon=False, fontsize=12)
o = R[(R.group == "overall") & (R.method == "G+T")].iloc[0]
pos = int((R[(R.method == "G+T") & (R.group != "overall")]["diff"] > 0).sum())
ax.set_title(f"Closest 5 vs rest: correlation {o.top5_corr:.2f} vs {o.rest_corr:.2f} ({o['diff']:+.2f}); positive in {pos} of 6 groups", fontsize=14)
fig.savefig(w.ROOT / "figures/analysis/rq1_groups.png")
J = json.loads((w.ROOT / "results/results.json").read_text(encoding="utf-8"))
J["rq1"] = dict(rows=R.round(6).astype(object).where(R.notna(), None).to_dict("records"), groups=info, positive_groups={m: int((R[(R.method == m) & (R.group != "overall")]["diff"] > 0).sum()) for m in METHODS},
                poster_case=dict(tmdb_id=int(ids[i]), name=S.name[i], n_top5_changed=-nd), note="descriptive interval conditional on fixed pairs and market means")
(w.ROOT / "results/results.json").write_text(json.dumps(J, indent=1, ensure_ascii=False), encoding="utf-8")
print(R.round(3).to_string())
print(json.dumps(info), "random-top5 check", round(np.mean(check), 4))
print(P.drop(columns=["overview", "markets"]).round(2).to_string())
