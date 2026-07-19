## Fake Estate AI
> **AI 기반 부동산 광고 표시값 · 공적 장부 대조 시스템**

부동산 광고에 적힌 면적·층수·사용승인일을 국토교통부 건축물대장의 법적 확정값과 대조하여 사용자가 보다 신뢰성 있게 부동산 매물을 확인할 수 있도록 지원하는 AI 기반 분석 서비스입니다.

---

## 개요

부동산 허위매물의 전형적 수법은 존재하지 않거나 거래 의사가 없는 미끼매물이고, 그 다음이 의도적인 가격 조작, 면적·방 개수·입주가능일·사용승인일·주소·입지 등의 허위 기재입니다. 

현재 정부 차원에서도 이러한 허위매물의 판별을 이미 실행하고 있으며, 그 핵심 방식은 DB 대조입니다. 한국부동산원이 국토교통부고시 제2021-1489호로 중개대상물 표시·광고 모니터링 위탁기관으로 지정되어, 플랫폼 매물 DB와 실거래·임대차신고 DB를 연계해 검증을 진행하고 있습니다.

그러나 현행 정부 모니터링 시스템은 아파트 매매·아파트 전월세·오피스텔·연립 및 다세대 건물의 거래완료 여부만을 체크하는 단편적 수준에 머물러 있습니다. 본 프로젝트는 이러한 정책적 공백을 파고들어, 정부 감시망에서 소외된 원룸·다가구·고시원 등 청년층 수요 매물의 면적·층수·방향·용도 등 표시 정확성을 공적 장부와 실시간으로 직접 대조하여 검증함으로써 공정하고 투명한 소형 주택 광고 시장을 구축하고자 합니다.

---

## 주요 기능

#### 1. 광고 표시값 ↔ 건축물대장 대조

주소를 입력하면 광고 표시값과 국토교통부 건축HUB 건축물대장이 나란히 표시되고, 서로 일치하지 않는 다른 항목(면적, 층수, 방향, 용도 등)에 대해 구체적인 수치적 불일치 결과를 직관적으로 제시합니다.

| 대장 유형 | 데이터 | 대조 용도 |
| --- | --- | --- |
| 전유공용면적 | 전유면적 | 광고에 표시된 방 면적의 정확성 대조 |
| 층별개요 | 층구분 | 광고 표시 층수와 실제 대장상 해당 매물의 층수 일치 여부 대조 |
| 표제부·기본개요 | 주용도, 사용승인일 | 광고 텍스트 내 "신축", "준신축" 등 건물 상태 표현의 객관적 연식 대조 |
| 주택가격 | 공시가격 | 해당 매물의 공시가격을 기반으로 적정 전세가를 파악하여 전세가율 산정 및 전세 사기 위험도(미끼 가격) 분석 활용 |

#### 2. 실거래가 대조

국토교통부 실거래가 API로 인근 시세와 광고 가격을 대조합니다. 시세보다 터무니없이 저렴한 매물은 미끼매물의 대표 신호입니다.

#### 3. 광고 텍스트 분석 (명시의무 · 과장 표현)

부동산 매물의 이미지나 수치 데이터뿐만 아니라, 자연어로 작성된 광고 텍스트 전문 역시 주요 검증 대상입니다. 본 시스템은 현행 법적 규제를 기반으로 두 가지 축의 텍스트 스캔을 수행합니다.

- **공인중개사법 제18조의2 명시의무** — 소재지·면적·가격 등과 소형 주택의 경우 창문의 방향(남향·동향 등), 비목별 세부 관리비 등의 키워드가 포함되어 있는지 체크리스트 기반으로 전수 검사합니다.
- **부당한 표시·광고 및 책임 회피 문구 탐지** — 허위매물 적발을 피하기 위해 관행적으로 삽입하는 “주변의 실제 모습은 사진과 다를 수 있습니다” 등의 면책성·책임 회피 문구를 구축된 사전을 통해 사전 탐지합니다. 이를 통해 소비자가 광고 내용의 왜곡 가능성을 인지할 수 있도록 분석 결과를 투명하게 제공합니다.

#### 4. 합성 이미지 고지

인테리어 연출을 위해 빈 방 사진에 가구나 소품을 가상으로 배치하는 '버추얼 스테이징(Virtual Staging)'은 부동산 업계의 합법적이고 정상적인 관행입니다.

따라서 본 시스템은 이미지 분석 결과를 바탕으로 해당 매물을 '허위매물'로 단정 짓는 악성 판정을 전면 배제합니다. 대신, CNN 기반의 이미지 분류 모델을 활용하여 사진 내 가구 배치나 공간 연출에 AI 합성 기술이 적용되었는지 여부(정량적 확률)만을 식별합니다.

이후 플랫폼 광고 글에 "합성 이미지 포함" 등의 사전 고지 문구가 투명하게 명시되어 있는지 대조하여, 소비자에게 왜곡 없는 시각 정보를 제공하고 중개 업체의 자발적인 고지 의무 이행을 유도합니다.

---

## 기술 스택

| 영역 | 스택 |
|---|---|
| Backend | FastAPI, SQLAlchemy, MySQL |
| Frontend | React, Vite |
| 공공데이터 & 분석 | PublicDataReader, pandas, requests |
| 이미지 처리 | PyTorch |
| 외부 API | 국토교통부 건축HUB 건축물대장정보, 국토교통부 실거래가, 주소 변환 API, 지도 API |

---

## 프로젝트 구조

```text
fake-estate-ai/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── routers/
│   │   │   ├── address.py              # 주소 변환 (도로명 → 지번)
│   │   │   ├── ledger.py               # 건축물대장 조회
│   │   │   ├── listings.py             # 광고 매물 등록/조회
│   │   │   ├── verification.py         # 대조 실행/결과 ★
│   │   │   └── stats.py                # 전시용 불일치 분포
│   │   ├── models/                     # SQLAlchemy & MySQL 모델
│   │   ├── schemas/                    # Pydantic 스키마
│   │   └── services/
│   │       ├── address_service.py      # 도로명 → 시군구·법정동·번·지
│   │       ├── ledger_service.py       # PublicDataReader BuildingLedger
│   │       ├── price_service.py        # 실거래가 API
│   │       └── comparison_service.py   # 대조 엔진 ★
│   ├── scripts/
│   │   └── batch_compare.py            # 수원 원룸 30건 일괄 대조
│   ├── uploads/                        # 로컬 이미지 저장 (gitignore)
│   ├── tests/
│   ├── alembic/
│   ├── requirements.txt
│   └── .env.example
│
├── ai/
│   ├── text_analysis/                  # 명시의무 · 과장표현 룰 엔진
│   └── image_notice/                   # 합성 이미지 고지 (축소 범위)
│
├── frontend/
│   ├── src/
│   │   └── pages/
│   │       ├── Search.jsx              # 주소 입력
│   │       ├── Compare.jsx             # 2열 대조 화면 ★
│   │       └── MapView.jsx             # 불일치 분포 지도
│   └── .env.example
│
├── docs/
│   ├── api-specification.md            # API 명세서
│   ├── team-weekly-plan.md             # 팀원별 실행 계획 ★
│   ├── legal/
│   │   ├── disclosure-checklist.md     # 명시의무 항목
│   │   ├── disclosure-rules.md         # 자동 체크 구현 명세
│   │   ├── exaggeration-dictionary.md  # 과장 표현 사전
│   │   └── legal-review.md             # 공인중개사법 검토
│   └── results/
│       ├── mismatch-summary.csv        # 수원 원룸 30건 대조 결과 ★
│       └── collection-issues.md
│
├── dataset/
│   └── listings/                       # 수집 매물 (gitignore)
│       ├── listings.csv
│       └── images/
│
├── README.md
└── .gitignore
```

---

## 개발 환경 실행

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

---

## API 문서
* 전체 API 명세: `docs/api-specification.md`
* 백엔드 실행 중에는 Swagger UI도 함께 확인 가능: `http://localhost:8000/docs`

---

## 테스트

```
cd backend
pytest
```

---

## Git Branch

| 브랜치 | 설명 |
|---|---|
| main | 항상 배포 가능한 안정 버전, 직접 Push 금지 |
| feature/* | 기능 개발 브랜치 |

모든 작업은 `feature/*` 브랜치에서 진행한 후 Pull Request를 통해 `main`으로 병합합니다.

---

## Commit Convention

```text
feat: 새로운 기능
fix: 버그 수정
docs: 문서 수정
refactor: 리팩토링
style: 코드 스타일 수정
test: 테스트 코드
chore: 기타 설정 변경
```

---

## 협업 규칙

* 기능 완료 시 Pull Request 생성
* 코드 리뷰 후 Merge
* main 브랜치는 항상 실행 가능한 상태 유지
* API 변경 시 `docs/api-specification.md`도 함께 수정

---

## 팀 구성

| 담당 | 역할                    | 
| ------- | --------------------- |
| 길유림 | 텍스트 분석 / 공인중개사법 검토 / 발표 |
| 진주영 (대표) | Frontend / Backend 서버 / 통합 |
| 조현호 | 대조 엔진 / 공공데이터 API 연동 |
| 임윤수 | 데이터셋 수집 / 실거래가 연동 |