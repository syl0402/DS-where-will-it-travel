"""Supplementary p-values for the paired model comparisons, requested by the user AFTER the 2024-25 results were
seen (2026-12-04). The adoption rule (title bootstrap interval) and the adopted model (M2) are unchanged.

Reads only the stored per-title Precision@10 (results/eval_titles.csv, written once by s4_eval.py).
No model is refit and nothing is re-scored.

H0: the mean title-level difference (model A - model B, P@10) is 0. H1: it is not 0 (two-sided). alpha = 0.05.
Main test: paired t-test (scipy.stats.ttest_rel), the independent unit is the title (n = 453).
Check: sign-flip randomization test on the same differences (20,000 draws, default_rng(0)), no normality assumption.
No multiple-comparison correction: M3-M2 is the single pre-set main comparison; the rest are supporting.
Writes results.json["supplementary_pvalues"] (refuses to overwrite).
Run: .venv/Scripts/python -u -X utf8 scripts/s9_pvalues.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RJ = ROOT / "results" / "results.json"
R = json.loads(RJ.read_text(encoding="utf8"))
if "supplementary_pvalues" in R:
    raise SystemExit("results.json already has supplementary_pvalues; not overwriting")
T = pd.read_csv(ROOT / "results" / "eval_titles.csv")
assert len(T) == R["rq2_eval"]["n"] == 453
P = {m: T[f"p10_{m}"].to_numpy() for m in ("M0", "M1", "M2", "M3", "M3a", "ANN")}

stored = dict(R["rq2_eval"]["diffs"])
stored["M3a-M2"] = R["exploratory_post_hoc"]["M3a-M2"]
rng = np.random.default_rng(0)
B = 20_000
signs = rng.choice([-1.0, 1.0], size=(B, len(T)))  # same sign draws for every comparison
out = {}
for key, saved in stored.items():
    a, b = key.split("-")
    d = P[a] - P[b]
    assert abs(d.mean() - saved["diff"]) < 1e-12, key  # stored mean difference reproduced
    t = stats.ttest_rel(P[a], P[b])
    perm = np.abs((signs * d).mean(1)) >= abs(d.mean()) - 1e-15
    p_perm = (perm.sum() + 1) / (B + 1)
    ci_excludes_0 = saved["ci_lo"] > 0 or saved["ci_hi"] < 0
    out[key] = dict(diff=float(d.mean()), t=float(t.statistic), df=int(t.df), p_t=float(t.pvalue),
                    p_signflip=float(p_perm), n=len(d), ci_excludes_0=bool(ci_excludes_0),
                    agree_with_interval=bool((t.pvalue < 0.05) == ci_excludes_0),
                    role="pre-set main" if key == "M3-M2" else ("post hoc" if key == "M3a-M2" else "supporting"))
    print(f"{key:7s} diff {d.mean() * 10:+.3f}/10  t={t.statistic:6.2f}  p_t={t.pvalue:.4f}  "
          f"p_signflip={p_perm:.4f}  CI[{saved['ci_lo'] * 10:+.3f}, {saved['ci_hi'] * 10:+.3f}]  "
          f"agree={out[key]['agree_with_interval']}")

R["supplementary_pvalues"] = dict(
    comparisons=out, alpha=0.05, test="paired t-test, two-sided (scipy.stats.ttest_rel)",
    check="sign-flip randomization test, 20,000 draws, numpy default_rng(0)",
    note="Requested after the 2024-25 results were seen (2026-12-04). Supplementary only: the adoption rule "
         "(paired title bootstrap interval, lower bound > 0) and M2 are unchanged. No correction for multiple "
         "comparisons; M3-M2 is the single pre-set main comparison. Stored per-title P@10 only; no refit, no re-scoring.")
RJ.write_text(json.dumps(R, indent=1, ensure_ascii=False), encoding="utf8")
print("wrote results.json supplementary_pvalues")
