"""Check that the report PDF matches the DOCX text and that key numbers agree with results/results.json.
Run: .venv/Scripts/python -u -X utf8 report/verify.py [where_will_it_travel_team_brief]
"""
import json
import re
import sys
from pathlib import Path

import pypdfium2 as pdfium
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf8"))
NAME = sys.argv[1] if len(sys.argv) > 1 else "where_will_it_travel_team_report"
doc = Document(ROOT / "report" / f"{NAME}.docx")
pdf = pdfium.PdfDocument(str(ROOT / "report" / f"{NAME}.pdf"))


def norm(s):
    return re.sub(r"[\s­￾‐-]+", "", s)  # ignore spaces and line-break hyphens


pdf_text = norm("".join(p.get_textpage().get_text_range() for p in pdf))
texts = [p.text for p in doc.paragraphs if not p.style.name.lower().startswith("toc")]  # TOC lines carry dot leaders
for t in doc.tables:
    for row in t.rows:
        for c in row.cells:
            texts.extend(q.text for q in c.paragraphs)
chunks = [norm(t) for t in texts if len(norm(t)) >= 12]
missing = [c for c in chunks if c[:40] not in pdf_text]
print(f"pages {len(pdf)}; DOCX text blocks checked {len(chunks)}; not found in PDF {len(missing)}")
for m in missing[:10]:
    print("  missing:", m[:80])

M = {m["model"]: m for m in R["rq2_eval"]["metrics"]}
D = R["rq2_eval"]["diffs"]
expect = {
    "random": f"{M['random']['p10'] * 10:.2f}", "M0": f"{M['M0']['p10'] * 10:.2f}", "M1": f"{M['M1']['p10'] * 10:.2f}",
    "M2": f"{M['M2']['p10'] * 10:.2f}", "M3": f"{M['M3']['p10'] * 10:.2f}", "M3a": f"{M['M3a']['p10'] * 10:.2f}",
    "ANN": f"{M['ANN']['p10'] * 10:.2f}", "ceiling": f"{M['ceiling']['p10'] * 10:.2f}",
    "M1-M0": f"+{D['M1-M0']['diff'] * 10:.2f}", "M2-M1": f"+{D['M2-M1']['diff'] * 10:.2f}", "M3-M2": f"+{D['M3-M2']['diff'] * 10:.2f}",
    "ANN-M3": f"+{D['ANN-M3']['diff'] * 10:.2f}", "M2-M0": f"+{D['M2-M0']['diff'] * 10:.2f}",
    "rq1": f"+{[r for r in R['rq1']['rows'] if r['group'] == 'overall' and r['method'] == 'G+T'][0]['diff']:.2f}",
    "hist": str(R["talk_lead"]["history_titles"]), "n_eval": str(R["rq2_eval"]["n"]), "n_train": str(R["rq2_selection"]["n_refit"]),
}
# Precision@10 (%, %p) is the core unit; hits per 10 is the business reading. Either form counts.
PCT = {"random": M["random"]["p10"], "M0": M["M0"]["p10"], "M1": M["M1"]["p10"], "M2": M["M2"]["p10"], "M3": M["M3"]["p10"],
       "M3a": M["M3a"]["p10"], "ANN": M["ANN"]["p10"], "ceiling": M["ceiling"]["p10"]}
alt = {k: f"{v * 100:.1f}%" for k, v in PCT.items()}
alt.update({k: f"+{D[k]['diff'] * 100:.1f}%p" for k in ("M1-M0", "M2-M1", "M3-M2", "ANN-M3", "M2-M0")})
found = {k: norm(v) in pdf_text or (k in alt and norm(alt[k]) in pdf_text) for k, v in expect.items()}
for k, v in expect.items():
    print(f"  {k:8s} {v:>6s} / {alt.get(k, '-'):>8s} {'ok' if found[k] else 'NOT FOUND'}")
assert not missing and all(found.values())
print("PDF matches DOCX; key numbers found")
