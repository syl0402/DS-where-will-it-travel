"""Build the Korean team report (A4 portrait DOCX). Numbers are read from results/results.json where they are quoted
as values; prose restates docs/project_plan.md, method_rationale.md and insights_log.md. No new analysis.
Run: .venv/Scripts/python -u -X utf8 report/make_figures.py
     .venv/Scripts/python -u -X utf8 report/build_report.py
     powershell -File report/to_pdf.ps1      (Word: update TOC, export PDF)
"""
import json
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "report" / "figures"
OUT = ROOT / "report" / "where_will_it_travel_team_report.docx"
R = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf8"))

GREEN, INK, GOLD = "32664F", "20312A", "F6DDA1"
PALE, IVORY, RULE, MUTED = "E8EEE5", "F8F6EF", "D5D9CB", "666B59"
FONT = "Malgun Gothic"
FIG_SCALE = 0.86  # report figures are drawn for 16 cm; scaled to fit the page budget

# ---------------------------------------------------------------- stored numbers used in the text
E = R["rq2_eval"]
MET = {m["model"]: m for m in E["metrics"]}
D = E["diffs"]


def h10(x):
    return f"{x * 10:.2f}"


def ci10(d):
    lo = d["ci_lo"] * 10
    return f"[{0.0 if abs(lo) < 5e-3 else lo:+.2f}, {d['ci_hi'] * 10:+.2f}]".replace("+0.00", "0.00")


def dd(k):
    return f"{D[k]['diff'] * 10:+.2f}곳 {ci10(D[k])}"


EX = R["exploratory_post_hoc"]["M3a-M2"]  # post-hoc exploratory comparison (scripts/s8_explore_m3a.py)
DX = f"{EX['diff'] * 10:+.2f}곳 {ci10(EX)}"
PV = R["supplementary_pvalues"]["comparisons"]  # scripts/s9_pvalues.py, supplementary only
pv = lambda k: "< 0.001" if PV[k]["p_t"] < 0.001 else f"{PV[k]['p_t']:.3f}"


# Precision@10 (%) is the core metric; hits per 10 (x 10) is the business reading.
def pc(m):
    return f"{MET[m]['p10'] * 100:.1f}%"


def dp(d):
    lo = 0.0 if abs(d["ci_lo"] * 100) < 0.05 else d["ci_lo"] * 100
    return f"{d['diff'] * 100:+.1f}%p [{lo:+.1f}, {d['ci_hi'] * 100:+.1f}]".replace("+0.0,", "0.0,").replace("−", "-")


SIZE = {m["model"]: m["parameters_total"] for m in R["model_complexity"]}
SIZE["M3a"] = SIZE["M3"]  # same logistic structure as M3 (11 inputs, 12 estimates)
SYNTH_HEAD = ["모델", "더한 정보", "Precision@10", "앞 단계 대비 [95% 구간]", "p값", "1%p 이상", "추정 파라미터", "제안"]


def synth_rows(post_hoc_mark="*"):
    """Overall judgment per model: Precision@10, paired gain over the previous step with its interval, the
    supplementary p-value, the 1%p threshold, model size and the post-hoc business suggestion."""
    spec = [("M0", None, "시장 기본 이력", "쓰지 않음 (기준)"),
            ("M1", "M1-M0", "+ 언어·제작국·지역 이력", "**실무 우선 도입**"),
            ("M2", "M2-M1", "+ 장르·회차", "확장 대안"),
            ("M3", "M3-M2", "+ 유사작 (줄거리 포함)", "도입 보류"),
            ("ANN", "ANN-M3", "M3 정보 + 신경망", "도입 보류"),
            ("M3a", "M3a-M2", "+ 유사작 (언어·장르로 찾음, M2 대비)", "향후 검증 후보")]
    rows = []
    for m, k, info, use in spec:
        name = m + (post_hoc_mark if m == "M3a" else "")
        if k is None:
            rows.append([name, info, pc(m), "기준", "–", "–", f"{SIZE[m]:,}", use])
            continue
        d = EX if k == "M3a-M2" else D[k]
        rows.append([name, info, pc(m), dp(d), pv(k), "O" if d["diff"] >= 0.01 else "X", f"{SIZE[m]:,}", use])
    return rows


SYNTH_NOTE = ("* 사후 탐색: 결과를 본 뒤 고른 비교라 확증이 아니다. 앞 단계 대비 = 같은 작품끼리의 평균 차이(작품 부트스트랩 95% 구간), "
              "p값 = 작품별 짝지은 t-검정(양측, 보조), 다중비교 보정 없음. **제안은 유의성 O/X 하나로 정한 것이 아니라** Precision@10, 개선 폭, "
              "p값과 구간, 1%p 기준, 모델 복잡성을 함께 보고 결과 확인 후 도출한 실무 제안이며, 비용은 재지 않아 경제적 최적성을 입증하지 않았다.")
assert pc("M1") == "61.3%" and dp(D["M1-M0"]) == "+16.9%p [+14.5, +19.3]"


assert h10(MET["M2"]["p10"]) == "6.19" and h10(MET["ANN"]["p10"]) == "6.25" and h10(MET["ceiling"]["p10"]) == "7.17"
assert dd("M1-M0") == "+1.69곳 [+1.45, +1.93]" and dd("M3-M2") == "+0.04곳 [0.00, +0.09]"

doc = Document()
fig_no, tab_no = [0], [0]
FIGLIST = []  # (no, title, source) for the appendix


# ---------------------------------------------------------------- low-level helpers
def set_font(run, size=None, bold=None, color=None, italic=None, font=FONT):
    run.font.name = font
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(a), font)
    rfonts.set(qn("w:eastAsia"), FONT)  # Hangul always in Malgun Gothic
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def shade(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"), shd.set(qn("w:color"), "auto"), shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def cell_margins(table, top=40, bottom=40, left=80, right=80):
    tblpr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for side, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:w"), str(v)), e.set(qn("w:type"), "dxa")
        mar.append(e)
    tblpr.append(mar)


def borders(table, color=RULE, size=4, inside=True):
    tblpr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{side}")
        none = side in ("left", "right", "insideV") or (not inside and side == "insideH")
        e.set(qn("w:val"), "nil" if none else "single")
        e.set(qn("w:sz"), str(size)), e.set(qn("w:color"), color)
        b.append(e)
    tblpr.append(b)


def cell_border(cell, side, color, size):
    tcpr = cell._tc.get_or_add_tcPr()
    b = tcpr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders")
        tcpr.append(b)
    e = OxmlElement(f"w:{side}")
    e.set(qn("w:val"), "single"), e.set(qn("w:sz"), str(size)), e.set(qn("w:color"), color)
    b.append(e)


def para_spacing(p, before=0, after=4, line=1.18, keep=False):
    pf = p.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing = Pt(before), Pt(after), line
    if keep:
        pf.keep_with_next = True


def rich(p, text, size=9.3, color=INK, base_bold=False):
    """**bold** and `code` markup."""
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**"):
            set_font(p.add_run(part[2:-2]), size, True, color)
        elif part.startswith("`"):
            set_font(p.add_run(part[1:-1]), size - 0.8, base_bold, "4A5A50", font="Consolas")
        else:
            set_font(p.add_run(part), size, base_bold, color)
    return p


# ---------------------------------------------------------------- block helpers
def P(text, size=9.3, after=4, align=None, color=INK, keep=False):
    p = doc.add_paragraph()
    rich(p, text, size, color)
    para_spacing(p, after=after, keep=keep)
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p


def bullets(items, size=9.2):
    for t in items:
        p = doc.add_paragraph(style="List Bullet")
        rich(p, t, size)
        para_spacing(p, after=1.5)
        p.paragraph_format.left_indent = Cm(0.55)


def H1(text, new_page=True):
    p = doc.add_heading(level=1)
    if new_page:
        p.paragraph_format.page_break_before = True
    set_font(p.add_run(text), 16, True, GREEN)
    para_spacing(p, before=0 if new_page else 14, after=6, keep=True)
    pbdr = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    bot.set(qn("w:val"), "single"), bot.set(qn("w:sz"), "10"), bot.set(qn("w:color"), GREEN), bot.set(qn("w:space"), "3")
    pbdr.append(bot)
    p._p.get_or_add_pPr().append(pbdr)


def H2(text):
    p = doc.add_heading(level=2)
    set_font(p.add_run(text), 11.5, True, GREEN)
    para_spacing(p, before=7, after=3, keep=True)


def H3(text):
    p = doc.add_paragraph()
    set_font(p.add_run(text), 9.8, True, INK)
    para_spacing(p, before=4, after=2, keep=True)


def table(header, rows, widths, size=8.2, head_fill=GREEN, zebra=True, bold_first=False, caption=None, source=None,
          highlight=None):
    if caption:
        tab_no[0] += 1
        cp = doc.add_paragraph()
        set_font(cp.add_run(f"표 {tab_no[0]}. "), 8.6, True, GREEN)
        set_font(cp.add_run(caption), 8.6, True, INK)
        para_spacing(cp, before=3, after=2, keep=True)
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t)
    cell_margins(t)
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]
        shade(c, head_fill)
        c.paragraphs[0].text = ""
        rich(c.paragraphs[0], h, size, "FFFFFF", base_bold=True)
        para_spacing(c.paragraphs[0], after=0, line=1.05)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.rows[i + 1].cells[j]
            if highlight is not None and i in highlight:
                shade(c, GOLD)
            elif zebra and i % 2 == 1:
                shade(c, IVORY)
            lines = str(v).split("\n")
            for k, line in enumerate(lines):
                p = c.paragraphs[0] if k == 0 else c.add_paragraph()
                rich(p, f"**{line}**" if (bold_first and j == 0 and line) else line, size)
                para_spacing(p, after=0, line=1.05)
    whole = len(t.rows) <= 9  # short tables stay on one page; long ones keep at least the header with row 1
    for r_i, row in enumerate(t.rows):
        trpr = row._tr.get_or_add_trPr()
        trpr.append(OxmlElement("w:cantSplit"))  # keep a row on one page
        for j, w in enumerate(widths):
            row.cells[j].width = Cm(w)
            if (whole and r_i < len(t.rows) - 1) or r_i == 0:
                for q in row.cells[j].paragraphs:
                    q.paragraph_format.keep_with_next = True
    hdr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    hdr.append(th)
    if source:
        sp = doc.add_paragraph()
        set_font(sp.add_run(f"출처: {source}"), 7.3, False, MUTED)
        para_spacing(sp, before=1, after=5)
    else:
        sp = doc.add_paragraph()
        para_spacing(sp, after=3)
        sp.paragraph_format.line_spacing = 0.6
    return t


def callout(title, lines, fill=PALE, edge=GREEN, size=8.9):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t, inside=False, color=fill, size=2)
    cell_margins(t, 70, 70, 140, 120)
    c = t.rows[0].cells[0]
    c.width = Cm(17.0)
    shade(c, fill)
    cell_border(c, "left", edge, 24)
    t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    p = c.paragraphs[0]
    set_font(p.add_run(title), size + 0.6, True, GREEN if fill != GREEN else "FFFFFF")
    para_spacing(p, after=2, keep=True)
    for k, line in enumerate(lines):
        q = c.add_paragraph()
        rich(q, line, size)
        para_spacing(q, after=1.2, line=1.12, keep=k < len(lines) - 1)
    sp = doc.add_paragraph()
    para_spacing(sp, after=2)
    sp.paragraph_format.line_spacing = 0.6


def formula(text, note=None):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t, inside=False, color=IVORY, size=2)
    cell_margins(t, 50, 50, 120, 120)
    c = t.rows[0].cells[0]
    c.width = Cm(17.0)
    shade(c, IVORY)
    p = c.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(text), 10, False, INK, font="Cambria Math")
    para_spacing(p, after=1 if note else 0)
    if note:
        q = c.add_paragraph()
        q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rich(q, note, 8)
        para_spacing(q, after=0)
    sp = doc.add_paragraph()
    para_spacing(sp, after=2)
    sp.paragraph_format.line_spacing = 0.6


def figure(path, title, source, width=16.0, reading=None):
    fig_no[0] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Cm(width * FIG_SCALE))
    para_spacing(p, before=2, after=1, keep=True)
    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(cp.add_run(f"그림 {fig_no[0]}. "), 8.6, True, GREEN)
    set_font(cp.add_run(title), 8.6, True, INK)
    para_spacing(cp, after=0, keep=True)
    sp = doc.add_paragraph()
    sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(sp.add_run(f"출처: {source}"), 7.2, False, MUTED)
    para_spacing(sp, after=4, keep=bool(reading))
    FIGLIST.append((fig_no[0], title, source))
    if reading:
        rows = [(k, v) for k, v in zip(("보여주는 것", "읽는 법", "발견", "해석", "비즈니스 의미"), reading) if v]
        t = doc.add_table(rows=len(rows), cols=2)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        borders(t, color=RULE, size=2)
        cell_margins(t, 25, 25, 70, 70)
        for i, (k, v) in enumerate(rows):
            a, b = t.rows[i].cells
            a.width, b.width = Cm(2.3), Cm(14.7)
            shade(a, PALE)
            rich(a.paragraphs[0], k, 7.9, GREEN, base_bold=True)
            rich(b.paragraphs[0], v, 7.9)
            para_spacing(a.paragraphs[0], after=0, line=1.05), para_spacing(b.paragraphs[0], after=0, line=1.05)
            trpr = t.rows[i]._tr.get_or_add_trPr()
            trpr.append(OxmlElement("w:cantSplit"))
        sp = doc.add_paragraph()
        para_spacing(sp, after=4)
        sp.paragraph_format.line_spacing = 0.6


def field(paragraph, instr, size=8, color=MUTED):
    r = paragraph.add_run()
    set_font(r, size, False, color)
    f1 = OxmlElement("w:fldChar")
    f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    f2 = OxmlElement("w:fldChar")
    f2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = "1"
    f3 = OxmlElement("w:fldChar")
    f3.set(qn("w:fldCharType"), "end")
    for e in (f1, it, f2, t, f3):
        r._r.append(e)


def page_break():
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)
    para_spacing(p, after=0)


# ---------------------------------------------------------------- document setup
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.0)
sec.top_margin, sec.bottom_margin = Cm(1.9), Cm(1.7)
sec.header_distance, sec.footer_distance = Cm(0.9), Cm(0.8)
sec.different_first_page_header_footer = True

st = doc.styles["Normal"]
st.font.name, st.font.size = FONT, Pt(9.3)
st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
for name in ("Heading 1", "Heading 2", "List Bullet"):
    s = doc.styles[name]
    s.font.name = FONT
    s.element.get_or_add_rPr()
    rf = s.element.rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        s.element.rPr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia"):
        rf.set(qn(a), FONT)
    s.font.color.rgb = RGBColor.from_string(GREEN if name.startswith("Heading") else INK)

from docx.enum.style import WD_STYLE_TYPE
for lvl, size, ind in ((1, 9.0, 0.0), (2, 8.4, 0.5)):
    ts = doc.styles.add_style(f"toc {lvl}", WD_STYLE_TYPE.PARAGRAPH)
    ts.base_style = doc.styles["Normal"]
    ts.font.size = Pt(size)
    ts.font.bold = lvl == 1
    ts.paragraph_format.space_before = Pt(2.5 if lvl == 1 else 0)
    ts.paragraph_format.space_after = Pt(0)
    ts.paragraph_format.line_spacing = 1.0
    ts.paragraph_format.left_indent = Cm(ind)
hp = sec.header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
set_font(hp.add_run("Where Will It Travel?  ·  팀원용 종합 분석 보고서"), 7.5, False, MUTED)
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_font(fp.add_run("– "), 8, False, MUTED)
field(fp, "PAGE")
set_font(fp.add_run(" –"), 8, False, MUTED)

# ================================================================= COVER
t = doc.add_table(rows=1, cols=1)
borders(t, inside=False, color=GREEN, size=2)
cell_margins(t, 260, 260, 380, 380)
c = t.rows[0].cells[0]
c.width = Cm(17.0)
shade(c, GREEN)
p = c.paragraphs[0]
set_font(p.add_run("데이터사이언스입문 팀 프로젝트  ·  팀원용 종합 분석 보고서"), 9.5, False, "D9E4DB")
para_spacing(p, after=10)
p = c.add_paragraph()
set_font(p.add_run("Where Will It Travel?"), 30, True, "FFFFFF")
para_spacing(p, after=2)
p = c.add_paragraph()
set_font(p.add_run("넷플릭스 신작이 먼저 검토할 해외 시장 10곳"), 16, True, GOLD)
para_spacing(p, after=8)
p = c.add_paragraph()
set_font(p.add_run("폭싹 속았수다로 따라가는 데이터, 방법, 결과, 활용"), 10.5, False, "FFFFFF")
para_spacing(p, after=0)
P("", after=10)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run().add_picture(str(FIG / "s01_r_01_tangerines_prerelease.png"), width=Cm(15.5))
para_spacing(p, after=8)
table(["이 보고서는", "내용"],
      [["누구를 위한 문서인가", "PPT 담당자와 발표 담당자. 발표 슬라이드(14장 + 부록)에 다 담지 못한 데이터, 방법, 세부 결과를 한곳에 모았다"],
       ["숫자의 기준", "모든 수치는 results/results.json(분석 결과 저장 파일)과 figures/data의 CSV에서 옮겼다. 새 분석·재학습·재채점은 하지 않았다"],
       ["슬라이드와의 관계", "발표 흐름(폭싹 속았수다 → 데이터 → 유사작 → 모형 → 결과 → 활용)을 그대로 따른다. 슬라이드에 쓸 그림의 파일 경로는 부록 A"],
       ["작성 기준일", "2026-12-04. 기획안(docs/project_plan.md)이 문서 간 기준"]],
      [3.6, 13.4], size=8.3, bold_first=True)

# ================================================================= EXECUTIVE SUMMARY
H1("핵심 요약 (Executive Summary)")
P("**질문.** 넷플릭스 글로벌 콘텐츠·마케팅 전략팀(가정)이 새 오리지널 시리즈를 공개하기 전, 93개 해외 시장 중 **어디를 먼저 검토하고 지역 팀과 협의할지** 10곳을 고른다. "
  "10곳은 우리가 가정한 검토 여력이다. 결과 변수는 **공개 후 8개 차트 주 안에 그 나라 Top 10에 들었는가(진입 0/1)**이며, 시청자 수·매출·홍보 효과는 측정하지 않는다.")
P("**자료와 설계.** Netflix 국가별 주간 TV Top 10, TMDB 작품 정보, Netflix 시청 보고서를 연결해 넷플릭스 단독 TV 시즌 1 작품을 만들었다. "
  "**2022–23년 502편으로 학습·선택하고, 2024–25년 453편으로 한 번 평가**했다. 이 기간 자료는 설계 전에 탐색된 적이 있어 독립 평가가 아니라 시간순 평가다. "
  "이력 변수는 의사결정일(공개 분기 첫날)까지 관측이 끝난 작품만으로 계산해 미래 정보가 섞이지 않게 했다.")
table(["단계", "질문", "핵심 결과 (수치는 results.json)"],
      [["EDA", "언어·제작국만으로 시장이 갈리나?", "동·동남아 진입률: 한국어 작품 71% [58, 83] vs 영어 13% [10, 16]. 해외 10곳 미만 진입 53%"],
       ["RQ1 상관", "내용이 비슷한 작품은 비슷한 시장에 갔나?", "같은 언어·제작국 안에서 가까운 5편과의 진입 패턴 상관 0.31 vs 나머지 0.18 (차이 +0.13, 6개 묶음 모두 양수). 관련 경향이며 예측 성과는 아님"],
       ["RQ2 분류", "어떤 정보가 추천 10곳을 개선하나?", f"10곳 중 적중: 무작위 {h10(MET['random']['p10'])} · M0 {h10(MET['M0']['p10'])} · M1 {h10(MET['M1']['p10'])} · **M2 {h10(MET['M2']['p10'])}** · M3 {h10(MET['M3']['p10'])} · ANN {h10(MET['ANN']['p10'])} · 상한 {h10(MET['ceiling']['p10'])}. "
        f"Precision@10 M0 {pc('M0')} → M1 {pc('M1')} → M2 {pc('M2')} → M3 {pc('M3')} → ANN {pc('ANN')}. M1−M0 {dp(D['M1-M0'])}, p < 0.001; 유사작 검증의 주 비교 M3−M2 {dp(D['M3-M2'])}, p = {pv('M3-M2')}"],
       ["RQ3 보조", "어떤 작품에서 맞춤 추천이 나은가?", "M2−M0은 미국 영어 +1.07곳, 그 외 +2.04곳으로 모두 양수. 집단 간 차이는 검정하지 않음"],
       ["적용", "폭싹 속았수다라면?", "추천 모델 M1 목록 10곳 모두 실제 진입(사례 그림의 M2 목록도 10곳). 기본 목록 M0은 1곳. 친숙함으로 고른 설명용 예시"]],
      [1.8, 4.4, 10.8], size=8.1, bold_first=True, caption="질문별 핵심 결과")
callout("결론: '어느 모델'보다 '어떤 정보부터'", [
    "• **목적과 방법:** 공개 전 콘텐츠 정보로 해외 시장별 Top 10 진입을 예측해 먼저 검토할 10곳을 추천했다. 로지스틱 회귀에 정보를 한 묶음씩 더하고, 같은 입력의 ANN으로 비선형 모델의 추가 가치도 확인했다. 핵심 지표는 Precision@10이다.",
    f"• **개선의 대부분은 언어·제작국·지역 이력에서:** Precision@10 {pc('M0')} → {pc('M1')}({dp(D['M1-M0'])}, p < 0.001). 이후 장르·유사작·신경망의 추가분은 모두 1%p 미만이고 유의하지 않았으며, 모델은 더 복잡해졌다.",
    "• **통계적 유의성 ≠ 실질적 의미:** 사후 탐색 M3a−M2는 p = " + pv("M3a-M2") + "로 유의했지만 +0.5%p에 그쳤고, 결과를 본 뒤 고른 비교라 확증이 아니다.",
    "• **추천:** Precision@10, 개선 폭, p값과 구간, 1%p 기준, 모델 복잡성을 함께 보면 **M1 우선 도입**, M2 확장 대안, M3a 향후 검증 후보, M3·ANN 도입 보류다. 결과를 보고 도출한 실무 제안이며 경제적 최적성을 입증하지 않았다.",
    "• 말하지 않는 것: 인과(\"언어가 진입을 만든다\"), 어느 모델이 최적이라는 주장, M2의 통계적 우월성, 비용 대비 효율(비용은 재지 않음), 시청 규모.",
])
P("**이 보고서를 쓰는 법.** 발표 흐름은 1장(배경) → 8장(결론)과 같다. 슬라이드 제작은 각 장의 그림과 부록 A의 파일 경로, 발표 준비는 각 장 끝의 ‘다음 분석으로’와 8장의 ‘지원하는 판단 / 지원하지 않는 판단’을 먼저 보면 된다.", size=8.8)

# ================================================================= TOC
tp = doc.add_paragraph()
tp.paragraph_format.page_break_before = True
set_font(tp.add_run("목차"), 16, True, GREEN)
para_spacing(tp, after=4)
tp = doc.add_paragraph()
field(tp, 'TOC \\o "1-2" \\h \\z \\u', size=9.3, color=INK)

# ================================================================= CH1
H1("1. 배경: 폭싹 속았수다, 어느 시장부터 볼까?")
H2("1.1 비즈니스 문제와 의사결정자")
P("폭싹 속았수다(When Life Gives You Tangerines)는 2025-03-07 공개된 한국어 드라마(16부작)다. 이 보고서는 이 작품이 **아직 공개 전이라고 가정**하고, 공개 분기 첫날인 "
  "**2025-01-01**에 전략팀이 무엇을 결정할 수 있었는지를 따라간다. 넷플릭스 오리지널은 여러 나라에 동시에 공개되지만, 전략팀과 지역 팀이 모든 시장을 같은 깊이로 검토할 수는 없다. "
  "그래서 질문은 ‘어디서 흥행할까’가 아니라 **‘어느 시장을 먼저 검토할까’**라는 순서의 문제가 된다.")
table(["항목", "내용"],
      [["의사결정자(가정)", "글로벌 콘텐츠·마케팅 전략팀"],
       ["결정 시점(가정)", "공개 분기 첫날. 그 분기 작품의 메타데이터(언어, 제작국, 장르, 회차, 줄거리)는 안다고 본다"],
       ["결정", "작품마다 먼저 검토하고 지역 팀과 협의할 해외 시장 10곳 (10은 가상의 검토 여력)"],
       ["산출물", "시장 순위, 참고할 과거 작품 3편과 그 시장, 시장별 참고 정보(과거 진입률), 주의사항"],
       ["말하지 않는 것", "시청자 수, 수익, 홍보 효과, 예산, 제작 여부"]],
      [3.4, 13.6], bold_first=True, caption="의사결정 설정", source="docs/project_plan.md 1절")
H2("1.2 산업 사례와 선행연구")
P("**Netflix Technology Blog(Dye, Ekanadham, Saluja, Rastogi, 2020-12) ‘Supporting content decision makers with machine learning’**은 콘텐츠 의사결정자의 두 질문, "
  "“이 작품은 어떤 과거 작품과 비교할 수 있나”와 “어느 지역에서 얼마나 볼까”를 다룬다. 메타데이터·태그·줄거리로 작품 임베딩을 만들고, 유사한 과거 작품의 국가별 성과(또는 유사도 가중평균)를 "
  "시청자 예측의 변수로 쓰며, 예측기는 은닉층 1개 신경망이다. 유사작 변수가 정확도를 높였다고 쓰지만 **수치는 공개하지 않았다**. 공식 주소는 자동 열람이 막혀(403) 재게시 본문을 읽었고 공식 본문은 팀원이 따로 확인했다.")
table(["연구", "다룬 내용", "우리가 쓰는 곳", "확인 범위"],
      [["Dye 외 (2020) Netflix Tech Blog", "유사작과 지역별 시청 예측", "문제 설정, 유사작 변수, ANN 구조", "재게시 본문 전체"],
       ["Lee & Ji (2024) PLOS ONE", "작품–국가 관련성(동시 진입 기반), 표본 밖 평가 없음", "작품–시장 관계라는 관점", "방법·결과"],
       ["Agah 외 (2025) arXiv 2505.02693", "신작 순위 평가", "신작 단위 순위 평가 관점", "v1 본문"],
       ["Lee, Lim, Choi, Jeong arXiv 2502.19043", "나라별 흥행 차이", "시장마다 다른 기본 수준(base)", "방법·결과"],
       ["Lee, Lim, Jeong arXiv 2507.01620", "나라 간 확산", "지역 근접성 변수의 배경", "서론·결과"],
       ["Jang, Kim, Baek (2023) Applied Economics Letters 30(3)", "언어·거리·문화와 콘텐츠 소비", "언어·지역 변수의 배경", "초록"],
       ["Reimers & Gurevych (2019) Sentence-BERT", "문장 임베딩", "줄거리 유사도", "초록"]],
      [5.0, 4.6, 4.4, 3.0], size=7.8, caption="선행연구와 확인 범위 (확인하지 못한 문헌은 싣지 않음)",
      source="docs/literature.md. 다른 연구의 성능과 비교하지 않으며 ‘최초’라고 쓰지 않는다")
H2("1.3 우리 프로젝트는 무엇이 다른가: 범위")
table(["", "Netflix 사례", "이 프로젝트"],
      [["자료", "내부 시청 자료", "공개 자료: 국가별 Top 10, TMDB, 시청 보고서"],
       ["예측 대상", "지역별 시청자 규모", "8주 안 국가별 Top 10 진입 여부(0/1)"],
       ["산출", "시청 예측", "작품마다 먼저 검토할 시장 10곳의 순위"],
       ["유사작의 역할", "예측 변수", "예측 변수(M3)로 시험하고, 추가 가치가 없으면 설명 자료"],
       ["평가", "수치 공개 안 됨", "2022–23년 학습·선택 → 2024–25년 1회 평가, 10곳 중 적중 수"]],
      [3.0, 5.6, 8.4], bold_first=True, caption="Netflix 사례와의 차이 — 우리는 Netflix 모델을 재현하지 않는다")
P("**왜 10곳인가.** 10은 가상의 검토 여력이며 분석 결과로 정한 값이 아니다. 실제 자료에서도 2022–23년 작품의 53%가 해외 10곳 미만에 진입해, 10곳을 모두 맞히는 것은 많은 작품에서 애초에 불가능하다. "
  "그래서 성과는 10점 만점이 아니라 **상한(가능한 최대)과 무작위 목록 사이**에서 읽는다(5.5절).")
H2("1.4 연구 질문과 전체 흐름")
table(["RQ", "질문", "바뀌는 결정", "수업 개념"],
      [["RQ1", "같은 언어·제작국 안에서도 내용이 비슷한 작품은 비슷한 시장에 진입했나?", "유사작을 시장 추천의 근거로 볼 수 있나", "Correlation"],
       ["RQ2", "유사작 정보는 언어·제작국·장르별 국가 이력보다 시장 추천을 개선하나?", "어떤 추천 규칙(모형)을 쓸까", "Classification, Complexity, Evaluation"],
       ["RQ3(보조)", "어떤 작품에서 맞춤 추천이 기본 시장 목록보다 나은가?", "맞춤 추천을 먼저 검토할 작품은?", "Interpretation"]],
      [1.6, 7.4, 4.6, 3.4], size=8.1, bold_first=True, caption="연구 질문")
figure(FIG / "f01_flow.png", "분석의 흐름: 각 단계의 결과가 다음 질문을 만든다", "report/figures/f01_flow.png (보고서용 새 도식, 기획안 0절)", width=16.0)

# ================================================================= CH2
H1("2. 데이터: 무엇을 어떻게 모았나", new_page=False)
H2("2.1 자료 출처와 수집")
table(["자료", "기간", "쓰는 것", "쓰지 않는 것"],
      [["Netflix 국가별 주간 TV Top 10", "2021-07-04 ~ 2026-11-22", "작품×국가 진입(결과), 과거 이력", "순위, 시청 시간(사후 값)"],
       ["TMDB 목록·상세", "시즌 1 방영 2021-07 ~ 2025-12", "원어, 제작국, 장르, 회차, 영어 줄거리, 포스터(표시용)", "투표·인기도, 키워드, 러닝타임"],
       ["Netflix 시청 보고서(engagement)", "2023–25 반기 보고서", "공개일, 전 세계 제공 여부(표본 조건만)", "시청 시간(사후 값)"]],
      [4.4, 3.6, 5.2, 3.8], size=8.0, bold_first=True, caption="자료 출처", source="docs/data_dictionary.md, docs/project_plan.md 2절")
P("**작품 목록은 차트와 무관하게 만들었다.** TMDB에서 방송망이 넷플릭스 단독인 TV 시리즈를 분기별로 모은 뒤 차트와 연결했다. 차트에 오른 작품만 모으면 성공작만 남는 **선택 편향**이 생기므로, "
  "**해외 미진입작도 표본에 포함**했다(미진입 157편 중 143편은 작품 존재를 확인, 14편은 0으로 둠).")
figure(FIG / "f02_pipeline.png", "데이터 파이프라인: 세 자료를 작품 단위로 연결해 작품 표와 진입 표를 만든다",
       "report/figures/f02_pipeline.png (scripts/data_build/s1_match.py, scripts/wt_core.py 기준)", width=14.5)
H2("2.2 Top 10–TMDB 연결(matching)")
bullets(["제목을 정규화(대소문자·악센트·기호 제거)한 키와 TMDB 별칭으로 연결한다. 시청 보고서와는 **공개일 차이 30일 이내**만 인정한다.",
         "차트 라벨은 작품의 공개 주부터 **8개 차트 주 안**에서만 연결한다. ‘Season 2’ 같은 이후 시즌 라벨은 제외하고, 다른 작품과 별칭이 겹친 라벨은 수작업으로 제외했다.",
         "공개일은 시청 보고서 값을 우선하고 없으면 TMDB 시즌 1 방영일을 쓴다. 이름과 공개일이 같은 중복은 하나만 남긴다."])
H2("2.3 표본, 단위, 결과 변수")
table(["구분", "용도", "편수(주 분석)"],
      [["2021 하반기 공개", "이력 전용(학습·평가하지 않음)", "148"],
       ["2022년 공개, 2023-01-01까지 마감", "검증용 학습", "253"],
       ["2023년 공개, 2024-01-01까지 마감", "검증(k와 ANN 설정 선택)", "203"],
       ["2022–23년 공개, 2024-01-01까지 마감", "최종 학습(253 + 203 + 2022년 말 미마감 46)", "502"],
       ["2024–25년 공개", "평가 1회 (미국 영어 139, 그 외 314)", "453"]],
      [5.6, 8.2, 3.2], size=8.2, caption="표본 구성 (전 세계 제공 'No' 제외)", source="docs/project_plan.md 2절, results.json rq2_selection·rq2_eval",
      highlight=[3])
bullets(["**표본 조건:** TMDB 방송망 넷플릭스 단독, TV 시즌 1, 장르 있음. 주 분석은 사후 보고서에서 전 세계 제공 ‘No’인 작품을 뺀다(실무자는 판권 범위를 안다고 가정). ‘확인 불가’는 남긴다(평가 54편). ‘No’ 포함 530편은 민감도 분석으로 한 번 계산했다(6.5절).",
         "**시장:** 2021 하반기 차트에 있던 93개국(러시아 제외). 대상 작품의 **제작국은 해외 시장에서 뺀다**(한국 작품이면 한국 칸 제외).",
         "**결과 변수(종속변수):** 공개 주부터 8개 차트 주 안에 그 나라 Top 10에 들면 1, 아니면 0. 마감(closed) = 8주차 일요일 + 7일.",
         "**분석 단위:** 작품×해외 시장 행은 약 4만 6천 개지만 **독립 표본은 작품(502편)**이다. 한 작품의 시장 행은 서로 얽혀 있으므로, 분할·구간 계산은 모두 작품 단위로 한다."])
H2("2.4 변수 정리와 결측·범주 처리")
table(["변수", "처리", "이유 / 상태"],
      [["원어", "원래 코드 유지(31개 중 16개가 10편 미만)", "희소 언어는 이력 계산에서 시장 평균 쪽으로 당김(m=5)"],
       ["제작국", "여러 국가면 하나라도 겹치는 작품을 같은 제작국으로 봄", "공동 제작 25편(2022–25)"],
       ["장르", "TMDB 장르를 10개로 묶음(Kids와 Family는 하나)", "10개에 해당 없으면 base(2021 하반기 3편, 평가 1편). 유형(다큐·리얼리티·애니)은 장르 태그로 반영"],
       ["회차", "log(1 + 시즌 1 회차)", "작품 수준 통제. 순위는 바꾸지 않음"],
       ["줄거리", "영어 overview → Sentence-BERT 384차원", "중앙값 24단어, 빈 줄거리 7편은 유사도에서 T를 빼고 L·G만 평균"],
       ["제외", "러닝타임(787편 결측), 제작사(135)·창작자(521) 결측, 키워드(미수집)", "결측이 많거나 공개 뒤 바뀔 수 있음"],
       ["누수로 금지", "투표·인기도·순위·시청 시간·진입국 수·태그 수·번역 수", "공개 뒤에 생기는 값. 로더가 결과 파생 열을 제거"]],
      [2.4, 6.8, 7.8], size=7.9, bold_first=True, caption="변수별 처리 (결측 수는 2022–25년 장르 있는 1,118편 기준)",
      source="docs/data_dictionary.md, docs/omitted_variables.md")
P("학습 기간 502편은 22개 언어, 장르 태그는 드라마 214편, 다큐멘터리 115, 코미디 103, 범죄 100, 리얼리티 75편 순이다. 원어·제작국·장르·회차에는 빈값이 없다.", size=8.8)
H2("2.5 시간순 설계와 누수(Data Leakage) 방지")
figure(FIG / "f03_timeline.png", "학습·검증·평가 기간. 평가 기간은 모형과 선택을 results.json에 저장한 뒤 한 번만 채점했다",
       "report/figures/f03_timeline.png (figures/data/sample_timeline.csv)", width=14.5)
table(["규칙", "내용", "왜"],
      [["이력은 결정일까지 마감된 작품만", "대상 작품의 이력·유사작은 closed ≤ 공개 분기 첫날인 작품만 (학습·검증·평가 행 모두)", "결정일에 알 수 없던 결과를 쓰지 않기 위해"],
       ["작품 단위 분할", "한 작품의 모든 시장 행은 한 집합에만. 무작위 행 분할 없음", "같은 작품이 학습과 평가에 동시에 들어가지 않게"],
       ["평가 중 계수 고정", "평가 기간에는 계수를 고정하고 이력만 분기마다 갱신", "실무에서 분기마다 자료가 쌓이는 상황 재현"],
       ["표준화", "평균·표준편차는 학습 행에서만 계산", "평가 자료의 분포가 학습에 새지 않게"],
       ["유사도에 결과 미사용", "유사작은 메타데이터와 줄거리로만 고름", "결과로 고르면 유사작 성과가 과장됨"],
       ["검사", "가짜 결과로 코드 실행, 미래 작품의 결과를 바꿔도 변수 값이 하나도 변하지 않음을 확인", "누수가 없음을 코드로 확인"]],
      [3.8, 7.6, 5.6], size=7.9, bold_first=True, caption="누수 방지 규칙", source="docs/project_plan.md 3절, scripts/wt_core.py history(), scripts/s3_check.py")
H2("2.6 품질 문제와 한계")
bullets(["**탐색 이력:** 2022–25년 자료와 2026년 1~9월 결과 일부는 이 설계 전에 탐색된 적이 있다. 그래서 “2022–23년에 학습·선택, 2024–25년에 평가”라고만 쓰고 독립 평가라고 하지 않는다.",
         "**사후 메타데이터:** 줄거리·장르·회차는 현재 TMDB 값이라 공개 뒤 수정됐을 수 있다. 제공 여부도 사후 보고서이고 나라별 정보가 아니다.",
         "**Top 10 기준 변경:** 넷플릭스가 2023-06에 기준을 시청 시간에서 조회수로 바꿨다고 발표했다(국가별 목록 적용 여부는 확인하지 못함).",
         "**알려진 오류:** 잔망루피(2025-11 공개)의 TMDB 제작국이 북한(KP)으로 되어 있다. 한국의 오류로 판단하지만 원자료를 고치지 않았다(표본에서 KP는 이 한 편).",
         "**초기 이력이 얇음:** 이력 작품은 2022년 1분기 97편, 2024년 1분기 650편이다. 초기 분기의 이력 변수는 시장 평균 쪽으로 더 당겨진다."])
P("**다음 분석으로:** 자료가 준비됐으니, 먼저 기본 정보(언어·제작국)만으로 시장이 얼마나 갈리는지 본다(3장).", size=8.8, color=GREEN)

# ================================================================= CH3
H1("3. 탐색적 분석(EDA): 기본 정보만으로 충분한가?", new_page=False)
P("**목적.** EDA는 다음 질문의 근거를 만드는 데만 썼다(2022–23년 502편). ① 언어·제작국이 이미 강한 정보인가 → 강한 기준선 필요성, ② 10곳을 맞히는 데 상한이 있나 → 평가 기준, "
  "③ 같은 언어·장르 안에서도 차이가 있나 → 줄거리와 유사작이 필요한가.")
figure(FIG / "s04_r_04_language_region_heatmap.png", "작품 언어 × 시장 지역별 해외 진입률 (2022–23년)",
       "figures/final_ko/r_04_language_region_heatmap.png (발표 4장) · 영어판 figures/final · 분석판 figures/analysis/eda_1_language_region.png", width=15.5,
       reading=["언어별 작품이 각 지역 시장의 Top 10에 든 비율(해외 칸 기준). 행 = 작품 언어(편수), 열 = 시장 지역",
                "진할수록 진입률이 높다. 편수가 적은 언어(독일어 10편 등)는 구간이 넓어 일반화하지 않는다",
                "한국어 작품의 동·동남아 진입률 71% [58, 83] vs 영어 13% [10, 16]. 힌디어 작품은 남아시아 76%. 한국어 작품은 중동·북아프리카 43%, 남아시아 42%로 북미(14%)·유럽(17%)보다 높다",
                "언어를 알면 먼저 볼 지역이 크게 좁혀진다. 다만 진입률에는 배급·더빙·홍보가 섞여 있어 ‘시장 취향’이라고 읽지 않는다",
                "첫 검토 목록은 언어·제작국의 과거 이력에서 시작할 수 있다 → 모형은 이 정보를 이미 가진 **강한 기준선**을 넘어야 가치가 있다"])
figure(FIG / "s05_r_05_reach_contrast.png", "같은 언어·같은 장르인데 해외 도달은 81곳 대 1곳 (+ 해외 진입 시장 수 분포)",
       "figures/final_ko/r_05_reach_contrast.png (발표 5장) · 분석판 figures/analysis/eda_2_entry_counts.png, eda_3_contrast_pair.png", width=15.5,
       reading=["왼쪽: 한국 리얼리티 피지컬: 100과 사이렌: 불의 섬의 해외 진입 시장 수. 오른쪽: 502편의 해외 진입 시장 수 분포",
                "왼쪽 사례는 규칙(RQ1 실행 전 고정)으로 고른 **일부러 극단적인 쌍**이다. 한국 작품 121쌍 중 진입 패턴 상관이 가장 낮은 쌍(r = −0.06, 121쌍 중앙값 0.42). 증거가 아니라 질문을 보여 주는 예시",
                "피지컬: 100은 81곳, 사이렌은 1곳(공통 시장 싱가포르). 전체 502편 중 0곳 142편(28%), 10곳 미만 264편(53%), 중앙값 8곳",
                "같은 언어·장르여도 도달 범위가 다를 수 있다. 그러나 121쌍의 중앙값 0.42가 보여 주듯 대부분은 기본 정보만으로도 어느 정도 닮는다",
                "언어·장르 밖의 내용 정보(줄거리, 비슷한 과거 작품)를 시험해 볼 이유가 된다. 또 10곳 미만 진입작이 절반이라 P@10에는 상한이 있다(학습 기간 상한 5.74곳, 무작위 2.41곳)"])
callout("EDA에서 얻은 것과 다음 질문", [
    "• **언어·제작국은 이미 강한 정보다.** → 모형 비교의 기준선을 M0(시장 평균)만이 아니라 언어·제작국·장르 이력을 가진 M1·M2로 둔다.",
    "• **10곳 만점이 아니다.** → 결과는 상한·무작위와 함께 본다. 학습 기간 해외 진입률은 2022년 21%에서 2023년 29%로 올랐다(연도 변화 → 확률 대신 순위만 평가).",
    "• **같은 언어 안에서도 갈린다.** → 내용이 비슷한 작품이 비슷한 시장에 갔는지 확인한다(RQ1, 4장).",
])

# ================================================================= CH4
H1("4. RQ1 유사도와 상관: 비슷한 작품은 비슷한 시장에 갔나?", new_page=False)
H2("4.1 비즈니스 목적")
P("전략팀은 새 작품을 볼 때 자연스럽게 “예전에 비슷한 작품은 어디서 잘 됐지?”를 묻는다. 이 직관이 자료에서도 보이는지, 즉 **유사작을 시장 추천의 근거로 삼을 수 있는지**를 먼저 확인한다. "
  "언어가 같으면 비슷한 시장에 가는 것은 당연하므로(3장), **같은 언어·제작국 안에서** 내용까지 비교해야 새 정보가 있다.")
H2("4.2 유사도의 정의")
figure(FIG / "f05_similarity.png", "유사도 S의 세 요소와 쓰임", "report/figures/f05_similarity.png (scripts/wt_feat.py similarity(), wt_sim.py)", width=14.5)
formula("G(i, j) = |장르ᵢ ∩ 장르ⱼ| ÷ |장르ᵢ ∪ 장르ⱼ|      cos(i, j) = vᵢ · vⱼ  (정규화된 384차원 벡터)",
        "T = 후보 안 코사인 백분위 = (평균 순위 − 1) ÷ (후보 수 − 1)      S = (L + G + T) ÷ 3")
bullets(["**Sentence-BERT(Reimers & Gurevych 2019):** 이미 학습된 모델 `all-MiniLM-L6-v2`로 영어 줄거리를 숫자 384개로 바꾼다. 미세조정하지 않았고, 1,267편을 한 번 계산해 모델명·버전과 함께 저장했다(같은 100편 재계산 최대 차이 약 1e-7).",
         "**왜 줄거리 임베딩인가:** 줄거리가 중앙값 24단어로 짧아 같은 단어가 겹치지 않는 경우가 많다. 뜻이 가까운 문장을 가까운 벡터로 두는 도구가 적합하다고 판단했다(대안: TF-IDF).",
         "**왜 백분위인가:** 코사인 값의 크기는 후보 집합마다 분포가 달라, 후보 안 상대 순위로 바꿔 L·G와 같은 0~1 척도에 맞췄다.",
         "**왜 단순 평균인가(가중치):** 유사도에는 정답이 없고, 결과로 가중치를 학습하면 결과가 유사도에 섞인다. 팀원이 설명할 수 있는 동일 가중을 택했다. **동일 가중 자체는 임의적**이며 이것이 한계다."])
H2("4.3 상관 분석 방법")
formula("패턴ᵢ꜀ = 진입ᵢ꜀ − 시장 c의 평균 진입률(502편)      rᵢⱼ = Pearson(패턴ᵢ, 패턴ⱼ), 공통 해외 시장",
        "작품 i의 값 = 내용이 가장 가까운 5편과의 평균 r − 나머지 작품과의 평균 r   (같은 언어·제작국 묶음 안)")
bullets(["**표본:** 502편 → 같은 (원어, 제작국) 묶음이 20편 이상인 단독 제작국 작품 327편(미국 영어 185, 영국 영어 35, 한국어 35, 스페인 스페인어 28, 일본어 24, 인도 힌디어 20) → "
         "해외 1곳 이상·전부 미만 진입작만 **234편**(상관을 계산할 수 있는 작품).",
         "**내용 유사도:** RQ1에서는 언어·제작국이 같으므로 L을 빼고 G와 T의 평균으로 ‘가까운 5편’을 고른다. 장르(G)만 쓴 값도 함께 본다.",
         "**구간:** 묶음 안 작품을 2,000번 다시 뽑은 **기술적 95% 구간**이다. 이미 계산한 쌍과 시장 평균을 고정한 조건부 구간이라 폭이 정확하지 않을 수 있어, 0 포함 여부로 유의성을 판정하지 않는다."])
H2("4.4 결과")
figure(FIG / "f09_rq1_groups.png", "가까운 5편과의 진입 패턴 상관 − 나머지와의 상관 (묶음별, 장르만 vs 장르+줄거리)",
       "report/figures/f09_rq1_groups.png (figures/data/rq1_groups.csv) · 발표판 figures/final_ko/r_07_rq1_association.png", width=14.5,
       reading=["점 = 묶음 평균 차이, 선 = 기술적 95% 구간. 초록 = 장르+줄거리로 고른 5편, 갈색 = 장르만으로 고른 5편",
                "0보다 오른쪽이면 ‘내용이 가까운 작품끼리 진입 시장이 더 닮았다’는 뜻이다. n이 작은 일본어(13편)는 구간이 넓다",
                "전체 상관 0.31 vs 0.18, 차이 **+0.13 [0.11, 0.15]**(장르만 +0.10). 6개 묶음 모두 양수: 미국 영어 +0.18, 일본어 +0.16, 힌디어 +0.10, 한국어 +0.08, 스페인어 +0.03, 영국 영어 +0.02",
                "같은 언어·제작국 안에서도 내용이 가까우면 시장이 더 닮는 **경향(연관)**이 있다. 다만 미국 작품이 53%라 전체 평균을 끌어올리고, 한국·스페인은 줄거리를 더해도 커지지 않았다. 묶음 간 차이는 검정하지 않았다",
                "유사작을 **참고 자료**로 보는 것은 근거가 있다. 그러나 가까운 5편도 평균 상관 0.31이라 한 편을 그대로 따라갈 만큼 강하지 않다"])
figure(FIG / "s06_r_06_synopsis_comparison.png", "셀러브리티의 비교작: 장르만 vs 장르+줄거리 (같은 시기 작품끼리의 사후 비교)",
       "figures/final_ko/r_06_synopsis_comparison.png (발표 6장), figures/data/rq1_poster_case.csv", width=14.0)
P("셀러브리티(2023)는 기획안의 규칙(한국 작품 중 두 방식의 상위 5편이 가장 많이 다른 작품)으로 고른 사례다. 줄거리를 넣자 상위 5편 중 3편이 바뀌었고, 장르 기준 5위였던 **마스크걸이 1위**가 됐다. "
  "둘 다 온라인에서 보이는 인물을 다룬다. 마스크걸은 셀러브리티보다 늦게 공개돼(2023-08-18) **공개 전 추천 사례가 아니라 같은 기간 작품의 사후 비교**다. 반대로 점검 중 본 Wednesday의 줄거리 이웃에는 어린이물이 섞여, 짧은 줄거리의 한계도 보였다.", size=8.9)
callout("RQ1의 한계와 RQ2로 가는 이유", [
    "• 비슷한 진입 패턴은 판권·더빙·홍보 같은 배급의 공통점에서도 나올 수 있다. **인과가 아니라 관련**이다.",
    "• ‘나머지’ 작품끼리도 이미 많이 닮았다(힌디어 0.66, 한국어 0.35). 언어 이력을 이미 쓰는 모형 위에서는 유사작이 더할 여지가 작을 수 있다.",
    "• **관련이 있다는 것과 예측에 새 정보를 준다는 것은 다르다.** RQ1은 진입이 있는 단독 제작국 작품의 사후 비교이고, 실제 결정은 미진입작을 포함한 새 작품의 사전 순위다 → RQ2에서 M3−M2로 검증한다.",
])

# ================================================================= CH5
H1("5. RQ2 방법: 변수 만들기, 분류 모형, 평가", new_page=False)
H2("5.1 변수 만들기(Feature Engineering): 과거 기록을 ‘시장별 이력’으로")
P("**왜 필요한가.** 국가 더미와 작품 특성만 넣은 로지스틱은 작품 특성이 모든 시장에 같은 값을 더하므로 **모든 작품에 같은 시장 순서**를 준다. 순위를 작품마다 다르게 하려면 "
  "‘이 시장에서 이 언어·제작국·장르의 작품이 얼마나 자주 진입했나’처럼 **시장마다 값이 다른 변수**가 필요하다. 아래 예시는 폭싹 속았수다 × 인도네시아(결정일 2025-01-01, 이력 865편 중 한국어 58편)다.")
lr = R["talk_lead"]["market_rates"]
table(["원본 데이터", "생성 변수", "계산 방법", "실제 예시 (폭싹 × 인도네시아)", "포함 이유"],
      [["이력 작품의 진입(0/1)", "base: 시장 기본 진입률", "그 시장의 해외 칸 진입 수 ÷ 해외 칸 수", f"{lr['base']:.0%}", "시장마다 해외 작품의 기본 진입 수준이 다름 (M0~)"],
       ["시장 주 언어 표", "same_lang (0/1)", "작품 원어가 시장의 주 언어인가", "0 (인도네시아어 ≠ 한국어)", "언어 근접성 (M1~)"],
       ["시장 지역 표", "same_region (0/1)", "제작국과 시장이 같은 지역인가", "1 (둘 다 동·동남아)", "지역 근접성 (M1~)"],
       ["원어 + 진입", "h_lang: 언어 이력", "같은 원어 이력 작품의 진입률, 수축 보정", f"{lr['h_lang']:.0%}", "언어별 시장 차이 (M1~)"],
       ["제작국 + 진입", "h_origin: 제작국 이력", "제작국이 겹치는 작품의 진입률, 수축 보정", f"{lr['h_origin']:.0%}", "제작국별 시장 차이 (M1~)"],
       ["원어 + 진입", "w_lang: 언어 세계 이력", "h_lang의 93개 시장 평균(작품 수준)", "작품마다 하나의 값", "작품 전체 수준 통제(순위 불변)"],
       ["장르 + 진입", "h_genre / w_genre", "작품이 가진 장르들의 이력 평균 / 그 세계 평균", f"{lr['h_genre']:.0%} (드라마)", "같은 언어 안 콘텐츠 차이 (M2~)"],
       ["회차", "log_ep", "log(1 + 시즌 1 회차)", "log(17) ≈ 2.83", "통제 변수(순위 불변) (M2~)"],
       ["유사작 10편 + 진입", "h_comp / w_comp", "유사도 가중 진입률, 수축 보정", f"{lr['h_comp']:.0%}", "Netflix 사례의 핵심 아이디어 (M3)"]],
      [2.6, 3.0, 4.0, 3.4, 4.0], size=7.7, caption="생성 변수와 실제 예시",
      source="scripts/wt_feat.py build(), results.json talk_lead.market_rates, figures/data/lead_evidence.csv")
formula("이력(c) = (진입 수 + m · base(c)) ÷ (편수 + m),   m = 5",
        "유사작 이력(c) = (Σ wⱼ · 진입ⱼ꜀ + m · base(c)) ÷ (Σ wⱼ + m),   wⱼ = k · Sⱼ ÷ ΣS (유사작이 그 나라 제작이면 합에서 제외)")
P("**수축(shrinkage) 보정.** 편수가 적은 언어·장르는 진입률이 우연히 0%나 100%가 되기 쉽다. 그래서 분자와 분모에 ‘시장 평균 5편 분량’을 더해 평균 쪽으로 당긴다. "
  "편수가 5편이면 시장 평균 쪽 가중이 절반이고, 편수가 많을수록 자기 기록을 따른다. **m = 5는 같은 자료의 이전 탐색 설정을 가져온 고정값**이며 다시 고르지 않았다. "
  "모든 이력은 결정일까지 마감된 작품의 **해외 칸**만으로 계산하고, 이력 작품의 자국 칸은 분자·분모에서 뺀다.", size=8.9)
H2("5.2 분류(Classification): 로지스틱 회귀와 모형 사다리")
formula("P(진입ᵢ꜀ = 1) = 1 ÷ (1 + e^(−zᵢ꜀)),      zᵢ꜀ = β₀ + Σₖ βₖ · xᵢ꜀ₖ",
        "학습: 로그 손실 + (1 ÷ 2C) · Σ βₖ²  (L2 정규화, C = 0.1 고정)  →  작품마다 z가 큰 해외 시장 10곳을 추천")
bullets(["**What/How:** 작품×해외 시장마다 진입(1)/미진입(0)을 나누는 이진 분류. 연속 변수는 학습 행 기준으로 표준화하고, 0/1 변수는 그대로 둔다. 점수 z로 시장을 줄 세운다(확률로 바꿔도 순서는 같다). 진입/미진입을 가르는 기준값(threshold)은 쓰지 않는다.",
         "**Why:** 결과가 0/1이고, 변수를 한 단계씩 더하며 ‘어떤 정보가 순위를 바꾸는지’ 비교하기 쉽다. 독립 표본이 502편으로 많지 않아 단순한 모형이 맞다.",
         "**순위를 바꾸는 변수와 바꾸지 않는 변수:** 더하기 형태의 로지스틱에서 작품 수준 변수(w_lang, w_genre, log_ep)는 한 작품의 모든 시장 점수에 같은 값을 더하므로 **시장 순서를 바꾸지 못한다.** 순서를 바꾸는 것은 시장마다 값이 다른 이력 변수다.",
         "**M0**은 학습 없이 base만으로 줄 세운다. 그래서 작품 특성과 상관없이 **같은 분기의 작품에 같은 순서**를 준다(제작국 제외·동점 처리 전)."])
figure(FIG / "f06_model_ladder.png", "모형 사다리: 정보를 한 단계씩 더한다 (입력 수 / 추정값 수)",
       "report/figures/f06_model_ladder.png (scripts/wt_feat.py COLS, results.json model_complexity)", width=14.5)
table(["변수", "M1", "M2", "읽는 법"],
      [["same_lang", "+0.32", "+0.61", ""], ["same_region", "+0.32", "+0.15", ""], ["h_lang", "+0.17", "+0.03", "변수끼리 겹쳐 따로 읽기 어려움"],
       ["h_origin", "+0.49", "+0.75", ""], ["h_genre", "–", "+0.76", ""], ["base", "+0.00", "−0.43", "다른 이력과 겹쳐 음수. 원인·취향으로 읽지 않음"]],
      [3.2, 2.2, 2.2, 9.4], size=7.8, caption="표준화 계수(최종 502편 학습, 참고용). 예측 목적이므로 계수를 원인으로 해석하지 않는다",
      source="results.json rq2_selection.coefficients_standardised")
H2("5.3 신경망(ANN): 비선형이 더 필요한가?")
figure(FIG / "f07_ann.png", "ANN 구조: M3와 같은 입력 11개, 은닉층 1개(16노드)", "report/figures/f07_ann.png (scripts/wt_model.py Ann)", width=14.0)
P("ANN은 scikit-learn `MLPClassifier`로 만들었다. 은닉층에서 가중합 → ReLU를 거쳐 출력에서 진입 확률을 낸다. 비선형이라 로지스틱과 달리 작품 수준 변수도 순위에 관여할 수 있다. "
  "**과적합(Overfitting) 대비:** 502편에 맞춰 은닉층을 1개로 제한하고, L2 정규화(alpha), **30 epoch 고정**(조기 종료 없음, 무작위 행 분할을 피하기 위해), 시드 5개 확률 평균을 썼다. "
  "학습·검증 손실 곡선은 6.4절에 있다.", size=8.9)
H2("5.4 하이퍼파라미터: 실제로 튜닝한 값과 고정한 값")
P("**2023년 검증에서 고른 것은 두 가지뿐이다.** 2022년 253편으로 학습해 2023년 203편의 Precision@10으로 ① M3의 유사작 수 k를, ② 그 k의 M3 입력에서 ANN의 노드 수와 alpha를 순서대로 골랐다. "
  "동점이면 작은 k, 작은 노드, 큰 alpha를 고르기로 미리 정했다. 그 밖의 값은 모두 사전에 고정했다.", size=8.9)
s = R["rq2_selection"]
table(["하이퍼파라미터", "후보값", "검증 결과 (10곳 중 적중)", "최종 선택값", "선정 근거"],
      [["**[튜닝]** 유사작 수 k", "5, 10, 20", f"{s['valid_p10_by_k']['5'] * 10:.3f} / {s['valid_p10_by_k']['10'] * 10:.3f} / {s['valid_p10_by_k']['20'] * 10:.3f}", "10", "검증 P@10 최고"],
       ["**[튜닝]** ANN 은닉 노드 × alpha", "{8, 16} × {0.01, 1}",
        " / ".join(f"{k}: {v * 10:.3f}" for k, v in s["valid_p10_ann"].items()), "16 / 1", "검증 P@10 최고"],
       ["[고정] 수축 m", "–", "튜닝 안 함", "5", "이전 탐색 설정을 가져옴. 2023년 결과를 이미 본 값이라 다시 고르지 않음"],
       ["[고정] 로지스틱 C (L2)", "–", "튜닝 안 함", "0.1", "위와 같음"],
       ["[고정] ANN 학습 설정", "–", "튜닝 안 함", "은닉층 1, ReLU, Adam, 학습률 0.001, 배치 512, 30 epoch, 시드 5", "기획 단계 고정. 은닉층 1개는 Netflix 글의 구조와 502편의 과적합 위험을 고려"],
       ["[고정] 유사도 가중", "–", "튜닝 안 함", "L, G, T 동일", "정답이 없고 결과를 쓰지 않기 위함(4.2절)"],
       ["[고정] 추천 수", "–", "–", "10곳", "가상의 검토 여력"],
       ["[사전 저장] 유사작 가까움 기준", "–", "–", f"S 평균 ≥ {s['closeness_cut']:.3f}", "최종 학습 502편의 중앙값. 평가 채점 전에 저장(RQ3용)"]],
      [3.6, 2.4, 4.6, 2.9, 3.5], size=7.5, caption="하이퍼파라미터: 튜닝 vs 고정", source="results.json rq2_selection, docs/project_plan.md 6절, scripts/wt_model.py",
      highlight=[0, 1])
figure(FIG / "f08_hyper.png", "검증에서의 선택: 후보 사이 차이는 0.06곳 이내로 작다", "report/figures/f08_hyper.png (results.json rq2_selection)", width=14.0)
P(f"검증 기간 값(선택용, 최종 성과 아님): 무작위 {s['valid_context']['random'] * 10:.2f} · M0 {s['valid_p10_context']['M0'] * 10:.2f} · M1 {s['valid_p10_context']['M1'] * 10:.2f} · "
  f"M2 {s['valid_p10_context']['M2'] * 10:.2f} · M3 {s['valid_p10_context']['M3'] * 10:.2f} · M3a {s['valid_p10_context']['M3a'] * 10:.2f} · 상한 {s['valid_context']['ceiling'] * 10:.2f}. "
  "검증의 M3·ANN은 여러 후보 중 최고를 고른 값이라 약간 유리하다. 선택 뒤 502편으로 다시 학습하고 모든 선택과 계수를 저장한 다음 평가했다.", size=8.6)
H2("5.5 검증과 평가(Validation & Evaluation)")
formula("Precision@10ᵢ = (1/10) · Σ_{c ∈ 추천 상위 10} 진입ᵢ꜀       상한ᵢ = min(해외 진입 수ᵢ, 10) ÷ 10",
        "모형 성과 = 453편 평균 (해외 0곳 진입작 포함). 발표에서는 × 10 = ‘10곳 중 평균 몇 곳’")
table(["지표 / 장치", "내용", "왜"],
      [["Precision@10 (주 지표)", "추천 상위 10개 해외 시장 중 실제 진입 비율, 작품 평균. 동점은 고정 시드 무작위(모든 모형 같은 순서)", "검토 여력이 10곳인 결정과 같다"],
       ["무작위 기준", "무작위 10곳의 기대 적중 = 작품별 해외 진입 비율의 평균", "‘아무렇게나 골라도’의 기준"],
       ["상한(ceiling)", "작품별 min(진입 수, 10)/10의 평균", "10곳 미만 진입작이 많아 만점이 불가능"],
       ["AUC (보조)", "작품 안에서 진입 시장이 미진입 시장보다 높은 점수를 받을 확률. 1곳 이상·전부 미만 진입작 376편", "상위 10곳 밖 순서까지 본다"],
       ["짝지은 부트스트랩 95% 구간", "반기 안에서 작품을 2,000번 다시 뽑아 같은 작품의 두 모형 점수 차이를 계산. 예측은 고정", "작품 단위 불확실성. 학습 자료의 불확실성은 빠진다"],
       ["보조 p값 (결과 확인 후 추가)", "짝지은 t-검정, H0: 작품별 차이의 평균 = 0, 양측, 유의수준 5%. 확인용 부호 뒤집기 무작위화 검정 20,000회", "수업에서 쓰는 p값으로 같은 비교를 확인. 사전 규칙에는 쓰지 않음"],
       ["유사작 검증의 사전 규칙", "RQ2에서 유사작 정보의 추가 가치를 보는 장치(전체 모델 중 최적을 고르는 규칙이 아님). M3−M2 구간 하한 > 0 **그리고** 점추정 ≥ 1%p(10곳 중 0.1곳)이면 M3, 아니면 M2. 규칙이 M2를 고르려면 M2−M0 하한 > 0도 필요(이 조건은 통계 기준만). ANN은 규칙 밖", "통계적 유의성과 실질적 크기를 함께 보기 위해. 결과를 보기 전에 정함"]],
      [3.6, 8.6, 4.8], size=7.8, bold_first=True, caption="평가 지표와 판정 규칙", source="docs/project_plan.md 7절, scripts/wt_model.py top10()·p10(), scripts/s4_eval.py")
P("**주 비교는 M3−M2 하나**이고, M1−M0, M2−M1, M3−M3a, ANN−M3, M2−M0, M3−M0은 보조 비교다(다중 비교). 규칙을 평가 기간 결과에 적용했으므로 그 판정은 약간 낙관적일 수 있다.", size=8.6)

# ================================================================= CH6
H1("6. RQ2 결과와 모형 선택", new_page=False)
H2("6.1 모든 모형의 성과")
rows = []
for m, lab in (("random", "무작위"), ("M0", "M0 기본 목록"), ("M1", "M1 + 언어·제작국·지역"), ("M2", "M2 + 장르·회차"), ("M3", "M3 + 유사작"),
               ("M3a", "M3a 유사작(줄거리 제외)"), ("ANN", "ANN (M3 입력)"), ("ceiling", "상한")):
    x = MET[m]
    ci = f"[{x['ci_lo'] * 100:.1f}, {x['ci_hi'] * 100:.1f}]" if "ci_lo" in x else "–"
    auc = f"{x['auc']:.3f}" if "auc" in x else "–"
    rows.append([lab + (" (추천 모델)" if m == "M1" else ""), pc(m), ci, h10(x["p10"]), auc])
table(["모형", "Precision@10", "95% 구간 (%)", "10곳 중 적중", "AUC (376편)"], rows, [5.6, 2.8, 3.4, 2.8, 2.4], size=8.2, caption="평가 결과 (2024–25년 453편, 1회 채점)",
      source="results.json rq2_eval.metrics", highlight=[2])
figure(FIG / "s10_r_10_hits_per_ten.png", "Precision@10: 무작위 36.9% → M0 44.5% → M2 61.9%, 가능한 최대 71.7% (발표 10장은 유사작 검증의 기준인 M2를 보여 준다)",
       "figures/final_ko/r_10_hits_per_ten.png (발표 10장) · 분석판 figures/analysis/rq2_hits.png", width=14.5,
       reading=["추천 10곳 중 실제로 Top 10에 든 시장 수의 평균(453편). 칸 하나 = 시장 1곳",
                "무작위와 상한 사이 어디에 있는지 본다. 상한이 7.17곳이라 10곳 만점으로 읽지 않는다",
                "M2는 61.9%(10곳 중 6.19곳)로 가능한 최대의 86%, M0보다 +17.4%p [15.1, 19.8]. 추천 모델 M1도 61.3%(6.13곳)로 거의 같다",
                "언어·제작국·장르 이력만으로도 가능한 최대에 꽤 가깝다. 남은 여지는 약 1곳",
                "10곳을 검토하면 평균 6곳 남짓이 실제 진입 시장이다. 기본 목록(M0)보다 작품당 약 1.7곳 더 맞는다"])
H2("6.2 정보를 더할 때마다 얼마나 나아졌나")
figure(FIG / "f11_diffs.png", "단계별 추가 가치 (짝지은 차이와 95% 구간)", "report/figures/f11_diffs.png (figures/data/rq2_diffs.csv) · 분석판 figures/analysis/rq2_diffs.png", width=14.5,
       reading=["같은 작품에서 두 모형의 적중 수 차이. 0을 걸치면 차이를 확인하지 못한 것", None,
                f"M1−M0 {dd('M1-M0')}가 압도적. M2−M1 {dd('M2-M1')}, **주 비교 M3−M2 {dd('M3-M2')}**, M3−M3a {dd('M3-M3a')}, ANN−M3 {dd('ANN-M3')}",
                "M3−M2는 하한이 0에 걸치고 점추정이 1%p(0.1곳)에 못 미쳐 사전 규칙상 **‘유사작의 추가 가치를 확인하지 못함’**. M3와 M2의 적중이 같은 작품이 453편 중 396편(늘어난 36편, 줄어든 21편)",
                "M0→M1의 큰 차이는 **넣은 순서에 따른 값**이다. 뒤에 넣은 장르·유사작은 언어·제작국과 겹치므로 변수별 고유 기여로 말하지 않는다"])
OXR = lambda d: ("O" if d["ci_lo"] * 10 > 5e-3 else "X", "O" if d["diff"] >= 0.01 else "X")
rows = []
for k, d, kind in [("M1-M0", D["M1-M0"], "보조"), ("M2-M1", D["M2-M1"], "보조"), ("M3-M2", D["M3-M2"], "**주 비교**"),
                   ("M3a-M2", EX, "사후 탐색"), ("M3-M3a", D["M3-M3a"], "보조"), ("ANN-M3", D["ANN-M3"], "보조"),
                   ("M2-M0", D["M2-M0"], "규칙 기준선 (M2)"), ("M3-M0", D["M3-M0"], "규칙 기준선 (M3)")]:
    st, pr = OXR(d)
    rows.append([k.replace("-", " − "), kind, dp(d).split(" [")[0], "[" + dp(d).split(" [")[1], f"{d['diff'] * 10:+.2f}곳", f"{PV[k]['t']:.2f}", pv(k), st, pr])
table(["비교", "성격", "Precision@10 차이", "95% 구간 (%p)", "10곳 중", "t", "p값", "통계", "실질"], rows, [1.9, 2.3, 2.2, 2.6, 1.7, 1.3, 1.6, 1.2, 1.2], size=7.6,
      caption="짝지은 비교: Precision@10 개선 폭, 95% 구간, 보조 p값 (453편, 통계 = 구간 하한 > 0, 실질 = 평균 차이 ≥ 1%p)",
      source="results.json rq2_eval.diffs, exploratory_post_hoc, supplementary_pvalues (scripts/s9_pvalues.py)", highlight=[2])
P("**보조 검정 p값(결과 확인 후 추가, 사전 규칙과 무관).** 수업에서 쓰는 p값으로도 같은 비교를 확인했다. "
  "**귀무가설 H0:** 같은 작품에서 두 모형의 Precision@10 차이의 평균이 0이다. **대립가설 H1:** 0이 아니다(양측). "
  "**방법:** 짝지은 t-검정. 같은 453편을 두 모형이 각각 채점했으므로 작품별 차이를 쓰는 짝지은 검정이 맞고, 작품 수가 많아 평균의 분포가 정규에 가깝다. "
  "정규분포를 가정하지 않는 부호 뒤집기 무작위화 검정(20,000회)으로도 확인했고 판단이 같았다. 이 검정도 작품 간 독립과, H0에서 작품별 차이가 0을 중심으로 대칭이라는 가정을 둔다. "
  "**유의수준 5%:** p < 0.05이면 ‘평균 차이가 0이라고 보기 어렵다(통계적으로 유의)’로 읽는다. 이 자료에서는 8개 비교 모두 p < 0.05 여부가 95% 구간의 판단(하한 > 0)과 같았다. "
  "p값은 **차이의 크기를 말해 주지 않으므로** 실질 기준(1%p)과 모델 복잡성을 따로 본다. 여러 비교를 했지만 보정은 하지 않았다: 주 비교는 M3−M2 하나이고 나머지는 보조다.", size=8.6)
H2("6.3 모델 복잡도(Model Complexity)와 판단")
figure(FIG / "s11_r_11_paired_model_complexity.png", "개선은 대부분 앞 단계에서, 더 복잡한 모델의 이득은 확인되지 않음",
       "figures/final_ko/r_11_paired_model_complexity.png (발표 11장), figures/data/model_complexity.csv", width=14.5)
table(SYNTH_HEAD, synth_rows(), [1.2, 4.3, 1.9, 3.2, 1.3, 1.3, 1.6, 2.2], size=7.6, bold_first=True, highlight=[1],
      caption="모델 종합 판단 (Precision@10 · 개선 폭 · p값과 구간 · 1%p 기준 · 모델 복잡성)", source="results.json rq2_eval, exploratory_post_hoc, supplementary_pvalues, model_complexity")
P(SYNTH_NOTE, size=7.8, color=MUTED)
P("**판단의 흐름:** 어떤 정보를 더했나 → Precision@10이 얼마나 올랐나 → 통계적으로 유의한가(p값·구간) → 실질적으로 의미 있는가(1%p) → 그만큼 모델이 복잡해지는가. "
  f"언어·제작국·지역 이력(M1)은 {dp(D['M1-M0'])}로 크고 유의하며, 추정 파라미터 7개로 가장 단순하고 계수와 시장별 이력값으로 ‘왜 이 시장인지’를 설명할 수 있다. "
  "그래서 **M1을 실무에서 먼저 도입**하고, 장르·회차를 안정적으로 쓸 수 있으면 **M2로 확장**한다. M2−M1은 유의하지 않지만(p = " + pv("M2-M1") + ") 구간 상한이 +1.3%p라 실질적 개선 가능성도 배제할 수 없다. "
  "M3·ANN은 줄거리 임베딩·유사작 탐색·신경망이 더 필요하지만 추가분이 1%p 미만이라 보류하고, M3a는 사후 탐색이라 미리 정한 규칙으로 다시 검증할 후보로 둔다. "
  "유사작 검증의 사전 규칙(5.5)은 M3가 M2에 더하는 가치를 본 장치이며, 이 실무 제안과 별개로 그대로 적용했다.", size=8.9)
P("**사례와 추천 모델을 구분한다.** 7장의 폭싹 속았수다와 세 작품 그림은 RQ2 유사작 검증에서 비교 기준이 된 **M2의 목록**으로 그렸다(사례로 그대로 둔다). 추천 모델 M1의 목록은 7.1의 표에 함께 적었다.", size=8.8)
H2("6.4 과적합 점검과 결과 분포")
figure(FIG / "f10_ann_curve.png", "ANN 학습·검증 손실 (16노드, alpha 1)", "report/figures/f10_ann_curve.png (figures/data/ann_curves.csv) · 분석판 figures/analysis/ann_curve.png", width=13.0,
       reading=[None, "두 선의 간격이 커지며 검증 손실이 다시 오르면 과적합 신호다",
                f"학습 손실은 {R['rq2_selection']['ann_curve']['epoch1']['train_loss']:.2f} → {R['rq2_selection']['ann_curve']['epoch30']['train_loss']:.2f}로 계속 내려가고, 검증 손실은 0.49 부근에서 평평(최저 {R['rq2_selection']['ann_curve']['best_valid_epoch']} epoch, {R['rq2_selection']['ann_curve']['best_valid_loss']:.3f})",
                "30 epoch 고정과 L2 정규화 아래에서 검증 손실이 뚜렷하게 다시 오르지 않았다. 다만 이것이 ANN이 로지스틱보다 낫다는 뜻은 아니다", None])
figure(FIG / "f12_hits_dist.png", "작품별 적중 수 분포: 평균 6.2곳보다 중앙값 8곳이 높은 양극 분포", "report/figures/f12_hits_dist.png (figures/data/rq2_hits_distribution.csv) · 분석판 figures/analysis/rq2_hits_distribution.png", width=14.0,
       reading=[None, None, "M2: 10곳 모두 197편(43%), 0곳 90편(이 중 74편은 해외 미진입), 1~7곳 121편. M2는 M0보다 230편에서 늘고 202편에서 같고 21편에서 줄었다",
                "평균은 ‘보통 작품’을 대표하지 않는다. 어떤 모형도 해외 미진입 74편(16%)은 맞힐 수 없다",
                "사례 카드(7장)는 모두 평균보다 높은 작품이므로 이 분포와 함께 보여 줘야 과장이 없다"])
H2("6.5 RQ3, 민감도, 예상과 다른 점")
figure(FIG / "f13_rq3.png", "RQ3: 집단별 M2−M0과 M3−M2 (95% 구간)", "report/figures/f13_rq3.png (figures/data/rq3_groups.csv) · 분석판 figures/analysis/rq3_groups.png", width=14.0)
P("M2−M0은 네 집단 모두 0보다 크다: 미국 영어 +1.07 [0.76, 1.41](139편), 그 외 +2.04 [1.74, 2.33](314편), 유사작 가까움 +1.72(349편), 멂 +1.82(104편). "
  "→ 네 집단 모두 ‘맞춤 추천을 먼저 검토해 볼 후보 조건’이지만, **집단 간 차이를 검정하지 않았고** ‘멂’ 104편 중 103편이 미국 영어가 아니어서 두 구분은 겹친다. "
  "유사작이 가까운 작품에서 M3가 더 낫다는 근거도 없다(M3−M2 +0.03, +0.06, 둘 다 구간 0 포함).", size=8.9)
a = E["appendix"]
table(["민감도 분석", "M3 − M2 (10곳 중)", "95% 구간", "읽는 법"],
      [["k = 5", f"{a['k5']['m3_minus_m2']['diff'] * 10:+.2f}", f"[{a['k5']['m3_minus_m2']['ci_lo'] * 10:+.2f}, {a['k5']['m3_minus_m2']['ci_hi'] * 10:+.2f}]", "0 포함"],
       ["k = 20", f"{a['k20']['m3_minus_m2']['diff'] * 10:+.2f}", f"[{a['k20']['m3_minus_m2']['ci_lo'] * 10:+.3f}, {a['k20']['m3_minus_m2']['ci_hi'] * 10:+.2f}]", "0보다 크나 1%p(0.1곳) 미만"],
       ["제공 'No' 포함 530편", f"{a['keep_no']['m3_minus_m2']['diff'] * 10:+.2f}", f"[{a['keep_no']['m3_minus_m2']['ci_lo'] * 10:+.2f}, {a['keep_no']['m3_minus_m2']['ci_hi'] * 10:+.2f}]", "0보다 크나 1%p 미만. 표본이 달라 방향·크기만 비교"]],
      [4.4, 3.4, 3.6, 5.6], size=8.0, caption="민감도: 유사작에는 작은 양(+)의 신호가 있으나 모두 실질 기준(1%p, 0.1곳) 미만", source="results.json rq2_eval.appendix")
callout("예상과 다른 점 (반대 증거 포함)", [
    "• **RQ1의 관련이 RQ2의 가치로 이어지지 않았다.** 유사작 유사도 S에 언어·제작국(L)이 들어가 M2의 이력과 겹치고, M2가 이미 상한의 86%에 있으며, 3장에서 본 것처럼 같은 언어 작품끼리 이미 많이 닮았다. 관련(RQ1)과 예측의 추가 정보(RQ2)는 다르다.",
    "• 줄거리를 뺀 M3a(6.24)가 M3(6.23)보다 조금 높았다(구간 0 포함): 줄거리의 추가 가치를 확인하지 못했다. “내용이 중요하지 않다”는 뜻은 아니다. "
    "이를 본 뒤 추가로 계산한 M3a−M2는 " + DX + "로 개선 가능성이 관찰됐지만, 사후 탐색(여덟 번째 비교)이라 확증되지 않았고 1%p에 못 미친다. 사전 규칙의 판정은 바꾸지 않는다.",
    "• ANN이 수치상 최고(6.25)지만 M3보다 +0.02곳이고 구간이 0을 포함한다.",
    "• 평가 기간 해외 진입률(37%)이 학습 기간(24%)보다 높아 무작위와 상한이 함께 올랐다. 그래서 확률이 아니라 순위만 평가했다.",
])

# ================================================================= CH7
H1("7. 적용: 폭싹 속았수다와 규칙으로 고른 세 작품", new_page=False)
H2("7.1 폭싹 속았수다의 의사결정 과정")
P("결정일 2025-01-01에는 그때까지 관측이 끝난 **865편**(한국어 58편)의 이력만 쓸 수 있다. 이 이력으로 인도네시아 한 시장의 값을 따라가면 정보가 더해질 때 순위가 어떻게 바뀌는지 보인다.")
figure(FIG / "s08_r_08_tangerines_indonesia.png", "한 시장만 따라가기: 인도네시아의 순위가 M0 86위 → M1 3위 → M2 1위",
       "figures/final_ko/r_08_tangerines_indonesia.png (발표 8장), figures/data/lead_evidence.csv", width=14.5,
       reading=["폭싹 속았수다 × 인도네시아의 모형별 입력값과 해외 92개 시장 중 순위",
                "비율 하나로 순위가 정해지지 않는다. 순위는 92개 시장 전체와의 비교이고, 일부 입력만 표시했다(M1은 같은 지역·주 언어, M2는 회차도 쓴다)",
                "시장 기본 진입률 17%만 보면 86위. 한국어 이력 70%, 한국 제작 이력 67%가 들어가면 3위, 장르 이력 32%를 더한 M2에서 1위. 유사작 이력은 72%",
                "같은 시장이라도 어떤 정보로 보느냐에 따라 우선순위가 크게 달라진다. 높은 이력값이 그 순위의 **원인**이라고 쓰지 않는다",
                "지역 팀에 “왜 인도네시아인가”를 설명할 때 이 값들을 근거 자료로 보여 줄 수 있다"])
figure(FIG / "s09_r_09_tangerines_rank_changes.png", "정보를 더할수록 상위 10곳이 바뀐다 (M0→M1 10곳, M1→M2 1곳, M2→M3 0곳)",
       "figures/final_ko/r_09_tangerines_rank_changes.png (발표 9장, 필수 모형 설명 그림), figures/data/lead_ranks.csv", width=14.5)
table(["모형", "상위 10곳", "적중"],
      [["M0 기본 목록", "마르티니크, 누벨칼레도니, 과들루프, 캐나다, 몰타, 슬로바키아, 레위니옹, 아랍에미리트, 모리셔스, 헝가리", "1 / 10"],
       ["M1 (추천 모델)", "싱가포르, 홍콩, 인도네시아, 말레이시아, 베트남, 태국, 필리핀, 대만, 카타르, 일본", "10 / 10"],
       ["M2 (사례 그림의 목록)", "인도네시아, 싱가포르, 홍콩, 베트남, 말레이시아, 태국, 필리핀, 대만, 카타르, 사우디아라비아", "10 / 10"],
       ["M3 (참고)", "M2와 같은 10곳(순서만 일부 다름)", "10 / 10"]],
      [2.6, 12.0, 2.4], size=8.0, bold_first=True, caption="폭싹 속았수다의 모형별 추천 10곳", source="figures/data/lead_ranks.csv, results.json talk_lead.hits", highlight=[1])
figure(FIG / "s12b_r_12b_tangerines_reveal.png", "담당자가 받는 카드와 실제 결과(사례 그림은 M2 목록, M1 목록도 10/10): M0 1/10 → M2 10/10, 해외 42곳 진입",
       "figures/final_ko/r_12b_tangerines_reveal.png (발표 12장 b). 결과 공개 전 버전 r_12a, 상세판 r_A1", width=14.5)
P("참고할 과거 작품 3편(유사도 S 상위)은 **너의 시간 속으로**(S 0.99, 해외 37곳), **이두나!**(0.95, 42곳), **연애대전**(0.81, 50곳)이다. 세 편 모두 결정일 전에 마감된 작품이다. "
  "실제로 폭싹 속았수다는 해외 42곳에 진입해 M2 목록 10곳이 모두 맞았지만, **42곳 중 32곳은 목록 밖**이었다. 목록은 전체 진출지가 아니라 먼저 볼 순서다.", size=8.9)
callout("이 사례를 읽는 법", [
    "• 폭싹 속았수다는 **친숙함·소재·이야기로 고른 설명용 예시**다(평가 결과를 본 뒤 사용자 승인으로 정했고, 이 작품의 결과를 열기 전에 기록함). 규칙으로 고른 사례가 아니다.",
    "• M0의 1곳은 전체 평균(4.45)과 다른 극단이고, M1도 이미 10곳이라 이 사례로 장르·유사작의 추가 가치를 말할 수 없다. 언어·제작국 이력만으로 충분했던 셈이며, M1부터 도입하자는 제안과 같은 방향이다(한 작품의 예시).",
], fill=IVORY, edge=GOLD)
H2("7.2 규칙으로 고른 세 작품")
figure(FIG / "s13_r_13_rule_selected_cases.png", "규칙으로 고른 세 작품: 캐셔로 7→10, 더 로열스 5→10, 헤벨리우시 3→8",
       "figures/final_ko/r_13_rule_selected_cases.png (발표 13장) · 상세 카드 r_A2~r_A4", width=14.5,
       reading=["평가 전에 정한 규칙으로 고른 세 작품의 M0(회색)과 M2(초록) 적중 수",
                "미국 영어가 아니고 해외 10~60곳에 진입했으며 포스터가 있는 121편을 M2 적중 순으로 세워 25%·50%·75% 위치를 자동 선택",
                "캐셔로(한국, 50% 위치, 해외 51곳) 7→10: M0의 누벨칼레도니·마르티니크·과들루프 대신 동남아 중심. 더 로열스(인도, 75%, 57곳) 5→10: 남아시아와 걸프. 헤벨리우시(폴란드, 25%, 30곳) 3→8(M3는 9)",
                "동점이 많아 50%와 75% 위치가 모두 10/10이다. 헤벨리우시의 유사작 1위 Feedback은 1곳, 3위 Hound's Hill은 4곳만 진입해 **가장 비슷한 작품도 도달 범위가 다를 수 있다**",
                "세 작품은 모두 평균(6.2곳)보다 높다. 사례는 카드를 읽는 법을 보여 줄 뿐 일반화하지 않는다(10~60곳 조건으로 미진입작이 빠짐)"])
P("**친숙한 작품 vs 규칙으로 고른 작품.** 폭싹 속았수다는 청중이 아는 작품이라 이야기를 따라가기 쉽지만 고른 과정에 판단이 들어간다. 세 작품은 결과를 보기 전 규칙으로 정해 선택 편향을 줄인다. "
  "그래도 어느 쪽도 453편 전체를 대표하지 않으므로, 사례는 반드시 6.4절의 분포와 함께 제시한다.", size=8.9)

# ================================================================= CH8
H1("8. 결론: 무엇을 결정할 수 있고, 무엇은 할 수 없나", new_page=False)
H2("8.1 비즈니스 질문에 대한 답")
table(["질문 (발표 1장)", "답", "근거"],
      [["어느 시장을 먼저 볼까?", "M1 목록 10곳부터(장르 정보가 안정적이면 M2). 폭싹 속았수다라면 싱가포르, 홍콩, 인도네시아 …", "Precision@10 M1 61.3%, M2 61.9% / 가능한 최대 71.7%"],
       ["가까운 나라 말고도 갈 만한 시장이 있을까?", "카타르처럼 언어·지역 밖이어도 과거 이력이 높은 시장이 M1 목록에 들어온다(M2 목록에는 사우디아라비아도)", "이력 변수, 3장 히트맵(한국 작품 중동 43%)"],
       ["어떤 과거 작품을 참고할까?", "유사작 3편을 **설명 자료**로. 순위에는 넣지 않는다", "RQ1 +0.13, M3−M2 확인 못함"],
       ["어느 지역팀에 먼저 연락할까?", "M1 목록 1위 시장(싱가포르) 담당 팀부터, 목록이 몰린 동·동남아 지역팀과 함께. 제공·더빙·홍보 여부를 확인(M2 목록에서는 인도네시아가 1위)", "누락 변수(8.4절)"]],
      [4.6, 7.6, 4.8], size=8.0, bold_first=True, caption="비즈니스 질문별 답")
H2("8.2 어떤 정보부터, 어떤 모형을")
bullets([f"**정보의 우선순위:** 복잡한 AI보다 먼저, 이미 가진 **언어·제작국·지역의 과거 이력**을 쓴다(Precision@10 {dp(D['M1-M0'])}, p < 0.001).",
         "**M1 (실무 우선 도입):** 처음 도입할 때. 입력 6개·추정값 7개로 가장 단순하고, 개선의 대부분을 담는다.",
         "**M2 (확장 대안):** 장르·회차 메타데이터를 안정적으로 쓸 수 있을 때. M1 대비 +0.6%p(p = " + pv("M2-M1") + ")로 우위는 확인되지 않았지만 개선 가능성도 배제할 수 없어 운영하며 비교한다.",
         "**M3a (향후 검증 후보) · M3·ANN (도입 보류):** 추가분이 1%p 미만. M3a는 사후 탐색이라 확증이 아니다. 유사작은 카드의 ‘참고할 과거 작품’으로 남긴다.",
         "이 제안은 결과를 보고 도출한 것이며, 비용은 재지 않아 경제적 최적성을 입증하지 않았다."])
figure(FIG / "s14_r_14_review_workflow.png", "검토 목록을 만들고 쓰는 법: M1 목록 → 유사작 확인 → 지역팀 협의 → 기록·갱신",
       "figures/final_ko/r_14_review_workflow.png (발표 14장)", width=14.5)
H2("8.3 지원하는 판단 / 지원하지 않는 판단")
table(["이 분석이 지원하는 것", "지원하지 않는 것"],
      [["먼저 검토할 시장 10곳의 순서", "시청자 수, 매출, 흥행 규모 예측"],
       ["‘왜 이 시장인가’에 대한 과거 이력 근거", "언어·장르가 진입을 ‘만든다’는 인과 주장"],
       ["기본 목록(M0)보다 맞춤 목록이 낫다는 판단(M1 +16.9%p)", "어느 모델이 최적이라거나 M2가 M1보다 낫다는 주장, 비용 대비 효율, M3a가 추천을 개선한다는 주장(사후 탐색, 미확증)"],
       ["유사작을 설명 자료로 쓰는 것", "유사작으로 순위를 정하는 것, 유사도를 신뢰도로 보는 것"],
       ["2022–23년 학습 → 2024–25년 시간순 평가 결과", "독립 평가, 확률값의 정확성(보정은 검증하지 않음)"]],
      [8.5, 8.5], size=8.0, caption="이렇게 쓰고, 이렇게 쓰지 않는다")
H2("8.4 한계와 향후 과제")
bullets(["**누락 변수(OVB):** 나라별 제공 여부, 더빙·자막, 홍보·추천 노출, 같은 주 경쟁작, 제작비·배우는 관측하지 못했다. 그래서 **0(미진입)에는 낮은 수요와 미제공·낮은 노출이 섞여** 있고, 이력 변수에는 과거 배급·홍보가 섞인다 → 지역팀 확인이 필요한 이유.",
         "**시간·자료:** 평가 기간은 이전에 탐색된 적이 있다(독립 평가 아님). TMDB 값과 제공 여부는 사후 자료다. Top 10 기준이 2023-06에 바뀌었다.",
         "**구간의 범위:** 부트스트랩은 예측을 고정해 학습 자료의 불확실성을 빼고, 작품끼리 완전히 독립이라고 확인하지 않았다. 모델 선택과 추천을 평가 결과를 보고 정했으니 다소 낙관적일 수 있다.",
         "**과거를 따라가는 추천:** 새 시장을 발굴하기보다 과거 패턴을 반복할 수 있고, 배급 전략이 바뀌면 관계가 유지될지 모른다.",
         "**사례 선정:** 폭싹 속았수다는 친숙함으로, 세 작품은 진입 10~60곳 조건으로 골랐다. 어느 쪽도 일반화하지 않는다."])
P("**향후 과제(제안, 이번 분석의 결과가 아님):** 나라별 제공·더빙 자료가 있다면 0의 의미를 나눌 수 있다. 시청 시간 같은 규모 지표로 질문을 넓히거나, 다음 해 자료가 쌓인 뒤 같은 규칙을 다시 점검할 수 있다. "
  "유사도 가중치를 별도 기간에서 학습하는 것도 시험해 볼 수 있다.", size=8.9)
H2("8.5 배운 점")
bullets(["강한 기준선이 없으면 어떤 새 정보든 좋아 보인다. 비교의 기준을 먼저 세운 것이 결론을 바꿨다.",
         "관련(RQ1)과 예측의 추가 가치(RQ2)는 다른 질문이다. 그럴듯한 직관도 시간순 평가로 확인해야 한다.",
         "규칙·지표·판정 기준을 결과 전에 정해 두면, 작은 차이를 과장하지 않고 그대로 보고할 수 있다."])

# ================================================================= APPENDIX
H1("부록")
H2("A. PPT 담당자용 그림·자료 위치")
table(["보고서 그림", "슬라이드 / 파일"],
      [[f"그림 {n}. {t}", src] for n, t, src in FIGLIST],
      [7.6, 9.4], size=7.0, zebra=True)
P("슬라이드 원본은 `figures/final`(영어, PNG+SVG)과 `figures/final_ko`(한국어). 슬라이드 PDF는 `slides/where_will_it_travel.pdf`, `slides/where_will_it_travel_ko.pdf`. "
  "보고서용 그림은 `report/figures`(재생성: `report/make_figures.py`). 숫자는 `results/results.json`만 기준으로 한다.", size=8.4)
H2("B. 수업 개념과 일곱 질문의 위치")
table(["수업 개념", "보고서 위치", "What · Why · How · When · Limitations · Interpretation · Application 요약"],
      [["EDA", "3장", "언어×지역 진입률·진입 수 분포 / 기준선과 상한을 정하려고 / 2022–23년만 / 사례는 극단 / 언어가 지역을 좁힌다 / 첫 목록의 출발점"],
       ["Correlation", "4장", "진입 패턴의 피어슨 상관 / 유사작 근거 확인 / 시장 평균 제거 후 5편 vs 나머지 / 사후 비교일 때 / 배급 공통점 / 0.31 vs 0.18, 관련 / 참고 자료"],
       ["Feature Engineering", "5.1", "과거 진입을 시장별 이력으로 / 순위를 작품마다 다르게 / 수축 보정 m=5 / 이력이 있을 때 / 홍보가 섞임 / 진입했던 비율 / 카드 참고 정보"],
       ["Classification", "5.2", "작품×시장 0/1 로지스틱 / 단계 비교와 설명 / 점수로 순위 / 표본이 작을 때 / 선형·계수 겹침 / 인과 아님 / 10곳 목록"],
       ["Model Complexity", "6.3", "M0→ANN 입력·추정값 / 복잡도의 대가 / 같은 평가로 비교 / 성능 차이가 작을 때 / 비용 미측정 / M2≈ANN의 99% / 정보 우선순위"],
       ["Hyperparameter Tuning", "5.4", "k와 ANN 설정만 검증에서 선택 / 나머지는 고정 / 2023 검증 P@10 / 후보 차이가 작음"],
       ["Overfitting & Regularization", "5.3, 6.4", "L2(C=0.1, alpha=1), 작은 구조, 30 epoch 고정 / 검증 손실 0.49에서 평평"],
       ["Data Leakage", "2.5", "결정일까지 마감된 이력만, 작품 단위 분할, 학습 행 표준화, 누수 검사"],
       ["Validation & Evaluation", "5.5, 6.1", "시간순 분할, P@10·상한·무작위·AUC, 짝지은 부트스트랩, 보조 p값, 유사작 검증의 사전 규칙"],
       ["Business Application", "7장, 8장", "시장 추천 카드, 검토 절차, 지원하는 판단 / 하지 않는 판단"]],
      [3.4, 1.8, 11.8], size=7.3, bold_first=True)
H2("C. 용어")
table(["용어", "뜻"],
      [["진입", "공개 후 8개 차트 주 안에 그 나라 Top 10에 듦"], ["해외 칸", "작품의 제작국을 뺀 시장"],
       ["결정일", "공개 분기 첫날. 이날까지 마감된 작품만 이력으로 사용"], ["이력", "과거 작품의 시장별 진입률(수축 보정)"],
       ["P@10 (10곳 중 적중)", "추천 10곳 중 실제 진입 시장 수 ÷ 10"], ["상한", "작품별 min(진입 수, 10)의 평균"],
       ["짝지은 부트스트랩", "같은 작품의 두 모형 점수 차이를 작품 재추출로 2,000번 계산한 구간"], ["%p", "P@10 차이. 1%p = 10곳 중 0.1곳"]],
      [3.8, 13.2], size=7.8, bold_first=True)
H2("D. 참고문헌")
for ref in ["Dye, M., Ekanadham, C., Saluja, A., & Rastogi, A. (2020-12). Supporting content decision makers with machine learning. Netflix Technology Blog. https://netflixtechblog.com/supporting-content-decision-makers-with-machine-learning-995b7b76006f",
            "Lee & Ji (2024). PLOS ONE. https://pmc.ncbi.nlm.nih.gov/articles/PMC11178207/",
            "Agah 외 (2025). arXiv:2505.02693. https://arxiv.org/html/2505.02693v1",
            "Lee, Lim, Choi, & Jeong. arXiv:2502.19043. https://arxiv.org/html/2502.19043v3",
            "Lee, Lim, & Jeong. arXiv:2507.01620. https://arxiv.org/html/2507.01620v2",
            "Jang, Kim, & Baek (2023). Applied Economics Letters, 30(3), 285–291.",
            "Reimers, N., & Gurevych, I. (2019). Sentence-BERT. arXiv:1908.10084. https://arxiv.org/abs/1908.10084",
            "자료: Netflix Top 10 (국가별 주간 TV), Netflix Engagement Reports 2023–25, TMDB API (포스터 출처 TMDB)"]:
    p = doc.add_paragraph()
    rich(p, ref, 7.6)
    para_spacing(p, after=1.5)
    p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(0.5), Cm(-0.5)
H2("E. 프로젝트 파일 지도")
table(["찾는 것", "위치"],
      [["기획(문서 간 기준)", "docs/project_plan.md"], ["방법을 고른 이유·일곱 질문", "docs/method_rationale.md"],
       ["결정 기록·인사이트", "docs/decision_log.md, docs/insights_log.md"], ["변수·자료 설명, 누락 변수", "docs/data_dictionary.md, docs/omitted_variables.md"],
       ["모든 최종 수치", "results/results.json"], ["그림용 수치(CSV)", "figures/data"], ["발표 대본·Q&A", "team_guide/slide_copy.md, team_guide/presentation_guide.md"],
       ["분석 코드", "scripts/wt_core.py, wt_feat.py, wt_model.py, wt_sim.py, s1~s5_*.py"]],
      [5.0, 12.0], size=7.8, bold_first=True)

doc.core_properties.title = "Where Will It Travel? 팀원용 종합 분석 보고서"
doc.save(OUT)
print("wrote", OUT.relative_to(ROOT), "figures", fig_no[0], "tables", tab_no[0])
