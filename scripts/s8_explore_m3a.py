"""Exploratory post-hoc comparison M3a - M2, requested by the user AFTER the 2024-25 results were seen (2026-12-04).
Not part of the pre-registered adoption rule; the rule and the adopted model (M2) are unchanged.

Reads only the stored per-title Precision@10 (results/eval_titles.csv, written once by s4_eval.py).
No model is refit and nothing is re-scored. The bootstrap is the same as s4_eval.py: titles resampled within
release half-years, 2,000 draws, numpy default_rng(0), predictions fixed. As a check, the stored secondary
differences are reproduced exactly before the new comparison is added.
Writes results.json["exploratory_post_hoc"] (refuses to overwrite).
Run: .venv/Scripts/python -u -X utf8 scripts/s8_explore_m3a.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RJ = ROOT / "results" / "results.json"
R = json.loads(RJ.read_text(encoding="utf8"))
if "exploratory_post_hoc" in R:
    raise SystemExit("results.json already has exploratory_post_hoc; not overwriting")
T = pd.read_csv(ROOT / "results" / "eval_titles.csv")
assert len(T) == R["rq2_eval"]["n"] == 453
half = T["half"].to_numpy()


def boot(D, strata, B=2000):  # identical to s4_eval.boot
    r, parts = np.random.default_rng(0), [np.flatnonzero(strata == s) for s in sorted(set(strata))]
    return np.array([D[np.concatenate([r.choice(p, len(p)) for p in parts])].mean(0) for _ in range(B)])


def diff(a, b):  # identical to s4_eval.diff
    d = np.asarray(a) - np.asarray(b)
    lo, hi = np.percentile(boot(d[:, None], half)[:, 0], [2.5, 97.5])
    return dict(diff=float(d.mean()), ci_lo=float(lo), ci_hi=float(hi), n=len(d))


P = {m: T[f"p10_{m}"].to_numpy() for m in ("M0", "M1", "M2", "M3", "M3a", "ANN")}
for m in P:  # stored means agree
    stored = [x for x in R["rq2_eval"]["metrics"] if x["model"] == m][0]["p10"]
    assert abs(P[m].mean() - stored) < 1e-12, m
for k, v in R["rq2_eval"]["diffs"].items():  # stored differences and intervals are reproduced exactly
    a, b = k.split("-")
    got = diff(P[a], P[b])
    assert all(abs(got[x] - v[x]) < 1e-12 for x in ("diff", "ci_lo", "ci_hi")), k
print("check: stored means and all", len(R["rq2_eval"]["diffs"]), "stored differences reproduced exactly")

d = diff(P["M3a"], P["M2"])
h = np.round((P["M3a"] - P["M2"]) * 10).astype(int)
counts = dict(more=int((h > 0).sum()), same=int((h == 0).sum()), fewer=int((h < 0).sum()))
out = {"M3a-M2": d | dict(role="exploratory, post hoc", titles_m3a_vs_m2=counts),
       "note": "Requested after the 2024-25 results were seen (2026-12-04). Not in the pre-registered rule; "
               "M2 stays adopted. Same paired title bootstrap as s4_eval.py on stored per-title P@10; no refit, no re-scoring."}
R["exploratory_post_hoc"] = out
RJ.write_text(json.dumps(R, indent=1, ensure_ascii=False), encoding="utf8")
f = lambda x: f"{x * 10:+.2f}"
print(f"M3a - M2: {f(d['diff'])} hits per 10 [{f(d['ci_lo'])}, {f(d['ci_hi'])}], n={d['n']}; titles more/same/fewer {counts}")
