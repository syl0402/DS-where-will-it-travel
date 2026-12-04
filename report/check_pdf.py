"""Render the report PDF for a visual check: page count, headings per page, and contact sheets (4 pages each).
Run: .venv/Scripts/python -u -X utf8 report/check_pdf.py [out_dir] [pdf_name]
"""
import sys
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "report" / ((sys.argv[2] if len(sys.argv) > 2 else "where_will_it_travel_team_report") + ".pdf")
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "report" / "_check"
OUT.mkdir(parents=True, exist_ok=True)

pdf = pdfium.PdfDocument(str(PDF))
print("pages:", len(pdf))
pages = []
for i, page in enumerate(pdf):
    text = page.get_textpage().get_text_range()
    heads = [ln.strip() for ln in text.splitlines() if ln.strip()[:2] in {f"{n}." for n in range(1, 9)} or ln.strip().startswith(("부록", "핵심 요약"))]
    print(i + 1, " | ".join(h[:40] for h in heads[:4]))
    pages.append(page.render(scale=1.6).to_pil().convert("RGB"))
w, h = pages[0].size
for k in range(0, len(pages), 4):
    sheet = Image.new("RGB", (w * 2, h * 2), "white")
    for j, im in enumerate(pages[k:k + 4]):
        sheet.paste(im, ((j % 2) * w, (j // 2) * h))
    sheet.save(OUT / f"sheet_{k // 4 + 1:02d}.png")
for i, im in enumerate(pages):
    im.save(OUT / f"page_{i + 1:02d}.png")
