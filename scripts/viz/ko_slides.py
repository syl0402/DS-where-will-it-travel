"""Render a Korean copy of every final slide into figures/final_ko (rehearsal and team copy).

The English slide scripts run unchanged; only the drawn text is swapped through ko_text.
Untranslated text fails the run; strings wider than the English original are listed
for a visual check of the rendered slides.
Run: .venv/Scripts/python -u -X utf8 scripts/viz/ko_slides.py
"""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import matplotlib.axes
import lead_slides as L
import model_slides as M
import story_slides as S
from ko_text import EXACT, REGION_CODES, RULES, SYNOPSES, wrap

import matplotlib.pyplot as plt

plt.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]
L.style.FIG = L.style.ROOT / "figures" / "final_ko"
L.style.FIG.mkdir(exist_ok=True)

# English words allowed to stay: names, model labels, sources and non-Korean title names
KEEP = re.compile(r"(?<![A-Za-z])(M\d|ANN|AI|TMDB|Top|Precision|Netflix|Technology|Blog|K-pop|WHERE|WILL|IT|TRAVEL|L|G|T|n|Q\d|"
                  r"Feels|Like|Ishq|Guns|Gulaabs|Maamla|Legal|Hai|Feedback|Hold|Tight|Hound's|Hill)(?![A-Za-z])")
MAX_RATIO = 1.04
_orig_text = matplotlib.axes.Axes.text
_pairs, problems, wider = [], [], []


def translate(text):
    if text in EXACT:
        return EXACT[text]
    flat = " ".join(text.split())
    for start, korean in SYNOPSES.items():
        if flat.startswith(start):
            longest = max(len(line) for line in text.split("\n"))
            return wrap(korean, int(longest * 1.0))
    for pattern, repl in RULES:
        text = re.sub(pattern, repl, text)
    return text


def text(self, x, y, s, *args, **kwargs):
    english = str(s)
    korean = translate(english)
    if english in REGION_CODES and abs(x - 5.43) < 1e-9:
        x -= .30  # card region column: Korean names need the gap left of the M0 column
        kwargs = {**kwargs, "_shifted": True}
    shifted = kwargs.pop("_shifted", False)
    artist = _orig_text(self, x, y, korean, *args, **kwargs)
    _pairs.append((artist, english, korean, args, kwargs, x, y, shifted))
    return artist


def check(fig, stem):
    renderer = fig.canvas.get_renderer()
    for artist, english, korean, args, kwargs, x, y, shifted in _pairs:
        if re.search(r"[A-Za-z]{2,}", KEEP.sub("", korean)):
            problems.append(f"{stem}: untranslated {english!r} -> {korean!r}")
        ref = _orig_text(artist.axes, x, y, english, *args, **kwargs)
        ref.set_fontfamily(["DejaVu Sans"])
        en_box, ko_box = ref.get_window_extent(renderer), artist.get_window_extent(renderer)
        ref.remove()
        if not shifted and (ko_box.width > en_box.width * MAX_RATIO + 4 or ko_box.height > en_box.height * 1.25 + 4):
            wider.append(f"{stem}: larger than English ({ko_box.width / en_box.width:.2f}w, "
                            f"{ko_box.height / en_box.height:.2f}h) {korean!r}")
    _pairs.clear()


_save = L.save


def save(fig, stem):
    check(fig, stem)
    _save(fig, stem)
    print(f"saved {stem}")


matplotlib.axes.Axes.text = text
for module in (L, M, S):
    module.save = save


def main():
    data = L.card_data()
    L.transition_card(data, False)
    L.transition_card(data, True)
    L.full_card(data)
    L.opener()
    M.market_walkthrough()
    M.rank_walkthrough()
    metrics, diffs = M.evaluation_data()
    M.evaluation(metrics, diffs)
    M.complexity(metrics, diffs)
    S.cases()
    S.action_plan()
    S.setup()
    S.timeline()
    S.language_regions()
    S.reach_contrast()
    S.synopsis_comparison()
    S.association()
    S.full_card(L.card_data("lead"), "r_A2_cashero_full_card")
    S.full_card(L.card_data("good"), "r_A3_the_royals_full_card")
    S.full_card(L.card_data("weak"), "r_A4_heweliusz_full_card")
    print(f"{len(wider)} strings wider than English (check the rendered slides by eye):")
    print("\n".join(wider))
    print("\n".join(problems) or "all text translated")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
