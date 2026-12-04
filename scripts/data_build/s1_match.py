"""Stage 1b: apply the sample rules, link TMDB list to engagement reports and charts (weeks 1-8 only).

2026 releases are never opened; chart weeks after 2026-02-22 are dropped on load.
"""
import difflib
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

import tmdb_utils as u

LABEL = re.compile(r":\s*(season|part|limited series|volume|vol|book|chapter|collection|miniserie|class|temporada|series)\b.*$", re.I)


def key(s):
    s = unicodedata.normalize("NFKD", str(s or "")).casefold()
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("&", "and")
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s))


def base(t):
    return LABEL.sub("", str(t)).strip()


def later_season(t):
    m = re.search(r"\b(?:season|temporada)\s+(\d+)", str(t), re.I)
    return bool(m and int(m.group(1)) >= 2)


def week_end(d):
    return d + pd.to_timedelta((6 - d.dt.weekday) % 7, unit="D")


# reports -------------------------------------------------------------------
reps = []
REPORTS = ["2023Jan-Jun", "2023Jul-Dec", "2024Jan-Jun", "2024Jul-Dec", "2025Jan-Jun", "2025Jul-Dec"]  # 2026H1 stays closed
for f in [Path(f"data/raw/engagement/{r}.xlsx") for r in REPORTS]:
    sheets = pd.read_excel(f, sheet_name=None, header=5)
    for s, x in sheets.items():
        if s in ("Film", "Movies"):
            continue
        x = x.loc[:, ~x.columns.astype(str).str.startswith("Unnamed")]
        x["period"] = f.stem
        reps.append(x[["Title", "Available Globally?", "Release Date", "Hours Viewed", "period"]])
rep = pd.concat(reps).dropna(subset=["Title"])
rep.columns = ["title", "glob", "date", "hours", "period"]
rep["date"] = pd.to_datetime(rep.date, errors="coerce")
rep = rep[~(rep.date >= "2026-01-01")]
print("report rows", len(rep), "min hours by period", rep.groupby("period").hours.min().to_dict())
rd = rep.dropna(subset=["date"]).copy()
rd = rd[~rd.title.map(later_season)]
rd = rd.groupby(["title", "date"]).agg(glob=("glob", "first"), hours=("hours", "sum")).reset_index()
rkey = defaultdict(set)
for i, t in enumerate(rd.title):
    for part in t.split("//"):
        rkey[key(base(part))].add(i)
        rkey[key(part)].add(i)

# list and eligibility --------------------------------------------------------
L = pd.read_parquet("data/interim/s1_tmdb_list.parquet").copy()
L["tmdb_date"] = pd.to_datetime(L.s1_air.where(L.s1_air.fillna("") != "", L.first_air), errors="coerce")
L["nflx_only"] = L.networks.eq("Netflix")
akeys = [{key(a) for a in s.split("||")} - {""} for s in L.aliases]
rdate, rtitle, rglob, gapdays = [], [], [], []
for ks, d in zip(akeys, L.tmdb_date):
    c = {i for k in ks for i in rkey.get(k, ())}
    c = [(abs((rd.date[i] - d).days), i) for i in c] if pd.notna(d) else []
    if c and min(c)[0] <= 30:
        g, i = min(c)
        rdate.append(rd.date[i]); rtitle.append(rd.title[i]); rglob.append(rd.glob[i]); gapdays.append((rd.date[i] - d).days)
    else:
        rdate.append(pd.NaT); rtitle.append(None); rglob.append(None); gapdays.append(np.nan)
L["rep_date"], L["rep_title"], L["rep_glob"], L["date_gap"] = pd.to_datetime(pd.Series(rdate)), rtitle, rglob, gapdays
L["release"] = L.rep_date.fillna(L.tmdb_date)
L["reason_out"] = np.select(
    [L.tmdb_date.isna(), ~L.nflx_only, ~L.release.between("2021-07-01", "2025-12-31")],
    ["no date", "not Netflix-only", "outside dates"], "")
dupe = L[L.reason_out == ""].duplicated(["name", "release"])
L.loc[dupe[dupe].index, "reason_out"] = "duplicate"
L["w1"] = week_end(L.release)

# charts ----------------------------------------------------------------------
ch = pd.read_parquet("data/interim/netflix_tv_country.parquet")
ch = ch[ch.week <= "2026-02-22"].copy()
ch["season_title"] = ch.season_title.where(ch.season_title.ne("N/A") & ch.season_title.notna(), ch.show_title)
lab = ch[["show_title", "season_title"]].drop_duplicates().reset_index(drop=True)
lab["lid"] = lab.index
lab["later"] = lab.season_title.map(later_season)
ch = ch.merge(lab, on=["show_title", "season_title"])
ckey = defaultdict(set)
for i, s, t, lt in zip(lab.lid, lab.show_title, lab.season_title, lab.later):
    if not lt:
        for k in {key(s), key(base(s)), key(base(t)), key(t)}:
            ckey[k].add(i)
# links rejected by hand: a different show sharing an alias (season titles)
bad_title = {f"Avatar: The Last Airbender: Book {b}" for b in (1, 2, 3)} | {"Undercover: Season 1", "Invisible: Season 1"}
bylid = {i: g for i, g in ch.groupby("lid")}
ok = L.reason_out.eq("")
pairs, claims = [], defaultdict(set)
for n in np.flatnonzero(ok):
    ks = set(akeys[n])
    if L.rep_title[n]:
        for p in L.rep_title[n].split("//"):
            ks |= {key(base(p)), key(p)}
    lo, hi = L.w1[n], L.w1[n] + pd.Timedelta(weeks=7)
    for i in {i for k in ks for i in ckey.get(k, ())}:
        if lab.season_title[i] in bad_title:
            continue
        g = bylid[i]
        g = g[(g.week >= lo) & (g.week <= hi)]
        if len(g):
            claims[i].add(L.tmdb_id[n])
            pairs.append(g[["country_iso2", "week", "weekly_rank"]].assign(tmdb_id=L.tmdb_id[n], lid=i))
E = pd.concat(pairs)
L["n_countries"] = L.tmdb_id.map(E.groupby("tmdb_id").country_iso2.nunique()).fillna(0).astype(int)
L["charted"] = L.n_countries > 0
L.to_parquet("data/interim/s1_linked.parquet")
E.to_parquet("data/interim/s1_entries.parquet")
lab["first_week"] = lab.lid.map(ch.groupby("lid").week.min())
lab["ncty"] = lab.lid.map(ch.groupby("lid").country_iso2.nunique())
lab["claimed"] = lab.lid.isin(claims)
lab["audit_hidden"] = lab.first_week >= "2026-01-04"  # 2026 labels are never shown in checks
lab.to_parquet("data/interim/s1_labels.parquet")

S = L[ok & L.charted.notna()].copy()
S["yr"] = S.release.dt.year
print(L.reason_out.value_counts().to_dict())
print("label claimed by 2+ ids", sum(len(v) > 1 for v in claims.values()))
print(S.groupby("yr").agg(n=("yr", "size"), charted=("charted", "mean"), rep=("rep_title", lambda x: x.notna().mean())))
U = S[(S.yr >= 2022) & ~S.charted]
print("2022-25 n", (S.yr >= 2022).sum(), "uncharted", len(U), "uncharted in report", U.rep_title.notna().sum())
print(U.groupby("yr").agg(n=("yr", "size"), rep=("rep_title", lambda x: x.notna().sum())))
print("date gap != 0:", (S.date_gap.fillna(0) != 0).sum(), " >7:", (S.date_gap.abs() > 7).sum(), "rep_glob", S.rep_glob.value_counts().to_dict())
kr = S[(S.lang.eq("ko") | S.origin.str.contains("KR")) & S.yr.ge(2022)]
drama = ~kr.genres.str.contains("Reality|Talk|Documentary|News|Animation") & kr.type.isin(["Scripted", "Miniseries"])
print("KR", kr.groupby("yr").size().to_dict(), "KR drama", kr[drama].groupby("yr").size().to_dict())
print("types", S.type.value_counts().to_dict())

# possible missed links: uncharted titles vs unclaimed labels starting in weeks 1-8
fz = []
free = lab[~lab.claimed & ~lab.later & ~lab.audit_hidden]
for r in U.itertuples():
    c = free[free.first_week.between(r.w1, r.w1 + pd.Timedelta(weeks=7))]
    names = {key(a) for a in r.aliases.split("||")} | {key(r.name)}
    best = max(((max(difflib.SequenceMatcher(None, key(base(s)), a).ratio() for a in names if a), s) for s in c.show_title), default=(0, ""))
    fz.append((round(best[0], 2), r.name, best[1], r.release.date()))
for x in sorted(fz, reverse=True)[:30]:
    print(x)
# reverse check: charted first-season labels whose report row is global with a date, absent from list
rr = {k: (d, g) for t, d, g in zip(rd.title, rd.date, rd.glob) for p in t.split("//") for k in [key(base(p))]}
miss = free.assign(k=[key(base(s)) for s in free.show_title])
miss = miss[miss.k.map(lambda k: k in rr and rr[k][0].year in (2022, 2023, 2024, 2025) and rr[k][1] == "Yes")]
miss = miss[[abs((rr[k][0] - f).days) <= 60 for k, f in zip(miss.k, miss.first_week)]]
allkeys = {k: n for n, ks in enumerate(akeys) for k in ks}
miss["why"] = [L.reason_out[allkeys[k]] + " / " + L.networks[allkeys[k]] if k in allkeys else "not in TMDB list" for k in miss.k]
print("reverse misses", len(miss), miss.why.value_counts().head(12).to_dict())
print(miss.sort_values("ncty", ascending=False)[["season_title", "first_week", "ncty", "why"]].head(40).to_string())
print("uncharted, not in report:\n", U[U.rep_title.isna()][["name", "lang", "type", "genres", "release", "status"]].to_string())
