"""Summary-page figures for the short team report (Korean). Reads only results/results.json; no new analysis.
Run: .venv/Scripts/python -u -X utf8 report/make_brief_figures.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
R = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf8"))

PAPER, INK, GREEN = "#f8f6ef", "#20312a", "#32664f"
PALE, RULE, GOLD = "#e8eee5", "#d5d9cb", "#f6dda1"
MID, GREY = "#859b88", "#a7aa9e"
plt.rcParams.update({"font.family": ["Malgun Gothic", "DejaVu Sans"], "font.size": 9, "axes.edgecolor": RULE,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": PAPER,
                     "axes.facecolor": PAPER, "savefig.facecolor": PAPER, "axes.unicode_minus": False})


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=220, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print("saved", name)


def box(ax, x, y, w, h, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.08", fc=fc, ec="none"))


def summary_flow():
    """The whole project in six steps (plan sections 0-7)."""
    fig, ax = plt.subplots(figsize=(6.9, 1.2))
    ax.set_xlim(0, 13.8), ax.set_ylim(0.65, 2.6), ax.axis("off")
    steps = [("① 문제", "93개 해외 시장 중\n먼저 볼 10곳 고르기"),
             ("② 자료", "국가별 Top 10 +\nTMDB 작품 정보"),
             ("③ 변수", "과거 진입 기록을\n시장별 이력으로"),
             ("④ 학습·선택", "2022–23년\n502편"),
             ("⑤ 평가 1회", "2024–25년 453편\n10곳 중 적중 수"),
             ("⑥ 활용", "시장 10곳 +\n참고 작품 3편 카드")]
    for i, (head, body) in enumerate(steps):
        x = i * 2.32
        fc = GREEN if i in (0, 5) else (GOLD if i == 4 else PALE)
        box(ax, x, 1.75, 2.15, 0.8, fc)
        ax.text(x + 1.075, 2.15, head, ha="center", va="center", fontsize=8.6, weight="bold",
                color="white" if fc == GREEN else INK)
        ax.text(x + 1.075, 1.55, body, ha="center", va="top", fontsize=7.3, linespacing=1.3)
        if i < 5:
            ax.annotate("", (x + 2.3, 2.15), (x + 2.16, 2.15), arrowprops=dict(arrowstyle="-|>", color=MID, lw=1.1))
    save(fig, "b01_summary_flow")


def model_bars():
    """Precision@10 (%) by the information each model uses (stored evaluation, 453 titles)."""
    M = {m["model"]: m for m in R["rq2_eval"]["metrics"]}
    rows = [("random", "무작위로 10곳"), ("M0", "시장 평균만 (M0)"), ("M1", "+ 언어·제작국·지역 이력 (M1, 실무 추천)"),
            ("M2", "+ 장르·회차 (M2, 확장 대안)"), ("M3a", "+ 유사작, 줄거리 없이 (M3a)"),
            ("M3", "+ 유사작, 줄거리 포함 (M3)"), ("ANN", "M3 정보 + 신경망 (ANN)")]
    fig, ax = plt.subplots(figsize=(6.9, 2.55))
    for i, (k, lab) in enumerate(rows):
        y = len(rows) - 1 - i
        v = M[k]["p10"] * 100
        col = GREEN if k == "M1" else MID if k == "M2" else (GREY if k in ("random", "M0") else MID)
        ax.barh(y, v, height=0.62, color=col)
        if "ci_lo" in M[k]:
            ax.plot([M[k]["ci_lo"] * 100, M[k]["ci_hi"] * 100], [y, y], color=INK, lw=0.9)
        ax.text((M[k]["ci_hi"] * 100 if "ci_lo" in M[k] else v) + 1, y, f"{v:.1f}%", va="center", fontsize=8.4,
                weight="bold" if k == "M1" else "normal")
    ceil = M["ceiling"]["p10"] * 100
    ax.axvline(ceil, color="#b0812a", lw=1.1, ls="--")
    ax.text(ceil + 0.8, len(rows) - 0.45, f"가능한 최대 {ceil:.1f}%", fontsize=7.8, color="#8a6320", va="center")
    ax.set_yticks(range(len(rows)), [lab for _, lab in rows][::-1], fontsize=8.2)
    ax.set_xlim(0, 100), ax.set_xticks(range(0, 101, 20), [f"{x}%" for x in range(0, 101, 20)])
    ax.set_xlabel("Precision@10: 추천 10곳 중 실제 Top 10에 든 비율 (평균, 선 = 95% 구간)", fontsize=7.8)
    ax.tick_params(length=0)
    ax.spines["left"].set_visible(False)
    save(fig, "b02_model_bars")


def tangerines_dots():
    """When Life Gives You Tangerines: hits in the top 10 under the base list vs M2 (stored talk_lead.hits)."""
    h = R["talk_lead"]["hits"]
    fig, ax = plt.subplots(figsize=(6.9, 1.35))
    ax.set_xlim(-4.6, 13.5), ax.set_ylim(-0.6, 2.6), ax.axis("off")
    for y, k, lab in ((2, "M0", "기본 목록 (시장 평균만)"), (1, "M1", "M1 목록 (추천 모델)"), (0, "M2", "M2 목록 (사례 그림의 목록)")):
        ax.text(-0.5, y, lab, ha="right", va="center", fontsize=8.3, weight="normal" if k == "M0" else "bold")
        for j in range(10):
            hit = j < h[k]
            ax.scatter(j, y, s=110, color=(GREY if k == "M0" else GREEN) if hit else PAPER,
                       edgecolor=GREY if k == "M0" else GREEN, lw=1.1)
        ax.text(10.0, y, f"{h[k]} / 10", va="center", fontsize=9, weight="normal" if k == "M0" else "bold")
    ax.text(11.6, 1.0, f"실제 해외\n진입 {R['talk_lead']['n_overseas']}곳", va="center", fontsize=7.4, color=MID)
    save(fig, "b03_tangerines_dots")


def model_tree():
    """How the models relate, in Precision@10 (%). Arrows: paired mean difference from the previous model
    (rq2_eval.diffs; M3a-M2 is the post-hoc one in exploratory_post_hoc). Stored results only."""
    P = {m["model"]: m["p10"] * 100 for m in R["rq2_eval"]["metrics"]}
    D = dict(R["rq2_eval"]["diffs"], **{"M3a-M2": R["exploratory_post_hoc"]["M3a-M2"]})
    gain = lambda k: f"{D[k]['diff'] * 100:+.1f}%p".replace("-", "−")
    fig, ax = plt.subplots(figsize=(6.2, 6.3))
    ax.set_xlim(0, 12.4), ax.set_ylim(12.6, 0), ax.axis("off")
    W, H = 4.4, 1.35
    LINE, FILL, PICK = "#8a9a8c", "#f3f3f0", "#d6e6dc"
    node = {"M0": (6.2, 0.3, "시장 기본 이력"), "M1": (6.2, 2.55, "+ 언어·제작국·지역"),
            "M2": (6.2, 4.8, "+ 장르·회차"), "M3a": (2.75, 7.45, "+ 유사작 (줄거리 X)"),
            "M3": (9.35, 7.45, "+ 유사작 (줄거리 O)"), "ANN": (9.35, 9.85, "같은 정보 + 신경망")}
    for k, (cx, y, info) in node.items():
        pick = k == "M1"
        ax.add_patch(FancyBboxPatch((cx - W / 2, y), W, H, boxstyle="round,pad=0,rounding_size=0.18",
                                    fc=PICK if pick else FILL, ec=GREEN if pick else LINE, lw=2.4 if pick else 1.3))
        ax.text(cx, y + 0.45, f"{k} · {P[k]:.1f}%", ha="center", va="center", fontsize=13, weight="bold")
        ax.text(cx, y + 0.98, info, ha="center", va="center", fontsize=10.5)

    def arrow(p1, p2, dashed=False):
        ax.annotate("", p2, p1, arrowprops=dict(arrowstyle="-|>", color=LINE, lw=1.8, ls="--" if dashed else "-",
                                                 mutation_scale=14, shrinkA=0, shrinkB=0))

    def line(xs, ys, dashed=False):
        ax.plot(xs, ys, color=LINE, lw=1.8, ls="--" if dashed else "-", solid_capstyle="butt")

    arrow((6.2, 1.65), (6.2, 2.55))
    ax.text(6.55, 2.1, gain("M1-M0"), va="center", fontsize=11, weight="bold", color=GREEN)
    arrow((6.2, 3.9), (6.2, 4.8))
    ax.text(6.55, 4.35, gain("M2-M1"), va="center", fontsize=10.5)
    line([6.2, 6.2], [6.15, 6.75], dashed=True)
    line([6.2, 9.35], [6.75, 6.75])
    arrow((9.35, 6.75), (9.35, 7.45))
    ax.text(9.65, 7.05, gain("M3-M2"), va="center", fontsize=10.5)
    line([6.2, 2.75], [6.75, 6.75], dashed=True)
    arrow((2.75, 6.75), (2.75, 7.45), dashed=True)
    ax.text(3.05, 7.05, gain("M3a-M2") + "*", va="center", fontsize=10.5)
    arrow((4.95, 8.25), (7.15, 8.25), dashed=True)
    ax.text(6.05, 7.85, gain("M3-M3a"), ha="center", va="center", fontsize=10.5)
    arrow((9.35, 8.8), (9.35, 9.85))
    ax.text(9.65, 9.32, gain("ANN-M3"), va="center", fontsize=10.5)
    ax.text(8.6, 3.22, "실무 추천", va="center", fontsize=12, weight="bold", color=GREEN)
    ax.text(8.6, 5.47, "확장 대안", va="center", fontsize=10.5, weight="bold", color=MID)
    ax.text(2.75, 9.15, "향후 검증 후보*", ha="center", va="center", fontsize=10, color=MID)
    ax.text(6.9, 10.52, "M3 · ANN\n도입 보류", ha="right", va="center", fontsize=10, color=MID, linespacing=1.2)
    ax.text(0.1, 11.85, "숫자 = Precision@10 (추천 10곳 중 실제 Top 10 비율) · 화살표 = 같은 작품끼리 앞 모형 대비 평균 차이\n"
                        "* 사후 탐색: 결과를 본 뒤 고른 비교라 확증 아님 · 실무 추천은 결과를 보고 도출한 제안",
            fontsize=7.6, color=MID, va="center", linespacing=1.35)
    save(fig, "b04_model_tree")


summary_flow()
model_bars()
tangerines_dots()
model_tree()
