# 현재 상태 (여기부터 읽기)
- 2026-12-04: 1~4단계 완료. **2024–25년을 1회 채점했고 재채점은 막혀 있음. 채택 규칙 M2**

| 단계 | 상태 |
|---|---|
| 0 준비 | ✅ |
| 기획안 승인·고정 | ✅ |
| 1 임베딩·EDA (외부 검토 25/30, 수정 반영) | ✅ |
| 2 RQ1 (외부 검토 27/30, 수정 반영) | ✅ |
| 3 모형 (외부 검토 28/30, 수정 반영) | ✅ |
| 4 평가 (외부 검토 28/30, 수정 반영) | ✅ |
| 5 발표 | ▶ |

## 점검 결과 (2026-12-04, 2024–25년 진입 결과는 열지 않음)
- s0_check OK. 재활용 자료 3개는 원본과 해시 일치. 2023년까지 진입 기록은 모두 8주 창 안, 중복 없음
- 93개국 지역 표 빠짐 없음. 주 언어 표에 몰디브(MV)만 없음(같은 주 언어 = 0)
- 포스터 경로 1,147/1,149편. sentence-transformers 5.7.0 설치 완료, 기존 패키지 버전 변화 없음

## 시각화 작업 상태 (Codex는 🟢만 작업)
✅ 10·11·14장 수정 (2026-12-04, Codex 제작, Claude 검토·한국어판·PDF 재생성 완료): 모델별 판단(M0 미채택 / M1 대안 / M2 기본 / M3·M3a·ANN 보류), 11장 복잡도 계단, 14장 권고 띠·시사점·한계. 문구는 ../team_guide/slide_copy.md 10·11·14행.
✅ 최종 그림 1~14장(12a·12b)과 부록 A1~A4, figures/final (2026-12-04 검토 완료)
✅ 슬라이드 PDF 조립: slides/where_will_it_travel.pdf (19쪽 = 본편 15 + 부록 4, 16:9, 무손실, scripts/s6_pdf.py). 대본은 PDF에 없고 ../team_guide/slide_copy.md에 있음
✅ 한국어판 PDF: slides/where_will_it_travel_ko.pdf (같은 19쪽, figures/final_ko, scripts/viz/ko_slides.py). 영어 그림을 고치면 ko_slides.py → s6_pdf.py --ko 순서로 다시 만듦
✅ 팀원용 종합 분석 보고서 (2026-12-04): report/where_will_it_travel_team_report.pdf + .docx (A4 세로, 한국어). 만드는 법: report/make_figures.py → report/build_report.py → report/to_pdf.ps1(Word로 목차 갱신·PDF). 새 분석 없음, 숫자는 results.json·figures/data
✅ 팀원용 보고서 간결판 (2026-12-04): report/where_will_it_travel_team_brief.pdf + .docx (15쪽, 1쪽 핵심 요약). 만드는 법: report/make_figures.py → report/make_brief_figures.py → report/build_brief.py → report/to_pdf.ps1 -Name where_will_it_travel_team_brief → report/verify.py where_will_it_travel_team_brief. 기존 27쪽은 상세판으로 보존
✅ 5단계 최종 검토 (2026-12-04): scripts/s7_final_check.py로 슬라이드(영·한 SVG 글자)·대본·가이드·보고서 숫자와 표현 대조. 꼭 고칠 것 없음. 배정 시간 18:35는 기획안 기준 '18분 이내'보다 35초 김(수업 기준 15–20분은 충족)
⬜ 5단계 외부 검토(Codex) → 항목별 판단·반영
— 리허설 시간 측정: 사용자 판단으로 이 작업 범위에서 제외 (발표 담당자 몫)

## 발표 메시지
../team_guide/presentation_guide.md (장별 메시지, 하지 않는 말, 사례 말하는 법)

## 사용자 결정 대기
발표일

| 무엇 | 어디 |
|---|---|
| 규칙 / Codex 범위 | ../CLAUDE.md / ../AGENTS.md |
| 인수인계 / 기획안 | HANDOFF.md / project_plan.md |
| 결정 / 방법 이유 / 메모 | decision_log.md / method_rationale.md / insights_log.md |
| 데이터 / 누락 변수 / 선행연구 | data_dictionary.md / omitted_variables.md / literature.md |
| 수업 | course_guidelines.md, course_topics.md |
| 코드 | ../scripts/wt_core.py, s0_check.py |
