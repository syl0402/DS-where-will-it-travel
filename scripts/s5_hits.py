"""Distribution of hits per title (user request for the talk). Counts saved per-title values; nothing is scored again."""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import viz_style as v
import wt_core as w

v.apply_style()
T = pd.read_csv(w.ROOT / "results/eval_titles.csv")
R = json.loads((w.ROOT / "results/results.json").read_text(encoding="utf-8"))
h = {m: (T[f"p10_{m}"] * 10).round().astype(int) for m in ("M0", "M1", "M2", "M3")}
c = pd.DataFrame({m: x.value_counts().reindex(range(11), fill_value=0) for m, x in h.items()}).rename_axis("hits").reset_index()
c["ceiling"] = np.minimum(T.n_overseas, 10).value_counts().reindex(range(11), fill_value=0).values
c.to_csv(v.DATA / "rq2_hits_distribution.csv", index=False, encoding="utf-8-sig")
p = {x["model"]: x["p10"] for x in R["rq2_eval"]["metrics"]}
assert all(abs(h[m].mean() / 10 - p[m]) < 1e-9 for m in h) and abs((c.hits * c.ceiling).sum() / 4530 - p["ceiling"]) < 1e-9
z = T.n_overseas
g = dict(mean_M2=float(h["M2"].mean()), median_M2=float(h["M2"].median()), share_10=float((h["M2"] == 10).mean()), n_10=int((h["M2"] == 10).sum()), n_0=int((h["M2"] == 0).sum()), n_0_entered_none=int(((h["M2"] == 0) & (z == 0)).sum()),
         n_1_to_7=int(h["M2"].between(1, 7).sum()), n_8_to_10=int((h["M2"] >= 8).sum()), n_under10_markets=int((z < 10).sum()), n_at_ceiling=int((h["M2"] == np.minimum(z, 10)).sum()),
         case_hits={x.role: int(x.hits_M2) for x in pd.read_csv(v.DATA / "case_titles.csv").itertuples()}, median_M1=float(h["M1"].median()))
R["hits_distribution"] = g
(w.ROOT / "results/results.json").write_text(json.dumps(R, indent=1, ensure_ascii=False), encoding="utf-8")
fig, ax = plt.subplots(figsize=(11, 5.5))
ax.bar(c.hits, c.M2, color=[v.ACCENT if x in (8, 10) else v.NEUTRAL for x in c.hits], width=.75)
for x, n in zip(c.hits, c.M2):
    ax.text(x, n + 3, n, ha="center")
top = c.M2.max() * 1.25
ax.set_ylim(0, top)
ax.axvline(g["mean_M2"], color=v.TEXT, ls="--", lw=1.2)
ax.text(g["mean_M2"] - .1, top * .9, f"mean {g['mean_M2']:.1f}", ha="right")
ax.text(10, c.M2[10] + top * .07, "Cashero,\nThe Royals", ha="center", fontsize=12)
ax.text(8, c.M2[8] + top * .07, "Heweliusz", ha="center", fontsize=12)
ax.set_xticks(range(11))
ax.set(xlabel=f"Hits out of 10 (M2); {g['n_0_entered_none']} of the {g['n_0']} titles at 0 entered no overseas market", ylabel="Titles (n=453)")
ax.set_yticks([])
ax.set_title(f"All three cards score above the mean of {g['mean_M2']:.1f} hits", fontsize=15)
fig.savefig(w.ROOT / "figures/analysis/rq2_hits_distribution.png")
print(c.to_string(), json.dumps(g, indent=1))
