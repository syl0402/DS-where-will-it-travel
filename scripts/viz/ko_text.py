"""Korean on-screen text for the Korean slide version (team rehearsal copy).

Keys are the exact English strings the slide scripts draw; numbers come from the
English render, so nothing is retyped here except fixed wording. Unmatched strings
fall through RULES; anything still English is reported by ko_slides.py.
"""
import re


def wrap(text, width):
    """Wrap on spaces by display width (Hangul = 2, other = 1)."""
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and sum(2 if ord(c) > 0x1100 else 1 for c in candidate) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return "\n".join(lines + [line])


MARKETS = {
    "Indonesia": "인도네시아", "Singapore": "싱가포르", "Hong Kong": "홍콩", "Vietnam": "베트남",
    "Malaysia": "말레이시아", "Thailand": "태국", "Philippines": "필리핀", "Taiwan": "대만",
    "Qatar": "카타르", "Saudi Arabia": "사우디아라비아", "Martinique": "마르티니크",
    "New Caledonia": "누벨칼레도니", "Guadeloupe": "과들루프", "Canada": "캐나다", "Malta": "몰타",
    "Slovakia": "슬로바키아", "Réunion": "레위니옹", "United Arab Emirates": "아랍에미리트",
    "Mauritius": "모리셔스", "Hungary": "헝가리", "Japan": "일본", "Bangladesh": "방글라데시",
    "Pakistan": "파키스탄", "Maldives": "몰디브", "Sri Lanka": "스리랑카", "Bahrain": "바레인",
    "Oman": "오만", "Kuwait": "쿠웨이트", "Uruguay": "우루과이", "Ukraine": "우크라이나",
    "Argentina": "아르헨티나", "France": "프랑스", "Czech Republic": "체코", "Germany": "독일",
    "Kenya": "케냐", "Nigeria": "나이지리아", "South Africa": "남아프리카공화국", "Jordan": "요르단",
    "Lebanon": "레바논", "Egypt": "이집트", "Morocco": "모로코", "Poland": "폴란드", "India": "인도",
}
REGION_CODES = {"EAsia": "동·동남아", "SAsia": "남아시아", "MENA": "중동", "Europe": "유럽",
                "NorthAm": "북미", "LatAm": "중남미", "SSA": "아프리카", "Oceania": "오세아니아"}
LANGUAGES = {"Korean": "한국어", "English": "영어", "Spanish": "스페인어", "Japanese": "일본어",
             "Hindi": "힌디어", "Portuguese": "포르투갈어", "Italian": "이탈리아어", "Turkish": "튀르키예어",
             "Polish": "폴란드어", "French": "프랑스어", "German": "독일어",
             "US English": "미국 영어", "UK English": "영국 영어"}
TITLES = {  # Korean titles only where Netflix Korea uses one; script spellings for the rest
    "When Life Gives You Tangerines": "폭싹 속았수다", "Tangerines": "폭싹 속았수다",
    "A Time Called You": "너의 시간 속으로", "Doona!": "이두나!", "Love to Hate You": "연애대전",
    "Cashero": "캐셔로", "The Royals": "더 로열스", "Heweliusz": "헤벨리우시",
    "Song of the Bandits": "도적: 칼의 소리", "Mercy for None": "광장", "Bloodhounds": "사냥개들",
    "Mask Girl": "마스크걸", "Celebrity": "셀러브리티",
}
GENRES = {"Drama": "드라마", "Comedy": "코미디", "Mystery": "미스터리",
          "Action & Adventure": "액션·어드벤처", "Reality": "리얼리티"}
QUESTIONS = {
    "Which markets first?": "어느 시장부터?", "Which past patterns help?": "어떤 과거 패턴이 도움 될까?",
    "Do similar titles help?": "비슷한 작품이 도움 될까?", "Which information works?": "어떤 정보가 쓸모 있을까?",
    "Is more complexity worth it?": "더 복잡하면 나을까?", "How to use the list?": "목록을 어떻게 쓸까?",
}

S_TANGERINES = "제주에서 자란 당찬 소녀와 우직한 소년의 섬 이야기가, 좌절과 기쁨이 이어지는 평생의 이야기로 피어난다."
SYNOPSES = {  # first words of the English overview -> Korean
    "A grieving woman": "연인을 잃고 슬퍼하던 여자가 신비롭게 1998년으로 시간을 거슬러 가, 세상을 떠난 연인과 꼭 닮은 남자를 만난다.",
    "A college student": "평범한 대학생이 은퇴한 K-pop 스타와 한집에 살게 되는 특별한 처지 속에서 학교생활과 일상을 헤쳐 나간다.",
    "For an attorney": "남자에게 지는 건 질색인 변호사와 여자를 믿지 않는 톱배우. 사랑 따위 관심 없던 두 사람이 어쩔 수 없이 연애를 하게 된다.",
    "An ordinary man": "괴력을 물려받은 평범한 남자가 그 힘을 노리는 더 큰 악과 마주한다. 문제는 하나, 힘을 쓸 때마다 지갑의 돈이 줄어든다.",
    "In the lawless land": "무법천지 간도 땅, 거친 도적들이 소중한 터전과 사람들을 지키려 목숨을 걸고 싸운다.",
    "After severing ties": "조직을 떠났던 전직 조폭이 동생의 죽음에 얽힌 진실을 파헤치려 돌아와, 멈추지 않는 복수의 길에 오른다.",
    "Faced with ruthless": "폭력에 굶주린 무자비한 적들에 맞서, 두 젊은 복서가 손잡고 목숨을 걸어 정의와 소중한 사람들을 지킨다.",
    "When charming Prince": "매력적인 왕자 아비라즈가 자수성가한 사업가 소피아를 만나며, 왕실과 스타트업의 세계가 로맨스와 야망 속에 부딪친다.",
    "Short films follow": "뜻밖의 곳에서 사랑을 만나는 젊은이들의 여러 감정을 따라가는 단편 모음.",
    "In the cartel-run": "카르텔이 지배하는 마을 굴라브간즈, 전례 없는 아편 거래가 대도시 경찰과 사랑에 빠진 정비공을 혼란 속으로 끌어들인다.",
    "Chaos collides": "파트파르간즈 지방법원, 별난 직원들이 법 조문과 혼돈 사이에서 정의를 지키려 애쓴다. 물론 이의 제기도 끊이지 않는다.",
    "After a catastrophic": "참혹한 여객선 침몰 사고 뒤, 비번이던 선장이 목숨을 잃은 이들을 위해 진실과 정의를 찾아 나선다.",
    "A rock star": "알코올 중독으로 기억이 온전치 않은 록스타가 사라진 아들을 찾아 거친 수색에 나선다.",
    "When a young man": "친구가 죽은 직후 한 청년이 실종되자, 바르샤바 교외의 부유하고 끈끈한 동네가 서서히 무너지며 비밀과 거짓이 드러난다.",
    "A successful and": "트라우마와 정체 모를 협박범에 시달리는 유명 소설가가 풀지 못한 과거와 마주하려 고향으로 돌아온다.",
    "In Jeju, a spirited": S_TANGERINES,
}

EXACT = {
    # header and slide 1
    "WHERE WILL IT TRAVEL?": "WHERE WILL IT TRAVEL?",
    "Which markets should we look at first for\nWhen Life Gives You Tangerines?": "폭싹 속았수다,\n어느 시장부터 봐야 할까?",
    "Poster: TMDB": "포스터: TMDB", "Posters: TMDB": "포스터: TMDB",
    "Assume it is not released yet.": "아직 공개 전이라고 가정합니다.",
    "In Jeju, a spirited girl and a steadfast boy's island story blossoms into a\nlifelong tale of setbacks and triumphs.":
        "제주에서 자란 당찬 소녀와 우직한 소년의 섬 이야기가,\n좌절과 기쁨이 이어지는 평생의 이야기로 피어난다.",
    "Which markets should we look at first?": "어느 시장을 먼저 볼까?",
    "Are there markets beyond nearby countries?": "가까운 나라 말고도 갈 만한 시장이 있을까?",
    "Which past titles should we refer to?": "어떤 과거 작품을 참고할까?",
    "Which regional team should we contact first?": "어느 지역팀에 먼저 연락할까?",
    # slide 2
    "From 93 markets to 10 to review first": "93개 시장에서 먼저 검토할 10곳으로",
    "Overseas candidate markets": "해외 후보 시장", "Markets to review first": "먼저 검토할 시장",
    "10 is our assumption.": "10곳은 우리가 정한 가정입니다.",
    "What we can use": "쓸 수 있는 것", "Public country Top 10": "공개된 나라별 Top 10",
    "Entry = in a country's Top 10 within 8 weeks of release": "진입 = 공개 후 8주 안에 그 나라 Top 10에 듦",
    "What we cannot measure": "측정할 수 없는 것", "Viewers, revenue or promotion": "시청자 수, 매출, 홍보",
    "The list sets an order to review,\nnot a go/no-go decision.": "목록은 검토 순서를 정할 뿐,\n진출 여부를 결정하지 않습니다.",
    "Industry example: Netflix Technology Blog (2020)": "업계 사례: Netflix Technology Blog (2020)",
    # slide 3
    "Past titles only: what we knew at the decision date": "과거 작품만: 결정일에 알 수 있던 것",
    "History only": "이력으로만 사용", "Validation training": "검증용 학습", "Validation": "검증",
    "Final training": "최종 학습", "Evaluation": "평가", "Titles released 2021H2": "2021년 하반기 공개작",
    "Only titles whose 8-week window closed by the decision date are used.": "결정일까지 8주 관측이 끝난 작품만 씁니다.",
    "Previously explored; not an independent evaluation": "설계 전에 탐색한 적 있는 자료로, 독립적인 평가가 아님",
    # slide 4
    "Where a title travels differs by language": "작품이 가는 곳은 언어에 따라 다르다",
    "Overseas entry rates by title language and market region": "작품 언어 × 시장 지역별 해외 진입 비율",
    "East &\nSE Asia": "동·동남\n아시아", "South\nAsia": "남아시아", "Middle East\n& N. Africa": "중동·\n북아프리카",
    "North\nAmerica": "북미", "Latin\nAmerica": "중남미", "Sub-Saharan\nAfrica": "사하라 이남\n아프리카",
    "Oceania": "오세아니아",
    "Languages with few titles have wide intervals (e.g. German, n=10).": "작품 수가 적은 언어는 구간이 넓습니다(예: 독일어, n=10).",
    # slide 5
    "Same Language, Same Genre, Very Different Global Reach": "같은 언어, 같은 장르, 전혀 다른 해외 도달",
    "Deliberately selected extreme pair · Korean reality titles": "일부러 고른 극단적인 한 쌍 · 한국 리얼리티 예능",
    "Physical: 100": "피지컬: 100", "Siren:\nSurvive the Island": "사이렌:\n불의 섬",
    "Overseas markets entered": "진입한 해외 시장 수",
    "Overseas markets entered (2022–23 titles)": "진입한 해외 시장 수 (2022–23년 작품)",
    # slide 6
    "Which past titles look alike?": "어떤 과거 작품이 닮았을까?",
    "Celebrity · same-period, after the fact": "셀러브리티 · 같은 시기 작품끼리, 사후 비교",
    "Genre only": "장르만", "Genre + synopsis": "장르 + 줄거리",
    "1. Somebody": "1. 썸바디", "2. Daily Dose of\nSunshine": "2. 정신병동에도\n아침이 와요",
    "3. Doona!": "3. 이두나!", "1. Mask Girl": "1. 마스크걸", "2. Doona!": "2. 이두나!",
    "3. Remarriage &\nDesires": "3. 블랙의 신부",
    # slide 7
    "Closer content, more similar markets": "내용이 가까울수록 시장도 닮았다",
    "Correlation difference: closest five minus the rest": "상관 차이: 가장 가까운 5편 − 나머지",
    "Association, not prediction": "예측이 아닌 연관", "Conditional 95% intervals": "조건부 95% 구간",
    # slide 8
    "One market, step by step: Indonesia for Tangerines": "한 시장만 따라가기: 폭싹 속았수다와 인도네시아",
    "Historical entry rates · group rates shrunk toward the market average":
        "과거 진입 비율 · 묶음별 비율은 시장 평균 쪽으로 당겨 보정",
    "Base list": "기본 목록", "Base rate": "기본 비율", "+ Language & country": "+ 언어·제작국",
    "Same language": "같은 언어", "Shared production country": "같은 제작국", "+ Genre": "+ 장르",
    "Genre history": "장르 이력", "+ Comparables": "+ 유사작", "Comparable history": "유사작 이력",
    "Rank compares all 92 overseas markets; no single rate decides it.":
        "순위는 해외 92개 시장 전체와의 비교이며, 비율 하나로 정해지지 않습니다.",
    "Selected inputs shown. M1 also uses region and main language; M2 also episodes.":
        "일부 입력만 표시. M1은 지역·주 언어도, M2는 회차 수도 함께 씁니다.",
    # slide 9
    "How the top 10 changes as information is added": "정보를 더할수록 상위 10곳이 바뀐다",
    # slide 10
    "Precision@10 61.9%, against 44.5% from the base list": "Precision@10 61.9%, 기본 목록은 44.5%",
    "Precision@10 = share of the 10 recommended markets that reached Top 10 · 453 titles": "Precision@10 = 추천 10곳 중 실제 Top 10에 든 비율 · 453편",
    "Best possible is not 100%: many titles entered fewer than 10 overseas markets.": "최대가 100%가 아닌 이유: 해외 10곳 미만에 진입한 작품이 많음",
    "Pre-set check for comparables: M3 only if M3 − M2 has interval > 0 and ≥ 1%p.\nNot met → added value of comparables not confirmed; M2 stays.":
        "유사작 검증의 사전 규칙: M3 − M2의 구간 > 0이고 1%p 이상일 때만 M3.\n충족 못함 → 유사작의 추가 가치 확인 못함, M2 유지.",
    "Model": "모델", "Precision\n@10": "Precision\n@10", "Gain vs\nprevious": "앞 모델\n대비 개선", "p-value\n[95% interval]": "p값\n[95% 구간]",
    "Gain\n≥ 1%p?": "1%p\n이상?", "Estimated\nparameters": "추정\n파라미터", "Suggested use": "제안",
    "Not used": "쓰지 않음", "baseline": "기준", "+ neural network\n   (same inputs as M3)": "+ 신경망\n   (M3와 같은 입력)",
    "Gain: paired difference from the previous step (M3a: from M2). p-value: two-sided paired t-test per title; interval: paired title bootstrap. No correction for multiple comparisons.":
        "개선 = 같은 작품끼리 앞 단계 대비 평균 차이(M3a는 M2 대비). p값: 작품별 짝지은 t-검정(양측), 구간: 작품 부트스트랩. 다중비교 보정 없음.",
    "Significant is not the same as meaningful: M2 → M3a has p < 0.05 but adds only 0.5%p. The pre-set comparables check is on slide 10.":
        "통계적 유의 ≠ 실질적 의미: M2 → M3a는 p < 0.05지만 0.5%p 개선에 그침. 유사작 검증의 사전 규칙은 10장.",
    "Language, country and region history give most of the gain (+16.9%p). Later steps add under 1%p\nwhile needing more information and parameters → start with M1; keep M2 as an extension.":
        "개선의 대부분은 언어·제작국·지역 이력에서 (+16.9%p). 이후 단계는 1%p 미만인데\n정보와 파라미터는 더 필요 → M1부터 도입, M2는 확장 대안.",
    "A post hoc business suggestion weighing Precision@10, gains, p-values, intervals, the 1%p threshold and model size. Costs were not measured: not shown to be cost-optimal.":
        "Precision@10, 개선 폭, p값·구간, 1%p 기준, 모델 크기를 함께 보고 결과 확인 후 도출한 제안. 비용은 재지 않아 경제적 최적은 아님.",
    "Random list": "무작위 목록", "Best possible": "가능한 최대",
    "Not 10: many titles entered fewer than 10 overseas markets.": "최대가 10이 아닌 이유: 해외 10곳 미만에 진입한 작품이 많음",
    "Interval includes 0; the pre-set rule keeps M2.": "구간이 0을 포함하므로 미리 정한 규칙대로 M2를 유지합니다.",
    # slide 11
    "Is more complexity worth it? Not confirmed": "더 복잡하면 나을까? 확인되지 않음",
    "12 fitted coefficients": "추정 계수 12개",
    "5 networks averaged × 209 parameters each": "신경망 5개 평균 × 각 파라미터 209개",
    "ANN − M3 · paired difference in hits per 10 markets": "ANN − M3 · 10곳당 적중 수의 짝지은 차이",
    "No added value confirmed, so we keep the list that is easier to explain.":
        "추가 이득이 확인되지 않아, 설명하기 쉬운 목록을 유지합니다.",
    # slide 12 and cards
    "What the manager receives: the Tangerines card": "담당자가 받는 것: 폭싹 속았수다 카드",
    "Rank": "순위", "Market": "시장", "Region": "지역", "Entry": "진입", "Yes": "O", "No": "X",
    "East & Southeast Asia": "동·동남아시아", "Middle East & N. Africa": "중동·북아프리카",
    "Past titles for reference": "참고할 과거 작품", "What happened after release?": "공개 뒤에는 어떻게 됐을까?",
    "Chosen for familiarity;\nan illustration, not evidence": "친숙해서 고른 작품,\n근거가 아닌 예시",
    "Chosen for familiarity; an illustration, not evidence": "친숙해서 고른 작품, 근거가 아닌 예시",
    "Number of titles": "작품 수", "Hits out of 10": "10곳 중 적중 수",
    "Historical entry rates, shrunk toward the market average": "과거 진입 비율, 시장 평균 쪽으로 당겨 보정",
    "Used by M2": "M2가 사용", "Reference only": "참고만", "Hit": "적중", "Base": "기본", "Lang.": "언어",
    "Origin": "제작국", "Genre": "장르", "Comp.*": "유사작*", "Market / region": "시장 / 지역",
    "* M3 ranks and comparable history are reference only.": "* M3 순위와 유사작 이력은 참고용입니다.",
    "L Language & country · G Genre · T Synopsis": "L 언어·제작국 · G 장르 · T 줄거리",
    "Titles by hits out of 10": "10곳 중 적중 수별 작품 수",
    "Country availability and promotion are unobserved. Top 10 tracks entry; similarity describes resemblance.":
        "나라별 공개 여부와 홍보는 관측하지 못했습니다. Top 10은 진입만 보여 주고, 유사도는 닮은 정도일 뿐입니다.",
    # slide 13
    "Not only the familiar one: three titles picked by rule": "친숙한 작품만이 아니다: 규칙으로 고른 세 작품",
    "Familiar lead, not rule-selected": "친숙해서 고른 대표작, 규칙 선정 아님",
    "●  M0 Base list": "●  M0 기본 목록", "●  M2 Review list": "●  M2 검토 목록",
    # slide 14
    "How to build and use the review list": "검토 목록을 만들고 쓰는 법",
    "Qatar (Middle East) is on the list": "카타르(중동)가 목록에 있음",
    "A Time Called You, Doona!, Love to Hate You (reference only)": "너의 시간 속으로, 이두나!, 연애대전 (참고용)",
    "The Singapore team": "싱가포르 담당 지역팀",
    "Our proposal; not tested.": "우리의 제안이며, 검증하지 않았습니다.",
    "Build the\nM1 list": "M1 목록\n만들기", "Look at\nsimilar titles": "비슷한 작품\n살펴보기",
    "Check availability,\ndubbing and promotion\nwith the team": "지역팀과 함께\n공개 여부, 더빙,\n홍보 확인하기",
    "Record\nand update": "기록하고\n갱신하기",
    "Gives an order, not a go/no-go decision.": "순서를 줄 뿐, 진출 여부를 정하지 않습니다.",
    "Low demand and no availability both appear as 0.": "수요가 낮아도, 공개되지 않아도 똑같이 0으로 나타납니다.",
}
EXACT.update({f"Q{i}  {q}": f"Q{i}  {k}" for i, (q, k) in enumerate(QUESTIONS.items(), 1)})
EXACT.update(MARKETS)
EXACT.update(REGION_CODES)
EXACT.update(TITLES)
EXACT.update(GENRES)

EXACT.update({  # slides 10, 11 and 14 after the model-choice revision
    "Most of the gain comes early; more complexity not confirmed": "개선은 대부분 앞 단계에서, 더 복잡한 모델의 이득은 확인되지 않음",
    "Hits per 10 recommended markets · 453 titles": "추천 10곳당 적중 수 · 453편",
    "Market averages only": "시장 평균만",
    "+ language, country,\nregion history": "+ 언어·제작국·\n지역 이력",
    "+ genre, episodes\n(known before release)": "+ 장르·회차 수\n(공개 전에 아는 정보)",
    "+ comparables\n(synopsis embeddings,\nsimilarity search)": "+ 유사작\n(줄거리 임베딩,\n유사작 탐색)",
    "Same 11 inputs as M3 ·\n5 networks ×\n209 parameters": "M3와 같은 입력 11개 ·\n신경망 5개 ×\n파라미터 209개",
    "Not adopted": "채택 안 함", "Practical start": "실무 우선 도입",
    "Rule pick · extension": "규칙상 채택 · 확장 대안", "On hold": "보류",
    "M1  Practical start": "M1  실무 우선 도입", "M2  Pre-set rule pick": "M2  사전 규칙 채택",
    "· same order for every title": "· 작품 특성과 무관한 순서",
    "M0 order is shared within a quarter, before exclusions and tie-breaking.": "M0 순서는 같은 분기 작품이 공유(시장 제외·동점 처리 전).",
    "Pre-set rule: M3 only if it beats M2; otherwise M2.\nNot significant (interval includes 0) → M2.": "미리 정한 규칙: M3가 M2보다 나을 때만 M3, 아니면 M2.\n유의하지 않음(구간이 0을 포함) → M2.",
    "Same logistic regression, one block of information at a time · paired on the same 453 titles": "같은 로지스틱 회귀에 정보를 한 묶음씩 추가 · 같은 453편끼리 짝지어 비교",
    "Step": "단계", "Information added": "더한 정보", "Mean gain\n(hits per 10)": "평균 개선\n(10곳당)",
    "p-value": "p값", "Significant?\np < 0.05": "통계적 유의?\np < 0.05", "Meaningful?\ngain ≥ 0.1": "실질적 개선?\n0.1곳 이상",
    "Recommendation": "추천",
    "+ language, country,\n   region history": "+ 언어·제작국·\n   지역 이력", "+ genre, episodes": "+ 장르·회차 수",
    "+ comparables\n   (synopsis embeddings)": "+ 유사작\n   (줄거리 임베딩)", "+ neural network\n   (1,045 parameters)": "+ 신경망\n   (파라미터 1,045개)",
    "+ comparables found by\n   language and genre": "+ 언어·장르로\n   찾은 유사작",
    "Start here": "우선 도입", "Extension option": "확장 대안", "Re-test later": "향후 재검증",
    "Post hoc · chosen after the results were seen, so not confirmed": "사후 탐색 · 결과를 본 뒤 고른 비교라 확증 아님",
    "Significant: two-sided paired t-test per title (H0: mean gain = 0), p < 0.05. Meaningful: mean gain of at least 0.1 hits per 10, set before scoring.":
        "통계적 유의: 작품별 짝지은 t-검정, 양측(H0: 평균 개선 = 0), p < 0.05. 실질적 개선: 10곳당 평균 0.1곳 이상(채점 전에 정함).",
    "No correction for multiple comparisons. The 95% intervals agree with every p-value (report). The pre-set comparables rule: slide 10.":
        "다중비교 보정은 하지 않음. 95% 구간 판단도 모든 p값과 같음(보고서). 유사작에 대한 사전 규칙: 10장.",
    "Only M0 → M1 is both significant and meaningful → start with M1; add genre (M2) as an extension.":
        "통계적·실질적으로 모두 의미 있는 단계는 M0 → M1뿐 → M1부터 도입, 장르(M2)는 확장 대안.",
    "A suggestion drawn from these results; costs were not measured, so no model is shown to be cost-optimal.":
        "결과를 보고 도출한 제안이며, 비용은 재지 않아 어느 모델도 경제적 최적이라고 보이지 않음.",
    "Most of the gain is M0 → M1 (+1.69 hits): start with M1.\nM2 reaches 99% of ANN's hits without synopsis embeddings or neural networks.":
        "이득은 대부분 M0 → M1에서 나옴 (+1.69곳): 실무는 M1부터.\nM2는 줄거리 임베딩·신경망 없이 ANN 적중의 99%에 도달.",
    "M2 is not shown to beat M1.": "M2가 M1보다 낫다고 확인하지 못함.",
    "ANN − M2 not tested separately.": "ANN − M2는 따로 검정하지 않음.",
    "M3 without synopsis (M3a) 6.24; M3 − M3a −0.01 [−0.04, +0.03].": "줄거리를 뺀 M3(M3a) 6.24곳, M3 − M3a −0.01 [−0.04, +0.03].",
    "M3: 12 coefficients; ANN: 1,045 parameters in total": "M3 계수 12개, ANN 파라미터 모두 1,045개",
    "Start: M1 list · Extension: M2 (+ genre, episodes) ·\nOn hold: comparables, synopsis embeddings, neural networks (gain not confirmed)":
        "우선 도입: M1 목록 · 확장 대안: M2 (+ 장르·회차) ·\n보류: 유사작, 줄거리 임베딩, 신경망 (이득 확인 안 됨)",
    "Answers above: the M1 list (10 of 10 hit). The M2 list shown earlier starts with Indonesia.":
        "위 답은 M1 목록(10곳 모두 적중). 앞에서 본 M2 목록은 인도네시아가 1위.",
    "Start with language, country and region history; add genre as an extension.": "언어·제작국·지역 이력부터 쓰고, 장르는 확장으로 더한다.",
    "Availability and promotion unobserved; the pre-set rule was applied to evaluation-period results, so performance may be slightly optimistic.":
        "제공 여부와 홍보는 관측하지 못했고, 미리 정한 규칙을 평가 기간 결과로 적용해 성과가 다소 낙관적일 수 있음.",
})

_names = "|".join(sorted(map(re.escape, MARKETS), key=len, reverse=True))
_langs = "|".join(sorted(map(re.escape, LANGUAGES), key=len, reverse=True))
_genres = "|".join(sorted(map(re.escape, GENRES), key=len, reverse=True))
RULES = [  # applied in order to strings without an exact match
    (r"^Titles released (\S+)$", r"\1년 공개작"),
    (r"^Rank (\d+)$", r"\1위"),
    (r"^(\d+) replaced$", r"\1곳 바뀜"),
    (r"^(\d+) episodes$", r"\1부작"),
    (r"^Japan · out$", "일본 · 빠짐"), (r"^Saudi Arabia · in$", "사우디아라비아 · 들어옴"),
    (r"\+ Language & country$", "+ 언어·제작국"), (r"\+ Genre$", "+ 장르"), (r"\+ Comparables$", "+ 유사작"),
    (r"Base list", "기본 목록"), (r"Review list", "검토 목록"), (r"Comparison", "비교용"),
    (r"Logistic regression", "로지스틱 회귀"), (r"Neural networks", "신경망"),
    (r"^Tangerines decision date: ", "폭싹 속았수다 결정일: "),
    (r"^Same (\d+) inputs · (\d+) evaluation titles$", r"같은 입력 \1개 · 평가 작품 \2편"),
    (r"^Average hits per 10 recommended markets · (\d+) titles$", r"추천 10곳당 평균 적중 수 · \1편"),
    (r"^All (\d+) → eligible groups (\d+) → analyzed (\d+)$", r"전체 \1편 → 조건 충족 묶음 \2편 → 분석 \3편"),
    (r"^Overall ", "전체 "),
    (r"^Mask Girl: (\d+)th → (\d+)st$", r"마스크걸: \1위 → \2위"),
    (r"^Shared market: (.+)$", lambda m: f"공통 시장: {MARKETS[m[1]]}"),
    (r"^(\d+%) entered fewer than 10\noverseas markets$", r"\1는 해외 시장\n10곳 미만에 진입"),
    (r"^With vs without synopsis: (\S+) hits; interval includes zero\.$", r"줄거리 유무 차이: \1곳, 구간이 0을 포함"),
    (r"^Both groups: M2 vs M0 · US English (\S+) hits; other titles (\S+)\. No between-group test\.$",
     r"두 묶음의 M2 − M0 ·미국 영어 \1곳, 그 외 \2곳. 묶음 간 차이 검정은 하지 않음"),
    (r"^Selected by rule: (\d+)% position of (\d+) titles$", r"규칙으로 선정: \2편 중 \1% 위치"),
    (r"^(\d+)% position$", r"\1% 위치"),
    (r"^Picked from (\d+) non-US-English titles with posters that entered (\S+) markets; not representative of all (\d+)\.$",
     r"포스터가 있고 \2개 시장에 진입한 미국 영어 외 작품 \1편에서 선정. 전체 \3편을 대표하지 않음"),
    (r"^Markets to review first · (\S+) ranking$", r"먼저 검토할 시장 · \1 순위"),
    (r"^Markets to review first · (\S+)$", r"먼저 검토할 시장 · \1"),
    (r"^Actual hits\s+", "실제 적중  "),
    (r"^Entered (\d+) overseas markets in total$", r"전체로는 해외 \1개 시장에 진입"),
    (r"^(\d+) overseas entries · best possible (\d+)$", r"해외 진입 \1곳 · 가능한 최대 \2"),
    (r"^(\S+) across all (\d+) titles$", r"전체 \2편에서 \1"),
    (r"^Mean (\S+) · Median (\S+)$", r"평균 \1 · 중앙값 \2"),
    (r"^Mean 95% interval\s+", "평균의 95% 구간  "),
    (r"^Of (\d+) titles with zero hits,\n(\d+) entered no overseas market\.$", r"적중 0인 \1편 중 \2편은\n해외 어디에도 진입하지 않음"),
    (r"^(\d+) of (\d+) at zero entered no overseas market\.$", r"적중 0인 \2편 중 \1편은 해외 진입 없음"),
    (r"^Entered all (\d+) listed markets$", r"목록 \1곳 모두 진입"),
    (r"^Entered listed ranks: none$", "진입한 목록 순위: 없음"),
    (r"^Entered listed ranks: ", "진입한 목록 순위: "),
    (r"^Shared: ", "공통 장르: "),
    (r"^(.+) \(10 markets\)$", lambda m: ", ".join(MARKETS.get(x, x) for x in m[1].rstrip("…").split(", ")) + "… (10곳)"),
    (r"^The (\S+) team$", lambda m: f"{MARKETS[m[1]]} 담당 지역팀"),
    (r"^(%s) · (%s)$" % (_langs, "South Korea|India|Poland"),
     lambda m: f"{LANGUAGES[m[1]]} · " + {"South Korea": "한국", "India": "인도", "Poland": "폴란드"}[m[2]]),
    (r"^(%s) · (\S+) · (\d+) episodes$" % _langs, lambda m: f"{LANGUAGES[m[1]]} · {GENRES.get(m[2], m[2])} · {m[3]}부작"),
    (r"^(%s)(  ·  n=\d+)$" % _langs, lambda m: LANGUAGES[m[1]] + m[2]),
    (r"^(%s) (\d+%%)" % _langs, lambda m: f"{LANGUAGES[m[1]]} {m[2]}"),
    (r"(%s)" % _genres, lambda m: GENRES[m[1]]),
    (r"^(\d+\.\d+) of 10$", r"10곳 중 \1곳"),
    (r"95% interval", "95% 구간"), (r"^95% CI ", "95% 구간 "),
    (r"([+−]?\d+\.\d+) hits", r"\1곳"),
]
