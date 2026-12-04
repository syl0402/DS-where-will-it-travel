"""Stage 4 analysis figures from figures/data only."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import viz_style as v
import wt_core as w

v.apply_style()
AN = w.ROOT / "figures/analysis"
M, D = pd.read_csv(v.DATA / "rq2_metrics.csv").set_index("model"), pd.read_csv(v.DATA / "rq2_diffs.csv").set_index("comparison")
# 1. hits out of 10
o = ["random", "M0", "M1", "M2", "M3", "M3a", "ANN"]
fig, ax = plt.subplots(figsize=(11, 5.5))
h = M.p10[o] * 10
ax.bar(o, h, color=[v.NEUTRAL, v.NEUTRAL, v.SUPPORT, v.ACCENT, v.SUPPORT, v.NEUTRAL, v.NEUTRAL], width=.65)
q = [x for x in o if x != "random"]
ax.errorbar(q, M.p10[q] * 10, yerr=[(M.p10 - M.ci_lo)[q] * 10, (M.ci_hi - M.p10)[q] * 10], fmt="none", ecolor=v.TEXT, capsize=4, lw=1)
for i, x in enumerate(h):
    ax.text(i, .25, f"{x:.2f}", ha="center", color="white", fontweight="bold")
c = M.p10["ceiling"] * 10
ax.axhline(c, color=v.TEXT, ls="--", lw=1.2)
ax.text(6.45, c + .08, f"ceiling {c:.2f}", ha="right")
ax.set_ylim(0, 8)
ax.set_ylabel("Hits per 10 recommended markets")
ax.set_title(f"M1 adds {D.loc['M1-M0', 'diff'] * 10:.1f} hits over M0; M3 adds {D.loc['M3-M2', 'diff'] * 10:.2f} over M2 (n=453)", fontsize=15)
fig.savefig(AN / "rq2_hits.png")
# 2. differences
o = ["M3-M2", "M1-M0", "M2-M1", "M3-M3a", "ANN-M3", "M2-M0", "M3-M0"]
fig, axs = plt.subplots(1, 2, figsize=(13, 4.8), gridspec_kw=dict(width_ratios=[1, 1.4]))
for ax, keys in ((axs[0], ["M1-M0", "M2-M0", "M3-M0"]), (axs[1], ["M3-M2", "M2-M1", "M3-M3a", "ANN-M3"])):
    for i, k in enumerate(keys):
        r, col = D.loc[k], v.ACCENT if k == "M3-M2" else v.SUPPORT
        ax.hlines(i, r.ci_lo * 100, r.ci_hi * 100, color=col, lw=2.5)
        ax.plot(r["diff"] * 100, i, "o", color=col, ms=10)
        ax.text(r.ci_hi * 100, i - .18, f"{r['diff'] * 100:+.1f} [{r.ci_lo * 100 + 0:.1f}, {r.ci_hi * 100:.1f}]".replace("[-0.0,", "[0.0,"), ha="right", fontsize=12)
    ax.set_yticks(range(len(keys)), [k + (" (main)" if k == "M3-M2" else "") for k in keys])
    ax.invert_yaxis()
    ax.axvline(0, color=v.MUTED, lw=1)
    ax.set_xlabel("P@10 difference (%p)")
axs[1].axvline(1, color=v.MUTED, lw=1, ls=":")
axs[1].text(1.02, 3.4, "1%p", color=v.MUTED, fontsize=11)
axs[0].set_xlim(-1, 24)
axs[1].set_xlim(-1, 1.8)
fig.suptitle("Large gap to M0, small gaps after that (scales differ)", x=.1, ha="left", fontweight="bold")
fig.savefig(AN / "rq2_diffs.png")
# 3. lead title: market order M0 -> M3 (required model-explanation figure)
R, T = pd.read_csv(v.DATA / "case_ranks.csv", keep_default_na=False), pd.read_csv(v.DATA / "case_titles.csv").set_index("role").loc["lead"]
R = R[R.role == "lead"]
ms = ["M0", "M1", "M2", "M3"]
fig, ax = plt.subplots(figsize=(10, 7))
# slide 9 hides outcomes; they are shown on slide 12
for j, m in enumerate(ms):
    for r in R[R[f"rank_{m}"] <= 10].itertuples():
        k = getattr(r, f"rank_{m}")
        ax.add_patch(plt.Rectangle((j - .3, k - .4), .6, .8, color=v.SUPPORT if m != "M3" else v.NEUTRAL, lw=0))
        ax.text(j, k, r.market, ha="center", va="center", color="white", fontweight="bold")
        if j < 3 and (n := getattr(r, f"rank_{ms[j + 1]}")) <= 10:
            ax.plot([j + .3, j + .7], [k, n], color=v.NEUTRAL, lw=1)
ax.set(xlim=(-.5, 3.5), ylim=(10.6, .3))
ax.set_xticks(range(4), [m + ("\n(reference)" if m == "M3" else "") for m in ms])
ax.set_yticks(range(1, 11))
ax.tick_params(length=0)
ax.set_title(f"{T['name']}: 10, then 1, then 0 of the top-10 markets change\n(order still moves: Thailand goes from 6th to 1st, M1 to M2)", fontsize=14)
m = {x: set(R[R[f'rank_{x}'] <= 10].market) for x in ms}
assert [10 - len(m[a] & m[b]) for a, b in zip(ms, ms[1:])] == [10, 1, 0]
th = R.set_index("market").loc["TH"]
assert (th.rank_M1, th.rank_M2) == (6, 1)
print("sets M1/M2/M3", len(m["M1"] & m["M2"]), len(m["M2"] & m["M3"]))
fig.savefig(AN / "case_lead_ranks.png")
# 4. RQ3
G = pd.read_csv(v.DATA / "rq3_groups.csv")
G = G[G.comparison == "M2-M0"]
fig, ax = plt.subplots(figsize=(10, 4.5))
for i, r in enumerate(G.itertuples()):
    ax.hlines(i, r.ci_lo * 10, r.ci_hi * 10, color=v.ACCENT, lw=2.5)
    ax.plot(r.diff * 10, i, "o", color=v.ACCENT, ms=10)
ax.set_yticks(range(4), [f"{dict(us_english='US English', other='Other titles', near='Close comparables', far='Distant comparables')[g]} (n={n})" for g, n in zip(G.group, G.n)])
ax.invert_yaxis()
ax.axvline(0, color=v.MUTED, lw=1)
ax.set_xlim(-.1, 2.7)
ax.set_xlabel("Extra hits per 10 markets, M2 minus M0 (95% interval)\n103 of 104 'distant' titles are not US English: the two splits overlap")
ax.set_title("M2 beats the base list in every group", fontsize=15)
fig.savefig(AN / "rq3_groups.png")
