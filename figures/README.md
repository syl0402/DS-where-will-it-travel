# 그림 설명과 Codex 시각화 지침
각 그림: 스크립트, n, 한 줄 결론, 해석 2~3문장

## Codex 지침
- **담당자의 여섯 질문(Q1~Q6)이 이야기의 축이다**(team_guide/presentation_guide.md). 모든 장 위쪽에 같은 모양의 작은 질문 띠를 두고, 제목은 기법 이름이 아니라 담당자의 질문이나 답으로 쓴다. 화면 문구는 team_guide/slide_copy.md(최신). 모델에는 쉬운 이름을 붙인다: M0 Base list, M1 + Language & country, M2 + Genre, M3 + Comparables
- 이야기 순서와 장별 그림은 docs/project_plan.md 9절. 장 번호와 문구가 다르면 slide_copy.md가 우선. **발표를 이끄는 작품은 폭싹 속았수다(When Life Gives You Tangerines, lead_*.csv)**: 1장(결과 숨김) → 8장(인도네시아 한 칸) → 9장(순위 변화, 적중 숨김) → 12장 카드(결과 공개) → 14장. 규칙으로 고른 3편(case_*.csv)과 EDA·RQ1 사례는 바꾸지 않으며 13장 비교 그림과 부록에서 쓴다. 12장은 간결한 두 상태(12a 결과 숨김, 12b 공개)이고 9-2절의 모든 구역을 담은 전체 카드는 부록. 12b에는 "Chosen for familiarity; an illustration, not evidence"를 적는다
- 카드: 9-2절의 구역을 모두 넣는다. 확률·신뢰도 표시 금지, 순위로 표시. 유사도는 "얼마나 닮았나"로만 쓴다
- RQ2 그림은 "10곳 중 몇 곳"으로 쓰고 무작위와 상한을 함께 그린다. 시장 10칸 도식 포함
- 포스터는 TMDB 출처를 적고, 없으면 제목 상자로 대신한다
- 카드마다 사례 선정 기준과 표시 순위 기준을 따로 적고, 이력값은 참고 정보로만 표시한다
- 히트맵: 동아시아의 한국어·영어 칸에 시선을 모으고 편수와 구간을 화면에 표시. 대조 사례: 두 작품 이름, 81곳·1곳, 공통 시장 싱가포르를 직접 표시
- 장별 메시지와 문구는 team_guide/presentation_guide.md를 따른다. 카드 장에는 전체 적중 분포와 평균을 함께 싣고, Heweliusz를 실패(fail)라고 쓰지 않는다(case CSV의 role 'weak'는 내부 이름. 화면에는 '25% position'). RQ3는 작게
- 수업 개념은 team_guide/presentation_guide.md의 문장으로 녹인다. **개념 설명용 장이나 표를 추가하지 않는다.** 14장 유지, 작은 개념 꼬리표는 장당 최대 1개(선택)이고 강조 5개(Feature Engineering, Classification, Model Evaluation, Model Complexity, Business Application) 위주
- 11장: model_complexity.csv로 같은 입력의 **M3(계수 12개)와 ANN(신경망당 209개 × 5개 평균 = 1,045개)**을 먼저 비교한다. M0는 '적합한 모형 계수 0개'(이력 계산은 필요). 가로축은 순서형이며 막대 높이만으로 우열을 말하지 않는다. 정확한 비교는 rq2_diffs의 짝지은 구간
- HTML은 선택이며 같은 3편만, 오프라인 단일 파일

- 13장은 카드 두 장이 아니라 **한 장짜리 비교 그림**(case_compare.csv): 규칙으로 고른 세 작품의 M0 → M2 적중을 점과 선으로, 포스터와 25/50/75% position, 가능한 최대 10. Tangerines는 다른 모양(familiar lead)으로 구분하고 121편·10~60곳 조건을 작은 글로 적는다
- 14장: 1장의 질문 4개와 답을 같은 순서로 두고 4단계 활용 순서 도식을 함께
- 8장은 Tangerines–인도네시아 한 칸을 단계별로(lead_evidence, lead_ranks). 유사작 72%는 M3 참고값. 높은 값이 순위의 원인이라고 쓰지 않는다
- 시장은 market_names.csv의 이름으로 쓴다. CSV는 `keep_default_na=False`로 읽는다

## Claude가 준비한 자료 (figures/data, 완료)
| 파일 | 주요 열 | 장 |
|---|---|---|
| eda_language_region | language, region, n_titles, rate | 4 |
| eda_entry_counts / eda_contrast_pair | 시장 수 구간, n / 두 작품, 시장, 진입 | 5 |
| rq1_poster_case | 대상, 방식(G, G+T), 순위, 제목, 장르, 줄거리, 포스터, 시장 | 6 |
| rq1_groups | 묶음, n, 제외 편수, 방식, 차이, 구간 | 7 |
| **lead_titles / lead_ranks / lead_evidence / lead_comparables** | 발표를 이끄는 작품. case_*와 같은 형식(scripts/s5_lead.py) | 1, 12 / 8, 9, 12 / 8, 12 / 12 |
| case_compare | 작품, 선정 방법, 포스터, 진입 수, 적중 M0·M2 | 13 |
| case_titles | 역할(50/75/25), tmdb_id, 제목, 언어, 장르, 줄거리, 포스터, P@10, 상한 | 13, 부록 |
| case_ranks | 작품, 시장, 지역, M0~M3 순위, 실제 진입 | 부록 |
| case_comparables / case_evidence | 유사작 3편, L·G·T, 시장별 진입 / 시장별 이력 값, 채택 규칙 사용 여부 | 부록 |
| rq2_metrics / rq2_diffs | 모형, P@10, 구간, 무작위, 상한 / 비교, 차이, 구간, n | 10, 11 |
| model_complexity / rq2_hits_distribution | 모형, 입력 수, 추정한 값의 수, 적중, 구간 / 적중 수별 편수 | 11, 12 |
| market_names / sample_timeline | 시장 코드, 이름, 지역 / 집합, 기간, 편수 | 8~13 / 3 |
| rq3_groups | 구분, 집단, n, 비교, 차이, 구간 | 11 |

## 분석 그림
스크립트는 모두 scripts/s1_eda.py, n=502편(2022–23년), 숫자는 figures/data의 같은 이름 CSV.

| 그림 | 결론 | 해석 |
|---|---|---|
| eda_1_language_region | 한국 작품은 동아시아 칸의 71%(95% 구간 58~83%)에, 영어 작품은 13%(10~16%)에 진입 | 언어에 따라 진입 지역이 다르다. 그래서 언어·제작국 이력을 기준선에 넣는다. 10~20편인 언어는 구간이 넓고, 독일어 10편의 높은 값은 조심한다. 진입률은 인기와 배급이 섞인 값이고, 0%는 관측된 진입이 없다는 뜻이며 구간 0–0%도 불가능을 뜻하지 않는다 |
| eda_2_entry_counts | 53%가 10곳 미만에 진입 | 10곳을 추천하면 다 맞힐 수 없는 작품이 절반을 넘는다. 학습 기간의 P@10 상한 0.574, 무작위 0.241 |
| eda_3_contrast_pair | 같은 언어와 장르(Reality)인데 81곳과 1곳 | 도입 사례로만 쓰고 RQ1의 증거로 쓰지 않는다. 슬라이드 제목: Same Language, Same Genre, Very Different Global Reach. 규칙으로 고른 극단 사례. 진입 **범위**의 차이이며 시장 취향이 다르다는 증거가 아니다(Siren의 싱가포르에 Physical도 진입). 선택 쌍을 포함한 적격 121쌍 전체의 상관 중앙값은 0.42 |

| 그림 (scripts/s2_rq1.py) | 결론 | 해석 |
|---|---|---|
| rq1_groups (n=234편) | 내용이 가까운 5편과의 진입 패턴 상관 0.31, 나머지 0.18, 차이 +0.13(기술적 구간 0.11~0.15) | 6개 묶음 모두 양(+)이지만 영국(+0.02)과 스페인(+0.03)은 작고 구간에 0이 있다. 줄거리를 더한 차이는 미국·일본·인도·영국에서 크고 한국·스페인에서는 G만 쓴 값보다 크지 않다. 예측 성과가 아니다 |

| 그림 (scripts/s4_fig.py, n=453편) | 결론 | 해석 |
|---|---|---|
| rq2_hits | 10곳 중 무작위 3.69, M0 4.45, M1 6.13, **M2 6.19(채택)**, M3 6.23, M3a 6.24, ANN 6.25, 상한 7.17 | M1 이후의 막대는 거의 같다. 막대의 구간이 겹치는 것으로 차이를 판단하지 말고 rq2_diffs의 짝지은 구간을 본다 |
| rq2_hits_distribution (scripts/s5_hits.py) | M2 적중 평균 6.2, 중앙값 8, 10곳 모두 197편(43%), 0곳 90편(이 중 74편은 해외 미진입) | 분포가 양 끝에 몰림. 세 사례(8, 10, 10)는 모두 평균보다 높다. 상한에 도달한 작품 308편에는 해외 미진입 74편이 들어 있다 |
| rq2_diffs | 주 비교 M3−M2 +0.4%p [0.0, 0.9] | 하한이 정확히 0이라 규칙상 "추가 가치를 확인하지 못함". 1%p 미만이라 하한과 관계없이 규칙은 M2. 두 칸의 축 눈금이 다르다 |
| case_lead_ranks | Cashero의 상위 10곳 중 바뀐 시장은 10→1→0곳, 순서는 움직임(태국 6위→1위) | 부록(Cashero). 발표 9장의 필수 모형 설명 그림은 lead_ranks로 그린다(바뀐 시장 10→1→0, **적중은 숨기고 12장에서 공개**) |
| rq3_groups | M2−M0은 네 집단 모두 양(+) | 집단 간 차이는 검정하지 않음. '멂' 104편 중 103편이 미국 영어가 아님 |

규칙 사례: 50% 위치 Cashero(한국), 잘 맞은 예 The Royals(인도), 덜 맞은 예 Heweliusz(폴란드). **대표와 잘 맞은 예가 모두 10/10**이라 13장에서 동점이 많았다고 밝힌다. 사례 선정 기준 M2, 표시 순위 기준 M2, M3는 참고. 121편 중 선정. 포스터 figures/posters/{tmdb_id}.jpg (TMDB 출처 표기).

부록 ann_curve (scripts/s3_fig.py): 선택된 ANN의 학습 손실은 30 epoch까지 줄지만 검증 손실은 0.49 부근에서 평평해진다(최저 24 epoch 0.487, 30 epoch 0.490). 손실이 뚜렷하게 다시 오르지는 않는다. 두 곡선의 간격에는 연도별 진입률 차이(2022년 20.8%, 2023년 28.9%)도 섞여 있어 전부 과적합이라 읽지 않는다. 숫자는 figures/data/ann_curves.csv.

RQ1 포스터 사례: Celebrity (rq1_poster_case.csv, 규칙으로 선정). 같은 기간 작품의 사후 비교(Mask Girl은 Celebrity보다 늦게 공개)라고 표시하고, Mask Girl의 5위→1위를 강조. 슬라이드 7: 표본 흐름 502→327→234편, 전체 행에 +0.13 [0.11, 0.15]. poster_path는 TMDB 경로, 이미지는 posters/에 내려받는다(4단계). G 상위 3: Somebody, Daily Dose of Sunshine, Doona! / G+T 상위 3: Mask Girl, Doona!, Remarriage & Desires.

## 한국어판 (figures/final_ko)
- 팀 리허설·공유용 복사본. 파일 이름과 순서는 figures/final과 같고, 화면 문구만 한국어다.
- 만드는 법: `scripts/viz/ko_slides.py`가 영어 그림 코드(lead/model/story_slides)를 그대로 실행하면서 그려지는 문구를 `scripts/viz/ko_text.py` 번역표로 바꾼다. 번역되지 않은 영어가 남으면 실패한다. 이어서 `scripts/s6_pdf.py --ko`.
- 숫자는 영어판과 같은 자료에서 읽는다. 영어 그림을 고치면 한국어판도 다시 만든다. 새 문구를 넣으면 ko_text.py에도 추가한다.

## 최종 그림

| 장 | 파일 (PNG + SVG) | 원본 | 메시지 |
|---|---|---|---|
| 1 | `r_01_tangerines_prerelease` | `lead_titles`의 작품 메타데이터, TMDB 포스터, `team_guide/slide_copy.md` | 공개 전 상황을 가정하고 담당자의 질문 네 개를 순서대로 제시한다. 작품의 진입과 적중은 공개하지 않는다. |
| 2 | `r_02_review_scope` | `market_names`, `lead_titles`, `slide_copy.md` | 93개 후보에서 처음 검토할 10곳으로 문제를 좁힌다. |
| 3 | `r_03_sample_timeline` | `sample_timeline`, `lead_titles` | 검증용 학습·검증과 최종 학습의 구성을 구분하고 결정일을 표시한다. |
| 4 | `r_04_language_region_heatmap` | `eda_language_region` | 동아시아·동남아시아의 한국어와 영어 작품 진입률 및 구간을 강조한다. |
| 5 | `r_05_reach_contrast` | `eda_contrast_pair`, `eda_entry_counts`, `market_names`, `results.json`, TMDB 포스터 | 극단 사례 두 작품의 진입 범위 차이와 공통 시장을 제시한다. |
| 6 | `r_06_synopsis_comparison` | `rq1_poster_case`, TMDB 포스터 | Celebrity의 장르 기준과 장르·줄거리 기준 상위 작품을 대조한다. |
| 7 | `r_07_rq1_association` | `rq1_groups`, `sample_timeline` | 묶음별 상관 차이와 기술적 구간 및 표본 흐름을 표시한다. |
| 8 | `r_08_tangerines_indonesia` | `lead_evidence`, `lead_ranks`, `market_names` | 인도네시아 순위 86→3→1과 그때 사용한 이력 정보를 단계별로 읽는다. 유사작 이력은 참고이며 실제 진입은 공개하지 않는다. |
| 9 | `r_09_tangerines_rank_changes` | `lead_ranks`, `market_names` | 상위 10곳 목록에서 바뀐 시장 수는 10→1→0이다. 선은 목록에 남은 시장의 순위 이동을 나타낸다. |
| 10 | `r_10_hits_per_ten` | `rq2_metrics`, `rq2_diffs`, `results.json` | 평가 작품 453편의 Precision@10: M2 61.9% vs 기본 목록 M0 44.5%(M2−M0 +17.4%p, p < 0.001, 구간 [15.1, 19.8]). M1 61.3%도 함께 표시. 유사작 검증의 사전 규칙(이 장에서만 설명): M3−M2 +0.4%p, p = 0.066으로 기준 미충족 → 유사작의 추가 가치 확인 못함. |
| 11 | `r_11_paired_model_complexity` | `model_complexity`, `rq2_metrics`, `rq2_diffs`, `rq3_groups`, `results.json` | 모델 종합 판단표: 더한 정보, Precision@10, 앞 단계 대비 개선, p값 [95% 구간], 1%p 이상 여부, 추정 파라미터, 제안. M0→M1 +16.9%p(p < 0.001)만 두 기준을 넘고 이후 단계는 모두 1%p 미만·유의하지 않음 → M1 우선 도입, M2 확장 대안, M3·ANN 보류, M3a(사후 탐색) 향후 검증 후보. 다중비교 보정 없음, 경제적 최적성 아님. |
| 12a | `r_12a_tangerines_card` | `lead_titles`, `lead_ranks`, `lead_comparables`, `market_names`, TMDB 포스터 | M2 검토 목록과 참고 작품을 소개한다. 작품의 진입과 적중은 공개하지 않는다. |
| 12b | `r_12b_tangerines_reveal` | 12a 원본 및 `rq2_hits_distribution`, `results.json` | 같은 위치에서 M0 1/10, M2 10/10을 공개한다. 친숙함으로 고른 사례임을 밝히고 전체 453편의 적중 분포를 병기한다. |
| 13 | `r_13_rule_selected_cases` | `case_compare`, `case_titles`, `lead_titles`, `results.json`, TMDB 포스터 | 규칙 선정 세 작품의 M0→M2 적중을 비교하고 친숙한 대표작은 다른 표식으로 구분한다. |
| 14 | `r_14_review_workflow` | `lead_ranks`, `lead_comparables`, `market_names`, `slide_copy.md` | 네 질문의 답(사전 규칙 M2 목록, 이 작품은 M1도 10/10)과 활용 순서에 실무 우선 M1·확장 대안 M2·추가 복잡도 보류를 연결한다. 제공 여부·홍보 미관측과 평가 기간에 판정 규칙을 적용한 한계를 명시한다. |
| A1 | `r_A1_tangerines_full_card` | 12b 원본 및 `lead_evidence` | 상세 이력과 참고 작품 정보를 보여 준다. M2가 쓰는 이력값과 M3 순위·유사작 이력 참고값을 구분한다. |
| A2 | `r_A2_cashero_full_card` | `case_titles`, `case_ranks`, `case_evidence`, `case_comparables`, `market_names`, `rq2_hits_distribution`, `results.json`, TMDB 포스터 | 121편 중 50% 위치 작품의 상세 카드. |
| A3 | `r_A3_the_royals_full_card` | A2와 같은 원본 | 121편 중 75% 위치 작품의 상세 카드. |
| A4 | `r_A4_heweliusz_full_card` | A2와 같은 원본 | 121편 중 25% 위치 작품의 상세 카드. |

1장·12장·A1은 `scripts/viz/lead_slides.py`, 8–11장은 `scripts/viz/model_slides.py`, 2–7장·13–14장·A2–A4는 `scripts/viz/story_slides.py`로 생성한다.

보고서 전용 그림 `report/figures/b04_model_tree.png` (report/make_brief_figures.py): 세로형 모형 관계 도식. M0 44.5% → M1 61.3%(+16.9%p, 실무 추천) → M2 61.9%(확장 대안) → M3 62.3% / M3a 62.4%(사후 탐색, 점선) → ANN 62.5%(도입 보류). 간결판 6장과 Project Brief 3쪽에 사용.
