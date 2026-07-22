# Fake Estate AI — API 명세서

버전: v2  
최종 수정: 2026-07-20  
작성 범위: Week 3 로드맵 기준

---

## 0. 개요

### 0-1. Base URL

| 환경     | URL                            |
| ------ | ------------------------------ |
| 로컬 개발  | `http://localhost:8000/api/v1` |
| 배포(예정) | 미정 |

### 0-2. 공통 응답 포맷

성공:

```json
{ "success": true, "data": { } }
```

실패:

```json
{
  "success": false,
  "error": { "code": "LEDGER_NOT_FOUND", "message": "해당 주소의 건축물대장을 찾을 수 없습니다." }
}
```

### 0-3. 공통 에러 코드

|HTTP Status|code|설명|
|---|---|---|
|400|VALIDATION_ERROR|요청 파라미터 형식/필수값 오류|
|404|NOT_FOUND|요청한 리소스 없음|
|409|CONFLICT|상태 충돌 (중복 요청, 이미 처리 중 등)|
|413|PAYLOAD_TOO_LARGE|업로드 파일 용량 초과|
|422|UNPROCESSABLE_ENTITY|형식은 맞지만 처리 불가능한 요청|
|429|TOO_MANY_REQUESTS|요청 횟수 제한 초과|
|500|INTERNAL_SERVER_ERROR|서버 내부 오류|
|502|EXTERNAL_API_ERROR|외부 공공데이터 API 응답 실패/쿼터 초과|

### 0-4. HTTP 상태 코드 사용 규칙

- POST(생성): **201 Created**
- POST(비동기 작업 접수): **202 Accepted**
- DELETE: **204 No Content**
- 위 코드들은 FastAPI 기본값(200)이 아니므로, 라우터에 `status_code=201/202/204`를 명시적으로 지정해야 합니다.

### 0-5. 날짜/시간 · 네이밍

- ISO 8601, KST(+09:00) (예: `2026-08-15T14:00:00+09:00`)
- JSON 필드는 전부 `snake_case`로 통일

### 0-6. 단위 규칙

- 면적은 ㎡(제곱미터)로 통일
- 원본 표기는 `advertised_value_raw`에 보존 (예: `8.5평`)

---

## 1. 주소 API

### 1-1. 주소 변환 (도로명 → 지번)

`POST /address/resolve`

**Request Body**

```json
{ "address": "경기도 수원시 영통구 월드컵로 206" }
```

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "road_address": "경기도 수원시 영통구 월드컵로 206",
    "jibun_address": "경기도 수원시 영통구 원천동 산5",
    "sigungu_code": "41117",
    "bjdong_code": "10300",
    "bun": "0005",
    "ji": "0000",
    "plat_gb_cd": "0",
    "latitude": 37.2820,
    "longitude": 127.0438
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|400|VALIDATION_ERROR|주소 문자열 누락|
|404|ADDRESS_NOT_FOUND|변환 가능한 지번이 존재하지 않음|
|502|EXTERNAL_API_ERROR|주소 변환 API 응답 실패|

---

## 2. 건축물대장 API

### 2-1. 건축물대장 조회

`GET /ledger?sigungu_code=41117&bjdong_code=10300&bun=0005&ji=0000&plat_gb_cd=0`

내부적으로 `PublicDataReader`의 `BuildingLedger` 클래스를 사용해 4개 대장 유형을 조회한 뒤 필요한 필드만 추려 반환합니다.

**Query Parameters**

| 이름 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| sigungu_code | string | O | 시군구코드 5자리 |
| bjdong_code | string | O | 법정동코드 5자리 | 
| bun | string | O | 번 4자리 |
| ji | string | O | 지 4자리 |
| plat_gb_cd | string | X | 대지/산 구분 (0: 대지(일반), 1: 산) |
| dong_ho | string | X | 동/호 (전유부 특정용) |

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "jibun_address": "경기도 수원시 영통구 원천동 산5",
    "exclusive_areas": [
      { "dong_ho": "201", "exclusive_area_m2": 22.4, "common_area_m2": 5.1, "floor": "2층" }
    ],
    "floor_overview": [
      { "floor": "지하1층", "main_purpose": "다가구주택", "area_m2": 84.2 },
      { "floor": "1층", "main_purpose": "다가구주택", "area_m2": 84.2 }
    ],
    "building_info": {
      "main_purpose": "단독주택-다가구주택",
      "approval_date": "2011-03-15",
      "total_floors_above": 4,
      "total_floors_below": 1
    },
    "housing_price": { "year": 2026, "official_price_krw": 128000000 },
    "fetched_at": "2026-07-24T10:00:00+09:00",
    "source": "국토교통부 건축HUB 건축물대장정보 서비스"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|404|LEDGER_NOT_FOUND|해당 지번의 대장 미등재 (무허가 건물 등)|
|422|UNIT_NOT_IDENTIFIABLE|다가구주택 등 호실별 전유면적이 대장에 없음|
|502|EXTERNAL_API_ERROR|건축HUB API 응답 실패/쿼터 초과|

---

## 3. 매물(광고) API

### 3-1. 광고 매물 등록

`POST /listings`

사용자가 확인하고 싶은 광고에 표시된 값을 등록합니다. 이 값이 대조의 좌변이 됩니다.

**Request Body**

```json
{
  "address": "경기도 수원시 영통구 월드컵로 206",
  "dong_ho": "201",
  "advertised": {
    "exclusive_area_raw": "8.5평",
    "floor_raw": "2층",
    "build_year_raw": "신축",
    "main_purpose_raw": "원룸",
    "deposit_krw": 5000000,
    "monthly_rent_krw": 450000
  },
  "listing_text": "역세권 신축 풀옵션 원룸! 채광 좋은 2층입니다. 실제 매물과 사진은 다를 수 있습니다.",
  "source_note": "직접 방문 시 수령한 안내문"
}
```

- `advertised.*_raw`는 광고에 적힌 문자열 그대로 넣습니다. 정규화는 서버가 합니다.
- `listing_text`는 명시의무·과장표현 분석(4-2 `disclosure_check`)의 입력입니다.

**Response 201 Created**

```json
{
  "success": true,
  "data": {
    "listing_id": "lst_9a1c3e",
    "address": "경기도 수원시 영통구 월드컵로 206",
    "dong_ho": "201",
    "advertised": {
      "exclusive_area_m2": 28.10,
      "exclusive_area_raw": "8.5평",
      "floor_raw": "2층",
      "build_year_raw": "신축",
      "main_purpose_raw": "원룸",
      "deposit_krw": 5000000,
      "monthly_rent_krw": 450000
    },
    "status": "registered",
    "created_at": "2026-07-25T10:00:00+09:00"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|400|VALIDATION_ERROR|address 누락, 면적 파싱 불가|
|404|ADDRESS_NOT_FOUND|주소 변환 실패|

---

### 3-2. 매물 조회 및 삭제

`GET /listings/{listing_id}` / `DELETE /listings/{listing_id}`

|Status|code|설명|
|---|---|---|
|404|LISTING_NOT_FOUND|존재하지 않는 매물|

---

### 3-3. 매물 이미지 업로드

`POST /listings/{listing_id}/images` `Content-Type: multipart/form-data`

**Query Parameters**

| 이름 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| image | file | O | jpg/png, 최대 10MB |

**Response 201 Created**

```json
{
  "success": true,
  "data": {
    "image_id": "img_4a21c9",
    "listing_id": "lst_9a1c3e",
    "image_url": "/uploads/img_4a21c9.jpg",
    "uploaded_at": "2026-07-25T10:05:00+09:00"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|400|INVALID_FILE_TYPE|jpg/png 외 형식|
|413|FILE_TOO_LARGE|10MB 초과|

---

## 4. 대조 API

### 4-1. 대조 요청

`POST /listings/{listing_id}/verification`

**Request Body**

```json
{ "modules": ["ledger", "text", "price"] }
```

- 생략 시 기본값 `["ledger", "text"]`
- 지원값: `ledger`(대장 대조), `text`(명시의무·과장표현), `price`(실거래가 대조), `image`(합성 고지, optional)

**Response 202 Accepted**

```json
{
  "success": true,
  "data": {
    "verification_id": "vrf_8f3d2b1c",
    "listing_id": "lst_9a1c3e",
    "status": "pending",
    "requested_modules": ["ledger", "text", "price"],
    "created_at": "2026-07-25T10:06:00+09:00"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|404|LISTING_NOT_FOUND|존재하지 않는 매물|
|409|VERIFICATION_IN_PROGRESS|동일 매물에 진행 중인 대조 존재|
|422|UNSUPPORTED_MODULE|지원하지 않는 모듈명|

---

### 4-2. 대조 상태/결과 조회

`GET /verifications/{verification_id}` (프론트에서 이 엔드포인트를 polling)

**Response 200 OK — 처리 중**

```json
{
  "success": true,
  "data": { "verification_id": "vrf_8f3d2b1c", "status": "processing" }
}
```

**Response 200 OK — 완료**

```json
{
  "success": true,
  "data": {
    "verification_id": "vrf_8f3d2b1c",
    "listing_id": "lst_9a1c3e",
    "status": "completed",
    "requested_modules": ["ledger", "text", "price"],

    "address": {
      "road_address": "경기도 수원시 영통구 월드컵로 206",
      "jibun_address": "경기도 수원시 영통구 원천동 산5",
      "dong_ho": "201"
    },

    "ledger_source": {
      "name": "국토교통부 건축HUB 건축물대장정보 서비스",
      "fetched_at": "2026-07-25T10:06:12+09:00"
    },

    "comparisons": [
      {
        "field": "exclusive_area_m2",
        "label": "전용면적",
        "advertised_value": 28.10,
        "advertised_value_raw": "8.5평",
        "ledger_value": 22.40,
        "unit": "m2",
        "ledger_field": "전유공용면적 · 전유면적",
        "match_status": "mismatch",
        "difference": 5.70,
        "difference_percent": 25.4
      },
      {
        "field": "floor",
        "label": "층수",
        "advertised_value": "2층",
        "ledger_value": "지하1층",
        "ledger_field": "층별개요 · 층구분",
        "match_status": "mismatch",
        "difference": null
      },
      {
        "field": "approval_date",
        "label": "사용승인일",
        "advertised_value": "신축",
        "ledger_value": "2011-03-15",
        "ledger_field": "표제부 · 사용승인일",
        "match_status": "mismatch",
        "note": "사용승인일로부터 15년 경과 (기준: 5년 이내를 신축으로 간주)"
      },
      {
        "field": "main_purpose",
        "label": "주용도",
        "advertised_value": "원룸",
        "ledger_value": "단독주택-다가구주택",
        "ledger_field": "표제부 · 주용도",
        "match_status": "match",
        "note": "다가구주택 내 원룸은 통상적 표기로 일치 처리"
      }
    ],
    "matched_count": 1,
    "mismatch_count": 3,
    "unverifiable_count": 0,

    "price_comparison": {
      "advertised_deposit_krw": 5000000,
      "advertised_monthly_rent_krw": 450000,
      "nearby_transactions_count": 12,
      "nearby_median_deposit_krw": 10000000,
      "nearby_median_monthly_rent_krw": 500000,
      "source": "국토교통부 실거래가 공개시스템",
      "note": "인근 동일 법정동 원룸 최근 6개월 실거래 기준"
    },

    "disclosure_check": {
      "required_items": [
        { "item": "소재지", "present": true, "legal_basis": "공인중개사법 제18조의2" },
        { "item": "면적", "present": true, "legal_basis": "공인중개사법 제18조의2" },
        { "item": "가격", "present": true, "legal_basis": "공인중개사법 제18조의2" },
        { "item": "향", "present": false, "legal_basis": "공인중개사법 제18조의2 (소형 주택 의무 표시)" }
      ],
      "missing_count": 1,
      "exaggeration_phrases": [
        { "phrase": "역세권", "category": "거리 과장", "note": "도보 거리·소요 시간 미표시" },
        { "phrase": "신축", "category": "상태 과장", "note": "사용승인일 2011-03-15" }
      ],
      "disclaimer_phrases": [
        { "phrase": "실제 매물과 사진은 다를 수 있습니다", "category": "책임 회피 문구" }
      ]
    },

    "image_notice": {
      "checked_image_count": 3,
      "synthetic_suspected_count": 1,
      "disclosure_recommended": true,
      "message": "합성으로 보이는 이미지가 포함되어 있습니다. 가구 합성(버추얼 스테이징)은 합법적 관행이며, 이 항목은 고지 여부만 확인합니다."
    },

    "created_at": "2026-07-25T10:06:00+09:00",
    "completed_at": "2026-07-25T10:06:14+09:00"
  }
}
```

**Response 200 OK — 대조 불가**

```json
{
  "success": true,
  "data": {
    "verification_id": "vrf_8f3d2b1c",
    "status": "failed",
    "error_detail": {
      "code": "UNIT_NOT_IDENTIFIABLE",
      "message": "다가구주택으로 호실별 전유면적이 건축물대장에 등재되어 있지 않아 면적 대조가 불가능합니다. 층별개요 기준 정보만 제공합니다."
    }
  }
}
```

> 요청 자체는 정상이고 결과가 "대조 불가"인 경우이므로 HTTP 200을 유지하고 `data.status`로 표현합니다.

**에러 케이스**

|Status|code|설명|
|---|---|---|
|404|VERIFICATION_NOT_FOUND|존재하지 않는 verification_id|

---

## 5. 리포트 API

### 5-1. 대조 리포트 조회

`GET /listings/{listing_id}/report`

프론트의 2열 비교 화면(좌: 광고 표시값 / 우: 건축물대장)이 바로 렌더링할 수 있는 형태입니다.

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "listing_id": "lst_9a1c3e",
    "verification_id": "vrf_8f3d2b1c",
    "address": { "road_address": "경기도 수원시 영통구 월드컵로 206", "dong_ho": "201" },
    "rows": [
      { "label": "전용면적", "advertised": "8.5평 (28.10㎡)", "ledger": "22.40㎡", "match": false, "highlight": true },
      { "label": "층수", "advertised": "2층", "ledger": "지하1층", "match": false, "highlight": true },
      { "label": "사용승인일", "advertised": "신축", "ledger": "2011-03-15", "match": false, "highlight": true },
      { "label": "주용도", "advertised": "원룸", "ledger": "단독주택-다가구주택", "match": true, "highlight": false }
    ],
    "summary_text": "광고 표시값과 건축물대장이 다른 항목이 4개 중 3개입니다.",
    "disclosure_summary_text": "명시의무 항목 중 향 표시가 누락되어 있습니다.",
    "ledger_source": "국토교통부 건축HUB 건축물대장정보 서비스 (2026-07-25 조회)",
    "generated_at": "2026-07-25T10:07:00+09:00"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|404|LISTING_NOT_FOUND|존재하지 않는 매물|
|422|NO_COMPLETED_VERIFICATION|완료된 대조가 없어 리포트 생성 불가|

---

## 6. 통계 API

### 6-1. 불일치 분포 조회

`GET /stats/mismatch?region=수원시 영통구`

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "region": "수원시 영통구",
    "total_listings": 30,
    "listings_with_mismatch": 17,
    "by_field": [
      { "field": "exclusive_area_m2", "label": "전용면적", "mismatch_count": 11 },
      { "field": "floor", "label": "층수", "mismatch_count": 6 },
      { "field": "approval_date", "label": "사용승인일", "mismatch_count": 9 },
      { "field": "main_purpose", "label": "주용도", "mismatch_count": 2 }
    ],
    "disclosure_missing_count": 14,
    "unverifiable_count": 3,
    "points": [
      { "listing_id": "lst_9a1c3e", "latitude": 37.2820, "longitude": 127.0438, "mismatch_count": 3 }
    ],
    "generated_at": "2026-07-31T18:00:00+09:00"
  }
}
```

---

## 7. Appendix

### 7-1. 대조 필드 정의

|field|label|광고 측 출처|대장 측 출처|대조 규칙|
|--|--|--|--|--|
|`exclusive_area_m2`|전용면적|광고 표시 면적 (평 → ㎡ 정규화)|전유공용면적·전유면적|차이 ±0.5㎡ 이내면 `match_status: match`|
|`floor`|층수|광고 표시 층수|층별개요·층구분|문자열 정규화 후 1:1 매칭 구조 비교|
|`approval_date`|사용승인일|광고 텍스트 내"신축", "준신축" 등 표기|표제부·사용승인일|광고에 "신축" 표기 시 실제 연식이 5년 이내인 경우에만 `match_status: match`|
|`main_purpose`|주용도|광고 표시 매물 유형(원룸, 고시원 등)|표제부·주용도|매핑 테이블 기반 비교(원룸 ↔ 다가구주택/단독주택 구조는 정상 일치 처리)|

---

### 7-2. 상태값 정의

**대조 상태 (`verification.status`)**

|값|의미|
|---|---|
|pending|대조 대기 중|
|processing|대조 처리 중|
|completed|대조 완료|
|failed|대조 불가 (대장 미등재, 호실 특정 불가 등)|

**매물 상태 (`listing.status`)**

|값|의미|
|---|---|
|registered|등록됨, 대조 이력 없음|
|verified|완료된 대조 1건 이상 존재|

---

### 7-3. Rate Limiting

- `POST /listings/{id}/verification`: IP당 분당 10회
- 공공데이터 API 일일 호출 쿼터가 있으므로 대장 조회 결과는 지번+동호 기준 24시간 캐시 (`ledger_cache` 테이블)
- 초과 시 `429 TOO_MANY_REQUESTS`

---

### 변경 이력

| 버전  | 날짜         | 내용                                              |
| --- | ---------- | ----------------------------------------------- |
| v1  | 2026-07-09 | 최초 작성 (Week 1~5 로드맵 기준 매물/이미지/분석/리포트/채광 API 설계) |
| v2 | 2026-07-20 | 전면 재작성 (중심축을 광고 표시값 ↔ 공적 장부 대조로 전환, 주소·대장·대조·통계 API 신설) |
| v2.1 | 2026-07-22 | comparisons 필드 타입 정비 (값 문자열화, match → match_status), plat_gb_cd(대지/산 구분) 추가 |