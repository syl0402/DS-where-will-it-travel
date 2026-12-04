"""Stage 5 final check: numbers and wording agree across slides (EN/KO SVG text), script, guide and team report.
Reads only saved outputs; no model is fitted or scored.
Run: .venv/Scripts/python -u -X utf8 scripts/s7_final_check.py
"""
import html
import json
import re
from collections import Counter
from pathlib import Path

import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf8"))


def svg_text(p):
    s = p.read_text(encoding="utf8")
    return " ".join(html.unescape(t) for t in re.findall(r"<text[^>]*>(.*?)</text>", s, flags=re.S))


def tidy(s):
    return re.sub(r"<[A-Za-z/][^<>]*>", " ", s).replace("−", "-").replace("–", "-")


slides_en = {p.stem: tidy(svg_text(p)) for p in sorted((ROOT / "figures" / "final").glob("r_*.svg"))}
slides_ko = {p.stem: tidy(svg_text(p)) for p in sorted((ROOT / "figures" / "final_ko").glob("r_*.svg"))}
copy = tidy((ROOT / "team_guide" / "slide_copy.md").read_text(encoding="utf8"))
guide = tidy((ROOT / "team_guide" / "presentation_guide.md").read_text(encoding="utf8"))
pdf = pdfium.PdfDocument(str(ROOT / "report" / "where_will_it_travel_team_report.pdf"))
report = tidy(re.sub(r"[­￾‐]|-\r?\n", "", "\n".join(p.get_textpage().get_text_range() for p in pdf)))
report = re.sub(r"\s+", " ", report)
DOCS = {"slides_en": " ".join(slides_en.values()), "slides_ko": " ".join(slides_ko.values()),
        "slide_copy": copy, "guide": guide, "report": report}
problems = []

# 1. Key numbers: each must appear in the deliverables that carry it
M = {m["model"]: m["p10"] * 10 for m in R["rq2_eval"]["metrics"]}
D = {k: v for k, v in R["rq2_eval"]["diffs"].items()}
f2 = lambda x: f"{x:.2f}"
ci = lambda d: f"[{d['ci_lo'] * 10:.2f}, {d['ci_hi'] * 10:.2f}]".replace("-0.00", "0.00")
rq1 = [r for r in R["rq1"]["rows"] if r["group"] == "overall" and r["method"] == "G+T"][0]
L = R["talk_lead"]
key = {
    "random": f2(M["random"]), "M0": f2(M["M0"]), "M1": f2(M["M1"]), "M2": f2(M["M2"]), "M3": f2(M["M3"]),
    "ANN": f2(M["ANN"]), "ceiling": f2(M["ceiling"]),
    "M1-M0": "+" + f2(D["M1-M0"]["diff"] * 10), "M1-M0 CI": ci(D["M1-M0"]),
    "M2-M1": "+" + f2(D["M2-M1"]["diff"] * 10), "M2-M1 CI": ci(D["M2-M1"]),
    "M3-M2": "+" + f2(D["M3-M2"]["diff"] * 10), "M3-M2 CI": ci(D["M3-M2"]),
    "ANN-M3": "+" + f2(D["ANN-M3"]["diff"] * 10),
    "M2-M0": "+" + f2(D["M2-M0"]["diff"] * 10), "M2-M0 CI": ci(D["M2-M0"]),
    "RQ1 diff": f"+{rq1['diff']:.2f}", "RQ1 CI": f"[{rq1['ci_lo']:.2f}, {rq1['ci_hi']:.2f}]",
    "RQ1 top5": f"{rq1['top5_corr']:.2f}", "RQ1 rest": f"{rq1['rest_corr']:.2f}",
    "n eval": str(R["rq2_eval"]["n"]), "n refit": str(R["rq2_selection"]["n_refit"]),
    "zero entry": str(R["rq2_eval"]["zero_entry"]), "share 10": f"{R['hits_distribution']['share_10']:.0%}",
    "ID ranks": f"{L['market_ranks']['M0']}", "base 17%": f"{L['market_rates']['base']:.0%}",
    "lang 70%": f"{L['market_rates']['h_lang']:.0%}", "origin 67%": f"{L['market_rates']['h_origin']:.0%}",
    "genre 32%": f"{L['market_rates']['h_genre']:.0%}", "comp 72%": f"{L['market_rates']['h_comp']:.0%}",
    "overseas 42": str(L["n_overseas"]), "ANN ratio 99%": f"{M['M2'] / M['ANN']:.0%}",
}
# Precision@10 (%, %p) is the core unit since the M1-first revision; the same stored value in that form also counts.
pct = lambda x: f"{x * 10:.1f}"
cip = lambda d: f"[{d['ci_lo'] * 100:.1f}, {d['ci_hi'] * 100:.1f}]".replace("-0.0,", "0.0,")
alt = {m: pct(M[m]) + "%" for m in ("random", "M0", "M1", "M2", "M3", "ANN", "ceiling")}
alt.update({k: f"+{D[k]['diff'] * 100:.1f}%p" for k in ("M1-M0", "M2-M1", "M3-M2", "ANN-M3", "M2-M0")})
alt.update({k + " CI": cip(D[k]) for k in ("M1-M0", "M2-M1", "M3-M2", "M2-M0")})
need = {"slides_en": ["random", "M0", "M2", "ceiling", "M1-M0", "M2-M1", "M3-M2", "ANN-M3", "M2-M0", "RQ1 diff",
                      "n eval", "base 17%", "lang 70%", "genre 32%", "ID ranks"],  # slide 11 redesign (p-value table) dropped the ANN ratio line
        "slide_copy": ["random", "M0", "M2", "ceiling", "M2-M0 CI", "M1-M0 CI", "M2-M1 CI", "M3-M2 CI", "RQ1 CI",
                       "RQ1 top5", "RQ1 rest", "ID ranks", "lang 70%"],
        "guide": ["M0", "M2", "M1-M0 CI", "M2-M1 CI", "M3-M2 CI", "ANN-M3", "zero entry", "share 10"],
        "report": list(key)}
need["slides_ko"] = need["slides_en"]
print("1. key numbers")
for doc, ks in need.items():
    text = DOCS[doc].replace("[+", "[").replace(", +", ", ")  # the report writes intervals as [+1.45, +1.93]
    miss = [f"{k}={key[k]}" for k in ks if key[k] not in text and not (k in alt and alt[k] in text)]
    print(f"  {doc:10s} {len(ks) - len(miss)}/{len(ks)}", "" if not miss else f"missing {miss}")
    problems += [f"{doc} missing {m}" for m in miss]

# 2. Every decimal in the deliverables must be derivable from results.json (rounded at 1-2 dp, x1/x10/x100)
vals = []


def walk(o):
    if isinstance(o, dict):
        [walk(v) for v in o.values()]
    elif isinstance(o, list):
        [walk(v) for v in o]
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        vals.append(float(o))


walk(R)
allowed = set()
for v in vals + [M["M2"] / M["ANN"]]:
    for s in (1, 10, 100):
        for dp in (1, 2):
            allowed.add(f"{abs(v * s):.{dp}f}")
print("2. decimals not traced to results.json (review by hand)")
for doc in ("slides_en", "slide_copy", "guide", "report"):
    nums = Counter(re.findall(r"(?<![\d.])\d+\.\d{1,2}(?![\d.])", DOCS[doc]))
    odd = sorted(n for n in nums if n not in allowed)
    print(f"  {doc:10s} {len(nums)} distinct decimals, untraced: {odd}")

# 3. EN and KO slides carry the same numbers
print("3. EN vs KO slide numbers (translation can add or drop digits, e.g. 2021H2 vs 2021년 하반기; read by hand)")
num = lambda s: Counter(re.findall(r"\d+(?:\.\d+)?", s))
for stem in slides_en:
    a, b = num(slides_en[stem]), num(slides_ko.get(stem, ""))
    if a != b:
        print(f"  {stem}: only EN {dict(a - b)} only KO {dict(b - a)}")
print(f"  compared {len(slides_en)} slides")

# 4. Wording: list hits with context for manual judgement (negated or limiting use is fine)
print("4. wording hits (judge by hand)")
en_bad = r"\b(unseen|independent test|effects?|caus\w*|drives?|boosts?|impact\w*|proves?|outperform\w*|cost[- ]effective|most efficient|superior)\b"
ko_bad = r"(효과|원인|독립 ?평가|독립 ?검정|우월|효율|증명|입증|인과)"
for doc, pat in (("slides_en", en_bad), ("slides_ko", ko_bad), ("slide_copy", ko_bad), ("guide", ko_bad), ("report", ko_bad)):
    hits = [(m.group(0), DOCS[doc][max(0, m.start() - 30):m.end() + 30].replace("\n", " ")) for m in re.finditer(pat, DOCS[doc], flags=re.I)]
    print(f"  {doc:10s} {len(hits)}")
    for w, ctx in hits:
        print(f"     [{w}] …{ctx}…")
for p in ("2026",):
    for doc in ("slides_en", "slide_copy", "guide"):
        if p in DOCS[doc]:
            print(f"  '{p}' appears in {doc} (check it is not used as an outcome)")

print("\nproblems:", problems if problems else "none")
