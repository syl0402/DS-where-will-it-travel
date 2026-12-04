"""Assemble the final slide PNGs into one PDF deck (lossless, 16:9).

Order: slides 1-11, 12a, 12b, 13, 14, then appendix A1-A4.
Run: .venv/Scripts/python -u -X utf8 scripts/s6_pdf.py        (English deck)
     .venv/Scripts/python -u -X utf8 scripts/s6_pdf.py --ko   (Korean copy from figures/final_ko)
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
KO = "--ko" in sys.argv
SRC = ROOT / "figures" / ("final_ko" if KO else "final")
OUT = ROOT / "slides" / ("where_will_it_travel_ko.pdf" if KO else "where_will_it_travel.pdf")

ORDER = [
    "r_01_tangerines_prerelease", "r_02_review_scope", "r_03_sample_timeline",
    "r_04_language_region_heatmap", "r_05_reach_contrast", "r_06_synopsis_comparison",
    "r_07_rq1_association", "r_08_tangerines_indonesia", "r_09_tangerines_rank_changes",
    "r_10_hits_per_ten", "r_11_paired_model_complexity", "r_12a_tangerines_card",
    "r_12b_tangerines_reveal", "r_13_rule_selected_cases", "r_14_review_workflow",
    "r_A1_tangerines_full_card", "r_A2_cashero_full_card", "r_A3_the_royals_full_card",
    "r_A4_heweliusz_full_card",
]
PAGE_W_IN = 13.333  # standard 16:9 slide width


def main():
    pngs = [SRC / f"{n}.png" for n in ORDER]
    missing = [p.name for p in pngs if not p.exists()]
    assert not missing, f"missing slides: {missing}"
    extra = sorted({p.stem for p in SRC.glob("r_*.png")} - set(ORDER))
    assert not extra, f"final figures not in the deck order: {extra}"

    OUT.parent.mkdir(exist_ok=True)
    with PdfPages(OUT, metadata={"Title": "Where Will It Travel?", "Creator": "scripts/s6_pdf.py"}) as pdf:
        for p in pngs:
            img = Image.open(p).convert("RGB")
            w, h = img.size
            assert abs(w / h - 16 / 9) < 0.01, f"{p.name} is not 16:9 ({w}x{h})"
            dpi = w / PAGE_W_IN
            fig = plt.figure(figsize=(w / dpi, h / dpi), dpi=dpi)
            fig.figimage(img, 0, 0)  # pixel-exact placement, no resampling
            pdf.savefig(fig, dpi=dpi)
            plt.close(fig)
            print(f"added {p.name} ({w}x{h})")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(pngs)} pages, {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
