"""Korean slide deck with the spoken script beside each slide (A4 landscape), for team rehearsal.
Slides: figures/final_ko/r_*.png (same order as scripts/s6_pdf.py). Script: team_guide/slide_copy.md, section "## 대본".
Run from the project root:
  .venv/Scripts/python -X utf8 report/build_slides_script.py
  powershell -ExecutionPolicy Bypass -File report/to_pdf.ps1 -Name slides_with_script_ko
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
SLIDES = ROOT / "figures" / "final_ko"
OUT = ROOT / "report" / "slides_with_script_ko.docx"
FONT, GREEN, INK, MUTED = "Malgun Gothic", RGBColor(0x2E, 0x5E, 0x45), RGBColor(0x22, 0x26, 0x22), RGBColor(0x6B, 0x70, 0x68)

# slide number -> image stems (12 has two states shown in turn)
PAGES = [(str(n), [s]) for n, s in enumerate([
    "r_01_tangerines_prerelease", "r_02_review_scope", "r_03_sample_timeline", "r_04_language_region_heatmap",
    "r_05_reach_contrast", "r_06_synopsis_comparison", "r_07_rq1_association", "r_08_tangerines_indonesia",
    "r_09_tangerines_rank_changes", "r_10_hits_per_ten", "r_11_paired_model_complexity"], start=1)]
PAGES += [("12", ["r_12a_tangerines_card", "r_12b_tangerines_reveal"]), ("13", ["r_13_rule_selected_cases"]),
          ("14", ["r_14_review_workflow"])]
PAGES += [(f"A{i}", [s]) for i, s in enumerate(["r_A1_tangerines_full_card", "r_A2_cashero_full_card",
                                                  "r_A3_the_royals_full_card", "r_A4_heweliusz_full_card"], start=1)]

copy = (ROOT / "team_guide" / "slide_copy.md").read_text(encoding="utf8")
head, script_part = copy.split("## 대본", 1)
SCRIPT = {m[1]: m[2].strip().strip('"') for m in re.finditer(r"^\*\*(\d+)\.\*\* (.*)$", script_part, re.M)}
META = {r[0]: (r[1], r[4]) for r in (
    [c.strip() for c in line.strip().strip("|").split("|")] for line in head.splitlines() if re.match(r"^\| \d+ \|", line))}
assert set(SCRIPT) == {str(i) for i in range(1, 15)} and set(META) == set(SCRIPT), (sorted(SCRIPT), sorted(META))
for _, stems in PAGES:
    for s in stems:
        assert (SLIDES / f"{s}.png").exists(), s


def run(p, text, size, bold=False, color=INK):
    r = p.add_run(text)
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(size), bold, color
    r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    return r


def spacing(p, before=0, after=0, line=None):
    f = p.paragraph_format
    f.space_before, f.space_after = Pt(before), Pt(after)
    if line:
        f.line_spacing = line


def no_borders(table):
    tbl_pr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "nil")
        b.append(e)
    tbl_pr.append(b)


doc = Document()
sec = doc.sections[0]
sec.orientation = WD_ORIENT.LANDSCAPE
sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
sec.left_margin = sec.right_margin = Cm(1.2)
sec.top_margin, sec.bottom_margin = Cm(1.0), Cm(0.9)
hp = sec.header.paragraphs[0]
run(hp, "Where Will It Travel?  ·  발표 슬라이드와 대본 (한글판)", 8, color=MUTED)

for i, (num, stems) in enumerate(PAGES):
    n_chars = len(SCRIPT.get(num, ""))
    # long scripts get a slightly smaller slide and type so each slide stays on one page
    LEFT = 16.6 if n_chars < 520 and len(stems) == 1 else 14.6
    RIGHT = 27.3 - LEFT
    size = 9.6 if n_chars < 520 else 9.2 if n_chars < 700 else 8.7
    t = doc.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    no_borders(t)
    left, right = t.rows[0].cells
    left.width, right.width = Cm(LEFT), Cm(RIGHT)
    tr_pr = t.rows[0]._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    tr_pr.append(cant)
    lp = left.paragraphs[0]
    width = 13.0 if len(stems) == 2 else LEFT - 0.2
    for k, s in enumerate(stems):
        if k:
            lp = left.add_paragraph()
        lp.add_run().add_picture(str(SLIDES / f"{s}.png"), width=Cm(width))
        spacing(lp, after=3)
    cap = left.add_paragraph()
    if num in META:
        q, t_alloc = META[num]
        label = f"{num}장  ·  {q}  ·  배정 {t_alloc}" + ("  ·  12a → 12b 순서로 넘김" if len(stems) == 2 else "")
    else:
        label = f"부록 {num}  ·  질의응답에서 필요할 때만"
    run(cap, label, 8.5, color=MUTED)

    rp = right.paragraphs[0]
    run(rp, f"{num}장 대본" if num in SCRIPT else f"부록 {num}", 12, bold=True, color=GREEN)
    spacing(rp, after=6)
    body = right.add_paragraph()
    if num in SCRIPT:
        run(body, SCRIPT[num], size)
        spacing(body, line=1.38)
    else:
        run(body, "대본 없음. 본 발표에서는 넘기지 않고, 질문이 나오면 이 카드로 답한다.", 9.6, color=MUTED)
    if i < len(PAGES) - 1:
        br = doc.add_paragraph()
        spacing(br)
        br.add_run().add_break(WD_BREAK.PAGE)

doc.save(OUT)
print("wrote", OUT.relative_to(ROOT), "pages", len(PAGES))
