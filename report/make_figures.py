"""Portrait figures for the team report (Korean). Reads only results/results.json and figures/data/*.csv.

No new analysis: every number is a stored result; diagrams restate the method in docs/project_plan.md.
Also crops the Korean slide PNGs (figures/final_ko) below their header bar for reuse in the report.
Run: .venv/Scripts/python -u -X utf8 report/make_figures.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
DATA = ROOT / "figures" / "data"
R = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf8"))

PAPER, INK, GREEN = "#f8f6ef", "#20312a", "#32664f"
PALE, RULE, GOLD = "#e8eee5", "#d5d9cb", "#f6dda1"
MID, GREY, DARKGOLD = "#859b88", "#a7aa9e", "#b0812a"
plt.rcParams.update({"font.family": ["Malgun Gothic", "DejaVu Sans"], "font.size": 9, "axes.edgecolor": RULE,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": PAPER,
                     "axes.facecolor": PAPER, "savefig.facecolor": PAPER, "axes.unicode_minus": False})


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=220, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    print("saved", name)


def box(ax, x, y, w, h, text, fc=PALE, ec="none", color=INK, size=8.5, weight="normal", align="center"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06", fc=fc, ec=ec, lw=0.8))
    tx = x + w / 2 if align == "center" else x + 0.12
    ax.text(tx, y + h / 2, text, ha=align, va="center", fontsize=size, color=color, weight=weight, linespacing=1.35)


def arrow(ax, x1, y1, x2, y2, color=MID):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", color=color, lw=1.1, shrinkA=0, shrinkB=0))


def canvas(w, h, xmax, ymax):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, xmax), ax.set_ylim(0, ymax), ax.axis("off")
    return fig, ax


# ---------------------------------------------------------------- diagrams
def flow():
    """Business question -> EDA -> RQ1 -> RQ2 -> RQ3 -> card (plan section 0)."""
    fig, ax = canvas(6.6, 1.75, 13.2, 3.5)
    steps = [("문제", "어느 해외 시장을\n먼저 검토할까?"), ("EDA", "언어·제작국만으로\n충분한가?"),
             ("RQ1 상관", "비슷한 작품은\n비슷한 시장에\n갔나?"), ("RQ2 분류", "어떤 정보가\n추천을\n개선하나?"),
             ("RQ3 보조", "언제 맞춤 추천이\n기본 목록보다\n나은가?"), ("적용", "시장 추천 카드와\n검토 절차")]
    for i, (head, body) in enumerate(steps):
        x = i * 2.2
        fc = GOLD if head.startswith("RQ2") else (GREEN if i in (0, 5) else PALE)
        col = "white" if fc == GREEN else INK
        box(ax, x, 1.65, 1.95, 0.75, head, fc=fc, color=col, size=9, weight="bold")
        ax.text(x + 0.975, 1.45, body, ha="center", va="top", fontsize=7.2, color=INK, linespacing=1.3)
        if i < 5:
            arrow(ax, x + 1.97, 2.02, x + 2.18, 2.02)
    save(fig, "f01_flow")


def pipeline():
    fig, ax = canvas(6.6, 4.3, 13.2, 8.6)
    src = [("Netflix 국가별 주간\nTV Top 10\n2021-07~2026-11", 0.2), ("TMDB 목록·상세\n방송망 Netflix 단독\n시즌 1, 2021-07~2025", 4.6),
           ("Netflix 시청 보고서\n2023–25\n공개일·전 세계 제공", 9.0)]
    for t, x in src:
        box(ax, x, 7.0, 4.0, 1.35, t, fc=PALE, size=8)
    box(ax, 0.2, 5.15, 12.8, 1.2, "작품 연결(matching): 정규화한 제목·별칭 키로 TMDB ↔ 시청 보고서(공개일 차이 30일 이내)\n"
        "↔ 차트 라벨(공개 주부터 8개 차트 주 안). 이후 시즌 라벨 제외, 다른 작품과 겹친 라벨은 수작업 제외", fc=GOLD, size=7.3)
    for x in (2.2, 6.6, 11.0):
        arrow(ax, x, 7.0, min(max(x, 3.0), 10.2), 6.37)
    box(ax, 0.2, 3.15, 6.3, 1.45, "작품 표(titles) 1,274편\n원어·제작국·장르·회차·공개일·제공 여부\n+ 영어 줄거리 → Sentence-BERT 384차원",
        fc=PALE, size=7.3)
    box(ax, 6.9, 3.15, 6.1, 1.45, "진입 표(entries)\n작품×시장: 8주 안 Top 10 = 1\n93개 시장(2021 하반기 차트, 러시아 제외)", fc=PALE, size=7.3)
    arrow(ax, 4.4, 5.15, 3.4, 4.62), arrow(ax, 8.8, 5.15, 9.9, 4.62)
    box(ax, 0.2, 1.05, 12.8, 1.5, "표본 규칙: 장르 있음 · 전 세계 제공 'No' 제외(주 분석) · 제작국 칸은 해외에서 제외\n"
        "· 2026년 공개작 미사용 · 이력 = 공개 분기 첫날까지 마감(8주차 일요일 + 7일)된 작품만\n"
        "→ 이력 변수(base, 언어·제작국·장르·유사작 이력)",
        fc=GREEN, color="white", size=7.3)
    arrow(ax, 3.4, 3.15, 4.5, 2.52), arrow(ax, 9.9, 3.15, 8.7, 2.52)
    ax.text(6.6, 0.4, "학습 502편(2022–23) → 모형 M0~M3·ANN → 평가 453편(2024–25, 1회) → 시장 추천 카드", ha="center", fontsize=8.2,
            weight="bold", color=GREEN)
    arrow(ax, 6.6, 1.03, 6.6, 0.68)
    save(fig, "f02_pipeline")


def timeline():
    t = pd.read_csv(DATA / "sample_timeline.csv")
    n = dict(zip(range(5), t.n_titles))
    fig, ax = plt.subplots(figsize=(6.6, 2.6))
    rows = [("이력 전용 2021 하반기", "2021-07-01", "2021-12-31", n[0], GREY),
            ("검증용 학습 2022", "2022-01-01", "2022-12-31", n[1], MID),
            ("검증(k·ANN 선택) 2023", "2023-01-01", "2023-12-31", n[2], GOLD),
            ("최종 학습 2022–23 (재학습)", "2022-01-01", "2023-12-31", n[3], GREEN),
            ("평가 2024–25 (1회 채점)", "2024-01-01", "2025-12-31", n[4], DARKGOLD)]
    for i, (lab, a, b, k, c) in enumerate(rows):
        a, b = pd.Timestamp(a), pd.Timestamp(b)
        y = len(rows) - 1 - i
        ax.barh(y, (b - a).days, left=matplotlib.dates.date2num(a), height=0.6, color=c)
        ax.text(matplotlib.dates.date2num(b) + 12, y, f"{k}편", va="center", fontsize=8.5, weight="bold")
    ax.set_yticks(range(len(rows))), ax.set_yticklabels([r[0] for r in rows][::-1], fontsize=8.3)
    ax.xaxis_date()
    ax.set_xlim(matplotlib.dates.date2num(pd.Timestamp("2021-06-01")), matplotlib.dates.date2num(pd.Timestamp("2026-04-01")))
    ax.axvline(matplotlib.dates.date2num(pd.Timestamp("2024-01-01")), color=INK, lw=0.8, ls="--")
    ax.text(matplotlib.dates.date2num(pd.Timestamp("2024-01-20")), 4.35, "모형·선택 저장 후 평가", fontsize=7.5)
    ax.tick_params(axis="y", length=0)
    ax.set_title("시간순 분할: 2022–23년에 학습·선택, 2024–25년에 평가", loc="left", fontsize=10, weight="bold")
    save(fig, "f03_timeline")


def similarity():
    fig, ax = canvas(6.6, 2.4, 13.2, 4.8)
    parts = [("L 언어·제작국", "0.5×(원어 같음)\n+ 0.5×(제작국 겹침)"), ("G 장르", "장르 태그 집합의\nJaccard\n|A∩B| ÷ |A∪B|"),
             ("T 줄거리", "Sentence-BERT\n384차원 코사인\n→ 후보 안 백분위")]
    for i, (h, b) in enumerate(parts):
        x = 0.1 + i * 3.1
        box(ax, x, 3.25, 2.85, 0.75, h, fc=GREEN, color="white", size=9, weight="bold")
        box(ax, x, 1.85, 2.85, 1.25, b, fc=PALE, size=7.4)
        arrow(ax, x + 2.87, 2.47, 9.58, 2.9 - i * 0.2) if i == 2 else None
    box(ax, 9.6, 1.85, 3.5, 2.15, "S = 세 값의 단순 평균\n(줄거리가 비면 L·G만)\n\n가중치를 학습하지 않음\n결과(진입)는 쓰지 않음", fc=GOLD, size=7.4)
    box(ax, 0.1, 0.1, 13.0, 1.0, "RQ1: 같은 언어·제작국 묶음 안에서 G와 T의 평균으로 '내용이 가까운 5편'\nRQ2: S 상위 k = 10편 = 유사작 → 유사작 이력(M3)",
        fc=PALE, size=7.4)
    save(fig, "f05_similarity")


def model_ladder():
    fig, ax = canvas(6.6, 3.1, 13.2, 6.2)
    rows = [("M0", "시장의 과거 해외 진입률 base만 (학습 없음)", "1 / 0", PALE),
            ("M1", "+ 같은 주 언어, 같은 지역, 언어 이력, 제작국 이력, 언어의 세계 이력", "6 / 7", GOLD),
            ("M2", "+ 장르 이력, 장르의 세계 이력, log(1+회차)", "9 / 10", PALE),
            ("M3", "+ 유사작 이력(L+G+T로 고른 10편), 유사작의 세계 이력", "11 / 12", PALE),
            ("M3a", "M3와 같되 유사작을 L+G로만 다시 고름 (줄거리 제외)", "11 / 12", PALE),
            ("ANN", "M3와 같은 입력 11개, 은닉층 1개(16노드), 신경망 5개 평균", "11 / 1,045", PALE)]
    ax.text(0.1, 5.95, "모형", weight="bold", fontsize=8.5), ax.text(1.6, 5.95, "넣는 정보", weight="bold", fontsize=8.5)
    ax.text(11.4, 5.95, "입력 / 추정값", weight="bold", fontsize=8.5)
    for i, (m, d, c, fc) in enumerate(rows):
        y = 5.0 - i * 0.92
        box(ax, 0.1, y, 1.3, 0.72, m, fc=GREEN, color="white", size=9.5, weight="bold")
        box(ax, 1.55, y, 9.6, 0.72, d, fc=fc, size=8, align="left")
        box(ax, 11.3, y, 1.8, 0.72, c, fc=fc, size=8.5)
    save(fig, "f06_model_ladder")


def ann_diagram():
    fig, ax = canvas(6.6, 2.7, 13.2, 5.4)
    ins = ["base", "같은 언어", "같은 지역", "언어 이력", "제작국 이력", "언어 세계", "장르 이력", "장르 세계", "log 회차", "유사작 이력", "유사작 세계"]
    yi = np.linspace(4.9, 0.5, 11)
    yh = np.linspace(4.8, 0.6, 16)
    for y in yi:
        for z in yh:
            ax.plot([2.4, 6.2], [y, z], color=RULE, lw=0.25, zorder=0)
    for z in yh:
        ax.plot([6.2, 9.2], [z, 2.7], color=RULE, lw=0.35, zorder=0)
    for t, y in zip(ins, yi):
        ax.text(2.2, y, t, ha="right", va="center", fontsize=7)
        ax.add_patch(plt.Circle((2.4, y), 0.13, color=MID))
    for z in yh:
        ax.add_patch(plt.Circle((6.2, z), 0.12, color=GREEN))
    ax.add_patch(plt.Circle((9.2, 2.7), 0.2, color=DARKGOLD))
    ax.text(2.4, 5.25, "입력 11 (표준화)", ha="center", fontsize=8, weight="bold")
    ax.text(6.2, 5.25, "은닉층 16노드 · ReLU", ha="center", fontsize=8, weight="bold")
    ax.text(9.2, 3.15, "진입 확률\n(시그모이드)", ha="center", fontsize=8, weight="bold")
    box(ax, 10.0, 0.4, 3.15, 4.6, "추정값 209개\n= 11×16 + 16\n+ 16×1 + 1\n\nAdam, 학습률 0.001\n배치 512, 30 epoch 고정\nL2 alpha = 1\n시드 5개 확률 평균\n(총 1,045개)",
        fc=PALE, size=7.6)
    save(fig, "f07_ann")


# ---------------------------------------------------------------- charts from stored results
def rq1_groups():
    d = pd.read_csv(DATA / "rq1_groups.csv")
    names = {"overall": "전체", "en-US": "미국 영어", "ko-KR": "한국어", "en-GB": "영국 영어", "es-ES": "스페인어", "ja-JP": "일본어", "hi-IN": "힌디어"}
    order = list(names)
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    for off, meth, col, lab in ((0.15, "G+T", GREEN, "장르 + 줄거리"), (-0.15, "G", DARKGOLD, "장르만")):
        s = d[d.method == meth].set_index("group").loc[order]
        y = np.arange(len(order))[::-1] + off
        ax.errorbar(s["diff"], y, xerr=[s["diff"] - s.ci_lo, s.ci_hi - s["diff"]], fmt="o", color=col, ms=4.5, lw=1.3, label=lab, capsize=0)
    nn = d[d.method == "G"].set_index("group").loc[order, "n"]
    ax.set_yticks(np.arange(len(order))[::-1]), ax.set_yticklabels([f"{names[g]} (n={int(nn[g])})" for g in order])
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_xlabel("진입 패턴 상관: 가장 가까운 5편 − 나머지 (기술적 95% 구간)")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.set_title("내용이 가까운 5편과의 상관이 6개 묶음 모두에서 더 높았다 (전체 +0.13)", loc="left", fontsize=10, weight="bold")
    save(fig, "f09_rq1_groups")


def hyper():
    s = R["rq2_selection"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.6, 2.3), gridspec_kw={"width_ratios": [3, 4]})
    ks = [5, 10, 20]
    v = [s["valid_p10_by_k"][str(k)] * 10 for k in ks]
    a.bar([str(k) for k in ks], v, color=[MID, GREEN, MID], width=0.6)
    for i, x in enumerate(v):
        a.text(i, x + 0.01, f"{x:.3f}", ha="center", fontsize=8)
    a.set_ylim(5.3, 5.65), a.set_xlabel("유사작 수 k"), a.set_ylabel("2023 검증: 10곳 중 적중")
    a.set_title("① k 선택 → 10", loc="left", fontsize=9.5, weight="bold")
    keys = ["8/0.01", "8/1", "16/0.01", "16/1"]
    v = [s["valid_p10_ann"][k] * 10 for k in keys]
    b.bar([k.replace("/", "\nα=") for k in keys], v, color=[MID, MID, MID, GREEN], width=0.6)
    for i, x in enumerate(v):
        b.text(i, x + 0.01, f"{x:.3f}", ha="center", fontsize=8)
    b.set_ylim(5.3, 5.65), b.set_xlabel("은닉 노드 / L2 alpha")
    b.set_title("② ANN 설정 → 16노드·α=1", loc="left", fontsize=9.5, weight="bold")
    fig.text(0.01, -0.06, "세로축은 5.3에서 시작(차이가 0.06곳 이내로 작음). 2022년 253편으로 학습, 2023년 203편의 Precision@10 × 10.", fontsize=7.3, color="#555")
    fig.tight_layout()
    save(fig, "f08_hyper")


def ann_curve():
    c = pd.read_csv(DATA / "ann_curves.csv")
    c = c[(c.nodes == 16) & (c.alpha == 1)]
    g = c.groupby("epoch")[["train_loss", "valid_loss"]]
    m, lo, hi = g.mean(), g.min(), g.max()
    fig, ax = plt.subplots(figsize=(6.6, 2.4))
    for col, colr, lab in (("train_loss", MID, "학습 손실 (2022, 253편)"), ("valid_loss", GREEN, "검증 손실 (2023, 203편)")):
        ax.fill_between(m.index, lo[col], hi[col], color=colr, alpha=0.18, lw=0)
        ax.plot(m.index, m[col], color=colr, lw=1.8, label=lab)
    ax.set_xlabel("epoch (30 고정, 띠 = 시드 5개 범위)"), ax.set_ylabel("log loss")
    ax.legend(frameon=False, fontsize=8)
    ax.set_title("검증 손실은 0.49 부근에서 평평해졌고 다시 뚜렷하게 오르지 않았다", loc="left", fontsize=10, weight="bold")
    save(fig, "f10_ann_curve")


def diffs():
    d = pd.read_csv(DATA / "rq2_diffs.csv").set_index("comparison")
    order = ["M1-M0", "M2-M1", "M3-M2", "M3-M3a", "ANN-M3"]
    lab = {"M1-M0": "M1 − M0 (언어·제작국·지역)", "M2-M1": "M2 − M1 (장르·회차)", "M3-M2": "M3 − M2 (유사작) ★주 비교",
           "M3-M3a": "M3 − M3a (줄거리)", "ANN-M3": "ANN − M3 (신경망)"}
    fig, ax = plt.subplots(figsize=(6.6, 2.5))
    for i, k in enumerate(order):
        r = d.loc[k] * 10
        y = len(order) - 1 - i
        col = GREEN if k == "M1-M0" else (DARKGOLD if k == "M3-M2" else MID)
        ax.errorbar(r["diff"], y, xerr=[[r["diff"] - r.ci_lo], [r.ci_hi - r["diff"]]], fmt="o", color=col, ms=5, lw=1.6)
        ax.text(r.ci_hi + 0.04, y, f"{r['diff']:+.2f} [{r.ci_lo:+.2f}, {r.ci_hi:+.2f}]".replace("-0.00", "0.00"), va="center", fontsize=7.8)
    ax.set_yticks(range(len(order))), ax.set_yticklabels([lab[k] for k in order][::-1], fontsize=8.2)
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_xlim(-0.2, 2.45), ax.set_xlabel("10곳 중 적중 수의 차이 (짝지은 부트스트랩 95% 구간, 453편)")
    ax.set_title("개선의 대부분은 M0 → M1에서, 이후 단계는 0.1곳 미만", loc="left", fontsize=10, weight="bold")
    save(fig, "f11_diffs")


def hits_dist():
    d = pd.read_csv(DATA / "rq2_hits_distribution.csv")
    fig, ax = plt.subplots(figsize=(6.6, 2.5))
    w = 0.27
    for off, col, colr, lab in ((-w, "M0", GREY, "M0 기본 목록"), (0, "M2", GREEN, "M2 목록 (사례 그림)"), (w, "ceiling", GOLD, "가능한 최대(상한)")):
        ax.bar(d.hits + off, d[col], width=w, color=colr, label=lab)
    for x, v in zip(d.hits, d.M2):
        ax.text(x, v + 4, str(v), ha="center", fontsize=6.8, color=GREEN)
    ax.set_xticks(range(11)), ax.set_xlabel("10곳 중 적중 수"), ax.set_ylabel("작품 수 (n=453)")
    ax.legend(frameon=False, fontsize=8, loc="upper center")
    ax.set_title("M2 적중은 양극: 10곳 모두 197편, 0곳 90편(이 중 74편은 해외 미진입)", loc="left", fontsize=10, weight="bold")
    save(fig, "f12_hits_dist")


def rq3():
    d = pd.read_csv(DATA / "rq3_groups.csv")
    lab = {("language", "us_english"): "미국 영어 작품", ("language", "other"): "그 외 작품",
           ("closeness", "near"): "유사작 가까움", ("closeness", "far"): "유사작 멂"}
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.0), sharey=True)
    for ax, comp, title in ((axes[0], "M2-M0", "M2 − M0"), (axes[1], "M3-M2", "M3 − M2")):
        s = d[d.comparison == comp]
        for _, r in s.iterrows():
            key = (r.split, r.group)
            y = list(lab).index(key)
            ax.errorbar(r["diff"] * 10, 3 - y, xerr=[[(r["diff"] - r.ci_lo) * 10], [(r.ci_hi - r["diff"]) * 10]], fmt="o",
                        color=GREEN if comp == "M2-M0" else DARKGOLD, ms=4.5, lw=1.4)
        ax.axvline(0, color=INK, lw=0.8)
        ax.set_title(title, fontsize=9.5, weight="bold", loc="left")
        ax.set_xlabel("10곳 중 적중 차이")
    n = {k: int(d[(d.split == k[0]) & (d.group == k[1])].n.iloc[0]) for k in lab}
    axes[0].set_yticks(range(4)), axes[0].set_yticklabels([f"{lab[k]} (n={n[k]})" for k in lab][::-1], fontsize=8)
    fig.text(0.01, -0.1, "M3−M2는 유사작 가까움 구분에서만 계산. '멂' 104편 중 103편은 미국 영어가 아니어서 두 구분은 겹침. 집단 간 차이는 검정하지 않음.",
             fontsize=7.2, color="#555")
    fig.tight_layout()
    save(fig, "f13_rq3")


# ---------------------------------------------------------------- slide crops
SLIDES = {"r_01_tangerines_prerelease": "s01", "r_02_review_scope": "s02", "r_04_language_region_heatmap": "s04",
          "r_05_reach_contrast": "s05", "r_06_synopsis_comparison": "s06", "r_07_rq1_association": "s07",
          "r_08_tangerines_indonesia": "s08", "r_09_tangerines_rank_changes": "s09", "r_10_hits_per_ten": "s10",
          "r_11_paired_model_complexity": "s11", "r_12b_tangerines_reveal": "s12b", "r_13_rule_selected_cases": "s13",
          "r_14_review_workflow": "s14", "r_A1_tangerines_full_card": "sA1"}
HEADER_PX = 116  # dark header bar of the 2880x1620 slides


def crop_slides():
    for stem, short in SLIDES.items():
        im = Image.open(ROOT / "figures" / "final_ko" / f"{stem}.png").convert("RGB")
        im.crop((0, HEADER_PX, im.width, im.height)).save(OUT / f"{short}_{stem}.png")
    print("cropped", len(SLIDES), "slides")


if __name__ == "__main__":
    flow(), pipeline(), timeline(), similarity(), model_ladder(), ann_diagram()
    rq1_groups(), hyper(), ann_curve(), diffs(), hits_dist(), rq3()
    crop_slides()
