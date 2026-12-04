# 새 Claude Code 세션 인수인계 (2026-12-04)
## 시작 순서
1. CLAUDE.md → STATUS.md → 이 문서 → project_plan.md
2. 사용자가 기획안을 승인했는지 확인하고 decision_log에 적는다. 승인 전에는 분석하지 않는다.
3. `.venv/Scripts/python -u -X utf8 scripts/s0_check.py`가 OK인지 확인한다(결과값 미출력).
4. (완료) 임베딩은 data/processed/embeddings.parquet에 저장됨. 이전 메모: sentence-transformers와 torch는 아직 설치하지 않았다(사용자 확인 뒤 설치). 앱 제어 DLL 차단이 계속되면 Colab에서 계산한다(입력은 tmdb_id, overview, 출력은 parquet).

## 확정된 결정 (다시 논의하지 않음)
- 이전 작업과 자료·방법이 겹치는 것은 사용자가 승인했다.
- 강한 기준선 M1·M2, 주 비교 M3−M2, 줄거리 임베딩 유지, ANN 1개(보조), RQ3 보조.
- 유사작의 추가 가치가 작거나 없어도 그대로 보고한다.

## 이미 알고 있는 것 (발표 수치로 쓰지 않음)
- 같은 자료를 쓴 이전 작업에서 나라별 언어·장르 이력은 **나라별 작품 선정**을 개선했고(2024–25년 +5.3%p), 비슷한 나라 정보의 추가 가치는 확인하지 못했다. 2024–25년과 2026년 1~9월 229편은 이미 채점됐다. 이번 질문(작품별 시장 순위, 유사작, 줄거리)은 채점되지 않았다.
- 전체 진입률은 2022년 20%에서 2024년 35%로 달라졌다. 2022–23년 작품의 약 42%가 해외 진입률 5% 미만이라 Precision@10에 상한이 있다.
- 넷플릭스가 2023-06-20에 Top 10 기준을 시청 시간에서 조회수로 바꿨다(이전 메모, 국가별 목록 적용 미확인). 한계로 쓴다.

## 파일 출처
| 여기 | 원본 | 처리 |
|---|---|---|
| data/processed/*, data/interim/* | born-local 같은 경로 | 그대로 |
| data/raw/engagement 2023–25 | beyond-borders | 그대로 (2026 제외) |
| scripts/data_build | born-local | 이력 보존용. 원본 캐시가 없어 재실행되지 않음 |
| scripts/wt_core.py, s0_check.py | born-local bl_core, s0_check | 수정. 작품군을 없애고 원 언어·제작국 유지, 결과 열 제거, 줄거리 결합, 마감 이력 함수 추가 |
| docs/reference_code/s4_features_original.py | beyond-borders | 참고만. **군집은 쓰지 않고, 자국 칸 제외는 새로 구현** |
| viz_style, course_*, review_prompt, team_guide_rules | born-local | 그대로 |

원본이 필요하면 읽기만: beyond-borders/data/raw/tmdb_cache, raw/netflix. 이전 결과·그림·슬라이드·2026 자료는 가져오지 않았다. Git 원격(비공개): https://github.com/syl0402/DS-where-will-it-travel
