"""Stage 1d: counts under the agreed rules and under the proposed corrections; writes results/results.json."""
import contextlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()):
    import s1_check as c
m, key, base = c.m, c.key, c.base
L, A, E = m.L.copy(), c.A, m.E
tv = A[~A.sheet.isin(["Film", "Movies"])]
film = A[A.sheet.isin(["Film", "Movies"])]


def keyset(df):
    return {key(q) for t in df.t for p in str(t).split("//") for q in (p, base(p))}


undated_tv, dated_tv = keyset(tv[tv.d.isna()]), keyset(tv[tv.d.notna()])
film_dates = {}
for t, d in zip(film.t, film.d):
    for p in str(t).split("//"):
        film_dates.setdefault(key(base(p)), []).append(d)
names = [{key(a) for a in s.split("||")} - {""} for s in L.aliases]
L["film_row"] = [any(pd.notna(d) and abs((d - r).days) <= 30 for k in ks for d in film_dates.get(k, [])) for ks, r in zip(names, L.release)]
L["undated_only"] = [bool(ks & undated_tv) and not bool(ks & dated_tv) for ks in names]
# link failures found by hand (same title family, same release week)
MANUAL = {"Aníkúlápó: Rise of the Spectre": "Aníkúlápó: The Series: Season 1: Rise of the Spectre", "Mabaso Family Reunion: The Funeral": "The Mabaso’s Family Reunion: Season 1"}
add = []
for nm, stitle in MANUAL.items():
    lid = m.lab[m.lab.season_title.eq(stitle)].lid.iloc[0]
    r = L[L.name.eq(nm)].iloc[0]
    g = m.bylid[lid]
    g = g[g.week.between(r.w1, r.w1 + pd.Timedelta(weeks=7))]
    add.append(g[["country_iso2", "week", "weekly_rank"]].assign(tmdb_id=r.tmdb_id, lid=lid))
Eb = pd.concat([E, *add])
for nm in ("Unseen", "The Influencer", "잔망루피", "Zanmang Loopy", "Old Enough", "Volume", "The Party", "Classified", "Penelope", "Persona: Sulli"):
    for r in L[L.name.eq(nm)].itertuples():
        g = E[E.tmdb_id == r.tmdb_id].merge(m.lab[["lid", "season_title"]], on="lid")
        print(nm, r.tmdb_id, r.release.date(), r.lang, g.groupby("season_title").country_iso2.nunique().to_dict())
pages = dict(zip(c.R.tmdb_id, [p[1] == 200 for p in c.P]))


def report(S, ent, tag):
    S = S.copy()
    S["n_countries"] = S.tmdb_id.map(ent.groupby("tmdb_id").country_iso2.nunique()).fillna(0)
    S["yr"] = S.release.dt.year
    z = S[(S.yr >= 2022) & S.n_countries.eq(0)]
    ev = np.select([z.rep_title.notna(), z.film_row, z.undated_only, z.tmdb_id.map(pages).fillna(False).astype(bool)],
                   ["report dated", "report film", "report undated", "netflix page"], "none")
    ev = pd.Series(ev, index=z.index)
    t = S[S.yr >= 2022]
    ru = t.w1 > pd.Timestamp("2022-02-27")
    partial = (t.w1 <= pd.Timestamp("2022-02-27")) & (t.w1 + pd.Timedelta(weeks=7) > pd.Timestamp("2022-02-27"))
    cells = 93 * len(t) + int((~ru & ~partial).sum())
    pos = int(ent[ent.tmdb_id.isin(t.tmdb_id) & ent.country_iso2.ne("RU")].drop_duplicates(["tmdb_id", "country_iso2"]).shape[0])
    by = {int(y): dict(n=len(g), charted=int((g.n_countries > 0).sum()), positives93=int(ent[ent.tmdb_id.isin(g.tmdb_id) & ent.country_iso2.ne("RU")].drop_duplicates(["tmdb_id", "country_iso2"]).shape[0])) for y, g in S.groupby("yr")}
    for v in by.values():
        v["entry_rate93"] = round(v["positives93"] / (93 * v["n"]), 4)
    kr = t[(t.lang.eq("ko") | t.origin.str.contains("KR")) & ~t.genres.str.contains("Reality|Talk|Documentary|News|Animation") & t.type.isin(["Scripted", "Miniseries"])]
    out = dict(n_2022_25=len(t), uncharted=len(z), evidence=ev.value_counts().to_dict(),
               judged_share=round(float((ev != "none").mean()), 4), dated_or_page_share=round(float(ev.isin(["report dated", "netflix page", "report film"]).mean()), 4),
               positives93=pos, entry_rate93=round(pos / (93 * len(t)), 4), by_year=by,
               kr_drama=kr.groupby("yr").size().astype(int).to_dict(),
               train_window_closed=int(((t.yr <= 2023) & (t.w1 + pd.Timedelta(weeks=7) < "2024-01-01")).sum()),
               lang_top=t.lang.value_counts().head(8).to_dict(),
               missing={k: int((t[k].fillna("") == "").sum()) for k in ("genres", "lang", "origin")},
               no_entry_countries_min_med_max=[float(x) for x in ent[ent.tmdb_id.isin(t.tmdb_id) & ent.country_iso2.ne("RU")].drop_duplicates(["tmdb_id", "country_iso2"]).groupby("country_iso2").size().div(len(t)).quantile([0, .5, 1]).round(3)])
    out["kr_drama"] = {int(k): int(v) for k, v in out["kr_drama"].items()}
    print("==", tag, json.dumps(out, ensure_ascii=False, indent=1, default=int))
    print(z[ev == "none"].name.tolist())
    return out


ok = L[L.reason_out.eq("")]
a = report(ok, E, "A agreed rules")
DUP = [304581]  # same show as 306662 (Zanmang Loopy); The Influencer ids are two different shows
b1 = ok[~ok.film_row & ~ok.tmdb_id.isin(DUP)]
b = report(b1, Eb, "B + link fixes, duplicates, film rows out")
cc = report(b1[~b1.undated_only], Eb, "C = B + undated-in-report (likely licensed) out, charted ones too")
print("film rows out", ok[ok.film_row][["name", "n_countries", "release"]].to_string())
und = ok[ok.undated_only]
print("undated-only n", len(und), "charted", int(und.charted.sum()), und[["name", "n_countries"]].head(60).values.tolist())
Path("results").mkdir(exist_ok=True)
Path("results/results.json").write_text(json.dumps({"stage1_provisional": {"A_agreed": a, "B_fixes": b, "C_fixes_no_undated": cc}}, ensure_ascii=False, indent=1, default=int), encoding="utf-8")
# missed links hidden by a different title: unclaimed first-season labels with no report row, in windows of uncharted titles
Z = m.U
g0 = E[E.tmdb_id.isin(ok[ok.name.isin(["Unseen", "The Influencer"])].tmdb_id)].merge(m.lab, on="lid")
print(g0.groupby(["tmdb_id", "season_title"]).agg(a=("week", "min"), z=("week", "max"), c=("country_iso2", "unique")).to_string())
fr = m.free[~m.free.show_title.map(lambda s: key(base(s)) in dated_tv | undated_tv)]
for r in fr.itertuples():
    w = Z[(Z.w1 - r.first_week).abs() <= pd.Timedelta(days=7)]
    if len(w) and r.first_week >= pd.Timestamp("2022-01-01"):
        print("  cand:", r.season_title, r.first_week.date(), r.ncty, "~", w.name.tolist())
