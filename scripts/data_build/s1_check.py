"""Stage 1c: evidence for uncharted titles not matched to dated report rows, plus link checks."""
import difflib
import io
import contextlib
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

import tmdb_utils as u

with contextlib.redirect_stdout(io.StringIO()):
    import s1_match as m

L, key, base = m.L, m.key, m.base
U = m.U
R = U[U.rep_title.isna()].copy()
allrows = []
for f in [Path(f"data/raw/engagement/{r}.xlsx") for r in m.REPORTS]:
    for s, x in pd.read_excel(f, sheet_name=None, header=5).items():
        x = x.dropna(subset=["Title"])
        d = pd.to_datetime(x["Release Date"], errors="coerce")
        allrows.append(pd.DataFrame(dict(t=x["Title"], d=d, sheet=s, per=f.stem)))
A = pd.concat(allrows)
A = A[~(A.d >= "2026-01-01")].drop_duplicates(["t", "d", "sheet"])
ak = {}
for t, d, s in zip(A.t, A.d, A.sheet):
    for p in str(t).split("//"):
        for k in {key(base(p)), key(p)}:
            ak.setdefault(k, []).append((t, str(d)[:10], s))


def page(i):
    h = u.get(f"/tv/{i}", append_to_response="alternative_titles,translations").get("homepage") or ""
    mm = re.search(r"netflix\.com/(?:[a-z-]+/)?title/(\d+)", h)
    if not mm:
        return h, None, None
    try:
        r = requests.get(f"https://www.netflix.com/title/{mm.group(1)}", headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"}, timeout=20)
        t = re.search(r"<title[^>]*>(.*?)</title>", r.text, re.S)
        return h, r.status_code, t.group(1)[:70] if t else None
    except requests.RequestException as e:
        return h, "ERR", type(e).__name__


with ThreadPoolExecutor(4) as ex:
    P = list(ex.map(page, R.tmdb_id))
out = []
for r, p in zip(R.itertuples(), P):
    ks = {key(a) for a in r.aliases.split("||")} - {""}
    ex_ = [x for k in ks for x in ak.get(k, [])][:2]
    near = A[(A.d - r.release).abs() <= pd.Timedelta(days=3)]
    best = max(((difflib.SequenceMatcher(None, key(base(q)), a).ratio(), t) for t in near.t for q in str(t).split("//") for a in ks), default=(0, ""))
    out.append((r.name, r.release.date(), ex_, (round(best[0], 2), best[1]), p))
for o in out:
    print(o)
pd.DataFrame(out, columns=["name", "release", "report_any", "report_near", "page"]).astype(str).to_csv("data/interim/s1_unresolved_evidence.csv", index=False)

print("--- same-key in-list but unlinked labels")
ms = m.miss[m.miss.why.str.startswith(" /")]
for r in ms.itertuples():
    n = m.allkeys[r.k]
    print(r.season_title, r.first_week.date(), r.ncty, "| list:", L.name[n], L.release[n], L.charted[n])
print("--- chart labels linked with no name/report-title equality")
for i, ids in m.claims.items():
    for t in ids:
        n = L.index[L.tmdb_id == t][0]
        names = {key(L.name[n]), key(L.original_name[n])} | {key(base(p)) for p in (L.rep_title[n] or "").split("//")}
        s, st = m.lab.show_title[i], m.lab.season_title[i]
        if not {key(s), key(base(s)), key(base(st))} & names:
            print(s, "|", st, "<-", L.name[n], L.release[n].date(), L.n_countries[n])
print("--- shared claims", [(m.lab.show_title[i], v) for i, v in m.claims.items() if len(v) > 1])
print("--- charted without report match", L[(L.reason_out == "") & L.charted & L.rep_title.isna() & (L.release >= "2022")][["name", "release", "n_countries"]].to_string()[:3500])
print("--- date gaps>3", L[(L.reason_out == "") & (L.date_gap.abs() > 3)][["name", "tmdb_date", "rep_date"]].to_string())
for q in ["DAHMER", "Aníkúlápó", "Mabaso"]:
    print(m.lab[~m.lab.audit_hidden & m.lab.show_title.str.contains(q, case=False)].to_string(), L[L.name.str.contains(q, case=False)][["name", "release", "n_countries", "reason_out"]].to_string())
kr = m.kr[m.drama]
print(kr[kr.yr >= 2024][["name", "release", "n_countries"]].to_string())
print("KR nondrama", m.kr[~m.drama & (m.kr.yr >= 2024)][["name", "genres", "type"]].to_string())
S = m.S[m.S.yr >= 2022]
print("KR excluded", L[(L.lang == "ko") & (L.reason_out != "") & (L.release >= "2022")][["name", "networks", "reason_out"]].to_string())
