"""Shared loading for Where Will It Travel. Rules: docs/project_plan.md. No modelling here."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
# Columns computed from outcomes: never features
OUTCOME_COLS = ["n_countries", "charted", "undated_only"]
GN = ["Drama", "Documentary", "Comedy", "Crime", "Reality", "Animation", "Sci-Fi & Fantasy", "Mystery", "Action & Adventure", "Kids|Family"]
# general knowledge, no outcomes used: main language(s) of each market
MAIN = {"en": "AU BS CA GB IE JM KE MU MT NZ NG SG TT US ZA IN PK LK PH", "es": "AR BO CL CO CR DO EC SV GT HN MX NI PA PY PE ES UY VE",
        "pt": "BR PT", "fr": "FR BE CH GP LU MQ NC RE CA", "de": "AT DE CH LU", "it": "IT CH", "nl": "NL BE", "ja": "JP", "ko": "KR",
        "hi": "IN", "ar": "AE BH EG JO KW LB MA OM QA SA", "tr": "TR", "pl": "PL", "sv": "SE", "da": "DK", "no": "NO", "nb": "NO", "fi": "FI",
        "zh": "TW HK SG", "cn": "HK", "th": "TH", "id": "ID", "ms": "MY", "vi": "VN", "tl": "PH", "el": "GR CY", "he": "IL", "hu": "HU", "cs": "CZ",
        "ro": "RO", "uk": "UA", "bn": "BD", "ur": "PK", "ta": "LK", "is": "IS", "zu": "ZA", "af": "ZA", "sk": "SK", "bg": "BG", "hr": "HR", "sr": "RS",
        "sl": "SI", "lt": "LT", "lv": "LV", "et": "EE", "sw": "KE"}
REGION = {"LatAm": "AR BO BR CL CO CR DO EC SV GT HN MX NI PA PY PE UY VE BS JM TT GP MQ", "NorthAm": "US CA",
          "Europe": "AT BE BG HR CY CZ DK EE FI FR DE GR HU IS IE IT LV LT LU MT NL NO PL PT RO RS SK SI ES SE CH UA GB",
          "MENA": "AE BH EG IL JO KW LB MA OM QA SA TR", "SAsia": "BD IN LK MV PK", "EAsia": "HK ID JP KR MY PH SG TH TW VN CN",
          "SSA": "KE MU NG ZA RE", "Oceania": "AU NZ NC"}


def markets():
    """93 markets: in the charts in 2021H2, minus Russia."""
    ch = pd.read_parquet(ROOT / "data/interim/netflix_tv_country.parquet", columns=["country_iso2", "week"])
    return sorted(set(ch[ch.week <= "2021-12-26"].country_iso2) - {"RU"})


def meta(max_release, keep_no=False):
    """Title metadata only; entries are not read."""
    S = pd.read_parquet(ROOT / "data/processed/titles.parquet")
    S = S[(S.release <= max_release) & (S.genres != "")]
    S["glob"] = S.rep_glob.fillna("NA")                 # post-release report: sample condition only, never a feature
    if not keep_no:
        S = S[S.glob != "No"]
    S = S.drop(columns=OUTCOME_COLS + ["rep_glob"]).reset_index(drop=True)
    D = pd.read_parquet(ROOT / "data/processed/tmdb_details.parquet", columns=["tmdb_id", "overview"])
    S = S.merge(D, on="tmdb_id", how="left", validate="1:1")
    S["closed"] = S.w1 + pd.Timedelta(days=56)          # Sunday of chart week 8 + 7 days
    S["qs"] = S.release.dt.to_period("Q").dt.start_time  # decision date: first day of the release quarter
    return S


def load(max_release, keep_no=False):
    """S titles, X entry matrix (titles x markets), C markets, O overseas mask.
    max_release stays "2023-12-31" until the single final evaluation."""
    S = meta(max_release, keep_no)
    E = pd.read_parquet(ROOT / "data/processed/entries.parquet", columns=["tmdb_id", "country_iso2"],
                        filters=[("tmdb_id", "in", S.tmdb_id.tolist())])   # only rows of titles released by max_release
    C = markets()
    X = (E.assign(v=1).pivot_table(index="tmdb_id", columns="country_iso2", values="v", fill_value=0)
         .reindex(index=S.tmdb_id, columns=C, fill_value=0).to_numpy(float))
    O = np.array([~np.isin(C, o.split("|")) for o in S.origin])
    return S, X, C, O


def split(S, start, end, closed_by=None):
    m = S.release.between(start, end)
    return np.flatnonzero((m if closed_by is None else m & (S.closed <= closed_by)).to_numpy())


def history(S, qs):
    """Mask of titles usable as history for decisions made on qs."""
    H = (S.closed <= qs).to_numpy()
    assert (S.release[H] < qs).all()
    return H
