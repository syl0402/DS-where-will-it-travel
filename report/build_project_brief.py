"""Build the two-page Korean Project Brief (A4 portrait, no cover) for teammates new to the project and the professor.
Each analysis step is laid out the way a technique is taught in class (question, technique and why, data and variables, how, result and link).
Same design helpers and stored numbers as the team reports; no new analysis. Every number comes from results/results.json.
Run: .venv/Scripts/python -u -X utf8 report/make_brief_figures.py   (b01-b04 figures, if not yet drawn)
     .venv/Scripts/python -u -X utf8 report/build_project_brief.py
     powershell -ExecutionPolicy Bypass -File report/to_pdf.ps1 -Name project_brief
"""
from pathlib import Path

_SRC = (Path(__file__).resolve().parent / "build_report.py").read_text(encoding="utf8")
exec(compile(_SRC.split("# ================================================================= COVER")[0], "build_report.py", "exec"))

OUT = ROOT / "report" / "project_brief.docx"
FIG_SCALE = 1.0
sec.top_margin, sec.bottom_margin = Cm(1.4), Cm(1.3)
sec.left_margin = sec.right_margin = Cm(1.9)
sec.header_distance, sec.footer_distance = Cm(0.7), Cm(0.6)
hp.runs[0].text = "Where Will It Travel?  ·  Project Brief"

f10 = lambda x: f"{x * 10:.2f}"
EX = R["exploratory_post_hoc"]["M3a-M2"]
dx = lambda d: f"{d['diff'] * 10:+.2f}곳 {ci10(d)}"
OX = lambda d: ("O" if d["ci_lo"] * 10 > 5e-3 else "X", "O" if d["diff"] >= 0.01 else "X")
PV = R["supplementary_pvalues"]["comparisons"]  # scripts/s9_pvalues.py, supplementary only
pv = lambda k: "< 0.001" if PV[k]["p_t"] < 0.001 else f"{PV[k]['p_t']:.3f}"
RQ1 = [r for r in R["rq1"]["rows"] if r["group"] == "overall" and r["method"] == "G+T"][0]
RQ3 = {r["group"]: r for r in E["rq3"] if r["split"] == "language"}
L = R["talk_lead"]
HD = R["hits_distribution"]
KO = R["eda"]["language_region"]["ko"]
EN = R["eda"]["language_region"]["en"]
N_TRAIN, N_EVAL = R["rq2_selection"]["n_refit"], E["n"]
W = 17.2  # text width in cm


def fix_width(t, cm=W):
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = t._tbl.tblPr
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    w = tblPr.find(qn("w:tblW"))
    if w is None:
        w = OxmlElement("w:tblW"); tblPr.append(w)
    w.set(qn("w:w"), str(int(cm * 567))); w.set(qn("w:type"), "dxa")


def head(num, title, new_page=False):
    """Section heading: green number chip + title with a thin rule under it."""
    p = doc.add_paragraph()
    set_font(p.add_run(f" {num} "), 9.6, True, "FFFFFF")
    p.runs[-1]._r.get_or_add_rPr().append(_shd(GREEN))
    set_font(p.add_run(f"  {title}"), 10.6, True, GREEN)
    para_spacing(p, before=3.5, after=2, keep=True)
    p.paragraph_format.page_break_before = new_page
    pPr = p._p.get_or_add_pPr()
    bd = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", RULE)):
        b.set(qn(k), v)
    bd.append(b)
    pPr.append(bd)


def _shd(fill):
    s = OxmlElement("w:shd")
    for k, v in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", fill)):
        s.set(qn(k), v)
    return s


def boxes(items, widths, fill=PALE, size=8.3, title_color=GREEN, gap=True):
    """Side-by-side boxes: items = [(title, [lines])]."""
    t = doc.add_table(rows=1, cols=len(items))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t, inside=True, color="FFFFFF", size=18)
    cell_margins(t, 60, 60, 110, 100)
    t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    for j, (title, lines) in enumerate(items):
        c = t.rows[0].cells[j]
        c.width = Cm(widths[j])
        shade(c, fill if not isinstance(fill, list) else fill[j])
        p = c.paragraphs[0]
        set_font(p.add_run(title), size + 0.5, True, title_color if not isinstance(title_color, list) else title_color[j])
        para_spacing(p, after=1.5, line=1.05)
        for line in lines:
            q = c.add_paragraph()
            rich(q, line, size)
            para_spacing(q, after=0.8, line=1.1)
    fix_width(t, sum(widths))
    if gap:
        sp = doc.add_paragraph()
        para_spacing(sp, after=1)
        sp.paragraph_format.line_spacing = 0.5
    return t


def small_table(header, rows, widths, size=8.0, highlight=None, bold_first=True):
    t = table(header, rows, widths, size=size, highlight=highlight, bold_first=bold_first)
    fix_width(t, sum(widths))
    return t


def pic(path, width, caption=None, new_page=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Cm(width))
    p.paragraph_format.page_break_before = new_page
    para_spacing(p, before=1, after=0 if caption else 2, keep=bool(caption))
    if caption:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rich(cp, caption, 7.8, MUTED)
        para_spacing(cp, after=3)


LR = L["market_rates"]


def card(num, title, concept, rows, label_w=2.5, size=7.8, new_page=False):
    """One analysis step, written the way a technique is taught in class: question, technique and why, data and
    variables, how, result and link. rows = [(label, text)]."""
    p = doc.add_paragraph()
    set_font(p.add_run(f" {num} "), 9.2, True, "FFFFFF")
    p.runs[-1]._r.get_or_add_rPr().append(_shd(GREEN))
    set_font(p.add_run(f"  {title}"), 9.8, True, GREEN)
    set_font(p.add_run(f"   {concept}"), 7.8, False, MUTED)
    para_spacing(p, before=3.5, after=1.5, keep=True)
    p.paragraph_format.page_break_before = new_page
    t = doc.add_table(rows=len(rows), cols=2)
    borders(t, color=RULE, size=2)
    cell_margins(t, 22, 22, 80, 70)
    for i, (k, v) in enumerate(rows):
        a, b = t.rows[i].cells
        a.width, b.width = Cm(label_w), Cm(W - label_w)
        shade(a, PALE)
        if k.startswith("→"):
            shade(b, GOLD)
        rich(a.paragraphs[0], k, size - 0.2, GREEN, base_bold=True)
        rich(b.paragraphs[0], v, size)
        for q in (a.paragraphs[0], b.paragraphs[0]):
            para_spacing(q, after=0, line=1.06)
            q.paragraph_format.keep_with_next = i < len(rows) - 1
        t.rows[i]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    fix_width(t)
    sp = doc.add_paragraph()
    para_spacing(sp, after=0)
    sp.paragraph_format.line_spacing = 0.4
    return t


def roadmap(steps, widths):
    """One-row chip diagram: [(head, body, fill)]."""
    t = doc.add_table(rows=1, cols=len(steps))
    borders(t, inside=True, color="FFFFFF", size=24)
    cell_margins(t, 45, 45, 50, 50)
    for j, (h, body, fill) in enumerate(steps):
        c = t.rows[0].cells[j]
        c.width = Cm(widths[j])
        shade(c, fill)
        dark = fill == GREEN
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(p.add_run(h), 7.9, True, "FFFFFF" if dark else GREEN)
        para_spacing(p, after=0, line=1.0)
        q = c.add_paragraph()
        q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(q.add_run(body), 7.0, False, "FFFFFF" if dark else INK)
        para_spacing(q, after=0, line=1.0)
    fix_width(t, sum(widths))
    sp = doc.add_paragraph()
    para_spacing(sp, after=0)
    sp.paragraph_format.line_spacing = 0.4


# ================================================================= PAGE 1
t = doc.add_table(rows=1, cols=1)
borders(t, inside=False, color=GREEN, size=2)
cell_margins(t, 100, 100, 240, 240)
fix_width(t)
c = t.rows[0].cells[0]
c.width = Cm(W)
shade(c, GREEN)
p = c.paragraphs[0]
set_font(p.add_run("PROJECT BRIEF  ·  데이터사이언스입문 팀 프로젝트  ·  2026-12-04"), 8.0, False, "D9E4DB")
para_spacing(p, after=2)
p = c.add_paragraph()
set_font(p.add_run("Where Will It Travel?"), 19, True, "FFFFFF")
set_font(p.add_run("   넷플릭스 신작이 먼저 검토할 해외 시장 10곳"), 11.5, True, GOLD)
para_spacing(p, after=2)
p = c.add_paragraph()
rich(p, "**한 줄 요약:** 공개 전에 아는 정보로 신작마다 ‘먼저 검토할 해외 시장 10곳’을 추천했다. "
        "개선의 대부분은 **언어·제작국·지역의 과거 시장 이력**에서 나왔고, 줄거리 유사작·신경망의 추가 가치는 확인되지 않았다.", 8.4, "FFFFFF")
para_spacing(p, after=0, line=1.12)
sp = doc.add_paragraph()
para_spacing(sp, after=0)
sp.paragraph_format.line_spacing = 0.4

head("0", "비즈니스 질문: 폭싹 속았수다를 어느 시장부터 준비할까")
boxes([("문제와 의사결정자", ["신작은 여러 나라에 동시 공개되지만 더빙·홍보는 시장마다 준비한다. 콘텐츠 전략팀(가정)은 **공개 분기 첫날** "
                              "**93개 해외 시장** 중 먼저 협의할 곳을 정해야 한다."]),
       ("따라가는 사례", ["폭싹 속았수다(한국어 16부작, 2025-03 공개)를 결정일 2025-01-01에 **아직 공개 전**이라고 가정하고, "
                         "분석 단계마다 이 작품의 목록이 어떻게 바뀌는지 본다."]),
       ("아이디어의 출처와 차별점", ["Netflix 기술 블로그(Dye 외 2020)는 ‘비슷한 과거 작품’을 예측에 쓴다. 우리는 **공개 자료**로 같은 아이디어가 "
                                   "**시장 순서 추천**을 좋게 하는지, 언어 이력이라는 **강한 기준선** 위에서 시험했다."])],
      [5.6, 5.4, 6.2], size=7.8)
P("**연구 질문:** RQ1 내용이 비슷한 작품은 비슷한 시장에 갔나? (상관분석) · RQ2 유사작 정보가 언어·제작국·장르 이력보다 추천을 좋게 하나? (회귀·신경망·평가) · "
  "RQ3 어떤 작품에서 맞춤 추천이 더 나은가? (보조)", size=7.9, after=2)
roadmap([("비즈니스 질문", "먼저 볼 10곳은?", GREEN), ("① EDA", "시장이 갈리나?", PALE), ("② 상관분석", "닮은 작품은\n닮은 시장?", PALE),
         ("③ 변수 만들기", "작품 정보 →\n시장별 이력", PALE), ("④ 로지스틱 회귀", "정보를 하나씩\n더해 예측", GOLD),
         ("⑤ ANN", "비선형이면\n더 맞히나?", PALE), ("⑥ 모델 평가", "2024–25년\n1회 채점", GOLD), ("적용", "시장 10곳 카드", GREEN)],
        [2.2, 2.0, 2.1, 2.2, 2.3, 2.0, 2.1, 2.3])

head("·", "데이터와 변수 한눈에 보기")
small_table(["구분", "내용"],
            [["데이터", "Netflix 국가별 주간 TV Top 10 + TMDB 작품 정보(언어·제작국·장르·회차·줄거리) + Netflix 시청 보고서(공개일). "
                      f"넷플릭스 단독 시리즈 시즌 1, **해외 미진입작 포함**(선택 편향 방지)"],
             ["분석 단위", f"**작품 × 해외 시장** 한 칸(제작국 제외 최대 92개 시장). 독립 표본은 **작품**: 학습 {N_TRAIN}편, 평가 {N_EVAL}편"],
             ["종속변수 y", "공개 후 **8주 안에 그 시장 Top 10에 들었나**(1) / 아니면(0)"],
             ["독립변수 x (시장마다 값이 다름)", "시장 기본 진입률, 언어·제작국·장르 **이력**, 같은 주 언어·같은 지역(0/1), 유사작 이력 → ③에서 만든다"],
             ["작품 수준 변수", "회차(log), 이력의 시장 평균: 한 작품 안 모든 시장에 같은 값 → **확률 수준은 바꾸지만 시장 순서는 못 바꾼다**"],
             ["시간 설계", "**2022–23년에 학습·선택, 2024–25년에 평가(1회 채점).** 과거 이력은 결정일까지 결과가 확정된 작품만 사용(미래 정보 누수 차단)"]],
            [3.3, 13.9], size=7.7)

card("①", "EDA (탐색적 자료 분석)", "수업 개념: 기술 통계, 교차표·히트맵, 신뢰구간", [
    ("알아낼 것", "언어·제작국 같은 기본 정보만으로도 진입 시장이 갈리는가? 모형이 넘어야 할 기준은 어디인가?"),
    ("기법과 이유", "언어 × 시장 지역별 **진입률 교차표(히트맵)**. 모형을 만들기 전에 자료의 구조와 기준선을 먼저 본다"),
    ("데이터·방법", f"학습 기간 {N_TRAIN}편의 작품×시장 진입 여부를 묶어 비율을 내고, 작품을 다시 뽑아(2,000번) 95% 구간을 붙였다"),
    ("결과", f"한국어 작품의 동·동남아 진입률 **{KO['EAsia']:.0%} [58, 83]** vs 영어 작품 **{EN['EAsia']:.0%} [10, 16]**. 학습 작품의 53%는 해외 10곳 미만에 진입"),
    ("→ 연결", "언어 이력만으로도 강한 단서다 → 새 정보는 **이 기준선을 넘어야** 가치가 있다. 10곳을 다 맞히기 불가능한 작품이 많아 ‘가능한 최대’도 함께 본다"),
])
pic(FIG / "s04_r_04_language_region_heatmap.png", 10.8, "① EDA 결과: 작품 언어 × 시장 지역별 Top 10 진입률 (학습 기간 2022–23년). 한국어는 동·동남아, 힌디어는 남아시아에 집중", new_page=True)
card("②", "상관분석 (RQ1)", "수업 개념: 피어슨 상관계수, 유사도, 텍스트 임베딩", rows=[
    ("알아낼 것", "같은 언어·제작국 안에서도 **내용이 비슷한 작품**은 비슷한 시장에 진입했나?"),
    ("기법과 이유", "**피어슨 상관**: 두 작품의 ‘시장별 진입 패턴’(시장 평균을 뺀 값)이 함께 움직이는지 재기에 알맞다"),
    ("데이터·변수", "같은 언어·제작국 묶음 안 234편. 내용 유사도 = (G + T) ÷ 2. G = 장르 태그의 Jaccard, T = 줄거리 임베딩(**Sentence-BERT**, all-MiniLM-L6-v2) 코사인을 후보 안 백분위로 바꾼 값. 같은 묶음 안이라 언어·제작국 항은 넣지 않았다"),
    ("방법", "작품마다 내용이 가장 가까운 5편과의 평균 상관을 나머지 작품과의 평균 상관과 비교"),
    ("결과", f"가까운 5편 **{RQ1['top5_corr']:.2f}** vs 나머지 **{RQ1['rest_corr']:.2f}**, 차이 +{RQ1['diff']:.2f} [{RQ1['ci_lo']:.2f}, {RQ1['ci_hi']:.2f}]. 닮는 경향은 있다(관련이지 인과 아님)"),
    ("→ 연결", "그렇다면 유사작 정보를 **예측 변수로 넣으면 추천이 좋아질까?** → RQ2. 관련이 있다고 예측에 새 정보를 준다고 단정할 수 없으므로 따로 시험한다"),
])
card("③", "Feature Engineering (변수 만들기)", "수업 개념: 범주형 변수 변환, 결측·희소 처리, 누수 방지", [
    ("알아낼 것", "작품 정보(‘한국어’, ‘드라마’)를 **시장마다 값이 다른** 예측 재료로 어떻게 바꿀까?"),
    ("왜 필요한가", "‘한국어 = 1’을 그대로 넣으면 모든 시장에 같은 값이 더해져 **작품 안 시장 순서가 바뀌지 않는다**"),
    ("방법", "결정일까지 확정된 과거 작품으로 “같은 언어 작품이 **이 시장**에 든 비율” 같은 **이력 변수**를 계산. 편수가 적으면 시장 평균 쪽으로 당긴다(수축 보정)"),
    ("예시: 폭싹 × 인도네시아", f"시장 기본 진입률 {LR['base']:.0%} → 언어 이력 {LR['h_lang']:.0%} · 제작국 이력 {LR['h_origin']:.0%} · 장르(드라마) 이력 {LR['h_genre']:.0%} · 유사작 이력 {LR['h_comp']:.0%}"),
    ("→ 연결", "이 이력들이 ④ 회귀식의 독립변수 x가 된다. 정보를 더할수록 인도네시아 순위가 86위 → 3위 → 1위로 올라간다"),
])
pic(FIG / "s08_r_08_tangerines_indonesia.png", 13.0, "변수 만들기 예시: 폭싹 속았수다 × 인도네시아 한 칸. 정보를 더할수록 순위가 86위 → 3위 → 1위 (해외 92개 시장 중, 발표 8장)")

# ================================================================= PAGE 2
head("④", "로지스틱 회귀 (RQ2): 무엇을 예측하고, 정보를 어떻게 더해 비교했나", new_page=True)
small_table(["", "내용"],
            [["예측 대상", "작품 i가 시장 c에서 8주 안에 Top 10에 들 **확률** P(y = 1). 작품마다 확률이 높은 해외 시장 10곳을 추천한다"],
             ["회귀식", "P(y = 1) = 1 ÷ (1 + e^(−z)),   z = β₀ + β₁·기본 진입률 + β₂·언어 이력 + β₃·제작국 이력 + … (③의 변수)"],
             ["선택 이유", "y가 0/1인 **분류 문제**이고, 확률로 시장을 줄 세울 수 있으며, 계수로 ‘왜 이 시장인지’ 설명 가능. 독립 표본 502편에 맞는 단순한 모형"]],
            [2.4, 14.8], size=7.7)
small_table(["단계", "같은 회귀식에 더한 변수", "이 비교가 답하는 질문", "이름"],
            [["0", "시장 기본 진입률만 (작품 정보 없음, 학습 없음)", "작품을 모르면 어디를 추천하나? (기준선)", "M0 기본 목록"],
             ["1", "+ 언어·제작국 이력, 같은 주 언어·같은 지역", "언어·제작국 이력은 얼마나 더 맞히나?", "M1"],
             ["2", "+ 장르 이력, 회차", "장르·회차는 더 맞히나?", "M2"],
             ["3", "+ 유사작 이력 (유사도 S 상위 10편, 줄거리 포함)", "**유사작은 더 맞히나? (RQ2의 주 비교)**", "M3"],
             ["3a", "+ 유사작 이력 (S에서 줄거리 T를 뺀 (L + G) ÷ 2로 찾음)", "줄거리의 몫은? (M3와 비교)", "M3a"]],
            [1.1, 6.6, 6.5, 3.0], size=7.6, highlight=[3], bold_first=True)
P("**유사작 유사도(M3):** S = (L + G + T) ÷ 3. L = 0.5×(원어 같음) + 0.5×(제작국이 하나라도 겹침), G = 장르 Jaccard, T = 줄거리 코사인의 후보 안 백분위(줄거리가 없으면 L, G만 평균). "
  "결정일 전에 결과가 확정된 작품 중 S 상위 10편(k = 10은 2023년 검증으로 선택)의 시장별 진입을 S로 가중하고 편수가 적으면 시장 평균 쪽으로 당겨 ‘유사작 이력’을 만든다.", size=7.3, after=2)
card("⑤", "ANN (인공신경망)", "수업 개념: 은닉층, 활성화 함수, 과적합·정규화, 하이퍼파라미터", [
    ("알아낼 것 · 이유", "같은 정보를 **비선형으로 결합**하면 더 맞히나? Netflix 사례가 은닉층 1개 신경망을 쓴 것을 따랐다"),
    ("방법", "회귀 3단계(M3)와 같은 입력 11개 → 은닉층 1개(ReLU). 502편뿐이라 작게 만들고 L2 정규화·학습 횟수 고정·5개 평균으로 **과적합 위험을 줄였다**(검증 손실이 0.49 부근에서 평평하고 다시 뚜렷이 오르지 않음). 노드 수와 정규화 강도만 2023년 검증으로 골랐다"),
])
SEL = R["rq2_selection"]
vp = lambda m: f"{SEL['valid_p10_context'][m] * 100:.1f}%"
auc = lambda m: f"{MET[m]['auc']:.3f}"
card("⑥", "모델 평가", "수업 개념: 학습/평가 분리, 평가 지표, 부트스트랩 신뢰구간", [
    ("지표와 이유", "정확도 대신 **Precision@10**(추천 10곳 중 실제 Top 10에 든 비율). 담당자가 받는 10곳 목록과 같은 모양의 지표다. ‘10곳 중 몇 곳’은 보조 표현"),
    ("방법", f"2022–23년에 학습·선택한 모형을 저장한 뒤 2024–25년 {N_EVAL}편에 **한 번** 채점. 같은 작품끼리 두 모형의 차이를 작품 재추출로 95% 구간을 냄"),
    ("판정 기준", "**통계적:** p < 0.05, 구간 하한 > 0 (우연만으로 보기 어려움) · **실질적:** 평균 +1%p 이상 (10곳 중 0.1곳, 채점 전에 정함) · **복잡성:** 필요한 정보와 추정 파라미터 수"),
    ("p값", "짝지은 t-검정. H0: 같은 작품에서 두 모형의 Precision@10 차이 평균 = 0, H1: ≠ 0, 유의수준 5%. 결과 확인 후 보조로 추가, 다중비교 보정 없음. p < 0.05 여부가 구간 판단과 모두 같았다"),
    ("사전 규칙 (RQ2, 채점 전 고정)", "유사작의 추가 가치를 판정하는 장치. **M3−M2의 95% 구간 하한 > 0 그리고 평균 차이 ≥ 1%p**, 또 M3−M0 하한 > 0이면 M3, 아니면 M2(M2−M0 하한 > 0 필요). "
                                     f"M1·M3a·ANN은 규칙 밖 보조 비교. 결과: M3−M2 {dp(D['M3-M2'])} → 미충족, 유사작의 추가 가치 확인 못함. 최적 모델을 고르는 규칙은 아니다"),
    ("검증 vs 평가 패턴", f"Precision@10, 2023년 검증 {SEL['n_valid']}편: M0 {vp('M0')} → M1 {vp('M1')} → M2 {vp('M2')} → M3 {vp('M3')} → ANN {SEL['valid_p10_ann']['16/1'] * 100:.1f}% / "
                          f"2024–25년 평가 {N_EVAL}편: {pc('M0')} → {pc('M1')} → {pc('M2')} → {pc('M3')} → {pc('ANN')}. 두 기간 모두 M0→M1에서 크게 오르고 그 뒤는 작다"
                          f"(검증의 M2→M3 약 {(SEL['valid_p10_context']['M3'] - SEL['valid_p10_context']['M2']) * 100:.1f}%p는 평가에서 0.4%p). 평가 기간 진입률이 높아 수준 자체는 다르다"),
    ("보조 지표 ROC-AUC", f"작품 안에서 진입 시장이 미진입 시장보다 높은 점수를 받을 확률(작품별 AUC 평균, 평가 {R['rq2_eval']['n_auc']}편): "
                          f"M0 {auc('M0')} → M1 {auc('M1')} → M2 {auc('M2')} → M3 {auc('M3')} → ANN {auc('ANN')}로 같은 모양. "
                          f"진입 0곳 {R['rq2_eval']['zero_entry']}편은 AUC를 계산할 수 없어 빠지지만 Precision@10에는 포함(어떤 모형도 맞힐 수 없음)"),
])
pic(FIG / "b04_model_tree.png", 6.6, "모형 관계와 Precision@10: 개선의 대부분은 언어·제작국·지역 이력(M0→M1)에서 나온다")

head("·", "그래서 어떤 모델을, 어떻게 쓰나: 성과·유의성·실질 기준·복잡성을 함께 보았다")
small_table(SYNTH_HEAD, synth_rows(), [1.2, 4.1, 1.9, 3.3, 1.3, 1.3, 1.7, 2.4], size=7.3, highlight=[1], bold_first=True)
P(SYNTH_NOTE, size=7.3, after=2, color=MUTED)
rq3 = {(r["split"], r["group"], r["comparison"]): r for r in R["rq2_eval"]["rq3"]}
g = lambda a, b, c="M2-M0": dp(rq3[(a, b, c)])
P("**RQ3 (보조): 어떤 작품에서 맞춤 추천이 더 나은가?** 기본 목록 대비 개선(M2−M0)은 미국 영어 작품 " + g("language", "us_english") + f"({rq3[('language', 'us_english', 'M2-M0')]['n']}편), "
  "그 외 언어 " + g("language", "other") + f"({rq3[('language', 'other', 'M2-M0')]['n']}편)로 둘 다 양수였고 비영어 작품에서 더 컸다. "
  "유사작이 가까운/먼 작품은 비슷했고(" + dp(rq3[("closeness", "near", "M2-M0")]).split(" [")[0] + " / " + dp(rq3[("closeness", "far", "M2-M0")]).split(" [")[0] + "), 집단 간 차이는 검정하지 않았다. "
  "**시사점:** 비영어 작품일수록 기본 목록 대신 맞춤 목록(M1)을 먼저 검토할 가치가 클 수 있다.", size=7.6, after=2)
pic(FIG / "b03_tangerines_dots.png", 7.2, "폭싹 속았수다: 기본 목록 1곳, 추천 모델 M1 목록 10곳 적중 (이 문서의 사례 그림은 RQ2 비교 기준인 M2 목록, 역시 10곳)")
boxes([("폭싹 속았수다에 적용하면", [f"기본 목록 **{L['hits']['M0']}곳** → 추천 모델 **M1 목록 {L['hits']['M1']}곳 모두 적중**(사례 그림의 M2 목록도 {L['hits']['M2']}곳): "
                                    "언어·제작국 이력만으로 같은 결과. 잘 알려진 한 작품의 예시일 뿐이다."]),
       ("활용 (제안, 효과는 검증 안 함)", ["① M1 목록 10곳(장르 정보가 안정적이면 M2) → ② 비슷한 과거 작품 3편을 설명 자료로 → ③ 1순위 시장부터 지역팀 확인 → ④ 결과를 다음 분기 이력에 기록"]),
       ("한계", ["제공 여부·홍보 노출은 관측 못함 · 평가 기간은 설계 전 탐색한 적 있음 · 과거 패턴을 따라 새 시장 발굴엔 약함"])],
      [5.9, 6.0, 5.3], fill=[PALE, IVORY, IVORY], size=7.6)

t = doc.add_table(rows=1, cols=1)
borders(t, inside=False, color=GREEN, size=2)
cell_margins(t, 70, 70, 200, 200)
fix_width(t)
c = t.rows[0].cells[0]
c.width = Cm(W)
shade(c, GREEN)
p = c.paragraphs[0]
set_font(p.add_run("결론: 복잡한 AI보다, 과거 시장 이력을 체계적으로 쓰는 것이 먼저다"), 10.2, True, GOLD)
para_spacing(p, after=1.5)
for line in [f"• **무엇을 더했나 → 얼마나 나아졌나:** 언어·제작국·지역 이력을 더하자 Precision@10 {pc('M0')} → {pc('M1')}(+16.9%p, p < 0.001).",
             "• **그 뒤:** 장르(+0.6%p), 유사작(+0.4%p), 신경망(+0.2%p)은 모두 1%p 미만이고 유의하지 않았지만 정보와 파라미터는 늘었다. 닮은 작품은 닮은 시장에 가는 경향이 있었지만(RQ1), 언어·제작국·장르 이력 위에서 추가 가치는 확인되지 않았다.",
             "• **통계적 유의성 ≠ 실질적 의미:** 사후 탐색 M3a는 p = 0.023이지만 +0.5%p에 그쳤고 확증이 아니다.",
             "• **추천:** **M1 우선 도입**, M2 확장 대안, M3a 향후 검증 후보, M3·ANN 도입 보류. 결과를 보고 도출한 실무 제안이며 경제적 최적성을 입증하지 않았다."]:
    q = c.add_paragraph()
    rich(q, line, 8.1, "FFFFFF")
    para_spacing(q, after=0.6, line=1.1)

assert f10(MET["M1"]["p10"]) == "6.13" and dx(D["M1-M0"]) == "+1.69곳 [+1.45, +1.93]"
assert round(LR["h_lang"] * 100) == 70 and round(KO["EAsia"] * 100) == 71
from docx.shared import Pt as _Pt
from docx.enum.text import WD_LINE_SPACING as _LS
_end = doc.add_paragraph()  # Word needs a paragraph after the last table; keep it 1 pt so it cannot spill onto a new page
_end.paragraph_format.space_before = _end.paragraph_format.space_after = _Pt(0)
_end.paragraph_format.line_spacing_rule = _LS.EXACTLY
_end.paragraph_format.line_spacing = _Pt(1)
set_font(_end.add_run(""), 1)
doc.save(OUT)
print("wrote", OUT.relative_to(ROOT))
