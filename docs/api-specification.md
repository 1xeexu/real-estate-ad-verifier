# Fake Estate AI — API 명세서

버전: v1.1
최종 수정: 2026-07-12
작성 범위: Week 1~5 로드맵 기준

> ⚠️ **v1.1 변경 사항**: 지도교수 1차 피드백에 따라 프로젝트 중심축이 "사진 분석"에서
> "광고 표시값 ↔ 공적 장부(건축물대장·실거래가) 대조"로 바뀌었습니다.
> **8절(건축물대장·실거래가 대조 API)이 신규 핵심 API**이며, 기존 4절(분석 API)의
> `distortion`/`ela`/`gan_detection` 모듈은 **보류 상태**로 스키마만 남겨둡니다
> (사유: EXIF 손실로 왜곡보정 정확도 저하, ELA는 재압축에 취약, GAN탐지는
> "AI생성=허위" 등식이 성립하지 않아 재정의 필요 — `docs/team-weekly-plan.md` 참고).
> `gan_detection`은 "합성 이미지 포함 고지 여부" 확인용으로 축소된 범위로 유지합니다.
>
> ⚠️ **리소스 네이밍 주의**: 2026-07-19 팀 회의 계획에서는 진주영이 이번 주 서버를 만들며
> `/properties` 대신 **`/listings`**, `report`/`registry-check` 대신 **`/verifications`** 를
> 쓰기로 했습니다. 아래 1~8절은 아직 `/properties` 기준(v1 초안)입니다. 실제 라우터가
> `/listings`로 구현되면 이 문서도 함께 맞춰주세요 — 진주영이 구현하며 확정하는 값이
> 우선입니다.

---

## 0. 개요

### Base URL

| 환경     | URL                            |
| ------ | ------------------------------ |
| 로컬 개발  | `http://localhost:8000/api/v1` |
| 배포(예정) | `https://api.fakeestate.ai/v1` |

### 인증 방식

- JWT Bearer Token
- Header: `Authorization: Bearer {access_token}`
- 인증 불필요 API: 회원가입, 로그인, 토큰 재발급

### 공통 응답 포맷

성공:

```json
{
  "success": true,
  "data": { }
}
```

실패:

```json
{
  "success": false,
  "error": {
    "code": "PROPERTY_NOT_FOUND",
    "message": "해당 매물을 찾을 수 없습니다."
  }
}
```

### 공통 에러 코드

|HTTP Status|code|설명|
|---|---|---|
|400|VALIDATION_ERROR|요청 파라미터 형식/필수값 오류|
|401|UNAUTHORIZED|인증 토큰 없음 또는 만료|
|403|FORBIDDEN|권한 없음 (본인 리소스가 아님)|
|404|NOT_FOUND|요청한 리소스 없음|
|409|CONFLICT|상태 충돌 (중복 요청, 이미 처리 중 등)|
|413|PAYLOAD_TOO_LARGE|업로드 파일 용량 초과|
|422|UNPROCESSABLE_ENTITY|형식은 맞지만 처리 불가능한 요청|
|429|TOO_MANY_REQUESTS|요청 횟수 제한 초과|
|500|INTERNAL_SERVER_ERROR|서버 내부 오류|
|502|BAD_GATEWAY|외부 API(Google Maps 등) 연동 오류|

### HTTP 상태 코드 사용 규칙

- POST(생성): **201 Created**
- POST(비동기 작업 접수): **202 Accepted**
- DELETE: **204 No Content**
- 위 코드들은 FastAPI 기본값(200)이 아니므로, 라우터에 `status_code=201/202/204`를 명시적으로 지정해야 합니다.

### Pagination

쿼리 파라미터: `?page=1&size=20` (size 최대 100)

```json
{
  "success": true,
  "data": {
    "items": [ ],
    "page": 1,
    "size": 20,
    "total": 57,
    "total_pages": 3
  }
}
```

### 날짜/시간 형식

ISO 8601, KST(+09:00) 기준. 예: `2026-08-15T14:00:00+09:00`

### 필드 네이밍

JSON 필드는 전부 `snake_case`로 통일합니다. (FastAPI + Pydantic 기본 직렬화 방식과 일치. 프론트에서 camelCase가 필요하면 axios interceptor 등에서 변환하는 것을 추천)

---

## 1. 인증 API

### 1-1. 회원가입

`POST /auth/register`

**Request Body**

```json
{
  "email": "user@ajou.ac.kr",
  "password": "Str0ngP@ss!23",
  "name": "김아주"
}
```

**Response 201 Created**

```json
{
  "success": true,
  "data": {
    "user_id": "usr_3f8a2b",
    "email": "user@ajou.ac.kr",
    "name": "김아주",
    "created_at": "2026-07-09T10:00:00+09:00"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|400|VALIDATION_ERROR|이메일 형식 오류, 비밀번호 8자 미만|
|409|EMAIL_ALREADY_EXISTS|이미 가입된 이메일|

---

### 1-2. 로그인

`POST /auth/login`

**Request Body**

```json
{
  "email": "user@ajou.ac.kr",
  "password": "Str0ngP@ss!23"
}
```

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "Bearer",
    "expires_in": 3600
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|401|INVALID_CREDENTIALS|이메일 또는 비밀번호 불일치|

---

### 1-3. 토큰 재발급

`POST /auth/refresh`

**Request Body**

```json
{ "refresh_token": "eyJhbGciOiJIUzI1NiIs..." }
```

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "expires_in": 3600
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|401|INVALID_REFRESH_TOKEN|토큰 만료 또는 위조됨|

---

## 2. 매물 API

### 2-1. 매물 등록

`POST /properties` 🔒 인증 필요

**Request Body**

```json
{
  "title": "아주대 인근 원룸",
  "address": "경기도 수원시 영통구 월드컵로 206",
  "latitude": 37.2820,
  "longitude": 127.0438,
  "claimed_area_m2": 28.0,
  "description": "역세권, 풀옵션 원룸"
}
```

**Response 201 Created**

```json
{
  "success": true,
  "data": {
    "property_id": "prop_9a1c3e",
    "title": "아주대 인근 원룸",
    "address": "경기도 수원시 영통구 월드컵로 206",
    "latitude": 37.2820,
    "longitude": 127.0438,
    "claimed_area_m2": 28.0,
    "description": "역세권, 풀옵션 원룸",
    "status": "draft",
    "created_at": "2026-07-09T10:00:00+09:00"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|400|VALIDATION_ERROR|title/address 누락, 위경도 범위 초과|
|401|UNAUTHORIZED|인증 토큰 없음/만료|

---

### 2-2. 매물 목록 조회

`GET /properties?page=1&size=20&keyword=원룸`

**Query Parameters**

|이름|타입|필수|설명|
|---|---|---|---|
|page|int|X (기본 1)|페이지 번호|
|size|int|X (기본 20, 최대 100)|페이지당 개수|
|keyword|string|X|제목/주소 검색어|

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "property_id": "prop_9a1c3e",
        "title": "아주대 인근 원룸",
        "address": "경기도 수원시 영통구 월드컵로 206",
        "grade": "B",
        "created_at": "2026-07-09T10:00:00+09:00"
      }
    ],
    "page": 1,
    "size": 20,
    "total": 1,
    "total_pages": 1
  }
}
```

---

### 2-3. 매물 상세 조회

`GET /properties/{property_id}`

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "property_id": "prop_9a1c3e",
    "title": "아주대 인근 원룸",
    "address": "경기도 수원시 영통구 월드컵로 206",
    "latitude": 37.2820,
    "longitude": 127.0438,
    "claimed_area_m2": 28.0,
    "description": "역세권, 풀옵션 원룸",
    "status": "analyzed",
    "images": [
      { "image_id": "img_4a21c9", 
        "image_url": "https://cdn.lenscare.ai/uploads/img_4a21c9.jpg" 
      }
    ],
    "latest_grade": "C",
    "created_at": "2026-07-09T10:00:00+09:00",
    "updated_at": "2026-07-09T10:10:00+09:00"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|404|PROPERTY_NOT_FOUND|존재하지 않는 매물|

---

### 2-4. 매물 수정

`PATCH /properties/{property_id}` 🔒 인증 필요 (본인 매물만)

**Request Body** (일부 필드만 전송 가능)

```json
{ "description": "역세권, 풀옵션 원룸 (즉시 입주 가능)" }
```

**Response 200 OK** — 수정된 매물 전체 반환 (3-3과 동일 포맷)

**에러 케이스**

|Status|code|설명|
|---|---|---|
|403|FORBIDDEN|본인이 등록한 매물이 아님|
|404|PROPERTY_NOT_FOUND|존재하지 않는 매물|

---

### 2-5. 매물 삭제

`DELETE /properties/{property_id}` 🔒 인증 필요 (본인 매물만)

**Response 204 No Content**

**에러 케이스**

|Status|code|설명|
|---|---|---|
|403|FORBIDDEN|본인이 등록한 매물이 아님|
|404|PROPERTY_NOT_FOUND|존재하지 않는 매물|

---

## 3. 이미지 API

### 3-1. 이미지 업로드

`POST /properties/{property_id}/images` 🔒 인증 필요 `Content-Type: multipart/form-data`

**Request**

|필드|타입|필수|설명|
|---|---|---|---|
|image|file|O|jpg/png, 최대 10MB|

**Response 201 Created**

```json
{
  "success": true,
  "data": {
    "image_id": "img_4a21c9",
    "property_id": "prop_9a1c3e",
    "image_url": "https://cdn.lenscare.ai/uploads/img_4a21c9.jpg",
    "width": 4032,
    "height": 3024,
    "uploaded_at": "2026-07-09T10:05:00+09:00"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|400|INVALID_FILE_TYPE|jpg/png 외 형식 업로드|
|404|PROPERTY_NOT_FOUND|존재하지 않는 매물|
|413|FILE_TOO_LARGE|10MB 초과|
|422|IMAGE_RESOLUTION_TOO_LOW|분석 최소 해상도(800x600) 미달|

---

### 3-2. 매물 이미지 목록 조회

`GET /properties/{property_id}/images`

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "image_id": "img_4a21c9",
        "image_url": "https://cdn.lenscare.ai/uploads/img_4a21c9.jpg",
        "width": 4032,
        "height": 3024,
        "latest_analysis_status": "completed",
        "uploaded_at": "2026-07-09T10:05:00+09:00"
      }
    ]
  }
}
```

---

### 3-3. 이미지 삭제

`DELETE /images/{image_id}` 🔒 인증 필요

**Response 204 No Content**

**에러 케이스**

|Status|code|설명|
|---|---|---|
|404|IMAGE_NOT_FOUND|존재하지 않는 이미지|
|409|IMAGE_ANALYSIS_IN_PROGRESS|분석 진행 중인 이미지는 삭제 불가|

---

## 4. 분석 API (이미지 기반, v1.1 기준 대부분 보류)

> `distortion`, `ela`는 1차 발표 범위에서 보류. `gan_detection`만 "합성 이미지 포함
> 고지 여부" 확인용으로 축소된 범위로 유지(범위 확정 전까지 스키마는 잠정).
> 핵심 흐름은 8절(건축물대장·실거래가 대조)을 우선 구현할 것.

### 4-1. 분석 요청

`POST /images/{image_id}/analysis` 🔒 인증 필요

**Request Body**

```json
{ "modules": ["gan_detection"] }
```

- `modules` 생략 시 기본값 `["gan_detection"]` (`distortion`/`ela`는 보류 — 요청 시 `422 UNSUPPORTED_MODULE`)
- 지원값(v1.1 기준): `gan_detection`. `distortion`, `ela`는 스키마만 유지, 재개 여부 미정

**Response 202 Accepted**

```json
{
  "success": true,
  "data": {
    "analysis_id": "an_8f3d2b1c",
    "image_id": "img_4a21c9",
    "status": "pending",
    "requested_modules": ["distortion", "ela", "gan_detection"],
    "created_at": "2026-07-09T10:06:00+09:00"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|404|IMAGE_NOT_FOUND|존재하지 않는 이미지|
|409|ANALYSIS_IN_PROGRESS|동일 이미지에 대해 이미 진행 중인 분석 존재|
|422|UNSUPPORTED_MODULE|지원하지 않는 모듈명 요청|

---

### 4-2. 분석 상태/결과 조회

`GET /analysis/{analysis_id}` (프론트에서 이 엔드포인트를 polling)

**Response 200 OK — 처리 중**

```json
{
  "success": true,
  "data": {
    "analysis_id": "an_8f3d2b1c",
    "status": "processing",
    "progress": 45
  }
}
```

> `progress` 필드는 optional 구현입니다. 최소 구현 시 생략 가능합니다.

**Response 200 OK — 완료**

```json
{
  "success": true,
  "data": {
    "analysis_id": "an_8f3d2b1c",
    "image_id": "img_4a21c9",
    "status": "completed",
    "requested_modules": ["distortion", "ela", "gan_detection"],
    "distortion": {
      "reference_image": "corrected",
      "distortion_coefficient": 0.42,
      "detected_reference_objects": [
        {
          "label": "door_frame",
          "bbox": { "x_min": 0.12, "y_min": 0.30, "x_max": 0.28, "y_max": 0.95 },
          "assumed_real_width_cm": 90
        }
      ],
      "estimated_area_m2": 24.3,
      "claimed_area_m2": 28.0,
      "area_diff_percent": 13.2,
      "exaggerated_regions": [
        { "bbox": { "x_min": 0.55, "y_min": 0.10, "x_max": 0.95, "y_max": 0.60 }, "severity": "high" }
      ]
    },
    "ela": {
      "edit_score": 78,
      "edited_regions": [
        {
          "bbox": { "x_min": 0.40, "y_min": 0.05, "x_max": 0.60, "y_max": 0.25 },
          "type": "wallpaper_defect_suspected",
          "confidence": 0.81
        }
      ]
    },
    "gan_detection": {
      "ai_generated_probability": 0.12,
      "verdict": "real"
    },
    "created_at": "2026-07-09T10:06:00+09:00",
    "completed_at": "2026-07-09T10:06:47+09:00"
  }
}
```

**Response 200 OK — 실패**

```json
{
  "success": true,
  "data": {
    "analysis_id": "an_8f3d2b1c",
    "status": "failed",
    "error_detail": {
      "code": "NO_REFERENCE_OBJECT_DETECTED",
      "message": "표준 사물(문틀/타일)을 인식하지 못해 실면적 역산이 불가능합니다."
    }
  }
}
```

> 처리 자체는 정상 완료됐고 결과가 "실패"인 경우이므로 HTTP 상태 코드는 200을 유지하고, 실패 사유는 `data.status`와 `data.error_detail`로 표현합니다. (요청 자체가 잘못된 것과 구분)

**에러 케이스** (요청 자체가 잘못된 경우)

|Status|code|설명|
|---|---|---|
|404|ANALYSIS_NOT_FOUND|존재하지 않는 analysis_id|

---

## 5. 채광 시뮬레이션 API (보류, 10/8 확장 계획으로 이관)

> 위경도·방위만으로는 주변 건물 차폐가 반영되지 않아 원룸 밀집지에서 부정확함.
> 3D 건물 데이터(브이월드 등) 확보가 선행되어야 하며 1차 발표(8/22) 범위에는 포함하지 않음.

### 5-1. 채광 시뮬레이션 요청

`POST /properties/{property_id}/sunlight`

사용자가 지정하는 날짜/시간에 따라 결과가 달라지는 인터랙티브 기능이라, 정적 분석 파이프라인(왜곡보정/ELA/GAN탐지)과 분리해 별도 엔드포인트로 설계했습니다.

**Request Body**

```json
{ "date": "2026-08-15", "time": "14:00" }
```

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "property_id": "prop_9a1c3e",
    "date": "2026-08-15",
    "time": "14:00",
    "sun_azimuth": 235.4,
    "sun_altitude": 52.1,
    "estimated_daylight_hours": 6.5,
    "visualization_url": "https://cdn.lenscare.ai/sunlight/prop_9a1c3e_20260815_1400.png"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|400|VALIDATION_ERROR|날짜/시간 형식 오류|
|404|LOCATION_NOT_SET|매물에 위경도 정보 없음|
|502|EXTERNAL_API_ERROR|Google Maps API 응답 실패/쿼터 초과|

---

## 6. 통합 리포트 API

> ⚠️ **v1.1 재검토 필요**: 아래 `trust_score`/`grade`는 v1 초안이며, "허위 가능성 80%" 식
> 판정형 표현은 명예훼손·업무방해 리스크로 지양하기로 했습니다(README "표현 가이드라인" 참고).
> 실제 구현 시에는 점수/등급 대신 **7절의 대조 결과(불일치 항목 목록)를 그대로 나열**하는
> 방향을 제안합니다. 최종 스키마는 Backend·PM 협의로 확정해주세요.

### 6-1. 매물 리포트 조회

`GET /properties/{property_id}/report`

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "property_id": "prop_9a1c3e",
    "trust_score": 62,
    "grade": "C",
    "grade_label": "주의",
    "summary": {
      "distortion_avg_diff_percent": 13.2,
      "ela_avg_edit_score": 78,
      "gan_detected_image_count": 0
    },
    "image_reports": [
      { "image_id": "img_4a21c9", "analysis_id": "an_8f3d2b1c", "grade": "C" }
    ],
    "generated_at": "2026-07-09T10:07:00+09:00"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|404|PROPERTY_NOT_FOUND|존재하지 않는 매물|
|422|NO_COMPLETED_ANALYSIS|완료된 분석 결과가 없어 리포트 생성 불가|

---

## 7. 건축물대장·실거래가 대조 API (신규 핵심, v1.1)

> 사진에서 면적을 추정하지 않습니다. 광고 표시값을 국토교통부 공공데이터와 대조합니다.
> 참고 구현: 파이썬 `PublicDataReader` 라이브러리의 `BuildingLedger` 클래스.
> 대장 조회는 지번 기준이므로, 도로명주소 → 지번 변환 단계가 선행되어야 합니다.

### 7-1. 건축물대장 대조 조회

`GET /properties/{property_id}/registry-check` 🔒 인증 필요

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "property_id": "prop_9a1c3e",
    "registry": {
      "exclusive_area_m2": 24.3,
      "floor": -1,
      "main_usage": "다가구주택",
      "approval_date": "2011-03-15"
    },
    "claimed": {
      "area_m2": 28.0,
      "floor_label": "2층",
      "usage_label": "신축급"
    },
    "mismatches": [
      { "field": "area_m2", "claimed": 28.0, "registry": 24.3, "diff_percent": 15.2 },
      { "field": "floor", "claimed": "2층", "registry": "지하1층(반지하)" }
    ],
    "checked_at": "2026-07-17T10:00:00+09:00"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|404|PROPERTY_NOT_FOUND|존재하지 않는 매물|
|404|REGISTRY_NOT_FOUND|해당 주소의 건축물대장을 찾을 수 없음(지번 변환 실패 포함)|
|502|REGISTRY_API_ERROR|건축HUB API 응답 실패|

### 7-2. 실거래가 대조 조회

`GET /properties/{property_id}/market-price-check` 🔒 인증 필요

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "property_id": "prop_9a1c3e",
    "claimed_price_monthly": 300000,
    "nearby_market_price": {
      "average_monthly": 450000,
      "sample_count": 12,
      "radius_m": 500
    },
    "price_diff_percent": -33.3,
    "bait_listing_signal": true,
    "checked_at": "2026-07-17T10:00:00+09:00"
  }
}
```

- `bait_listing_signal`: 시세 대비 현저히 저렴할 때 `true` (임계값은 실측 데이터로 조정 예정)

**에러 케이스**

|Status|code|설명|
|---|---|---|
|404|PROPERTY_NOT_FOUND|존재하지 않는 매물|
|422|INSUFFICIENT_MARKET_DATA|인근 실거래 표본이 부족함|

### 7-3. 광고 텍스트 분석

`GET /properties/{property_id}/text-check` 🔒 인증 필요

**Response 200 OK**

```json
{
  "success": true,
  "data": {
    "property_id": "prop_9a1c3e",
    "disclosure_violations": [
      { "field": "orientation", "issue": "향(방향) 표시 누락", "law_ref": "공인중개사법 제18조의2" }
    ],
    "exaggerated_phrases": [
      { "phrase": "역세권", "note": "최인접 역까지 도보 15분 이상" }
    ],
    "liability_waiver_phrases": [
      "실제 모습은 사진과 다를 수 있습니다"
    ],
    "checked_at": "2026-07-17T10:00:00+09:00"
  }
}
```

**에러 케이스**

|Status|code|설명|
|---|---|---|
|404|PROPERTY_NOT_FOUND|존재하지 않는 매물|

---

## 8. Appendix

### 8-1. 등급 산정 기준 — v1.1에서 보류 (제안값, 재검토 필요)

⚠️ 이 등급표는 사진 기반(왜곡 오차율) 채점 방식의 v1 초안입니다. v1.1에서는
"허위 가능성 등급"을 매기는 방식 자체를 지양하기로 했으므로(README "표현 가이드라인"),
그대로 쓰지 말고 7절의 대조 결과(불일치 항목 나열) 방식으로 대체할지 Backend·PM이 재검토해주세요.

|trust_score|grade|grade_label|
|---|---|---|
|90~100|A|안전|
|70~89|B|양호|
|50~69|C|주의|
|30~49|D|위험|
|0~29|F|매우 위험|

### 8-2. 상태값 정의

**분석 상태 (`analysis.status`)**

|값|의미|
|---|---|
|pending|분석 대기 중|
|processing|분석 처리 중|
|completed|분석 완료|
|failed|분석 실패|

**매물 상태 (`property.status`)**

|값|의미|
|---|---|
|draft|분석 이력 없음|
|analyzed|분석 완료된 이미지 1개 이상 존재|

### 8-3. Rate Limiting (제안)

- `POST /images/{image_id}/analysis`: 사용자당 분당 10회
- `GET /properties/{property_id}/registry-check`: 건축HUB API 쿼터 보호를 위해 매물당 캐싱(TTL 24h) 권장
- 초과 시 `429 TOO_MANY_REQUESTS`

### 8-4. 향후 고려사항

- 분석 완료 알림을 polling 대신 WebSocket/SSE로 전환하면 서버 부하를 줄이고 실시간성을 높일 수 있습니다. 다만 MVP 범위에서는 polling으로 충분합니다.
- 배포 환경 헬스체크용 `GET /health` 엔드포인트 추가 추천 (인증 불필요, 단순 200 OK 응답)
- FastAPI는 라우터만 정의하면 `/docs`에서 Swagger UI가 자동 생성되므로, 이 명세서의 필드를 Pydantic 모델로 옮기면 문서와 코드가 항상 일치하게 유지할 수 있습니다.
- 건축HUB API는 신청 후 통상 1~2시간, 일부 서비스는 1~2일 소요 → 가능한 빨리 활용신청 필요.

### 변경 이력

| 버전   | 날짜         | 내용                                                                 |
| ---- | ---------- | -------------------------------------------------------------------- |
| v1   | 2026-07-09 | 최초 작성 (Week 1~5 로드맵 기준 매물/이미지/분석/리포트/채광 API 설계)                    |
| v1.1 | 2026-07-12 | 지도교수 피드백 반영. 7절(건축물대장·실거래가·텍스트 대조 API) 신규 추가, 4/5/6절 사진 기반 API 보류 표시 |
