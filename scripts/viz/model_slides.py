"""Render the model walkthrough and saved evaluation figures."""

import json
import math
from decimal import Decimal, ROUND_HALF_UP
from matplotlib.patches import Rectangle

from lead_slides import GOLD, GREEN, INK, PALE, RULE, box, canvas, label, read, save, style

MODELS = ("M0", "M1", "M2", "M3")
MODEL_LABELS = ("Base list", "+ Language & country", "+ Genre", "+ Comparables")


def rank_data():
    columns = ["market", *(f"rank_{model}" for model in MODELS)]
    ranks = read("lead_ranks", columns).merge(read("market_names"), on="market", validate="one_to_one")
    if len(ranks) != len(read("lead_ranks", ["market"])):
        raise ValueError("A ranked market has no display name")
    return ranks


def market_walkthrough():
    ranks = rank_data().set_index("name")
    rank = ranks.loc["Indonesia"]
    market_count = len(ranks)
    evidence = read("lead_evidence", ["market", "base", "h_lang", "h_origin", "h_genre", "h_comp"])
    rates = evidence.set_index("market").loc[rank.market]
    fields = ("base", "h_lang", "h_origin", "h_genre", "h_comp")
    if [round(rates[f] * 100) for f in fields] != [17, 70, 67, 32, 72] or [
        rank[f"rank_{model}"] for model in MODELS[:3]
    ] != [86, 3, 1]:
        raise ValueError("Indonesia values disagree with slide copy")
    fig, ax = canvas(4, "One market, step by step: Indonesia for Tangerines")
    label(ax, .55, 1.83, "Historical entry rates · group rates shrunk toward the market average", 18, color=GREEN)
    groups = ((("Base rate", "base"),),
              (("Same language", "h_lang"), ("Shared production country", "h_origin")),
              (("Genre history", "h_genre"),), (("Comparable history", "h_comp"),))
    for index, (model, heading, group) in enumerate(zip(MODELS, MODEL_LABELS, groups)):
        x = .55 + 3.79 * index
        box(ax, x, 2.36, 3.52, 4.54, PALE if index < 3 else "#efede4")
        label(ax, x + .23, 2.79, model, 23, bold=True, color=GREEN)
        label(ax, x + .23, 3.24, heading, 17, bold=True)
        for item, (metric, field) in enumerate(group):
            y = 3.86 + 1.28 * item
            label(ax, x + .23, y, metric, 16)
            label(ax, x + .23, y + .56, f"{rates[field]:.0%}", 32, bold=True)
        if index < 3:
            label(ax, x + .23, 6.62, f"Rank {rank[f'rank_{model}']}", 24, bold=True, color=GREEN)
        else:
            label(ax, x + .23, 6.62, "Reference only", 18, bold=True, color=GREEN)
        if index in (0, 1):
            label(ax, x + 3.655, 6.62, "→", 17, align="center", color=GREEN)
    label(ax, .55, 7.23, f"Rank compares all {market_count} overseas markets; no single rate decides it.", 16)
    label(ax, .55, 7.57, "Selected inputs shown. M1 also uses region and main language; M2 also episodes.", 16)
    start, end, axis_y = .80, 15.12, 8.25
    ax.plot([start, end], [axis_y, axis_y], lw=1.5, color=INK)
    for model, (text_x, text_y) in zip(MODELS, ((13.72, 8.72), (2.55, 8.72), (.78, 8.72))):
        position = rank[f"rank_{model}"]
        x = start + (end - start) * (position - 1) / (market_count - 1)
        ax.plot([x, text_x], [axis_y, text_y - .22], lw=1, color=GREEN)
        ax.plot(x, axis_y, marker="o", ms=8, color=GREEN)
        label(ax, text_x, text_y, f"{model} · {position}", 12, bold=True, color=GREEN)
    label(ax, end, 8.05, str(market_count), 12, align="right")
    save(fig, "r_08_tangerines_indonesia")


def rank_walkthrough():
    ranks = rank_data()
    top = [ranks.nsmallest(10, f"rank_{model}") for model in MODELS]
    sets = [set(frame.market) for frame in top]
    changes = [len(new - old) for old, new in zip(sets, sets[1:])]
    if changes != [10, 1, 0]:
        raise ValueError(f"Unexpected top-ten replacements: {changes}")
    fig, ax = canvas(4, "How the top 10 changes as information is added")
    xs = [.99, 4.84, 8.69, 12.54]
    y_start, step, width = 2.45, .50, 2.91
    for index, (frame, x, model, heading) in enumerate(zip(top, xs, MODELS, MODEL_LABELS)):
        if index == 1:
            label(ax, x, 1.70, model, 17, bold=True)
            label(ax, x, 2.04, heading, 17, bold=True)
        else:
            label(ax, x, 1.87, f"{model}  {heading}", 17, bold=True)
        if index == 3:
            label(ax, x, 2.19, "Reference only", 12, color=GREEN)
        if index < 3:
            for market in sets[index] & sets[index + 1]:
                row = ranks.loc[ranks.market == market].iloc[0]
                y1 = y_start + (row[f"rank_{model}"] - 1) * step + .22
                y2 = y_start + (row[f"rank_{MODELS[index + 1]}"] - 1) * step + .22
                ax.plot([x + width, xs[index + 1]], [y1, y2], color="#728f7a", lw=1.35)
        for item, row in enumerate(frame.itertuples()):
            y = y_start + item * step
            departing = index == 1 and row.market not in sets[2]
            arriving = index == 2 and row.market not in sets[1]
            changed = departing or arriving
            box(ax, x, y, width, .44, GOLD if row.name == "Indonesia" or changed else PALE)
            name = f"{row.name} · {'out' if departing else 'in'}" if changed else row.name
            label(ax, x + .13, y + .22, name, 16, bold=changed)
            if index == 0:
                label(ax, .81, y + .22, item + 1, 16, align="right")
    for index, count in enumerate(changes):
        x = (xs[index] + width + xs[index + 1]) / 2
        label(ax, x, 7.80, f"{count} replaced", 16, align="center", bold=True, color=GREEN)
    save(fig, "r_09_tangerines_rank_changes")


def evaluation_data():
    metrics = read("rq2_metrics").set_index("model")
    diffs = read("rq2_diffs").set_index("comparison")
    outcome = json.loads((style.ROOT / "results/results.json").read_text(encoding="utf-8"))["rq2_eval"]
    for row in outcome["metrics"]:
        if any(not math.isclose(metrics.loc[row["model"], key], row[key], abs_tol=1e-12)
               for key in ("p10", "n")):
            raise ValueError(f"Metric mismatch: {row['model']}")
    for name, row in outcome["diffs"].items():
        if any(not math.isclose(diffs.loc[name, key], row[key], abs_tol=1e-12)
               for key in ("diff", "ci_lo", "ci_hi", "n")):
            raise ValueError(f"Difference mismatch: {name}")
    return metrics, diffs


def interval(ax, row, x0, x1, y, bound, *, weight=3):
    """Draw a paired interval in hits per ten on a symmetric scale."""
    def position(value):
        return x0 + (value + bound) / (2 * bound) * (x1 - x0)

    zero = position(0)
    ax.plot([x0, x1], [y, y], color=RULE, lw=1.2)
    ax.plot([zero, zero], [y - .33, y + .30], color=INK, lw=1.4)
    ax.plot([position(row.ci_lo * 10), position(row.ci_hi * 10)], [y, y],
            lw=weight, color=GREEN, solid_capstyle="round")
    ax.plot(position(row["diff"] * 10), y, marker="o", ms=10, color=GREEN)
    for value in (-bound, 0, bound):
        label(ax, position(value), y + .51, f"{value * 10:+.1f}%p" if value else "0", 12, align="center")


def evaluation(metrics, diffs):
    row = diffs.loc["M3-M2"]
    n = int(row.n)
    m2, m0 = metrics.p10[["M2", "M0"]] * 10
    # Shorten the displayed two-decimal scores using the slide copy's convention.
    m2_title, m0_title = [
        Decimal(f"{hits:.2f}").quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        for hits in (m2, m0)
    ]
    fig, ax = canvas(4, f"Precision@10 {m2 * 10:.1f}%, against {m0 * 10:.1f}% from the base list")
    label(ax, .55, 1.81, f"Precision@10 = share of the 10 recommended markets that reached Top 10 · {n} titles", 17, color=GREEN)
    label(ax, 15.45, 6.02, "M0 order is shared within a quarter, before exclusions and tie-breaking.",
          12, color=GREEN, align="right")
    for index, (model, name) in enumerate(
        (("random", "Random list"), ("M0", "M0  Base list"), ("M1", "M1  + Language & country"), ("M2", "M2  + Genre"),
         ("ceiling", "Best possible"))
    ):
        y = 2.25 + index * .75
        hits = metrics.loc[model, "p10"] * 10
        color = GREEN if model == "M2" else "#899d8a"
        label(ax, .55, y + (.11 if model == "M0" else .25), name,
              16 if model in ("M1", "M2") else 20, bold=model == "M2")
        if model == "M0":
            label(ax, .55, y + .40, "· same order for every title", 14)
        for slot in range(10):
            x = 4.29 + slot * .87
            filled = min(1, max(0, hits - slot))
            if model == "ceiling":
                ax.add_patch(Rectangle((x, y), .74, .46, fill=False, edgecolor=RULE, lw=1))
                if filled:
                    ax.add_patch(Rectangle((x, y), .74 * filled, .46, fill=False,
                                           edgecolor=GREEN, lw=1.7, ls="--"))
            else:
                height = .12 if model == "M1" else .46
                offset = (.46 - height) / 2
                box(ax, x, y + offset, .74, height, "#e1e5db")
                if filled:
                    box(ax, x, y + offset, .74 * filled, height, color)
        label(ax, 14.05, y + .25, f"{hits * 10:.1f}%", 17 if model == "M1" else 21, bold=True, align="right")
        label(ax, 15.45, y + .25, f"{hits:.2f} of 10", 12, color=style.MUTED, align="right")
    label(ax, .55, 6.02, "Best possible is not 100%: many titles entered fewer than 10 overseas markets.", 12)
    gap = diffs.loc["M2-M0"]
    box(ax, .55, 6.27, 14.9, 1.00, INK)
    tests = json.loads((style.ROOT / "results/results.json").read_text(encoding="utf-8"))["supplementary_pvalues"]["comparisons"]
    label(ax, .80, 6.81, f"M2 − M0: {gap['diff'] * 100:+.1f}%p   ·   p < 0.001   ·   95% interval [{gap.ci_lo * 100:.1f}, {gap.ci_hi * 100:.1f}]%p",
          21, bold=True, color="white")
    assert tests["M2-M0"]["p_t"] < .001
    box(ax, .55, 7.47, 14.9, 1.18, PALE)
    low = 0 if abs(row.ci_lo) < 1e-12 else row.ci_lo * 10
    label(ax, .81, 7.75, f"M3 − M2: {row['diff'] * 100:+.1f}%p · p = {tests['M3-M2']['p_t']:.3f} · 95% interval [{low * 10:.1f}, {row.ci_hi * 100:.1f}]%p", 16)
    label(ax, .81, 8.19, "Pre-set check for comparables: M3 only if M3 − M2 has interval > 0 and ≥ 1%p.\nNot met → added value of comparables not confirmed; M2 stays.", 13)
    interval(ax, row, 8.45, 14.99, 7.94, .10)
    save(fig, "r_10_hits_per_ten")


def complexity(metrics, diffs):
    """Slide 11: per model, information added -> Precision@10 -> gain over the previous step (%p) -> p-value and
    95% interval -> 1%p threshold -> model size -> suggested use. p-values: results.json supplementary_pvalues
    (paired t-test, scripts/s9_pvalues.py); intervals: paired title bootstrap (rq2_eval.diffs, exploratory_post_hoc)."""
    sizes = read("model_complexity").set_index("model")
    saved = json.loads((style.ROOT / "results/results.json").read_text(encoding="utf-8"))
    for item in saved["model_complexity"]:
        if any(sizes.loc[item["model"], key] != value for key, value in item.items() if key != "model"):
            raise ValueError(f"Model complexity mismatch: {item['model']}")
    tests = saved["supplementary_pvalues"]["comparisons"]
    post_hoc = saved["exploratory_post_hoc"]["M3a-M2"]
    p10 = metrics.p10 * 100
    rows = (  # (model, comparison, information added, size source, suggested use)
        ("M0", None, "Market averages only", "M0", "Not used"),
        ("M1", "M1-M0", "+ language, country,\n   region history", "M1", "Start here"),
        ("M2", "M2-M1", "+ genre, episodes", "M2", "Extension option"),
        ("M3", "M3-M2", "+ comparables\n   (synopsis embeddings)", "M3", "On hold"),
        ("ANN", "ANN-M3", "+ neural network\n   (same inputs as M3)", "ANN", "On hold"),
        ("M3a", "M3a-M2", "+ comparables found by\n   language and genre", "M3", "Re-test later"),
    )
    fig, ax = canvas(5, "Most of the gain comes early; more complexity not confirmed")
    label(ax, .55, 1.62, f"Same logistic regression, one block of information at a time · "
          f"paired on the same {int(metrics.loc['M2', 'n'])} titles", 15, color=GREEN)
    edges = (.55, 1.75, 4.70, 6.10, 7.55, 10.05, 11.40, 12.95, 15.45)
    heads = ("Model", "Information added", "Precision\n@10", "Gain vs\nprevious",
             "p-value\n[95% interval]", "Gain\n≥ 1%p?", "Estimated\nparameters", "Suggested use")
    box(ax, .55, 1.92, 14.90, .70, INK)
    for index, head in enumerate(heads):
        left, right = edges[index], edges[index + 1]
        x, align = ((left + .12, "left") if index in (0, 1, 7) else ((left + right) / 2, "center"))
        label(ax, x, 2.27, head, 12, bold=True, color="white", align=align, va="center")
    top, height = 2.70, .60
    centre = lambda i: (edges[i] + edges[i + 1]) / 2
    for index, (model, key, info, size_of, advice) in enumerate(rows):
        extra = model == "M3a"
        y = top + index * height + (.24 if extra else 0)
        fill = GOLD if model == "M1" else (PALE if index % 2 == 0 else "#f0eee4")
        box(ax, .55, y, 14.90, height - .06, fill)
        if extra:
            box(ax, .55, y, .07, height - .06, style.MUTED)
        middle = y + (height - .06) / 2
        label(ax, .67, middle, model, 16, bold=True, va="center")
        label(ax, 1.87, middle, info, 12.5, va="center")
        label(ax, centre(2), middle, f"{p10[model]:.1f}%", 16, bold=True, align="center", va="center")
        label(ax, centre(6), middle, f"{int(sizes.loc[size_of, 'parameters_total']):,}", 14, align="center", va="center")
        label(ax, edges[7] + .12, middle, advice, 14, bold=model in ("M1", "M2"),
              color=GREEN if model in ("M1", "M2") else INK, va="center")
        if key is None:
            label(ax, centre(3), middle, "baseline", 12, color=style.MUTED, align="center", va="center")
            continue
        row = post_hoc if extra else diffs.loc[key]
        test = tests[key]
        if not math.isclose(test["diff"], row["diff"], abs_tol=1e-12):
            raise ValueError(f"p-value table disagrees with the saved difference: {key}")
        if (test["p_t"] < .05) != (row["ci_lo"] > 0 or row["ci_hi"] < 0):
            raise ValueError(f"p-value and interval disagree: {key}")
        meaningful = row["diff"] >= .01
        label(ax, centre(3), middle, f"{row['diff'] * 100:+.1f}%p", 15, bold=True, align="center", va="center")
        p_text = "p < 0.001" if test["p_t"] < .001 else f"p = {test['p_t']:.3f}"
        low = 0 if abs(row["ci_lo"]) < 5e-4 else row["ci_lo"] * 100
        label(ax, centre(4), middle - .12, p_text, 13.5, bold=test["p_t"] < .05, align="center", va="center")
        label(ax, centre(4), middle + .15, f"[{low:+.1f}, {row['ci_hi'] * 100:+.1f}]", 11.5,
              color=style.MUTED, align="center", va="center")
        label(ax, centre(5), middle, "Yes" if meaningful else "No", 15, bold=meaningful,
              color=GREEN if meaningful else style.MUTED, align="center", va="center")
    label(ax, .55, top + 5 * height + .10, "Post hoc · chosen after the results were seen, so not confirmed", 11.5,
          color=style.MUTED, va="center")
    note_y = top + 6 * height + .42
    label(ax, .55, note_y, "Gain: paired difference from the previous step (M3a: from M2). p-value: two-sided paired t-test per title; "
          "interval: paired title bootstrap. No correction for multiple comparisons.", 11.5)
    label(ax, .55, note_y + .31, "Significant is not the same as meaningful: M2 → M3a has p < 0.05 but adds only 0.5%p. "
          "The pre-set comparables check is on slide 10.", 11.5)
    box(ax, .55, note_y + .52, 14.90, .86, INK)
    label(ax, .80, note_y + .95, f"Language, country and region history give most of the gain ({diffs.loc['M1-M0', 'diff'] * 100:+.1f}%p). "
          "Later steps add under 1%p\nwhile needing more information and parameters → start with M1; keep M2 as an extension.",
          15.5, bold=True, color="white", va="center")
    label(ax, .55, note_y + 1.68, "A post hoc business suggestion weighing Precision@10, gains, p-values, intervals, the 1%p threshold and model size. "
          "Costs were not measured: not shown to be cost-optimal.", 11.5, color=GREEN)
    groups = read("rq3_groups")
    by_language = groups[(groups.split == "language") & (groups.comparison == "M2-M0")].set_index("group")
    us, other = by_language["diff"][["us_english", "other"]] * 10
    label(ax, .55, note_y + 2.00, f"Both groups: M2 vs M0 · US English {us:+.1f} hits; other titles {other:+.1f}. No between-group test.", 11.5)
    save(fig, "r_11_paired_model_complexity")


if __name__ == "__main__":
    market_walkthrough()
    rank_walkthrough()
    saved_metrics, saved_diffs = evaluation_data()
    evaluation(saved_metrics, saved_diffs)
    complexity(saved_metrics, saved_diffs)
