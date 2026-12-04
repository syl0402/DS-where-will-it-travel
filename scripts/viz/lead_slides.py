"""Render the prerelease opener and the retrospective lead card."""

import json
from pathlib import Path
import re
import sys
from textwrap import fill

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import pandas as pd

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import viz_style as style

style.apply_style()
plt.rcParams["savefig.bbox"] = None
PAPER, INK, GREEN = "#f8f6ef", "#20312a", "#32664f"
PALE, RULE, GOLD = "#e8eee5", "#d5d9cb", "#f6dda1"
META = ["name", "overview", "poster_file", "episodes", "genres", "lang", "origin"]
QUESTIONS = (
    "Which markets first?", "Which past patterns help?", "Do similar titles help?",
    "Which information works?", "Is more complexity worth it?", "How to use the list?",
)
REGIONS = {"EAsia": "East & Southeast Asia", "MENA": "Middle East & N. Africa"}
OPENING_QUESTIONS = (
    "Which markets should we look at first?",
    "Are there markets beyond nearby countries?",
    "Which past titles should we refer to?",
    "Which regional team should we contact first?",
)


def read(name, columns=None):
    return pd.read_csv(style.DATA / f"{name}.csv", usecols=columns, keep_default_na=False)


def canvas(question, title):
    fig = plt.figure(figsize=(16, 9), facecolor=PAPER)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 16), ylim=(9, 0))
    ax.set_axis_off()
    box(ax, 0, 0, 16, .62, INK)
    label(ax, .52, .31, "WHERE WILL IT TRAVEL?", 12, color="white", bold=True)
    x = 9.10
    for number, question_text in enumerate(QUESTIONS, 1):
        if number == question:
            box(ax, x, .12, 3.42, .38, GOLD)
            label(ax, x + .13, .31, f"Q{number}  {question_text}", 12, color=INK, bold=True)
            x += 3.55
        else:
            label(ax, x + .24, .31, f"Q{number}", 12, align="center", color="#d9e4db")
            x += .56
    label(ax, .52, .92, title, 30, bold=True, va="top")
    return fig, ax


def box(ax, x, y, width, height, color):
    ax.add_patch(Rectangle((x, y), width, height, color=color, linewidth=0))


def label(ax, x, y, text, size, *, bold=False, color=INK, align="left", va="baseline"):
    if va == "baseline":
        y += .065
    text = re.sub(r"(?<![\w/])-(?=\d)", "−", str(text))
    ax.text(x, y, text, fontsize=size, color=color, ha=align, va=va,
            weight="bold" if bold else "normal", linespacing=1.18)


def poster(ax, row, x, y, width, height):
    path = style.ROOT / "figures" / row.poster_file
    if path.is_file():
        image = plt.imread(path)
        image_width = min(width, height * image.shape[1] / image.shape[0])
        image_height = image_width * image.shape[0] / image.shape[1]
        ax.imshow(image, extent=(x, x + image_width, y + image_height, y),
                  aspect="auto", interpolation="antialiased", zorder=2)
    else:
        box(ax, x, y, width, height, PALE)
        label(ax, x + width / 2, y + height / 2, fill(row["name"], 13), 12, align="center")


def save(fig, stem):
    for ext in ("png", "svg"):
        fig.savefig(style.FIG / f"{stem}.{ext}", bbox_inches=None, dpi=180)
    plt.close(fig)


def opener():
    # Intentionally exclude every outcome column from the opener's input.
    row = read("lead_titles", META).iloc[0]
    fig, ax = canvas(1, f"Which markets should we look at first for\n{row['name']}?")
    poster(ax, row, .55, 2.18, 4.05, 6.08)
    label(ax, .55, 8.53, "Poster: TMDB", 12, color=GREEN)
    label(ax, 5.1, 2.48, "Assume it is not released yet.", 20, color=GREEN, bold=True)
    synopsis = row.overview.split(" — ")[0].rstrip(".") + "."
    label(ax, 5.1, 3.02, fill(synopsis, 76), 18, va="top")
    for number, question in enumerate(OPENING_QUESTIONS, 1):
        y = 4.25 + (number - 1) * .93
        box(ax, 5.1, y, 10.33, .74, PALE if number % 2 else "#f0eee4")
        box(ax, 5.36, y + .16, .075, .42, GREEN)
        label(ax, 6.08, y + .37, question, 22, bold=True)
    save(fig, "r_01_tangerines_prerelease")


def card_data(case=None):
    prefix = "lead" if case is None else "case"
    rows = read(f"{prefix}_titles")
    row = rows.iloc[0] if case is None else rows.set_index("role", drop=False).loc[case]
    results = json.loads((style.ROOT / "results/results.json").read_text(encoding="utf-8"))
    model = row.display_model
    if results["rq2_eval"]["adopted"] != model:
        raise ValueError("Lead card and evaluation disagree on the adopted rule")
    ranks = read(f"{prefix}_ranks")
    ranks = ranks[ranks.tmdb_id == row.tmdb_id]
    shortlist = ranks[ranks[f"rank_{model}"] <= row.ceiling_hits].sort_values(f"rank_{model}")
    evidence = read(f"{prefix}_evidence")
    names = read("market_names")
    markets = shortlist.merge(evidence, on=["market", "tmdb_id", "role", "region"],
                              validate="one_to_one").merge(names, on=["market", "region"], validate="many_to_one")
    comparables = read(f"{prefix}_comparables")
    comparables = comparables[comparables.target_tmdb_id == row.tmdb_id].sort_values("rank").reset_index(drop=True)
    dist = read("rq2_hits_distribution")
    counts = results["hits_distribution"]
    metric = next(item for item in results["rq2_eval"]["metrics"] if item["model"] == model)
    if not (len(markets) == row.ceiling_hits
            and markets.display_rank.tolist() == shortlist[f"rank_{model}"].tolist()
            and markets.entered.sum() == row[f"hits_{model}"]
            and ranks.loc[ranks.rank_M0 <= row.ceiling_hits, "entered"].sum() == row.hits_M0
            and ranks.entered.sum() == row.n_overseas
            and len(comparables) == 3 and comparables.target_tmdb_id.eq(row.tmdb_id).all()
            and dist[model].sum() == results["rq2_eval"]["n"]
            and metric["n"] == dist[model].sum()
            and abs(10 * metric["p10"] - counts["mean_M2"]) < 1e-9
            and dist.loc[dist.hits == row.ceiling_hits, model].item() == counts["n_10"]
            and dist.loc[dist.hits == 0, model].item() == counts["n_0"]
            and abs((dist.hits * dist[model]).sum() / dist[model].sum() - counts["mean_M2"]) < 1e-9):
        raise ValueError("Lead card or distribution does not match saved outcomes")
    return row, markets, comparables, dist, counts, metric


def full_card(data, stem="r_A1_tangerines_full_card"):
    row, markets, comparables, dist, counts, metric = data
    model, total = row.display_model, row.ceiling_hits
    familiar = row.role == "talk_lead"
    title = "What the manager receives: the Tangerines card" if familiar else row["name"]
    selection = ("Chosen for familiarity; an illustration, not evidence" if familiar else
                 f"Selected by rule: {row.position}% position of {row.pool_size} titles")
    fig, ax = canvas(6, title)
    label(ax, .52, 1.60, selection, 15,
          bold=True, color=GREEN)
    poster(ax, row, .52, 1.92, 2.48, 3.61)
    label(ax, .52, 5.66, "Posters: TMDB", 9, color=GREEN)
    language = {"ko": "Korean", "hi": "Hindi", "pl": "Polish"}[row.lang]
    country = {"KR": "South Korea", "IN": "India", "PL": "Poland"}[row.origin]
    label(ax, .52, 5.89, f"{language} · {country}", 10.5)
    label(ax, .52, 6.11, row.genres.replace("|", " / "), 10.5)
    label(ax, .52, 6.31, f"{row.episodes} episodes", 10.5)
    label(ax, .52, 6.43, fill(row.overview.split(" — ")[0].rstrip(".") + ".", 35), 9, va="top")

    label(ax, 3.24, 2.02, f"Markets to review first · {model} ranking", 17, bold=True)
    label(ax, 3.24, 2.30, "Historical entry rates, shrunk toward the market average", 11, color=GREEN)
    label(ax, 7.02, 2.50, "Used by M2", 9, bold=True, color=GREEN)
    label(ax, 9.65, 2.50, "Reference only", 9, bold=True, color=GREEN)
    cols = [(3.46, model), (5.99, "M0"), (6.6, "Hit"), (7.13, "Base"), (7.81, "Lang."),
            (8.48, "Origin"), (9.16, "Genre"), (9.85, "Comp.*"), (10.55, "M3*")]
    box(ax, 3.23, 2.57, 7.58, .32, INK)
    box(ax, 9.53, 2.57, 1.28, .32, "#666b59")
    for x, title in cols:
        label(ax, x, 2.73, title, 9.3, bold=True, color="white", align="center")
    label(ax, 3.80, 2.73, "Market / region", 9.3, bold=True, color="white")
    for index, market in enumerate(markets.itertuples()):
        y = 2.91 + index * .31
        box(ax, 3.23, y, 7.58, .29, PALE if index % 2 == 0 else "#f1efe5")
        label(ax, 3.46, y + .145, market.display_rank, 10, bold=True, align="center")
        label(ax, 3.80, y + .145, market.name, 8.4 if len(market.name) > 18 else 10.3, bold=True)
        label(ax, 5.43, y + .145, market.region, 8.5, color=GREEN)
        values = [market.rank_M0, "Yes" if market.entered else "No", *(f"{rate:.0%}" for rate in
                  (market.base, market.h_lang, market.h_origin, market.h_genre, market.h_comp)),
                  market.rank_M3]
        for (x, _), value in zip(cols[1:], values):
            label(ax, x, y + .145, value, 9.6, align="center")
    label(ax, 3.24, 6.22, "* M3 ranks and comparable history are reference only.", 10, color=GREEN)
    box(ax, 3.23, 6.48, 7.58, .49, INK)
    label(ax, 3.42, 6.725, f"Actual hits   M0 {row.hits_M0}/{total}  →  {model} {row[f'hits_{model}']}/{total}",
          16, color="white", bold=True)
    label(ax, 10.61, 6.725, f"{row.n_overseas} overseas entries · best possible {total}", 10,
          color="white", align="right")

    label(ax, 11.08, 2.02, "Past titles for reference", 17, bold=True)
    for index, comp in comparables.iterrows():
        y = 2.36 + index * 1.48
        poster(ax, comp, 11.08, y, .84, 1.26)
        label(ax, 12.05, y + .06, comp["name"], 13.5, bold=True, va="top")
        label(ax, 12.05, y + .32, f"Shared: {comp.shared_genres.replace('|', ' / ')}", 9)
        label(ax, 12.05, y + .49, f"L {comp.L:.2f} / G {comp.G:.2f} / T {comp['T']:.2f}", 9)
        label(ax, 12.05, y + .63, fill(comp.overview, 54), 8.6, va="top")
        historical_markets = set(comp.markets.split("|"))
        listed_ranks = [str(r.display_rank) for r in markets.itertuples() if r.market in historical_markets]
        market_summary = (f"Entered all {len(markets)} listed markets" if len(listed_ranks) == len(markets)
                          else f"Entered listed ranks: {', '.join(listed_ranks) or 'none'}")
        label(ax, 12.05, y + 1.24, market_summary, 10, color=GREEN)
    label(ax, 11.08, 6.93, "L Language & country · G Genre · T Synopsis", 9, color=GREEN)

    box(ax, .52, 7.16, 14.96, 1.37, PALE)
    label(ax, .72, 7.45, f"{model} across all {dist[model].sum()} titles", 14, bold=True)
    label(ax, .72, 7.83, f"Mean {counts['mean_M2']:.1f} · Median {counts['median_M2']:.0f}", 15, bold=True)
    label(ax, .72, 8.10, f"Mean 95% interval  {10 * metric['ci_lo']:.2f}–{10 * metric['ci_hi']:.2f}", 10)
    label(ax, .72, 8.36, f"{counts['n_0_entered_none']} of {counts['n_0']} at zero entered no overseas market.", 10)
    label(ax, 5.95, 7.48, "Titles by hits out of 10", 10, color=GREEN)
    for hit, count in zip(dist.hits, dist[model]):
        x = 6.55 + hit * .79
        height = count / dist[model].max() * .70
        box(ax, x - .24, 8.21 - height, .48, height, GREEN if hit == total else "#859b88")
        label(ax, x, 8.15 - height, count, 8.7, align="center")
        label(ax, x, 8.39, hit, 9, align="center")
    label(ax, .52, 8.78, "Country availability and promotion are unobserved. Top 10 tracks entry; similarity describes resemblance.", 10, color=GREEN)
    save(fig, stem)


def transition_card(data, reveal):
    row, markets, comparables, dist, counts, _ = data
    model, total = row.display_model, row.ceiling_hits
    fig, ax = canvas(6, "What the manager receives: the Tangerines card")
    poster(ax, row, .52, 2.04, 3.02, 4.52)
    label(ax, .52, 6.76, f"Korean · {row.genres} · {row.episodes} episodes", 16)
    label(ax, .52, 7.07, "Posters: TMDB", 12, color=GREEN)

    label(ax, 4.03, 1.85, f"Markets to review first · {model}", 21, bold=True)
    box(ax, 4.02, 2.18, 7.02, .40, INK)
    for x, title in [(4.17, "Rank"), (5.01, "Market"), (7.48, "Region")]:
        label(ax, x, 2.38, title, 16, bold=True, color="white")
    if reveal:
        label(ax, 10.58, 2.38, "Entry", 16, bold=True, color="white", align="center")
    for index, market in enumerate(markets.itertuples()):
        y = 2.61 + index * .38
        box(ax, 4.02, y, 7.02, .36, PALE if index % 2 == 0 else "#f1efe5")
        label(ax, 4.40, y + .18, market.display_rank, 17, bold=True, align="center")
        label(ax, 5.01, y + .18, market.name, 17, bold=True)
        label(ax, 7.48, y + .18, REGIONS[market.region], 16)
        if reveal:
            label(ax, 10.58, y + .18, "Yes" if market.entered else "No", 16, bold=True,
                  align="center", color=GREEN)

    label(ax, 11.47, 1.85, "Past titles for reference", 20, bold=True)
    for index, (_, comp) in enumerate(comparables.iterrows()):
        y = 2.18 + index * 1.41
        poster(ax, comp, 11.48, y, .83, 1.22)
        label(ax, 12.52, y + .61, comp["name"], 17, bold=True)

    if reveal:
        box(ax, 4.02, 6.49, 7.02, .67, INK)
        label(ax, 4.19, 6.70, f"Actual hits  M0 {row.hits_M0}/{total} → {model} {row[f'hits_{model}']}/{total}",
              17, bold=True, color="white")
        label(ax, 4.19, 7.00, f"Entered {row.n_overseas} overseas markets in total", 16, color="white")
        label(ax, 11.48, 6.53, "Chosen for familiarity;\nan illustration, not evidence", 16, bold=True,
              color=GREEN, va="top")
        box(ax, .52, 7.25, 14.96, 1.55, PALE)
        label(ax, .73, 7.56, f"{model} across all {dist[model].sum()} titles", 17, bold=True)
        label(ax, .73, 7.94, f"Mean {counts['mean_M2']:.1f} · Median {counts['median_M2']:.0f}", 18, bold=True)
        label(ax, .73, 8.37, f"Of {counts['n_0']} titles with zero hits,\n{counts['n_0_entered_none']} entered no overseas market.", 13)
        label(ax, 5.86, 7.48, "Number of titles", 12, color=GREEN)
        for hit, count in zip(dist.hits, dist[model]):
            x = 6.10 + hit * .84
            height = count / dist[model].max() * .72
            box(ax, x - .24, 8.29 - height, .48, height, GREEN if hit == total else "#859b88")
            label(ax, x, 8.19 - height, count, 12, align="center")
            label(ax, x, 8.47, hit, 12, align="center")
        label(ax, 10.30, 8.68, "Hits out of 10", 12, align="center", color=GREEN)
    else:
        label(ax, 4.02, 7.84, "What happened after release?", 26, bold=True, color=GREEN)
    save(fig, "r_12b_tangerines_reveal" if reveal else "r_12a_tangerines_card")


if __name__ == "__main__":
    data = card_data()
    transition_card(data, False)
    transition_card(data, True)
    full_card(data)
    opener()
