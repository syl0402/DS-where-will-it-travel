"""Appendix figure: training vs validation loss of the chosen ANN."""
import json

import matplotlib.pyplot as plt
import pandas as pd

import viz_style as v
import wt_core as w

v.apply_style()
R = json.loads((w.ROOT / "results/results.json").read_text(encoding="utf-8"))["rq2_selection"]
D = pd.read_csv(v.DATA / "ann_curves.csv")
D = D[(D.nodes == R["ann"]["nodes"]) & (D.alpha == R["ann"]["alpha"])]
fig, ax = plt.subplots(figsize=(9, 5))
for c, col, lab in [("train_loss", v.SUPPORT, "Training (2022, 253 titles)"), ("valid_loss", v.ACCENT, "Validation (2023, 203 titles)")]:
    g = D.groupby("epoch")[c]
    ax.fill_between(g.mean().index, g.min(), g.max(), color=col, alpha=.15, lw=0)
    ax.plot(g.mean(), color=col, lw=2, label=lab)
ax.set(xlabel="Epoch (fixed at 30; band = range over 5 seeds)", ylabel="Log loss")
ax.legend(frameon=False)
ax.set_title(f"Validation loss levels off near {R['ann_curve']['epoch30']['valid_loss']:.2f} while training loss keeps falling", fontsize=13)
fig.savefig(w.ROOT / "figures/analysis/ann_curve.png")
