"""Render the study setup, descriptive evidence and closing decisions."""

import json
from textwrap import fill

from matplotlib import colormaps
from matplotlib.colors import to_hex
import pandas as pd

from lead_slides import (
    GOLD, GREEN, INK, PALE, RULE, OPENING_QUESTIONS, box, canvas, card_data, full_card,
    label, poster, read, save, style,
)
from model_slides import rank_data

SLIDE_COPY = style.ROOT / "team_guide/slide_copy.md"
TITLES = {
    int(fields[1].strip()): fields[3].strip()
    for line in SLIDE_COPY.read_text(encoding="utf-8").splitlines()
    if line.startswith("|") and (fields := line.split("|"))[1].strip().isdigit()
}


def setup():
    markets = read("market_names").market.nunique()
    review = int(read("lead_titles", ["ceiling_hits"]).ceiling_hits.item())
    fig, ax = canvas(1, TITLES[2])
    for x, color, value, caption in (
        (.55, PALE, markets, "Overseas candidate markets"), (8.55, GOLD, review, "Markets to review first"),
    ):
        box(ax, x, 2.07, 6.90, 2.21, color)
        label(ax, x + .30, 3.11, value, 51, bold=True, color=GREEN)
        label(ax, x + .30, 3.85, caption, 22, bold=True)
    label(ax, 8, 3.23, "→", 31, align="center", color=GREEN)
    label(ax, 8.55, 4.68, f"{review} is our assumption.", 17, bold=True)
    label(ax, .55, 5.63, "What we can use", 23, bold=True)
    label(ax, .55, 6.24, "Public country Top 10", 23)
    label(ax, .55, 6.81, "Entry = in a country's Top 10 within 8 weeks of release", 16, color=GREEN)
    label(ax, 8.55, 5.63, "What we cannot measure", 23, bold=True)
    label(ax, 8.55, 6.24, "Viewers, revenue or promotion", 22)
    label(ax, 8.55, 7.48, "The list sets an order to review,\nnot a go/no-go decision.", 16, color=GREEN)
    label(ax, .55, 8.33, "Industry example: Netflix Technology Blog (2020)", 12, color=GREEN)
    save(fig, "r_02_review_scope")


def timeline():
    stages = read("sample_timeline")
    if len(stages) != 5:
        raise ValueError("Unexpected timeline groups")
    lead = read("lead_titles", ["decision_date"]).iloc[0]
    fig, ax = canvas(1, TITLES[3])
    for index, (x, y, width, height, caption) in enumerate((
        (.55, 2.29, 3.44, 4.67, "History only"),
        (4.36, 2.29, 3.44, 2.10, "Validation training"),
        (8.17, 2.29, 3.44, 2.10, "Validation"),
        (4.36, 4.77, 7.25, 2.19, "Final training"),
        (11.98, 2.29, 3.44, 4.67, "Evaluation"),
    )):
        row = stages.iloc[index]
        box(ax, x, y, width, height, GOLD if index == 4 else PALE)
        label(ax, x + .21, y + .41, caption, 18, bold=True)
        label(ax, x + .21, y + 1.09, row.n_titles, 32, bold=True, color=GREEN)
        period = row["set"].split("released ")[1].replace("-", "–")
        label(ax, x + .21, y + 1.62, f"Titles released {period}", 16)
    label(ax, .55, 7.54, f"Tangerines decision date: {lead.decision_date}", 19, bold=True)
    label(ax, .55, 8.01, "Only titles whose 8-week window closed by the decision date are used.", 17, bold=True)
    label(ax, .55, 8.48, "Previously explored; not an independent evaluation", 17, color=GREEN)
    save(fig, "r_03_sample_timeline")


def language_regions():
    frame = read("eda_language_region")
    languages = {"ko":"Korean", "en":"English", "es":"Spanish", "ja":"Japanese", "hi":"Hindi",
                 "pt":"Portuguese", "it":"Italian", "tr":"Turkish", "pl":"Polish", "fr":"French", "de":"German"}
    regions = ["EAsia", "SAsia", "MENA", "Europe", "NorthAm", "LatAm", "SSA", "Oceania"]
    region_labels = ["East &\nSE Asia", "South\nAsia", "Middle East\n& N. Africa", "Europe",
                     "North\nAmerica", "Latin\nAmerica", "Sub-Saharan\nAfrica", "Oceania"]
    frame = frame.set_index(["language", "region"])
    fig, ax = canvas(2, TITLES[4])
    label(ax, .55, 1.63, "Overseas entry rates by title language and market region", 18, color=GREEN)
    start, step, row_step = 3.22, 1.52, .44
    for col, region in enumerate(region_labels):
        label(ax, start + col * step + .70, 2.36, region, 14, bold=True, align="center")
    for index, (code, name) in enumerate(languages.items()):
        y = 2.64 + index * row_step
        n = frame.loc[(code, regions[0]), "n_titles"]
        label(ax, .55, y + .25, f"{name}  ·  n={n}", 16, bold=index < 2)
        for col, region in enumerate(regions):
            row = frame.loc[(code, region)]
            x = start + col * step
            focus = index < 2 and col == 0
            shade = to_hex(colormaps["Greens"](min(.86, .10 + row.rate * .86)))
            box(ax, x, y, 1.43, .40, GOLD if focus else shade)
            label(ax, x + .715, y + .25, f"{row.rate:.0%}", 16, align="center", bold=focus,
                  color="white" if not focus and row.rate > .53 else INK)
    german_n = frame.loc[("de", regions[0]), "n_titles"]
    label(ax, .55, 7.72, f"Languages with few titles have wide intervals (e.g. German, n={german_n}).", 12)
    for x, code in ((.55, "ko"), (8.10, "en")):
        row = frame.loc[(code, regions[0])]
        box(ax, x, 8.00, 7.34, .61, GOLD)
        label(ax, x + .18, 8.36,
              f"{languages[code]} {row.rate:.0%}  ·  95% interval [{row.ci_lo:.0%}, {row.ci_hi:.0%}]",
              16, bold=True)
    save(fig, "r_04_language_region_heatmap")


def reach_contrast():
    pair = read("eda_contrast_pair")
    names = read("market_names").set_index("market")["name"]
    entries = read("eda_entry_counts")
    raw = json.loads((style.ROOT / "results/results.json").read_text(encoding="utf-8"))
    titles = raw["eda"]["contrast_pair"]["titles"]
    common = pair.loc[(pair.title_a == 1) & (pair.title_b == 1), "market"]
    totals = [int(pair[field].sum()) for field in ("title_a", "title_b")]
    if totals != [row["n_overseas"] for row in titles] or len(common) != 1:
        raise ValueError("The contrast pair and its saved summary disagree")
    fig, ax = canvas(2, TITLES[5])
    label(ax, .55, 1.68, "Deliberately selected extreme pair · Korean reality titles", 17, color=GREEN)
    for x, row, count in zip((.55, 8.15), titles, totals):
        box(ax, x, 2.17, 7.30, 3.43, PALE)
        asset = pd.Series({"name": row["name"], "poster_file": f"posters/{row['tmdb_id']}.jpg"})
        poster(ax, asset, x + .22, 2.35, 1.97, 3.04)
        name = row["name"].replace(": Survive", ":\nSurvive")
        label(ax, x + 2.48, 2.73, name, 21, bold=True, va="top")
        label(ax, x + 2.48, 4.61, count, 44, bold=True, color=GREEN)
        label(ax, x + 2.48, 5.13, "Overseas markets entered", 17)
    label(ax, .55, 6.02, f"Shared market: {names.loc[common.item()]}", 22, bold=True, color=GREEN)
    under_ten = entries.loc[entries.markets.isin(["0", "1-4", "5-9"]), "n"].sum() / entries.n.sum()
    label(ax, .55, 7.09, f"{under_ten:.0%} entered fewer than 10\noverseas markets", 20, bold=True, color=GREEN)
    ax.plot([5.95, 5.95, 9.72, 9.72], [6.64, 6.49, 6.49, 6.64], lw=1.5, color=GREEN)
    for index, row in enumerate(entries.itertuples()):
        x, height = 5.95 + index * 1.52, row.n / entries.n.max() * 1.22
        box(ax, x, 8.15 - height, .73, height, GREEN if index < 3 else "#869b87")
        label(ax, x + .365, 7.94 - height, row.n, 12, align="center")
        label(ax, x + .365, 8.45, row.markets.replace("-", "–"), 12, align="center")
    label(ax, .55, 8.42, "Posters: TMDB", 12, color=GREEN)
    label(ax, 10.1, 8.76, "Overseas markets entered (2022–23 titles)", 12, align="center")
    save(fig, "r_05_reach_contrast")


def synopsis_comparison():
    frame = read("rq1_poster_case")
    target = frame[frame.role == "target"].iloc[0]
    pairs = frame[frame.role == "comparable"]
    mask = pairs[pairs.name == "Mask Girl"].set_index("method")
    before, after = mask.loc["G", "rank"], mask.loc["G+T", "rank"]
    fig, ax = canvas(3, TITLES[6])
    label(ax, .55, 1.71, f"{target['name']} · same-period, after the fact", 20, color=GREEN)
    for x, method, name in ((.55, "G", "Genre only"), (8.17, "G+T", "Genre + synopsis")):
        box(ax, x, 2.17, 7.28, 4.84, PALE)
        label(ax, x + .22, 2.66, name, 22, bold=True)
        top = pairs[pairs.method == method].nsmallest(3, "rank")
        if len(top) != 3:
            raise ValueError("Missing ranked comparable poster")
        for index, (_, row) in enumerate(top.iterrows()):
            left = x + .23 + index * 2.40
            poster(ax, row, left, 3.03, 1.83, 2.73)
            label(ax, left, 5.93, fill(f"{row['rank']}. {row['name']}", 17), 16, bold=True, va="top")
    label(ax, .55, 7.67, f"Mask Girl: {before}th → {after}st", 27, bold=True, color=GREEN)
    label(ax, .55, 8.47, "Posters: TMDB", 12, color=GREEN)
    save(fig, "r_06_synopsis_comparison")


def association():
    frame = read("rq1_groups")
    frame = frame[frame.method == "G+T"]
    overall = frame[frame.group == "overall"].iloc[0]
    population = read("sample_timeline").loc[lambda d: d["set"].str.startswith("Final training"), "n_titles"].item()
    groups = frame[frame.group != "overall"]
    eligible = int(pd.to_numeric(groups.n_group).sum())
    group_labels = {"overall":"Overall", "en-US":"US English", "ko-KR":"Korean", "en-GB":"UK English",
                    "es-ES":"Spanish", "ja-JP":"Japanese", "hi-IN":"Hindi"}
    if groups.n.sum() != overall.n:
        raise ValueError("Group counts disagree with overall RQ1 count")
    fig, ax = canvas(3, TITLES[7])
    label(ax, .55, 1.70, f"All {population} → eligible groups {eligible} → analyzed {overall.n}", 19, color=GREEN)
    label(ax, 15.4, 1.70, f"Overall {overall['diff']:+.2f} [{overall.ci_lo:.2f}, {overall.ci_hi:.2f}]", 22,
          bold=True, align="right")
    lo, hi, start, end = -.05, .25, 4.55, 15.13

    def x(value):
        return start + (value - lo) / (hi - lo) * (end - start)

    ax.plot([x(0), x(0)], [2.25, 7.05], color=INK, lw=1.4)
    for index, row in enumerate(frame.itertuples()):
        y = 2.52 + index * .70
        label(ax, .55, y, f"{group_labels[row.group]}  ·  n={row.n}", 18, bold=index == 0)
        color = GREEN if index == 0 else "#78947f"
        ax.plot([x(row.ci_lo), x(row.ci_hi)], [y, y], color=color, lw=3)
        ax.plot(x(row.diff), y, marker="o", ms=10, color=color)
    for tick in (-.05, 0, .05, .10, .15, .20, .25):
        label(ax, x(tick), 7.32, f"{tick:.2f}", 12, align="center")
    label(ax, (start + end) / 2, 7.91, "Correlation difference: closest five minus the rest",
          17, align="center")
    label(ax, .55, 8.50, "Association, not prediction", 18, bold=True, color=GREEN)
    label(ax, 15.4, 8.50, "Conditional 95% intervals", 12, align="right", color=GREEN)
    save(fig, "r_07_rq1_association")


def cases():
    compare = read("case_compare").set_index("role")
    original = read("case_titles").set_index("role")
    lead = read("lead_titles").set_index("role")
    checks = pd.concat([original, lead])
    fields = ["tmdb_id", "hits_M0", "hits_M2", "ceiling_hits"]
    if not compare[fields].sort_index().equals(checks[fields].sort_index()):
        raise ValueError("Case comparison disagrees with the saved cards")
    fig, ax = canvas(6, TITLES[13])
    start, end, limit = 6.07, 14.90, int(compare.ceiling_hits.max())
    for tick in range(limit + 1):
        x = start + tick / limit * (end - start)
        ax.plot([x, x], [2.04, 7.27], color=RULE, lw=.8)
        label(ax, x, 7.55, tick, 12, align="center")
    for index, role in enumerate(("lead", "good", "weak", "talk_lead")):
        row = compare.loc[role]
        y = 2.65 + 1.33 * index + (.18 if role == "talk_lead" else 0)
        familiar = role == "talk_lead"
        poster(ax, row, .55, y - .48, .63, .95)
        label(ax, 1.44, y - .08, "Tangerines" if familiar else row["name"], 19, bold=True)
        label(ax, 1.44, y + .26, "Familiar lead, not rule-selected" if familiar else
              f"{original.loc[role, 'position']}% position", 14, color=GREEN)
        x0, x2 = [start + row[key] / limit * (end - start) for key in ("hits_M0", "hits_M2")]
        ax.plot([x0, x2], [y, y], color="#7f9681", lw=2, ls="--" if familiar else "-")
        for x, key, color in ((x0, "hits_M0", "#737970"), (x2, "hits_M2", GREEN)):
            ax.plot(x, y, marker="D" if familiar else "o", ms=12, color=color)
            label(ax, x, y - .22, row[key], 16, align="center", bold=True, color=color)
    label(ax, 6.07, 1.69, "●  M0 Base list", 16, color="#666d64")
    label(ax, 9.28, 1.69, "●  M2 Review list", 16, color=GREEN)
    label(ax, (start + end) / 2, 7.98, f"Hits out of {limit}", 17, align="center")
    counts = json.loads((style.ROOT / "results/results.json").read_text(encoding="utf-8"))
    label(ax, .55, 8.38, f"Picked from {original.pool_size.iloc[0]} non-US-English titles with posters that entered "
          f"10–60 markets; not representative of all {counts['rq2_eval']['n']}.", 12)
    label(ax, 15.41, 8.61, "Posters: TMDB", 12, align="right", color=GREEN)
    save(fig, "r_13_rule_selected_cases")


def action_plan():
    shortlist = rank_data().nsmallest(10, "rank_M1")  # the recommended model's list
    later = shortlist.loc[shortlist.name.isin(["Qatar", "Saudi Arabia"]), "name"].tolist()
    refs = read("lead_comparables").sort_values("rank")["name"].tolist()
    if later != ["Qatar"] or len(refs) != 3 or shortlist.iloc[0]["name"] != "Singapore":
        raise ValueError("Saved market list differs from the closing answers")
    answers = (
        f"{', '.join(shortlist.name.iloc[:3])}… ({len(shortlist)} markets)",
        f"{later[0]} (Middle East) is on the list",
        f"{', '.join(refs)} (reference only)",
        f"The {shortlist.iloc[0]['name']} team",
    )
    fig, ax = canvas(6, TITLES[14])
    for index, (question, answer) in enumerate(zip(OPENING_QUESTIONS, answers)):
        y = 1.64 + index * .64
        box(ax, .55, y, 14.9, .56, PALE if index % 2 == 0 else "#f0eee4")
        box(ax, .73, y + .10, .07, .36, GREEN)
        label(ax, .97, y + .31, question, 16, bold=True)
        label(ax, 7.42, y + .31, answer, 16, color=GREEN)
    steps = ("Build the\nM1 list", "Look at\nsimilar titles",
             "Check availability,\ndubbing and promotion\nwith the team", "Record\nand update")
    lead_hits = read("lead_titles", ["hits_M1"]).iloc[0]
    label(ax, .55, 4.39, "Our proposal; not tested.", 14, color=GREEN)
    label(ax, 15.45, 4.39, f"Answers above: the M1 list ({int(lead_hits.hits_M1)} of 10 hit). The M2 list shown earlier starts with Indonesia.",
          14, color=GREEN, align="right")
    for index, step in enumerate(steps):
        x = .55 + index * 3.79
        box(ax, x, 4.61, 3.51, 1.14, GOLD if index == 2 else PALE)
        label(ax, x + 1.755, 5.18, step, 16, align="center", bold=True, va="center")
        if index < len(steps) - 1:
            label(ax, x + 3.65, 5.18, "→", 16, align="center", color=GREEN)
    box(ax, .55, 5.99, 14.9, .95, INK)
    label(ax, .79, 6.17, "Start: M1 list · Extension: M2 (+ genre, episodes) ·\n"
          "On hold: comparables, synopsis embeddings, neural networks (gain not confirmed)",
          16, bold=True, color="white", va="top")
    label(ax, .55, 7.32, "Start with language, country and region history; add genre as an extension.", 18, bold=True)
    label(ax, .55, 7.77, "Gives an order, not a go/no-go decision.", 16, bold=True)
    label(ax, .55, 8.08, "Low demand and no availability both appear as 0.", 12, color=GREEN)
    label(ax, .55, 8.42, "Availability and promotion unobserved; the pre-set rule was applied to evaluation-period results, "
          "so performance may be slightly optimistic.", 12, color=GREEN)
    save(fig, "r_14_review_workflow")


if __name__ == "__main__":
    cases()
    action_plan()
    setup()
    timeline()
    language_regions()
    reach_contrast()
    synopsis_comparison()
    association()
    full_card(card_data("lead"), "r_A2_cashero_full_card")
    full_card(card_data("good"), "r_A3_the_royals_full_card")
    full_card(card_data("weak"), "r_A4_heweliusz_full_card")
