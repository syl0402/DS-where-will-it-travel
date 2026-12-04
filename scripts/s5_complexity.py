"""Slide 11: number of fitted parameters next to saved hits. Counts the frozen models; nothing is fitted or scored."""
import hashlib
import json

import joblib
import pandas as pd

import viz_style as v
import wt_core as w

p = w.ROOT / "results/results.json"
R = json.loads(p.read_text(encoding="utf-8"))
mp = w.ROOT / "data/processed/models.joblib"
assert hashlib.sha256(mp.read_bytes()).hexdigest() == R["rq2_selection"]["models_sha256"]
ms = joblib.load(mp)["main"]
E = {x["model"]: x for x in R["rq2_eval"]["metrics"]}
rows = [dict(model="M0", inputs=1, parameters=0)]
for m in ("M1", "M2", "M3"):
    rows.append(dict(model=m, inputs=len(ms[m].cols), parameters=int(ms[m].m.coef_.size + ms[m].m.intercept_.size)))
a = ms["ANN"].ms[0]
rows.append(dict(model="ANN", inputs=len(ms["ANN"].cols), parameters=int(sum(x.size for x in a.coefs_) + sum(x.size for x in a.intercepts_))))
D = pd.DataFrame(rows)
D["networks_averaged"] = [1, 1, 1, 1, len(ms["ANN"].ms)]
D["parameters_total"] = D.parameters * D.networks_averaged      # parameters = one fitted model
D["hits_per_10"] = [E[m]["p10"] * 10 for m in D.model]
D["ci_lo"], D["ci_hi"] = [E[m]["ci_lo"] * 10 for m in D.model], [E[m]["ci_hi"] * 10 for m in D.model]
D.to_csv(v.DATA / "model_complexity.csv", index=False, encoding="utf-8-sig")
R["model_complexity"] = D[["model", "inputs", "parameters", "networks_averaged", "parameters_total"]].to_dict("records")
p.write_text(json.dumps(R, indent=1, ensure_ascii=False), encoding="utf-8")
print(D.round(2).to_string())
