"""Talk lead title (chosen for familiarity, decision_log 2026-12-04): card tables from the frozen models.
One title only; nothing is fitted, and hits must equal the stored single evaluation. Rule-selected case_*.csv are not touched."""
import hashlib
import json

import joblib
import numpy as np
import pandas as pd

import viz_style as v
import wt_core as w
import wt_feat as f
import wt_model as mo

TID = 219246
R = json.loads((w.ROOT / "results/results.json").read_text(encoding="utf-8"))
mp = w.ROOT / "data/processed/models.joblib"
assert hashlib.sha256(mp.read_bytes()).hexdigest() == R["rq2_selection"]["models_sha256"]
K, ms, adopted = R["rq2_selection"]["k"], joblib.load(mp)["main"], R["rq2_eval"]["adopted"]
S, X, C, O = w.load("2025-03-07")
i = int(np.flatnonzero(S.tmdb_id == TID)[0])
s, CA = S.iloc[i], np.array(C)
F = f.build(S, X, C, O, np.array([i]), K)
SC = {"M0": F["base"], **{m: ms[m].score(F) for m in ("M1", "M2", "M3", "M3a", "ANN")}}
Xe, Oe = (X * O)[[i]], O[[i]]
hits = {m: int(round(mo.p10(z, Xe, Oe, [TID])[0] * 10)) for m, z in SC.items()}
st = pd.read_csv(w.ROOT / "results/eval_titles.csv").set_index("tmdb_id").loc[TID]
assert all(round(st[f"p10_{m}"] * 10) == h for m, h in hits.items()) and st.n_overseas == Xe.sum()   # same as the stored evaluation
post = pd.read_parquet(w.ROOT / "data/processed/posters.parquet").set_index("tmdb_id").poster_path
n = int(Xe.sum())
t = [dict(role="talk_lead", selected_by="familiarity, subject, business story (not by results)", tmdb_id=TID, name=s["name"], lang=s.lang, origin=s.origin, genres=s.genres, episodes=int(s.s1_episodes), release=str(s.release.date()),
          decision_date=str(s.qs.date()), overview=s.overview, poster_path=post[TID], poster_file=f"posters/{TID}.jpg", n_overseas=n, ceiling_hits=min(n, 10), display_model=adopted, **{f"hits_{m}": h for m, h in hits.items()})]
tie = np.random.default_rng([2026, TID]).permutation(93)
rk = {m: {c: r + 1 for r, c in enumerate([c for c in np.lexsort((tie, -np.round(z[0], 12))) if Oe[0, c]])} for m, z in SC.items()}
cells = np.flatnonzero(Oe[0])
r_ = [dict(role="talk_lead", tmdb_id=TID, market=CA[c], region=f.REG_OF[CA[c]], entered=int(Xe[0, c]), **{f"rank_{m}": rk[m][c] for m in rk}) for c in cells]
used = "|".join(f.COLS[adopted])
e_ = [dict(role="talk_lead", tmdb_id=TID, market=CA[c], region=f.REG_OF[CA[c]], display_rank=rk[adopted][c], **{h: float(F[h][0, c]) for h in ("base", "same_lang", "same_region", "h_lang", "h_origin", "h_genre", "h_comp")},
           used_by_display_model=used) for c in cells if min(rk["M0"][c], rk[adopted][c], rk["M3"][c]) <= 10]
H = np.flatnonzero(w.history(S, s.qs))
j, sim_, parts = f.comparables(f.prep(S), i, H, K, True)
c_ = []
for q in range(3):
    u, x = S.iloc[j[q]], X[j[q]] * O[j[q]]
    c_.append(dict(role="talk_lead", target_tmdb_id=TID, rank=q + 1, tmdb_id=int(u.tmdb_id), name=u["name"], lang=u.lang, origin=u.origin, genres=u.genres, shared_genres="|".join(sorted(set(u.genres.split("|")) & set(s.genres.split("|")))),
                   release=str(u.release.date()), overview=u.overview, poster_path=post.get(u.tmdb_id, ""), poster_file=f"posters/{u.tmdb_id}.jpg", S=float(sim_[q]), L=float(parts[0, q]), G=float(parts[1, q]), T=float(parts[2, q]),
                   n_overseas=int(x.sum()), markets="|".join(CA[x > 0])))
for name, d in dict(titles=t, ranks=r_, evidence=e_, comparables=c_).items():
    pd.DataFrame(d).to_csv(v.DATA / f"lead_{name}.csv", index=False, encoding="utf-8-sig")
# slide 13: one compact table, the familiar lead plus the three rule-selected titles
K3 = pd.read_csv(v.DATA / "case_titles.csv")
T = pd.DataFrame([dict(t[0], position="")] + K3.to_dict("records"))
T["selected_by"] = T.selected_by.fillna("rule: " + T.position.astype(str) + "% position of 121 titles")
T[["role", "selected_by", "tmdb_id", "name", "origin", "lang", "genres", "poster_file", "n_overseas", "ceiling_hits", "hits_M0", "hits_M2"]].to_csv(v.DATA / "case_compare.csv", index=False, encoding="utf-8-sig")
print(T[["name", "selected_by", "n_overseas", "ceiling_hits", "hits_M0", "hits_M1", "hits_M2", "hits_M3", "hits_M3a", "hits_ANN"]].to_string())
A = pd.DataFrame(r_).set_index("market")
nm = pd.read_csv(v.DATA / "market_names.csv", keep_default_na=False).set_index("market").name
tops = {m: set(A.index[A[f"rank_{m}"] <= 10]) for m in ("M0", "M1", "M2", "M3")}
print("changed", [10 - len(tops[a] & tops[b]) for a, b in (("M0", "M1"), ("M1", "M2"), ("M2", "M3"))], "hist", len(H), "ko", int((S.lang.iloc[H] == "ko").sum()))
for m in ("M0", "M1", "M2", "M3"):
    z = A.sort_values(f"rank_{m}").head(10)
    print(m, [(nm[k], int(e)) for k, e in zip(z.index, z.entered)])
top = A.sort_values("rank_M2").index[0]
print(nm[top], A.loc[top].to_dict(), [x for x in e_ if x["market"] == top])
print(pd.DataFrame(c_)[["name", "genres", "release", "S", "L", "G", "T", "n_overseas"]].to_string())
R["talk_lead"] = dict(tmdb_id=TID, name=s["name"], decision_date=str(s.qs.date()), history_titles=len(H), history_korean=int((S.lang.iloc[H] == "ko").sum()), n_overseas=n, hits=hits, changed_top10=[10 - len(tops[a] & tops[b]) for a, b in (("M0", "M1"), ("M1", "M2"), ("M2", "M3"))],
                      market=top, market_ranks={m: int(A.loc[top, f"rank_{m}"]) for m in tops}, market_rates={k: float(next(x for x in e_ if x["market"] == top)[k]) for k in ("base", "h_lang", "h_origin", "h_genre", "h_comp")})
(w.ROOT / "results/results.json").write_text(json.dumps(R, indent=1, ensure_ascii=False), encoding="utf-8")
