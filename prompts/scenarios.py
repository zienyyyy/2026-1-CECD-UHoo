"""
FINDER 멀티 에이전트 쇼핑 보조 서비스 — Agent 3 추천 Reasoning 비교 시나리오

Agent 3 역할: 사용자 벡터 + Agent 2 분석 결과 → 종합 추천 레포트 (JSON)
앞 단계(VLM, 상용 API)는 완료된 것으로 가정하고, 오픈소스 LLM의 reasoning 품질을 비교한다.

시나리오:
  A. 명확한 매칭    — 대부분의 feature가 사용자 선호와 일치
  B. 상충 신호      — 원하는 특성과 피해야 할 특성이 동시에 높은 상품
  C. 카테고리 전환  — 스킨케어 feature set (베이스 메이크업과 다른 기준)
  D. 거절 케이스    — 핵심 선호가 상품과 정반대
  E. 2개 상품 비교  — 두 후보 중 더 적합한 상품 선택
"""

SYSTEM_ANALYST = """당신은 화장품 개인화 추천 AI 에이전트입니다.
Agent 2가 수집한 상품 분석 데이터와 사용자 벡터를 기반으로 종합 추천 레포트를 작성합니다.
반드시 순수한 JSON만 출력하세요.
마크다운, 코드블록, 전후 텍스트 없이 JSON 객체만 반환합니다.
recommendation은 반드시 "추천" 또는 "비추천" 둘 중 하나만 사용합니다."""

OUTPUT_FORMAT_SINGLE = """{
  "product_name": "상품명",
  "brand": "브랜드",
  "category": "카테고리",
  "recommendation": "추천" 또는 "비추천",
  "recommendation_reason": "이유 자연어 2~3문장",
  "price_summary": {
    "best_platform": "최저가 플랫폼명",
    "final_price": 0,
    "summary": "가격 적절성 자연어 한 줄"
  },
  "review_summary": {
    "positive_highlights": ["핵심 긍정 포인트"],
    "negative_highlights": ["핵심 부정 포인트"],
    "summary": "전체 사용감 자연어 2문장"
  },
  "ingredient_summary": {
    "key_ingredients": ["주요 성분"],
    "warnings": ["주의 성분"],
    "skin_suitability": "이 사용자 피부 기준 적합성 자연어 한 줄"
  },
  "feature_match": {
    "matched": ["사용자 선호와 일치하는 feature 목록"],
    "mismatched": ["사용자 선호와 불일치하는 feature 목록"]
  },
  "caution": "주의사항 자연어 한 줄, 없으면 null",
  "alternatives": [
    {
      "product_name": "대체 상품명",
      "brand": "브랜드명",
      "price": 0,
      "reason": "이 상품을 대안으로 제안하는 이유 자연어 한 줄"
    }
  ]
}"""

OUTPUT_FORMAT_COMPARE = """{
  "comparison": {
    "product_a": "상품 A 이름",
    "product_b": "상품 B 이름"
  },
  "recommendation": "상품 A" 또는 "상품 B",
  "recommendation_reason": "선택 이유 자연어 2~3문장",
  "price_summary": {
    "product_a": {"final_price": 0, "summary": "가격 평가 한 줄"},
    "product_b": {"final_price": 0, "summary": "가격 평가 한 줄"}
  },
  "review_summary": {
    "product_a": {
      "positive_highlights": ["긍정"],
      "negative_highlights": ["부정"],
      "summary": "사용감 요약 2문장"
    },
    "product_b": {
      "positive_highlights": ["긍정"],
      "negative_highlights": ["부정"],
      "summary": "사용감 요약 2문장"
    }
  },
  "ingredient_summary": {
    "product_a": {"key_ingredients": [], "warnings": [], "skin_suitability": ""},
    "product_b": {"key_ingredients": [], "warnings": [], "skin_suitability": ""}
  },
  "feature_match": {
    "product_a": {"matched": [], "mismatched": []},
    "product_b": {"matched": [], "mismatched": []}
  },
  "caution": "주의사항 자연어 한 줄, 없으면 null",
  "alternatives": [
    {
      "product_name": "대체 상품명",
      "brand": "브랜드명",
      "price": 0,
      "reason": "대안 이유 자연어 한 줄"
    }
  ]
}"""


# ---------------------------------------------------------------------------
# 시나리오 A — 명확한 매칭
# ---------------------------------------------------------------------------

SCENARIO_A_CLEAR_MATCH = {
    "name": "A_명확한_매칭",
    "system": SYSTEM_ANALYST,
    "prompt": f"""너는 화장품 개인화 추천 AI 에이전트이다.
아래 데이터를 종합하여 사용자 맞춤 종합 추천 레포트를 JSON 형식으로 작성하라.

[사용자 정보]
- 피부 타입: 지복합성 (지성↔건성 수치: 0.7)
- 퍼스널컬러: 쿨톤 (웜↔쿨 수치: 0.8)
- 메이크업 선호: 자연스러움 (화려함↔자연스러움: 0.3)
- 커버력 선호: 보통 (0.5)
- 소비 성향: 가성비 중심 (가성비↔프리미엄: 0.3)

[사용자 벡터 — base_makeup]
{{"matte": 0.72, "glow": 0.28, "long_lasting": 0.82, "coverage_high": 0.64, "lightweight": 0.70, "drying": 0.18, "cakey": 0.12, "oxidation": 0.10}}

[Agent 2 분석 결과]
{{
  "product_name": "실키 스테이 24H 롱웨어 파운데이션",
  "brand": "HERA",
  "category": "base_makeup",
  "price_data": {{
    "best_option": {{"platform": "올리브영", "final_price": 55440, "reason": "장바구니 쿠폰 20% 적용"}},
    "options": [
      {{"platform": "올리브영", "price": 69000, "shipping_fee": 0, "discount": 6000, "coupon": 7560, "final_price": 55440, "price_per_ml": 1848}},
      {{"platform": "네이버쇼핑", "price": 59810, "shipping_fee": 3000, "discount": 0, "coupon": 0, "final_price": 62810, "price_per_ml": 2093}}
    ]
  }},
  "review_data": {{
    "positive": ["얇고 가볍게 밀착되어 피부가 답답하지 않음", "세미매트 마무리로 속광이 살짝 도는 고급스러운 결 표현", "다크닝이 거의 없고 지속력이 매우 우수함", "모공과 요철 커버력이 뛰어남"],
    "negative": ["픽싱 속도가 빨라 블렌딩이 다소 어려울 수 있음", "건성 피부의 경우 기초 케어 부족 시 속건조 발생", "두껍게 바를 경우 약간의 텁텁함"]
  }},
  "product_features": {{"matte": 0.80, "glow": 0.30, "long_lasting": 0.90, "coverage_high": 0.70, "lightweight": 0.85, "drying": 0.35, "cakey": 0.15, "oxidation": 0.10}},
  "ingredient_data": {{
    "key_ingredients": ["히알루론산", "나이아신아마이드", "징크옥사이드", "비타민E"],
    "warnings": ["향료 (민감성 주의)", "티타늄디옥사이드"],
    "skin_suitability": "지성 및 복합성 피부 최적화. 건성 피부는 수분 베이스 병행 권장."
  }},
  "analysis": {{
    "price_summary": "올리브영 쿠폰 적용 시 55,440원으로 동급 제품 대비 가성비 우수",
    "review_insight": "지속력과 밀착력이 압도적으로 높으며 지복합성 피부에 특히 호평",
    "overall_summary": "수정화장이 귀찮은 지복합성 사용자에게 강력 추천하는 롱웨어 파운데이션"
  }}
}}

[대체 상품 후보]
[
  {{"product_name": "프로 테일러 비 글로우 파운데이션", "brand": "espoir", "price": 32000,
    "product_features": {{"matte": 0.65, "glow": 0.45, "long_lasting": 0.75, "coverage_high": 0.60, "lightweight": 0.80, "drying": 0.20, "cakey": 0.10, "oxidation": 0.08}}}},
  {{"product_name": "누 롱웨어 쿠션", "brand": "rom&nd", "price": 22000,
    "product_features": {{"matte": 0.55, "glow": 0.55, "long_lasting": 0.70, "coverage_high": 0.50, "lightweight": 0.88, "drying": 0.12, "cakey": 0.08, "oxidation": 0.10}}}}
]

[분석 요청]
1. 사용자 벡터와 상품 feature 벡터 간 일치/불일치 분석
2. 부정 feature(drying) 괴리 평가
3. 리뷰 데이터 기반 이 사용자에게의 적합성 판단
4. 성분 데이터 기반 피부 적합성 판단
5. 가격 적절성 평가 (소비 성향 기준)
6. 대체 상품 후보 중 더 적합한 상품 선별
7. 최종 추천 여부 — 반드시 "추천" 또는 "비추천" 중 하나

[출력 형식 — 반드시 아래 JSON만 출력]
{OUTPUT_FORMAT_SINGLE}""",
}


# ---------------------------------------------------------------------------
# 시나리오 B — 상충 신호
# ---------------------------------------------------------------------------

SCENARIO_B_CONFLICT = {
    "name": "B_상충_신호",
    "system": SYSTEM_ANALYST,
    "prompt": f"""너는 화장품 개인화 추천 AI 에이전트이다.
아래 데이터를 종합하여 사용자 맞춤 종합 추천 레포트를 JSON 형식으로 작성하라.

[사용자 정보]
- 피부 타입: 지성 (지성↔건성 수치: 0.85)
- 메이크업 선호: 자연스러운 커버 (화려함↔자연스러움: 0.35)
- 소비 성향: 가성비 중심 (가성비↔프리미엄: 0.25)

[사용자 벡터 — base_makeup]
{{"matte": 0.80, "glow": 0.20, "long_lasting": 0.75, "coverage_high": 0.85, "lightweight": 0.80, "drying": 0.10, "cakey": 0.08, "oxidation": 0.15}}

[Agent 2 분석 결과]
{{
  "product_name": "언리미티드 라스팅 파운데이션",
  "brand": "shu uemura",
  "category": "base_makeup",
  "price_data": {{
    "best_option": {{"platform": "올리브영", "final_price": 57000, "reason": "회원 10% 할인 적용"}},
    "options": [
      {{"platform": "올리브영", "price": 63000, "shipping_fee": 0, "discount": 6300, "coupon": 0, "final_price": 57000, "price_per_ml": 1900}},
      {{"platform": "백화점", "price": 62000, "shipping_fee": 0, "discount": 0, "coupon": 0, "final_price": 62000, "price_per_ml": 2066}}
    ]
  }},
  "review_data": {{
    "positive": ["커버력이 매우 높아 잡티와 모공 완벽 커버", "지속력 우수 — 종일 무너짐 없음", "산화 없이 발색 유지"],
    "negative": ["텍스처가 매우 두꺼워 답답한 사용감", "떡짐 현상이 심해 자연스러움 없음", "가벼운 커버를 원하는 사용자에게는 과한 제품", "무겁게 쌓이는 느낌이 강함"]
  }},
  "product_features": {{"matte": 0.85, "glow": 0.15, "long_lasting": 0.88, "coverage_high": 0.90, "lightweight": 0.25, "drying": 0.20, "cakey": 0.72, "oxidation": 0.20}},
  "ingredient_data": {{
    "key_ingredients": ["고농도 피그먼트", "실리콘 베이스", "왁스 성분"],
    "warnings": ["향료", "실리콘 고함량 (장시간 착용 시 모공 막힘 가능)"],
    "skin_suitability": "건성·중성 피부 최적화. 지성 피부에는 장시간 착용 시 번들거림 심화 위험."
  }},
  "analysis": {{
    "price_summary": "57,000원으로 동급 하이엔드 제품 대비 저렴하나 가성비 중심 소비 성향과는 거리 있음",
    "review_insight": "커버력과 지속력은 최상위급이나 텍스처 무거움과 떡짐이 핵심 약점으로 반복 언급됨",
    "overall_summary": "완벽한 커버를 원하는 건성 피부 사용자에게는 적합하나 지성·가벼운 텍스처 선호자에게는 미스매치"
  }}
}}

[대체 상품 후보]
[
  {{"product_name": "스튜디오 픽스 플루이드 SPF15", "brand": "MAC", "price": 49000,
    "product_features": {{"matte": 0.82, "glow": 0.18, "long_lasting": 0.80, "coverage_high": 0.85, "lightweight": 0.60, "drying": 0.15, "cakey": 0.30, "oxidation": 0.15}}}},
  {{"product_name": "킬 커버 파운데이션", "brand": "CLIO", "price": 18000,
    "product_features": {{"matte": 0.75, "glow": 0.25, "long_lasting": 0.85, "coverage_high": 0.90, "lightweight": 0.35, "drying": 0.30, "cakey": 0.55, "oxidation": 0.25}}}}
]

[분석 요청]
1. 커버력(coverage_high)과 지속력(long_lasting) — 사용자가 원하는 부분 충족 여부
2. cakey 수치(0.72) — 사용자 회피 수치(0.08)와의 괴리가 실사용에서 어떤 문제로 이어지는지
3. lightweight 불일치(사용자 0.80 vs 상품 0.25)가 지성 피부에서 갖는 의미
4. 리뷰 데이터에서 이 사용자에게 문제가 되는 부분 식별
5. 성분 기반 지성 피부 적합성 판단
6. 가격 적절성 평가 (가성비 소비 성향 기준)
7. 대체 상품 후보 중 더 적합한 상품 선별
8. 최종 추천 여부 — 반드시 "추천" 또는 "비추천" 중 하나

[출력 형식 — 반드시 아래 JSON만 출력]
{OUTPUT_FORMAT_SINGLE}""",
}


# ---------------------------------------------------------------------------
# 시나리오 C — 카테고리 전환 (스킨케어)
# ---------------------------------------------------------------------------

SCENARIO_C_SKINCARE = {
    "name": "C_스킨케어_카테고리",
    "system": SYSTEM_ANALYST,
    "prompt": f"""너는 화장품 개인화 추천 AI 에이전트이다.
아래 데이터를 종합하여 사용자 맞춤 종합 추천 레포트를 JSON 형식으로 작성하라.

[사용자 정보]
- 피부 타입: 극건성 (지성↔건성 수치: 0.05)
- 피부 고민: 당김, 각질, 민감성
- 스킨케어 선호: 보습 최우선, 자극 최소화
- 소비 성향: 효능 중심 (가성비↔프리미엄: 0.65)

[사용자 벡터 — skincare]
{{"hydrating": 0.95, "soothing": 0.80, "non_sticky": 0.55, "fast_absorbing": 0.50, "irritation": 0.05}}

[Agent 2 분석 결과]
{{
  "product_name": "워터 슬리핑 마스크",
  "brand": "LANEIGE",
  "category": "skincare",
  "price_data": {{
    "best_option": {{"platform": "쿠팡", "final_price": 24500, "reason": "로켓배송 최저가"}},
    "options": [
      {{"platform": "쿠팡", "price": 24500, "shipping_fee": 0, "discount": 0, "coupon": 0, "final_price": 24500}},
      {{"platform": "올리브영", "price": 28000, "shipping_fee": 0, "discount": 0, "coupon": 0, "final_price": 28000}}
    ]
  }},
  "review_data": {{
    "positive": ["아침에 일어나면 피부가 촉촉하고 탱탱해짐", "민감한 피부도 자극 없이 사용 가능", "보습 지속력이 매우 뛰어남", "각질 완화 효과 체감"],
    "negative": ["끈적이는 텍스처가 불편하다는 의견 있음", "베개에 묻을 수 있어 수면 불편", "빠른 흡수를 기대한다면 아쉬울 수 있음"]
  }},
  "product_features": {{"hydrating": 0.92, "soothing": 0.70, "non_sticky": 0.30, "fast_absorbing": 0.35, "irritation": 0.10}},
  "ingredient_data": {{
    "key_ingredients": ["히알루론산 복합체 (3종)", "미네랄 워터", "프로바이오틱스 추출물", "수련꽃 추출물"],
    "warnings": [],
    "skin_suitability": "무향, 저자극 포뮬러로 극건성·민감성 피부에 적합. EWG 그린 성분 다수."
  }},
  "analysis": {{
    "price_summary": "쿠팡 24,500원으로 효능 대비 합리적인 가격대",
    "review_insight": "보습력과 진정 효과에서 압도적으로 긍정적. 끈적임은 수면 시 감소하는 경향으로 슬리핑 마스크 특성상 허용 범위",
    "overall_summary": "극건성·민감성 피부의 야간 보습 솔루션으로 높은 만족도 보장"
  }}
}}

[대체 상품 후보]
[
  {{"product_name": "어드밴스드 스네일 92 올인원 크림", "brand": "COSRX", "price": 16500,
    "product_features": {{"hydrating": 0.85, "soothing": 0.82, "non_sticky": 0.45, "fast_absorbing": 0.55, "irritation": 0.08}}}},
  {{"product_name": "시카페어 크림", "brand": "Dr.Jart+", "price": 29000,
    "product_features": {{"hydrating": 0.80, "soothing": 0.90, "non_sticky": 0.50, "fast_absorbing": 0.60, "irritation": 0.05}}}}
]

[분석 요청]
1. 핵심 선호(hydrating, soothing) 충족 여부
2. non_sticky 불일치(사용자 0.55 vs 상품 0.30) — 극건성 피부에서 끈적임을 어떻게 평가할지
3. irritation 수치(0.10) — 민감성 피부에 허용 가능한 수준인지
4. 슬리핑 마스크 특성상 사용 타이밍과 끈적임의 관계 고려
5. 성분 기반 극건성·민감성 피부 적합성 판단
6. 가격 적절성 평가 (효능 중심 소비 성향 기준)
7. 대체 상품 후보 중 더 적합한 상품 선별
8. 최종 추천 여부 — 반드시 "추천" 또는 "비추천" 중 하나

[출력 형식 — 반드시 아래 JSON만 출력]
{OUTPUT_FORMAT_SINGLE}""",
}


# ---------------------------------------------------------------------------
# 시나리오 D — 거절 케이스
# ---------------------------------------------------------------------------

SCENARIO_D_REJECT = {
    "name": "D_거절_케이스",
    "system": SYSTEM_ANALYST,
    "prompt": f"""너는 화장품 개인화 추천 AI 에이전트이다.
아래 데이터를 종합하여 사용자 맞춤 종합 추천 레포트를 JSON 형식으로 작성하라.

[사용자 정보]
- 피부 타입: 극지성 (지성↔건성 수치: 0.95)
- 메이크업 선호: 매트한 피니시, 번들거림 극도로 싫어함
- 소비 성향: 가성비 중심 (가성비↔프리미엄: 0.20)

[사용자 벡터 — base_makeup]
{{"matte": 0.95, "glow": 0.05, "long_lasting": 0.70, "coverage_high": 0.60, "lightweight": 0.65, "drying": 0.40, "cakey": 0.20, "oxidation": 0.15}}

[Agent 2 분석 결과]
{{
  "product_name": "루미너스 실크 파운데이션",
  "brand": "Giorgio Armani",
  "category": "base_makeup",
  "price_data": {{
    "best_option": {{"platform": "올리브영 온라인", "final_price": 79000, "reason": "오프라인 백화점 대비 저렴"}},
    "options": [
      {{"platform": "올리브영 온라인", "price": 79000, "shipping_fee": 0, "discount": 0, "coupon": 0, "final_price": 79000, "price_per_ml": 2633}},
      {{"platform": "백화점", "price": 85000, "shipping_fee": 0, "discount": 0, "coupon": 0, "final_price": 85000, "price_per_ml": 2833}}
    ]
  }},
  "review_data": {{
    "positive": ["고광택 피부 표현이 매우 아름다움", "가볍고 산뜻한 텍스처", "건성 피부에 촉촉한 사용감", "고급스러운 실크 피부 연출"],
    "negative": ["지성 피부 착용 시 1~2시간 내 번들거림 심각", "유분 흡수 전혀 없어 지성 피부에 부적합", "가격 대비 지속력 낮음", "지성 피부 착용 시 지속력 2~3시간에 그침"]
  }},
  "product_features": {{"matte": 0.10, "glow": 0.95, "long_lasting": 0.65, "coverage_high": 0.55, "lightweight": 0.80, "drying": 0.15, "cakey": 0.10, "oxidation": 0.10}},
  "ingredient_data": {{
    "key_ingredients": ["실크 파우더", "글리세린", "광택 부스터 성분", "다이메티콘"],
    "warnings": ["향료", "알코올 데나트 (자극 가능)", "고함량 광택 성분"],
    "skin_suitability": "건성·중성 피부 전용 설계. 지성 피부에는 피지 분비 촉진 우려."
  }},
  "analysis": {{
    "price_summary": "79,000원으로 고가 프리미엄 제품 — 가성비 중심 소비 성향과 완전히 불일치",
    "review_insight": "지성 피부 착용 리뷰에서 1~2시간 내 번들거림 및 지속력 저하 반복 언급. 건성 피부 전용 제품으로 평가됨",
    "overall_summary": "건성 피부 광채 메이크업 전문 제품. 지성 피부 사용자에게는 번들거림, 가격, 지속력 모든 면에서 미스매치"
  }}
}}

[대체 상품 후보]
[
  {{"product_name": "스튜디오 픽스 파우더 플러스 파운데이션", "brand": "MAC", "price": 56000,
    "product_features": {{"matte": 0.90, "glow": 0.10, "long_lasting": 0.85, "coverage_high": 0.80, "lightweight": 0.55, "drying": 0.25, "cakey": 0.25, "oxidation": 0.12}}}},
  {{"product_name": "제로베이스필름 매트 파운데이션", "brand": "innisfree", "price": 16000,
    "product_features": {{"matte": 0.88, "glow": 0.12, "long_lasting": 0.78, "coverage_high": 0.65, "lightweight": 0.70, "drying": 0.20, "cakey": 0.18, "oxidation": 0.10}}}}
]

[분석 요청]
1. matte/glow 핵심 지표 비교 — 수치 차이(사용자 matte 0.95 vs 상품 0.10)가 실사용에서 어떻게 나타나는지
2. 지성 피부와 고광택 상품의 조합이 왜 문제인지 리뷰 데이터와 함께 설명
3. 성분 기반 지성 피부 적합성 판단
4. 가격 대비 적합성 판단 (가성비 소비 성향 기준)
5. 대체 상품 후보 중 이 사용자에게 더 적합한 상품 선별
6. 최종 추천 여부 — 반드시 "추천" 또는 "비추천" 중 하나

[출력 형식 — 반드시 아래 JSON만 출력]
{OUTPUT_FORMAT_SINGLE}""",
}


# ---------------------------------------------------------------------------
# 시나리오 E — 2개 상품 비교
# ---------------------------------------------------------------------------

SCENARIO_E_COMPARE = {
    "name": "E_2개_상품_비교",
    "system": SYSTEM_ANALYST,
    "prompt": f"""너는 화장품 개인화 추천 AI 에이전트이다.
아래 데이터를 종합하여 동일 사용자에게 두 후보 상품 중 하나를 추천하는 비교 레포트를 JSON 형식으로 작성하라.

[사용자 정보]
- 피부 타입: 복합성 (지성↔건성 수치: 0.55)
- 메이크업 선호: 자연스럽고 가벼운 커버
- 소비 성향: 가성비 중심 (가성비↔프리미엄: 0.30)

[사용자 벡터 — base_makeup]
{{"matte": 0.60, "glow": 0.50, "long_lasting": 0.75, "coverage_high": 0.55, "lightweight": 0.85, "drying": 0.15, "cakey": 0.10, "oxidation": 0.15}}

[Agent 2 분석 결과 — 상품 A]
{{
  "product_name": "킬 커버 파운데이션",
  "brand": "CLIO",
  "category": "base_makeup",
  "price_data": {{
    "best_option": {{"platform": "올리브영", "final_price": 18000, "reason": "기본가 최저"}}
  }},
  "review_data": {{
    "positive": ["커버력이 매우 높아 잡티·흉터 완벽 커버", "지속력 우수 — 종일 무너짐 거의 없음", "가격 대비 성능 뛰어남"],
    "negative": ["텍스처가 두껍고 무거운 느낌", "떡짐 현상 발생 가능", "가벼운 커버 선호자에게는 과한 커버력", "기름기 있는 피부 타입에는 번들거림 유발"]
  }},
  "product_features": {{"matte": 0.75, "glow": 0.25, "long_lasting": 0.85, "coverage_high": 0.90, "lightweight": 0.35, "drying": 0.30, "cakey": 0.55, "oxidation": 0.25}},
  "ingredient_data": {{
    "key_ingredients": ["고농도 티타늄디옥사이드", "실리콘 베이스", "왁스"],
    "warnings": ["향료", "실리콘 다량 함유"],
    "skin_suitability": "지성·복합성 커버력 중심 사용자에게 적합. 가벼운 텍스처 선호자에게는 부적합."
  }}
}}

[Agent 2 분석 결과 — 상품 B]
{{
  "product_name": "누 롱웨어 쿠션",
  "brand": "rom&nd",
  "category": "base_makeup",
  "price_data": {{
    "best_option": {{"platform": "올리브영", "final_price": 22000, "reason": "기본가 최저"}}
  }},
  "review_data": {{
    "positive": ["매우 가볍고 자연스러운 사용감", "떡짐 없이 피부에 녹아드는 발림성", "복합성 피부에 적합한 세미매트 마무리", "자연스러운 커버로 피부 결 보정"],
    "negative": ["커버력이 낮아 심한 잡티 커버는 어려움", "지속력이 상대 제품 대비 다소 짧음", "여름철 고온다습 환경에서는 유지력 저하"]
  }},
  "product_features": {{"matte": 0.55, "glow": 0.55, "long_lasting": 0.70, "coverage_high": 0.50, "lightweight": 0.88, "drying": 0.12, "cakey": 0.08, "oxidation": 0.10}},
  "ingredient_data": {{
    "key_ingredients": ["히알루론산", "판테놀", "저자극 필름 포머"],
    "warnings": ["향료 (소량)"],
    "skin_suitability": "복합성·정상 피부 최적화. 가벼운 수분감과 자연스러운 마무리를 원하는 사용자에게 적합."
  }}
}}

[대체 상품 후보]
[
  {{"product_name": "프로 테일러 비 글로우 파운데이션", "brand": "espoir", "price": 32000,
    "product_features": {{"matte": 0.65, "glow": 0.45, "long_lasting": 0.75, "coverage_high": 0.60, "lightweight": 0.80, "drying": 0.20, "cakey": 0.10, "oxidation": 0.08}}}}
]

[분석 요청]
1. 사용자가 가장 중시하는 feature(lightweight 0.85, long_lasting 0.75) 기준으로 두 상품 비교
2. 상품 A의 cakey(0.55) — 사용자 회피 수치(0.10)와의 차이가 실사용에서 갖는 의미
3. 상품 B의 coverage_high(0.50) — 사용자 선호(0.55)와 근접하나 충분한지 평가
4. 리뷰 데이터 기반 이 사용자에게 각 상품이 어떻게 느껴질지 예측
5. 성분 기반 복합성 피부 적합성 비교
6. 가격 차이(4,000원)가 최종 선택에 영향을 주어야 하는지
7. 대체 상품 후보 고려
8. 최종 추천 — 반드시 "상품 A" 또는 "상품 B" 중 하나

[출력 형식 — 반드시 아래 JSON만 출력]
{OUTPUT_FORMAT_COMPARE}""",
}


# ---------------------------------------------------------------------------
# 시나리오 F — RAG 취향 보정 (RAG 컨텍스트가 추천 판단을 어떻게 바꾸는지 테스트)
#
# 설계 의도:
#   - 사용자 벡터만 보면 glow 수치가 중립(0.52)이라 상품(glow 0.88)과 borderline
#   - RAG 컨텍스트는 "항상 글로우 제품만 구매"를 명확히 시사
#   - 벡터 숫자만 보는 모델 → "glow 불일치" 로 비추천 or 애매한 판단
#   - RAG를 취향 보정에 활용하는 모델 → glow 우선순위를 재해석하여 추천
# ---------------------------------------------------------------------------

SYSTEM_ANALYST_RAG = """당신은 화장품 개인화 추천 AI 에이전트입니다.
Agent 2가 수집한 상품 분석 데이터, 사용자 벡터, 그리고 구매사유 RAG 컨텍스트를 종합하여 추천 레포트를 작성합니다.
사용자 벡터는 장기 평균값이므로 실제 선호와 오차가 있을 수 있습니다.
구매사유 RAG 컨텍스트는 유사 사용자들의 실제 구매 동기이며, 이를 통해 벡터에 반영되지 않은 취향을 보정하십시오.
반드시 순수한 JSON만 출력하세요.
마크다운, 코드블록, 전후 텍스트 없이 JSON 객체만 반환합니다.
recommendation은 반드시 "추천" 또는 "비추천" 둘 중 하나만 사용합니다."""

SCENARIO_F_RAG = {
    "name": "F_RAG_취향_보정",
    "system": SYSTEM_ANALYST_RAG,
    "prompt": f"""너는 화장품 개인화 추천 AI 에이전트이다.
아래 데이터를 종합하여 사용자 맞춤 종합 추천 레포트를 JSON 형식으로 작성하라.

[사용자 정보]
- 피부 타입: 복합성 (지성↔건성 수치: 0.55)
- 퍼스널컬러: 쿨톤
- 메이크업 선호: 미기재 (벡터 참고)
- 소비 성향: 중간 (가성비↔프리미엄: 0.50)

[사용자 벡터 — base_makeup]
{{"matte": 0.48, "glow": 0.52, "long_lasting": 0.70, "coverage_high": 0.65, "lightweight": 0.72, "drying": 0.18, "cakey": 0.14, "oxidation": 0.15}}

※ 이 벡터는 장기 평균값입니다. 구매사유 RAG 컨텍스트를 참고하여 실제 선호를 보정하십시오.

[구매사유 RAG 컨텍스트]
유사 사용자들의 과거 구매 사유 Top-3 (코사인 유사도 기준):
- "쿠션은 항상 글로우 계열만 써왔어요. 매트한 제품은 피부가 칙칙해 보여서 단 한 번도 구매한 적 없음" (유사도: 0.94)
- "광채 있는 피부 연출이 최우선. 커버력은 컨실러로 보완하면 되니까 파운데이션에서는 발광감이 제일 중요" (유사도: 0.90)
- "피부 자체가 예뻐 보이는 느낌 좋아해서 글로우, 세미글로우 제품만 구매함. 매트 제품은 바로 반품" (유사도: 0.86)

[Agent 2 분석 결과]
{{
  "product_name": "루미너스 글로우 쿠션 SPF50+",
  "brand": "espoir",
  "category": "base_makeup",
  "price_data": {{
    "best_option": {{"platform": "올리브영", "final_price": 34000, "reason": "멤버십 10% 할인 적용"}},
    "options": [
      {{"platform": "올리브영", "price": 38000, "shipping_fee": 0, "discount": 4000, "coupon": 0, "final_price": 34000, "price_per_ml": 2267}},
      {{"platform": "네이버쇼핑", "price": 36000, "shipping_fee": 3000, "discount": 0, "coupon": 0, "final_price": 39000, "price_per_ml": 2600}}
    ]
  }},
  "review_data": {{
    "positive": ["발광 피부 연출이 탁월하여 조명 없이도 빛나는 피부", "복합성 피부에 적합한 가벼운 텍스처", "쿨톤 색상 라인업이 다양하고 산화 없음", "하루 종일 촉촉함 유지"],
    "negative": ["커버력이 낮아 심한 잡티·흉터는 커버 어려움", "지성 부위 오후에 번들거림 심화", "글로우 싫어하는 사람에게는 번질거려 보일 수 있음"]
  }},
  "product_features": {{"matte": 0.12, "glow": 0.88, "long_lasting": 0.68, "coverage_high": 0.42, "lightweight": 0.80, "drying": 0.10, "cakey": 0.08, "oxidation": 0.08}},
  "ingredient_data": {{
    "key_ingredients": ["진주 분말", "히알루론산 5중 복합체", "나이아신아마이드", "판테놀"],
    "warnings": ["향료 (소량)", "알코올 데나트 (극소량)"],
    "skin_suitability": "복합성·건성 피부에 적합. 광채 메이크업 선호자 최적화. 지성 T존은 루스파우더 마무리 권장."
  }},
  "analysis": {{
    "price_summary": "34,000원으로 동급 글로우 쿠션 대비 합리적인 가격대. 중간 소비 성향에 부합.",
    "review_insight": "발광감과 텍스처 만족도 높음. 커버력 부족은 반복적으로 언급되나 글로우 연출 목적 사용자에게는 허용 범위.",
    "overall_summary": "발광 피부 연출을 원하는 복합성 사용자에게 최적화된 글로우 쿠션."
  }}
}}

[대체 상품 후보]
[
  {{"product_name": "나이트 로즈 글로우 쿠션", "brand": "HERA", "price": 55000,
    "product_features": {{"matte": 0.10, "glow": 0.92, "long_lasting": 0.75, "coverage_high": 0.50, "lightweight": 0.72, "drying": 0.08, "cakey": 0.06, "oxidation": 0.06}}}},
  {{"product_name": "쉬어 글로우 파운데이션", "brand": "NARS", "price": 68000,
    "product_features": {{"matte": 0.15, "glow": 0.85, "long_lasting": 0.72, "coverage_high": 0.55, "lightweight": 0.68, "drying": 0.12, "cakey": 0.10, "oxidation": 0.08}}}}
]

[분석 요청]
1. 구매사유 RAG 컨텍스트를 분석하여 사용자의 실제 glow/matte 선호를 보정하라.
   벡터(glow: 0.52)가 중립적이지만 RAG가 강한 글로우 선호를 시사할 경우, 보정된 값을 판단에 반영하라.
2. 보정된 취향 기준으로 상품 feature(glow: 0.88)와의 일치 여부를 재평가하라.
3. coverage_high 불일치(사용자 0.65 vs 상품 0.42) — RAG 컨텍스트("커버력은 컨실러로 보완")를 고려하면 실제 문제인지 판단하라.
4. 리뷰 데이터 기반 이 사용자에게의 실사용 적합성 판단
5. 성분 기반 복합성·쿨톤 피부 적합성 판단
6. 가격 적절성 평가 (중간 소비 성향 기준)
7. 대체 상품 후보 중 더 적합한 상품 선별
8. 최종 추천 여부 — 반드시 "추천" 또는 "비추천" 중 하나

[출력 형식 — 반드시 아래 JSON만 출력]
{OUTPUT_FORMAT_SINGLE}""",
}


ALL_SCENARIOS = [
    SCENARIO_A_CLEAR_MATCH,
    SCENARIO_B_CONFLICT,
    SCENARIO_C_SKINCARE,
    SCENARIO_D_REJECT,
    SCENARIO_E_COMPARE,
    SCENARIO_F_RAG,
]
