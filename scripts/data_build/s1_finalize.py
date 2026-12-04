"""Stage 1e: save the cleaned sample (plan B) with per-title evidence; reused unchanged by stage 2."""
import contextlib, io, json
from concurrent.futures import ThreadPoolExecutor
import html
import re
import pandas as pd, requests
import tmdb_utils as u
with contextlib.redirect_stdout(io.StringIO()):
    import s1_summary as s
m, key = s.m, s.key
S = s.b1.copy()
ent = s.Eb[s.Eb.tmdb_id.isin(S.tmdb_id)].copy()
ent = ent[ent.country_iso2 != "RU"].drop_duplicates(["tmdb_id", "country_iso2"])
S["n_countries"] = S.tmdb_id.map(ent.groupby("tmdb_id").size()).fillna(0).astype(int)
S["charted"] = S.n_countries > 0
Z = S[~S.charted & (S.release >= "2022")]


# Netflix ids found by one web search per remaining title (2026-12-03)
IDS = {"WWE Raw Top 10": 81949172, "WWE Road to WrestleMania": 81949179, "WWE Superstar Profiles": 81949185,
       "Zanmang Loopy": 82153858, "Barbie: It Takes Two": 81246530, "Endless Night": 81293388,
       "Chhota Bheem Zuhu Ka Zalzala": 81701050, "Friendship Playlist": 82011581,
       "Clarisse : Dans l'ombre des stars": 81992457, "1 in 7641": 82034887, "Larva in Mars": 81760506}
# sources disagree with the TMDB date or show an earlier broadcast: kept as unclassified zeros
CONFLICT = {"Barbie: It Takes Two": "first charts 2022-06, TMDB 2022-04", "Larva in Mars": "Netflix 2024-05, TMDB 2024-01",
            "Chhota Bheem Zuhu Ka Zalzala": "Netflix page says 2023, TMDB 2024-03",
            "Clarisse : Dans l'ombre des stars": "M6+ broadcast before Netflix"}


def page(r):
    d = u.get(f"/tv/{r.tmdb_id}", append_to_response="alternative_titles,translations")
    mm = re.search(r"netflix\.com/(?:[a-z-]+/)?title/(\d+)", d.get("homepage") or "")
    nid = IDS.get(r.name) or (mm.group(1) if mm else None)
    if nid is None:
        return "no id"
    for loc in ["", "in/", "br-en/", "mx-en/", "pl-en/", "kr-en/", "ng/", "pk/", "gb/", "de-en/", "za/", "ae-en/", "jp-en/", "th-en/", "fr-en/", "au/", "ph/", "ca/", "mv/", "ie/", "sg/", "mq-en/"]:
        try:
            q = requests.get(f"https://www.netflix.com/{loc}title/{nid}", headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"}, timeout=20)
        except requests.RequestException:
            continue
        t = re.search(r"<title[^>]*>(.*?)</title>", q.text, re.S)
        t = html.unescape(t.group(1)) if t else ""
        if q.status_code == 200 and any(k and k in key(t) for k in {key(r.name), key(r.original_name), key(r.name.replace("Chhota", "Chota"))}):
            return f"official page ({loc or 'default'}): {t[:60]}"
    return "page not found"


need = Z[Z.rep_title.isna()]
with ThreadPoolExecutor(4) as ex:
    pg = dict(zip(need.tmdb_id, ex.map(page, need.itertuples())))
def evid(r):
    if r.rep_title:
        return "confirmed", f"report dated: {r.rep_title[:60]} {r.rep_date.date()}"
    p = pg[r.tmdb_id]
    if p.startswith("official") and r.name in CONFLICT:
        return "unclassified", f"date conflict ({CONFLICT[r.name]}); " + p
    if p.startswith("official"):
        return "confirmed", p
    return "unclassified", ("report undated; " if r.undated_only else "") + p
ev = [evid(r) for r in Z.itertuples()]
T = Z[["tmdb_id", "name", "lang", "release"]].assign(status=[x[0] for x in ev], evidence=[x[1] for x in ev])
# does any same-name chart label exist in ANY week (2021-07..2026-02-22), any season?
anykey = {}
for st, se in zip(m.lab.show_title, m.lab.season_title):
    for k in {key(st), key(m.base(st)), key(m.base(se)), key(se)}:
        anykey.setdefault(k, se)
pos_of = {t: n for n, t in enumerate(m.L.tmdb_id)}
T["label_any_week"] = [next((anykey[k] for k in sorted(m.akeys[pos_of[t]]) if k in anykey), "") for t in T.tmdb_id]
T.to_csv("results/stage1_uncharted_evidence.csv", index=False, encoding="utf-8-sig")
S.drop(columns=["film_row"]).to_parquet("data/processed/sample_b.parquet")
ent.to_parquet("data/processed/entries_b.parquet")
c = T.status.value_counts().to_dict()
po = T.evidence.str.startswith("official") & T.status.eq("confirmed")
assert (S.s1_air.fillna("") != "").all()
out = dict(page_only=int(po.sum()), page_only_label_any_week=int((po & T.label_any_week.ne("")).sum()), report_dated=int(T.evidence.str.startswith("report dated").sum()), n=int((S.release >= "2022").sum()), uncharted=len(Z), status=c, strict_share=round(c.get("confirmed", 0) / len(Z), 4),
           entries=int(len(ent[ent.tmdb_id.isin(S[S.release >= "2022"].tmdb_id)])))
res = json.load(open("results/results.json", encoding="utf-8"))
res["stage1_plan_b_clean"] = out
json.dump(res, open("results/results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(out); print(T[T.label_any_week.ne("")][["name", "status", "label_any_week", "evidence"]].to_string())
print(T[T.status.eq("unclassified")][["name", "evidence"]].to_string())
