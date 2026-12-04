# AGENTS.md (Codex)
Codex makes final visuals; Claude owns analysis, checks, interpretation and analysis figures. User-facing text in Korean; code, file names and final slide figures in English.

Read first: CLAUDE.md (1, 3, 4) → docs/STATUS.md (시각화 작업 상태) → docs/project_plan.md → team_guide/slide_copy.md (latest slide numbers and wording) → team_guide/presentation_guide.md → figures/README.md → docs/team_guide_rules.md. Work only on 🟢 items.

| May write | Where |
|---|---|
| Final charts, market cards, concept diagrams (PNG+SVG) | figures/final/ (`c_` = made-up numbers, `r_` = real result) |
| HTML guide, phone version | team_guide/ |
| Visual-only code | scripts/viz/ |
| Descriptions | figures/README.md, section "최종 그림" only |

Must not change: data/, results/, figures/data/, figures/analysis/, docs/, scripts/*.py, scripts/data_build/, CLAUDE.md, AGENTS.md. Do not use `viz_style.save_final` (it writes figures/data).
- Never open data/, fit models or run analysis scripts. Plot only numbers in figures/data or results/results.json, read by code and never retyped. If a number is missing or looks wrong, stop and report.
- No new analysis or claim. "Associated with", never "effect". Show intervals and n. Follow team_guide/slide_copy.md and figures/README.md; they override project_plan.md section 9 where they differ. The talk lead is When Life Gives You Tangerines (lead_*.csv); the three rule-selected titles (case_*.csv) stay for slide 13 and the appendix. Never swap any of them. Ranks, not probabilities; similarity is not confidence.
- Never open .env. Do not commit or push unless asked. For review requests: read only.
