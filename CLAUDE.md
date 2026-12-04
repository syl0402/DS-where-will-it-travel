# CLAUDE.md — Where Will It Travel?

Read this, `docs/STATUS.md`, `docs/HANDOFF.md`, `docs/project_plan.md` and `docs/course_guidelines.md` before any work. `project_plan.md` is the reference when documents differ.
The user and teammates are Korean undergraduates. **Reply in Korean**; code, comments, file names in English; docs in Korean; slides and final figures in English at the end.

## 1. Scope
- Team project for 데이터사이언스입문 (Data Science for E-Business). Deliverable: **slides only**, 15–20 min, 12–14 slides.
- Aim: suggest the overseas markets to review first for a new Netflix original. Not genre coefficients, revenue, audience size or marketing effect.
- Standalone in deliverables: no earlier project is named and none of its numbers is used. Recompute every number here. Do disclose that the data were explored before this design.
- Read-only: `born-local`, `beyond-borders`, `how-local`, `kdrama-netflix` under `c:\Users\abovq\projects`.
- Say "trained and selected on 2022–23, evaluated on 2024–25". Never "unseen" or "independent test". Do not use 2026 outcomes as an evaluation.
- After the user approves `docs/project_plan.md` it is frozen. No new questions, models, metrics or features; weak or null results are reported as they are. Exceptions: leakage or code errors, or explicit user approval; log date, reason and whether results were seen.

## 2. Working rules
1. Check leakage, selection bias, sample size and class balance before coding. Say plainly when something is wrong.
2. Explain problem / why this / alternatives / limits in plain Korean in `docs/method_rationale.md`. Never invent a reason before the result exists.
3. Judge as a Netflix content or marketing analyst: which decision changes, when is it known, what would a practitioner object to?
4. Core only: "will this be on a slide?" Do not reopen planning; unclear details get the simplest choice, logged in `decision_log.md` before results.
5. **Stage end report:** roadmap (✅ ▶ ⬜) with a one-line 🟢/🟡/🔴, results, self-check table (clean re-run; numbers agree across outputs/results.json/docs; no leakage; no overclaiming; continuity; counter-evidence), a short insight section (key findings with numbers; what they mean; business implication; link to the next step and the research question; surprising results or title/market cases; what to stress and show in the talk; never forced or overstated, also appended to `insights_log.md`), self-evaluation 목적 적합성, 방법 선택, 실행 정확성, 해석, 산출물, 연결 (5 each, /30), then a Codex prompt from `docs/review_prompt.md`.
6. One external review per stage plus at most one check of fixes. Judge item by item (accept / partial / reject with evidence). Must-fix = leakage, selection bias, code or number error, analysis not matching the question, false claim. Others are optional (max 5).
7. Before any model: confirm `docs/omitted_variables.md` (the professor weighs this heavily).
8. Keep `STATUS.md`, `decision_log.md`, `data_dictionary.md`, `insights_log.md` and `results/results.json` current. Final numbers come only from results.json.
9. Commit or push only when asked. Never open or print `.env`.

## 3. Analysis and code
- Say "associated with", never "effect" or "cause". Intervals and practical size first. The independent unit is the **title**, not the title × market row.
- **Leakage:** history, comparables and their rates use only titles with `closed <= first day of the target's release quarter` (`wt_core.history`), for training rows too. A title's rows never split across sets. Never use votes, popularity, ranks, hours, `n_countries`, `charted`, or number of tags or translations.
- **Title-level variables cannot change the market order within a title in an additive logit.** Never present them as improving the ranking.
- Embeddings are computed once, saved with model name and version, and never fine-tuned. No random row split anywhere (no `early_stopping=True` in MLP).
- `wt_core.load("2023-12-31")` until the final evaluation. 2024–25 is scored once, after models and choices are written to results.json; the script refuses to overwrite. Re-run only for a logged error fix, reported before and after.
- Windows, python.org 3.12 in `.venv` (do not recreate with `uv venv`; Smart App Control). Run `.venv/Scripts/python -u -X utf8 scripts/x.py` from the project root. DLL load error from app control: retry up to 3 times. Over 2 minutes: background with progress. `n_jobs=8`.

## 4. Visualization
- One message per chart; the title states the actual result; shared style in `scripts/viz_style.py`; show uncertainty; readable from the back row.
- Analysis → `figures/analysis`, slides → `figures/final` (PNG+SVG), numbers → `figures/data`. Describe each final figure in `figures/README.md`. Required: one model-explanation figure (one title's market order from M0 to M3).
