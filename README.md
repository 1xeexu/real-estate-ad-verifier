# Fake Estate AI
> **AI 기반 부동산 광고 표시값 · 공적 장부 대조 및 현장 확인 체크리스트 서비스**

부동산 광고에 적힌 값(면적·층수·용도·사용승인일 등)을 국토교통부 건축물대장·실거래가와 대조하고, 광고 문구를 분석해 **확인이 필요한 신호**를 제시하는 AI 기반 검증 서비스입니다. 허위매물 여부를 **판정하지 않고**, 소비자가 계약 전 스스로 확인하도록 돕습니다.

---

## 개요

부동산 허위매물의 전형적 수법은 미끼매물, 가격 조작, 면적·층수·용도·사용승인일 등의 허위 기재입니다. 정부(한국부동산원)도 DB 대조로 이를 모니터링하지만, 아파트·오피스텔 등의 거래완료 여부 확인에 머물러 있어 **원룸·다가구·고시원 등 청년층 수요 매물은 감시 사각지대**에 있습니다.

본 프로젝트는 이 공백을 겨냥해, 소형 주택 광고를 공적 장부와 대조하고 위험 신호를 계층별로 제시합니다. **중개 플랫폼이 아닌 독립 검증 채널**로서, 세입자가 부동산 플랫폼에서 찾고 → Fake Estate AI에서 확인하는 흐름을 지향합니다.

### 핵심 원칙: 판정하지 않고 신호를 제시한다

상대는 면허를 가진 공인중개사이며 오탐은 법적 위험으로 이어집니다. 따라서 본 시스템은 "허위매물"이라 단정하지 않고 확인이 필요한 신호만을 제시하며, 위험 심각도를 3단계로 구분합니다.

- **계약 위험** — 계약 안전에 직결 (근생빌라·다가구·전입신고 불가 등)
- **미끼 의심** — 광고 과장·실제와 다를 수 있음 (면적 괴리·대조 불일치·과장 표현)
- **표기 미비** — 공인중개사법 명시의무 누락

---

## 주요 기능

### 1. 공적 장부 대조
주소를 변환해 건축물대장을 조회하고, 광고 표시값과 항목별로 대조합니다. 호수 정보가 없는 경우 임의 매칭 대신 확인 가능한 항목(사용승인일·주용도·전체 층수)을 중심으로 대조하며, 확인 불가 항목은 그대로 표시합니다.

### 2. 실거래가 비교
국토교통부 실거래가 API로 인근 시세와 광고 가격을 비교합니다. 유형·면적·거래유형 필터로 데이터 왜곡을 보정합니다.

### 3. 광고 문구 분석 (규칙 + LLM)
공인중개사법 제18조의2 명시의무 항목 누락과 과장 표현(거리·상태·크기·가치 과장 등), 전입신고 불가 명시 등을 규칙과 LLM 이중 체크로 탐지합니다.

### 4. 맞춤형 현장 확인 체크리스트
대조 결과와 매물 조건을 바탕으로, 방문 전 확인할 항목을 위험 심각도 3단계로 자동 생성합니다. 공통 필수 항목(등기부·전입신고·수압 등)과 이 매물 맞춤 항목(규칙+LLM)으로 구성됩니다.

### 5. 지도 시각화
구글 지도로 수집 매물 위치를 표시합니다.

---

## 기술 스택

| 영역 | 스택 |
|------|------|
| Backend | FastAPI, SQLAlchemy |
| Frontend | React, Vite, Tailwind CSS |
| LLM | Google Gemini |
| 공공데이터 | 건축물대장(건축HUB), 국토교통부 실거래가 |
| 외부 API | Google Maps |

---

## 개발 환경 실행

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # GEMINI_API_KEY 등 설정
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

---

## 프로젝트 구조

```
fake-estate-ai/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── database.py
│   │   │   ├── mock_store.py           # 대조 결과 임시 저장
│   │   │   └── response.py             # ok() 응답 포맷
│   │   ├── models/
│   │   │   ├── comparison.py
│   │   │   ├── image.py
│   │   │   ├── ledger_cache.py
│   │   │   ├── listing.py
│   │   │   └── verification.py
│   │   ├── routers/
│   │   │   ├── address.py              # 주소 변환
│   │   │   ├── ledger.py               # 건축물대장 조회
│   │   │   ├── listings.py             # 매물 조회 + 대조 실행
│   │   │   ├── verification.py         # 대조 상태/결과 조회
│   │   │   ├── price.py                # 실거래가 필터 조회
│   │   │   └── stats.py                # 불일치 분포
│   │   └── services/
│   │       ├── address_service.py      # 도로명 → 시군구·법정동·번·지
│   │       ├── ledger_service.py       # 건축물대장
│   │       ├── ledger_cache_service.py # 대장 캐시
│   │       ├── price_service.py        # 실거래가 (필터 지원)
│   │       ├── comparison_service.py   # 대조 엔진 + 문구 분석
│   │       ├── comparison/
│   │       │   ├── listing_comparator.py
│   │       │   ├── listing_extractor.py
│   │       │   └── listing_verifier.py
│   │       ├── llm_extractor.py        # Gemini 추출·문구·체크리스트·전입신고
│   │       ├── exaggeration_dict.py    # 과장 표현 사전
│   │       ├── checklist_service.py    # 현장 체크리스트 (규칙 + LLM)
│   │       ├── checklist_templates.py  # 공통 필수 체크리스트 + 3단계 정의
│   │       └── listing_store.py        # CSV 매물 로드
│   ├── prompts/
│   │   ├── extract_v1.txt
│   │   ├── disclosure_v1.txt           # 과장·명시의무 프롬프트
│   │   └── checklist_v1.txt            # 맞춤 체크리스트 프롬프트
│   ├── scripts/
│   │   └── check_ledger_api.py
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── index.html                      # 구글 지도 SDK
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       ├── api.js                      # fetchListings·requestVerification 등
│       ├── utils.js                    # formatKrw·displayValue·STATUS_META 등
│       ├── pages/
│       │   ├── Search.jsx              # 매물 목록 + 지도
│       │   └── Compare.jsx             # 대조 결과 (폴링)
│       ├── components/
│       │   ├── Section.jsx
│       │   ├── StatusBadge.jsx
│       │   ├── ComparisonTable.jsx     # 건축물대장 대조표
│       │   ├── PriceComparison.jsx     # 실거래가 (필터 UI)
│       │   ├── ExaggerationCheck.jsx   # 과장 표현
│       │   ├── DisclosureCheck.jsx     # 명시의무
│       │   ├── Checklist.jsx           # 3단계 현장 체크리스트
│       │   ├── ListingCard.jsx
│       │   ├── ReportDocument.jsx      # PDF 리포트 (브라우저 인쇄)
│       │   └── Map.jsx                 # 구글 지도
│       └── data/
│           └── coords.json             # 매물 좌표 (사전 저장)
│
├── dataset/
│   └── raw/
│       └── listings.csv                # 수집 매물
│
├── README.md
└── .gitignore
```

---

## 팀 구성

| 담당 | 역할 |
|------|------|
| 진주영 (대표) | Frontend · Backend · 통합 · LLM 문구/체크리스트 |
| 조현호 | 대조 엔진 · 공공데이터 API · 대장 기반 위험정보 |
| 임윤수 | 데이터셋 수집 · 실거래가 연동 |
| 길유림 | 법적 분석 · 정답 라벨링 · 발표 |
