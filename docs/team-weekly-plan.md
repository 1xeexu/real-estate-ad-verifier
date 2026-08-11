# Fake Estate AI — 상세 실행 계획

버전: v2
최종 수정: 2026-07-20

---

## 0. 개요

* 파일 경로는 README의 프로젝트 구조를 그대로 따릅니다. 실제 구현 시 폴더명이 다르면 이 문서도 함께 업데이트해주세요.
* 표기된 라이브러리·알고리즘은 예시로, 변경할 경우 이 문서와 `api-specification.md`를 함께 업데이트해주세요.

---

## 1. 팀 구성

| 담당 | 역할                    | 
| ------- | --------------------- |
| 길유림 | 텍스트 분석 / 공인중개사법 검토 / 발표 |
| 진주영 | Frontend / Backend 서버 / 통합 |
| 조현호 | 대조 엔진 / 공공데이터 API 연동 |
| 임윤수 | 데이터셋 수집 / 실거래가 연동 |

---

## 2. AI ↔ 시스템 데이터 계약

필드명은 `api-specification.md`와 1:1로 맞춥니다. 필드명을 임의로 변경하지 않습니다.

**길유림** → 시스템 (명시의무·과장표현) — `api-specification.md` 4-2 `disclosure_check`
```json
{
  "required_items": [
    { "item": "향", "present": false, "legal_basis": "공인중개사법 제18조의2 (소형 주택 의무 표시)" }
  ],
  "missing_count": 1,
  "exaggeration_phrases": [
    { "phrase": "신축", "category": "상태 과장", "note": "사용승인일 2011-03-15" }
  ],
  "disclaimer_phrases": [
    { "phrase": "실제 매물과 사진은 다를 수 있습니다", "category": "책임 회피 문구" }
  ]
}
```

**조현호** → 시스템 (대장 조회 + 대조 결과) — `api-specification.md` 4-2 `comparisons[]`
```json
{
  "ledger_source": { "name": "국토교통부 건축HUB 건축물대장정보 서비스", "fetched_at": "2026-07-25T10:06:12+09:00" },
  "comparisons": [
    {
      "field": "exclusive_area_m2",
      "label": "전용면적",
      "advertised_value": 28.10,
      "advertised_value_raw": "8.5평",
      "ledger_value": 22.40,
      "unit": "m2",
      "ledger_field": "전유공용면적 · 전유면적",
      "match": false,
      "difference": 5.70,
      "difference_percent": 25.4
    }
  ],
  "matched_count": 1,
  "mismatch_count": 3,
  "unverifiable_count": 0
}
```
- `match`는 boolean(true/false), 대조 불가(대장 미등재 등)는 `unverifiable_count`에 집계
- 문자열 비교 항목(층수·주용도 등)은 `difference: null` + 필요 시 `note`

**임윤수** → 시스템 (실거래가) — `api-specification.md` 4-2 `price_comparison`
```json
{
  "advertised_deposit_krw": 5000000,
  "advertised_monthly_rent_krw": 450000,
  "nearby_transactions_count": 12,
  "nearby_median_deposit_krw": 10000000,
  "nearby_median_monthly_rent_krw": 500000,
  "source": "국토교통부 실거래가 공개시스템",
  "note": "인근 동일 법정동 원룸 최근 6개월 실거래 기준"
}
```

---

## 3. 법적 리스크

특정 매물에 "허위 가능성" 등급을 붙이는 순간 명예훼손·업무방해 위험이 생기기 때문에, 판정하지 않고 사실만 제시합니다.

| 금지 | 사용 |
| --- | --- | 
| 허위 매물로 판정한다 | 광고 표시값과 공적 장부가 일치하지 않는다 |
| 허위 가능성 80% | 표시 면적과 대장 전유면적이 5.7㎡ 다름 |

- API 필드에 `trust_score`, `grade` (A~F) 두지 않음
- 크롤링 금지: 직접 촬영·지인 매물·공개 데이터셋만 활용

---

## 4. Week 3 (7/20~7/26)

**길유림**
- 명시의무 체크리스트 — 공인중개사법 제18조의2, 특히 소형 주택의 방향 명시의무 (`docs/legal/disclosure-checklist.md`)
- 과장 표현 사전 v1 (30개+) — 거리/상태/채광/책임회피 카테고리 (`docs/legal/exaggeration-dictionary.md`)  
- **Definition of Done:** 광고 텍스트 샘플에 체크리스트와 사전을 수동 적용해서 누락/과장 항목이 산출되는지 확인
- **산출물:** 위 두 문서

**진주영**
- FastAPI 프로젝트 구조 세팅 — `routers/` (address, ledger, listings, verification), `services/`, `models/`, `schemas/`
- DB 스키마 설계·마이그레이션 — `listings` (광고), `images`, `verifications`, `comparisons`, `ledger_cache` / Alembic 초기 세팅
- `.env.example` 정리 (공공데이터 3종 키 이름 등록)
- 매물 등록/조회 API — `POST /listings`, `GET /listings/{id}` (api-specification.md 3장)
- 대조 요청/조회 API 뼈대 — `POST /listings/{id}/verification` (202) + `GET /verifications/{id}` (polling)
- 프론트 뼈대 — 주소 입력(`Search.jsx`), 2열 대조 화면(`Compare.jsx`)
- **Definition of Done:** 주소 입력 → 대조 결과가 2열로 화면에 표시
- **산출물:** 라우터/모델/스키마, 프론트 2화면

**조현호**
- data.go.kr API 활용 신청
- 주소 → 지번 변환 — `backend/app/services/address_service.py`
- 건축물대장 조회 — `backend/app/services/ledger_service.py`
  - 전유공용면적(전유면적), 층별개요(층구분), 표제부(주용도·사용승인일)
- 대조 로직 — `backend/app/services/comparison_service.py`
  - 면적(평 ↔ ㎡ 정규화 후 비교), 층수, 신축 표기 ↔ 사용승인일
- **Definition of Done:** `fetch("경기도 수원시 ...)` 호출 시 전유면적·층구분·사용승인일 반환
- **산출물:** `address_service.py`, `ledger_service.py`, `comparison_service.py`, 조회 성공 콘솔 캡처

**임윤수**
- 수원 원룸 데이터셋 수집 착수 (30개+)
  - 항목: 주소(도로명), 광고 표시 면적·층·향·가격, 광고 텍스트 전문, 광고 사진
  - 저장: `dataset/listings/listings.csv` + `images/`
- 실거래가 API 활용 신청 + 연동 — `backend/app/services/price_service.py`
  - 광고가 vs 인근 실거래 시세 대조 (미끼매물 저가 신호)
- 공개 데이터셋 조사 — 검증용 정답값 있는 실내 이미지/원룸 데이터 확보 경로 정리
- **Definition of Done:** 실거래가 API로 특정 법정동 원룸 최근 거래가 조회됨
- **산출물:** `price_service.py`, `listings.csv`, 데이터셋 조사 메모

---

## 5. 다음 주 (7/27~) 잠정 계획 — 면담 후 확정

- 30건 전수 대조 → 불일치 건수 확보
- 대조 결과를 실제 API에 연결
- 리포트 화면 완성 (2열 비교, 불일치 강조)
- 면담 결과에 따라 심화 기능 착수 여부 결정

---

## 6. 7/27 지도교수 면담 안건

**산출물**
- 명시의무 체크리스트·과장 표현 사전 (길유림)
- 프론트 2열 대조 화면 (진주영)
- 주소 → 건축물대장 조회 동작 데모 (조현호)
- 광고값 ↔ 대장 대조 로직 초안 + 샘플 결과 (조현호)
- 수집 데이터셋 현황 + 실거래가 연동 (임윤수)

**질문**
- 광고값 ↔ 대장 대조만으로 "AI융합캡스톤디자인"에 적절한지, 부족하면 어떤 축을 더할지
- 심화 기능 중 어떤 것이 적절할지
  - 광각 복원 이미지 + 과장 정량화 — 원본 사진을 실제 비율로 연출해 소비자에게 시각적으로 보여주고, 얼마나 넓어 보이게 연출됐는지 정량화
  - 미끼매물 탐지 — 사진 중복(동일 사진 재사용) + 실거래가 이상치

---

## 변경 이력

| 버전  | 날짜         | 내용                                               |
| --- | ---------- | ------------------------------------------------ |
| v1  | 2026-07-10 | 최초 작성 (원본 7주 계획을 역할별 구체적 작업/산출물/JSON 스키마 단위로 상세화) |
| v2 | 2026-07-20 | 역할 변경 + 3주차 실행 계획 + 심화 기능은 면담 후 결정으로 보류 |
