"""Stage 3: choose k then ANN on 2023, refit on 2022-23, save everything before the single evaluation. No 2024-25 entries are read."""
import hashlib
import json
import sys

import joblib
import numpy as np
import pandas as pd

import viz_style as v
import wt_core as w
import wt_feat as f
import wt_model as mo

RP = w.ROOT / "results/results.json"
J = json.loads(RP.read_text(encoding="utf-8"))
if "rq2_eval" in J:
    sys.exit("evaluation already done; choices are frozen")
S, X, C, O = w.load("2023-12-31")
tr = w.split(S, "2022-01-01", "2022-12-31", "2023-01-01")
va = w.split(S, "2023-01-01", "2023-12-31", "2024-01-01")
ref = w.split(S, "2022-01-01", "2023-12-31", "2024-01-01")
ids = S.tmdb_id.iloc[va]
val = lambda s: float(mo.p10(s, X[va], O[va], ids).mean())

# 1. k for M3
A = {k: f.build(S, X, C, O, tr, k) for k in (5, 10, 20)}
B = {k: f.build(S, X, C, O, va, k) for k in (5, 10, 20)}
vk = {k: val(mo.Logit(f.COLS["M3"]).fit(A[k], X[tr], O[tr]).score(B[k])) for k in A}
k = min(vk, key=lambda x: (-round(vk[x], 12), x))
A, B = A[k], B[k]
# 2. ANN on fixed M3 inputs
va_ann, curves = {}, []
for nodes in (8, 16):
    for alpha in (0.01, 1):
        a = mo.Ann(f.COLS["M3"], nodes, alpha).fit(A, X[tr], O[tr], (B, X[va], O[va]))
        va_ann[(nodes, alpha)] = val(a.score(B))
        curves.append(pd.DataFrame(a.curve, columns=["seed", "epoch", "train_loss", "valid_loss"]).assign(nodes=nodes, alpha=alpha))
        print("ANN", nodes, alpha, round(va_ann[(nodes, alpha)], 4), flush=True)
best = min(va_ann, key=lambda x: (-round(va_ann[x], 12), x[0], -x[1]))
cv = pd.concat(curves)
cv.to_csv(v.DATA / "ann_curves.csv", index=False, encoding="utf-8-sig")
cc = cv[(cv.nodes == best[0]) & (cv.alpha == best[1])].groupby("epoch")[["train_loss", "valid_loss"]].mean()
# other models on validation: context only, nothing is chosen from these
vm = {"M0": val(B["base"]), **{m: val(mo.Logit(c).fit(A, X[tr], O[tr]).score(B)) for m, c in f.COLS.items()}}
n = (X[va] * O[va]).sum(1)
ctx = dict(ceiling=float((np.minimum(n, 10) / 10).mean()), random=float((n / O[va].sum(1)).mean()))

# refit on 502 (main) and 541 (sensitivity, "No" included, same k)
models, coefs = {}, {}
for tag, keep in (("main", False), ("sens", True)):
    Sx, Xx, _, Ox = w.load("2023-12-31", keep_no=keep)
    rx = w.split(Sx, "2022-01-01", "2023-12-31", "2024-01-01")
    Fx = f.build(Sx, Xx, C, Ox, rx, k)
    models[tag] = {m: mo.Logit(c).fit(Fx, Xx[rx], Ox[rx]) for m, c in f.COLS.items() if tag == "main" or m != "M3a"}
    if tag == "main":
        assert len(rx) == 502
        models[tag]["ANN"] = mo.Ann(f.COLS["M3"], *best).fit(Fx, Xx[rx], Ox[rx])
        cut = float(np.median(f.closeness(S, ref, k)))
        coefs = {m: dict(zip(c, models[tag][m].m.coef_[0].round(6).tolist())) | {"intercept": round(float(models[tag][m].m.intercept_[0]), 6)} for m, c in f.COLS.items()}
    else:
        assert len(rx) == 541
mp = w.ROOT / "data/processed/models.joblib"
joblib.dump(models, mp)

# evaluation-period group sizes from metadata only
T = w.meta("2025-12-31")
ev = np.flatnonzero(T.release.ge("2024-01-01"))
assert len(ev) == 453
us = (T.lang == "en").to_numpy()[ev] & np.array(["US" in o.split("|") for o in T.origin.iloc[ev]])
near = f.closeness(T, ev, k) >= cut
cross = {a: {b: int((x & y).sum()) for b, y in (("near", near), ("far", ~near))} for a, x in (("us_english", us), ("other", ~us))}
J["rq2_selection"] = dict(valid_p10_by_k={str(a): b for a, b in vk.items()}, k=k, valid_p10_ann={f"{a}/{b}": c for (a, b), c in va_ann.items()}, ann=dict(nodes=best[0], alpha=best[1]),
                          valid_p10_context=vm, valid_context=ctx, n_train=len(tr), n_valid=len(va), n_refit=len(ref), closeness_cut=cut, rq3_group_counts=cross,
                          ann_curve=dict(epoch1=cc.loc[1].round(5).to_dict(), epoch30=cc.loc[30].round(5).to_dict(), best_valid_epoch=int(cc.valid_loss.idxmin()), best_valid_loss=float(cc.valid_loss.min())),
                          coefficients_standardised=coefs, models_sha256=hashlib.sha256(mp.read_bytes()).hexdigest())
RP.write_text(json.dumps(J, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(J["rq2_selection"], indent=1))
