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
        label(ax, position(value), y + .51, f"{value:+.2f}" if value else "0", 12, align="center")


def evaluation(metrics, diffs):
    row = diffs.loc["M3-M2"]
    n = int(row.n)
    m2, m0 = metrics.p10[["M2", "M0"]] * 10
    # Shorten the displayed two-decimal scores using the slide copy's convention.
    m2_title, m0_title = [
        Decimal(f"{hits:.2f}").quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        for hits in (m2, m0)
    ]
    fig, ax = canvas(4, f"{m2_title} of 10 correct, against {m0_title} from the base list")
    label(ax, .55, 1.81, f"Average hits per 10 recommended markets · {n} titles", 19, color=GREEN)
    for index, (model, name) in enumerate(
        (("random", "Random list"), ("M0", "M0  Base list"), ("M1", "M1  Comparison"), ("M2", "M2  Review list"),
         ("ceiling", "Best possible"))
    ):
        y = 2.25 + index * .75
        hits = metrics.loc[model, "p10"] * 10
        color = GREEN if model == "M2" else "#899d8a"
        label(ax, .55, y + .25, name, 16 if model == "M1" else 20, bold=model == "M2")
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
        label(ax, 13.58, y + .25, f"{hits:.2f}", 18 if model == "M1" else 24, bold=True)
    label(ax, .55, 6.02, "Not 10: many titles entered fewer than 10 overseas markets.", 12)
    gap = diffs.loc["M2-M0"]
    box(ax, .55, 6.27, 14.9, 1.00, INK)
    label(ax, .80, 6.81, f"M2 − M0: {gap['diff'] * 10:+.2f} hits   ·   95% interval [{gap.ci_lo * 10:.2f}, {gap.ci_hi * 10:.2f}]",
          23, bold=True, color="white")
    box(ax, .55, 7.47, 14.9, 1.18, PALE)
    low = 0 if abs(row.ci_lo) < 1e-12 else row.ci_lo * 10
    label(ax, .81, 7.82, f"M3 − M2: {row['diff'] * 10:+.2f} hits · 95% interval [{low:.2f}, {row.ci_hi * 10:.2f}]", 16)
    label(ax, .81, 8.23, "Interval includes 0; the pre-set rule keeps M2.", 13)
    interval(ax, row, 8.45, 14.99, 7.94, .10)
    save(fig, "r_10_hits_per_ten")


def complexity(metrics, diffs):
    sizes = read("model_complexity").set_index("model")
    left, right = sizes.loc["M3"], sizes.loc["ANN"]
    row = diffs.loc["ANN-M3"]
    if not (left.inputs == right.inputs
            and right.parameters * right.networks_averaged == right.parameters_total
            and all(math.isclose(sizes.loc[model, "hits_per_10"], metrics.loc[model, "p10"] * 10)
                    for model in ("M3", "ANN"))):
        raise ValueError("Complexity data do not match the saved model comparison")
    fig, ax = canvas(5, "Is more complexity worth it? Not confirmed")
    label(ax, .55, 1.77, f"Same {int(left.inputs)} inputs · {int(row.n)} evaluation titles", 19, color=GREEN)
    for x, name, detail, saved in (
        (.55, "M3  Logistic regression", f"{int(left.parameters)} fitted coefficients", left),
        (8.12, "ANN  Neural networks", f"{int(right.networks_averaged)} networks averaged × {int(right.parameters)} parameters each", right),
    ):
        box(ax, x, 2.20, 7.33, 1.51, PALE)
        label(ax, x + .25, 2.57, name, 21, bold=True)
        label(ax, x + .25, 3.16, detail, 17)
        label(ax, x + 7.08, 2.59, f"{saved.hits_per_10:.2f} hits", 19, bold=True, align="right")
    label(ax, .55, 4.35, "ANN − M3 · paired difference in hits per 10 markets", 21, bold=True)
    label(ax, .55, 4.86, f"{row['diff'] * 10:+.2f} hits  ·  95% interval [{row.ci_lo * 10:+.2f}, {row.ci_hi * 10:+.2f}]", 19)
    bound = math.ceil(max(abs(row.ci_lo), abs(row.ci_hi)) * 1000) / 100
    interval(ax, row, 2.17, 14.02, 5.72, bound, weight=5)
    synopsis = diffs.loc["M3-M3a"]
    label(ax, .55, 6.88, f"With vs without synopsis: {synopsis['diff'] * 10:+.2f} hits; interval includes zero.", 16)
    groups = read("rq3_groups")
    by_language = groups[(groups.split == "language") & (groups.comparison == "M2-M0")].set_index("group")
    us, other = by_language["diff"][["us_english", "other"]] * 10
    label(ax, .55, 7.35, f"Both groups: M2 vs M0 · US English {us:+.1f} hits; other titles {other:+.1f}. No between-group test.", 16)
    label(ax, .55, 8.19, "No added value confirmed, so we keep the list that is easier to explain.", 19, bold=True, color=GREEN)
    save(fig, "r_11_paired_model_complexity")


if __name__ == "__main__":
    market_walkthrough()
    rank_walkthrough()
    saved_metrics, saved_diffs = evaluation_data()
    evaluation(saved_metrics, saved_diffs)
    complexity(saved_metrics, saved_diffs)
