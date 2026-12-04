# 데이터와 변수
| 파일 | 내용 |
|---|---|
| data/processed/titles.parquet | 1,274편(장르 결측 포함). lang, origin, genres, s1_episodes, release(보고서 공개일 → TMDB 시즌 1), w1(공개 주 일요일), rep_glob. **n_countries, charted, undated_only는 결과 관련 열이라 wt_core가 뺌** |
| data/processed/entries.parquet | 8주 안에 Top 10에 든 작품×국가 |
| data/processed/tmdb_details.parquet | overview(영어 줄거리) 등 |
| data/interim/netflix_tv_country.parquet | 국가별 주간 TV Top 10 (2021-07-04~2026-11-22) |
| data/raw/engagement | 시청 보고서 2023–25. 제공 여부 확인용 |

| 파생 | 뜻 |
|---|---|
| closed | 8주차 일요일 + 7일. 이때부터 이력으로 사용 |
| qs | 공개 분기 첫날 = 의사결정 시점 |
| O | 해외 칸(제작국 제외) |
| glob | 전 세계 제공 Yes / No / NA. 표본 조건에만 |

## 품질 (2022–25년, 장르 있는 1,118편)
| 변수 | 상태 |
|---|---|
| 원어·제작국·장르·회차 | 빈값 0. 원어 31개 중 16개가 10편 미만. 공동 제작 25편 |
| 줄거리 | 빈값 5, 중앙값 24단어, 20단어 미만 79 |
| 러닝타임 | 787편 빈값 → 제외 |
| 제작사 / 창작자 | 135 / 521편 빈값 → 제외 |
| 키워드 | 미수집. 공개 뒤 추가될 수 있어 쓰지 않음 |

미진입 157편(장르 결측 포함 1,125편 기준) 중 143편은 존재 확인, 14편은 0으로 둠.

포스터 경로는 아직 저장하지 않음(4단계에서 사례 작품만). TMDB `type`은 공개 뒤 바뀔 수 있어 쓰지 않음.

## 줄거리 임베딩 (1단계)
data/processed/embeddings.parquet: tmdb_id, text_sha256, e0~e383 (정규화, 2021 하반기~2025년 1,267편, 빈 줄거리 7편은 NaN). 모델·revision·버전은 embeddings_meta.json과 results.json의 embedding. 잘린 줄거리 0편, 같은 줄거리 1쌍(Elite 단편 2편, 2021년). 다시 계산하지 않음(scripts/s1_embed.py가 덮어쓰기 거부).

data/processed/posters.parquet: TMDB 포스터 경로(표시용). models.joblib: 재학습한 모형(main 502편, sens 541편), 해시는 results.json의 rq2_selection.
