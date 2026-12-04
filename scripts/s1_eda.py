"""Stage 1b: EDA on the 502 training titles of 2022-23 (plan section 4). Analysis figures, figures/data CSVs, results.json['eda']."""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import viz_style as v
import wt_core as w

v.apply_style()
AN = w.ROOT / "figures/analysis"
AN.mkdir(parents=True, exist_ok=True)
v.DATA.mkdir(parents=True, exist_ok=True)
S, X, C, O = w.load("2023-12-31")
idx = w.split(S, "2022-01-01", "2023-12-31", "2024-01-01")
S, X, O = S.iloc[idx].reset_index(drop=True), X[idx], O[idx]
assert len(S) == 502
C = np.array(C)
reg_of = {c: r for r, s in w.REGION.items() for c in s.split()}
creg = np.array([reg_of[c] for c in C])
REG = ["LatAm", "NorthAm", "Europe", "MENA", "SAsia", "EAsia", "SSA", "Oceania"]
NX = np.where(O, X, np.nan)                       # overseas cells only
n_ov = np.nansum(NX, 1).astype(int)
R = {}


def save(df, name):
    df.to_csv(v.DATA / f"{name}.csv", index=False, encoding="utf-8-sig")


def show(fig, name):
    fig.savefig(AN / f"{name}.png")
    plt.close(fig)


# 1. language x region: pooled rate over overseas cells, title bootstrap interval
NAME = dict(en="English", es="Spanish", ko="Korean", ja="Japanese", hi="Hindi", pt="Portuguese", it="Italian", pl="Polish", tr="Turkish", fr="French", de="German")
langs = [l for l, n in S.lang.value_counts().items() if n >= 10]
rng = np.random.default_rng(0)
rows = []
for l in langs:
    t = np.flatnonzero(S.lang == l)
    for r in REG:
        sub = NX[np.ix_(t, np.flatnonzero(creg == r))]
        k, n = np.nansum(sub, 1), (~np.isnan(sub)).sum(1)
        b = rng.integers(0, len(t), (2000, len(t)))
        lo, hi = np.percentile(k[b].sum(1) / n[b].sum(1), [2.5, 97.5])
        rows.append((l, r, len(t), int(n.sum()), k.sum() / n.sum(), lo, hi))
H = pd.DataFrame(rows, columns=["language", "region", "n_titles", "n_overseas_cells", "rate", "ci_lo", "ci_hi"])
save(H, "eda_language_region")
P = H.pivot(index="language", columns="region", values="rate").loc[langs, REG]
fig, ax = plt.subplots(figsize=(12, 6.5))
im = ax.imshow(P, cmap="Blues", vmin=0, aspect="auto")
ax.set_xticks(range(8), [f"{r}\n({(creg == r).sum()})" for r in REG])
ax.set_yticks(range(len(langs)), [f"{NAME.get(l, l)} (n={(S.lang == l).sum()})" for l in langs])
for i in range(len(langs)):
    for j in range(8):
        ax.text(j, i, f"{P.iloc[i, j]:.0%}", ha="center", va="center", color="white" if P.iloc[i, j] > P.max().max() * .55 else v.TEXT)
ax.tick_params(length=0)
q = H.set_index(["language", "region"])
cell = {l: f"{q.rate[l, 'EAsia']:.0%} ({q.ci_lo[l, 'EAsia']:.0%}-{q.ci_hi[l, 'EAsia']:.0%}, {q.n_titles[l, 'EAsia']} titles)" for l in ("ko", "en")}
ax.set_title(f"East Asia entry rate: Korean {cell['ko']},\nEnglish {cell['en']}", fontsize=16)
ax.set_xlabel("Share of overseas title-market cells. (n) = all markets in the region; each title's home market is left out of its cells\n(Korean titles: 9 of 10 in EAsia; US titles: Canada only in NorthAm). 0% means none observed, not impossible.", fontsize=11)
fig.colorbar(im, label="Share of title-market cells entered", format=lambda x, _: f"{x:.0%}")
show(fig, "eda_1_language_region")
R["language_region"] = {l: dict(n=int((S.lang == l).sum()), **{r: round(float(P.loc[l, r]), 4) for r in REG}) for l in langs}

# 2. number of overseas markets entered
lab, edges = ["0", "1-4", "5-9", "10-29", "30-59", "60+"], [-1, 0, 4, 9, 29, 59, 93]
cnt = pd.cut(pd.Series(n_ov), edges, labels=lab).value_counts().reindex(lab)
share5 = float((n_ov / O.sum(1) < .05).mean())
ceil_ = float((np.minimum(n_ov, 10) / 10).mean())
rand_ = float((n_ov / O.sum(1)).mean())
save(pd.DataFrame(dict(markets=lab, n=cnt.values, share=cnt.values / 502)), "eda_entry_counts")
fig, ax = plt.subplots(figsize=(10, 5.5))
ax.bar(lab, cnt, color=[v.ACCENT if x in lab[:3] else v.NEUTRAL for x in lab], width=.7)
for i, c in enumerate(cnt):
    ax.text(i, c + 3, f"{c} ({c / 502:.0%})", ha="center")
ax.set_xlabel("Overseas markets entered within 8 weeks")
ax.set_ylim(0, cnt.max() * 1.15)
ax.set_ylabel("Titles (n=502)")
ax.set_yticks([])
ax.set_title(f"{(n_ov < 10).mean():.0%} of titles entered fewer than 10 overseas markets")
show(fig, "eda_2_entry_counts")
R["entry_counts"] = dict(n=502, zero=int((n_ov == 0).sum()), under10=int((n_ov < 10).sum()), all_markets=int((n_ov == O.sum(1)).sum()), median=float(np.median(n_ov)), share_under_5pct=share5,
                         p10_ceiling=ceil_, p10_random=rand_, mean_rate_2022=float(np.mean((n_ov / O.sum(1))[S.release.dt.year == 2022])),
                         mean_rate_2023=float(np.mean((n_ov / O.sum(1))[S.release.dt.year == 2023])))

# 3. contrast pair, rule fixed in the plan: ko-KR, 1+ overseas entry (not all), Jaccard >= .5, lowest pattern correlation
mu = np.nanmean(NX, 0)
Z = NX - mu
ko = [i for i in np.flatnonzero((S.lang == "ko") & (S.origin == "KR")) if 0 < n_ov[i] < O[i].sum()]
G = [set(g.split("|")) for g in S.genres]
pairs = []
for a, i in enumerate(ko):
    for j in ko[a + 1:]:
        jac = len(G[i] & G[j]) / len(G[i] | G[j])
        if jac >= .5:
            m = O[i] & O[j]
            pairs.append((np.corrcoef(Z[i, m], Z[j, m])[0, 1], max(S.release[i], S.release[j]), i, j, jac))
# ties: rounding only absorbs float noise; then most recent release of the pair, then both tmdb_ids
pairs.sort(key=lambda p: (round(p[0], 12), -p[1].value, *sorted((S.tmdb_id[p[2]], S.tmdb_id[p[3]]))))
r, _, i, j, jac = pairs[0]
allr = np.array([p[0] for p in pairs])
E = pd.DataFrame(dict(market=C, region=creg, title_a=NX[i], title_b=NX[j]))
E = E[E.market != "KR"]
save(E, "eda_contrast_pair")
R["contrast_pair"] = dict(nested=bool((X[j] <= X[i])[O[i] & O[j]].all() or (X[i] <= X[j])[O[i] & O[j]].all()), n_korean_titles=len(ko), n_pairs=len(pairs), correlation=float(r), median_correlation_of_pairs=float(np.median(allr)), jaccard=float(jac), rule="lowest correlation, deliberately extreme",
                          titles=[dict(tmdb_id=int(S.tmdb_id[k]), name=S.name[k], genres=S.genres[k], release=str(S.release[k].date()), overview=S.overview[k], n_overseas=int(n_ov[k]), markets="|".join(C[O[k] & (X[k] == 1)])) for k in (i, j)])
fig, ax = plt.subplots(figsize=(11, 5.5))
y = np.arange(8)
for k, (t, col, d) in enumerate([("title_a", v.ACCENT, -.2), ("title_b", v.SUPPORT, .2)]):
    s = E.groupby("region")[t].sum().reindex(REG)
    ax.barh(y + d, s, .36, color=col, label=f"{S.name[[i, j][k]]} (markets entered: {n_ov[[i, j][k]]})")
    for yy, x in zip(y + d, s):
        ax.text(x + .1, yy, int(x), va="center", fontsize=12)
ax.set_yticks(y, [f"{q} ({(E.region == q).sum()})" for q in REG])
ax.invert_yaxis()
ax.set_xlabel("Markets entered")
ax.legend(frameon=False, loc="lower right", fontsize=12)
ax.set_title(f"Same Language, Same Genre, Very Different Global Reach\n(extreme pair by rule, r = {r:.2f}; median of {len(pairs)} Korean pairs {np.median(allr):.2f})", fontsize=15)
show(fig, "eda_3_contrast_pair")

# data description table (not a figure)
wc = S.overview.fillna("").str.split().str.len()
R["description"] = dict(n=502, languages=int(S.lang.nunique()), words_median=float(wc.median()), words_under20=int((wc < 20).sum()), empty=int((wc == 0).sum()),
                        coproduced=int(S.origin.str.contains("|", regex=False).sum()), genre_tags={g: int(S.genres.str.contains(g, regex="|" in g).sum()) for g in w.GN})
p = w.ROOT / "results/results.json"
J = json.loads(p.read_text(encoding="utf-8"))
J["eda"] = R
J["embedding"] = json.loads((w.ROOT / "data/processed/embeddings_meta.json").read_text(encoding="utf-8"))
p.write_text(json.dumps(J, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(R, indent=1, ensure_ascii=False))
print(H.to_string())
