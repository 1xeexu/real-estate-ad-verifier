# Fake Estate AI — API 명세서

버전: v1
최종 수정: 2026-07-09
작성 범위: Week 1~5 로드맵 기준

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

## 4. 분석 API

### 4-1. 분석 요청

`POST /images/{image_id}/analysis` 🔒 인증 필요

**Request Body**

```json
{ "modules": ["distortion", "ela", "gan_detection"] }
```

- `modules` 생략 시 기본값 `["distortion", "ela"]` (GAN탐지는 optional 기능이므로 기본 제외 추천)
- 지원값: `distortion`, `ela`, `gan_detection`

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

## 5. 채광 시뮬레이션 API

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

## 7. Appendix

### 7-1. 등급 산정 기준 (제안값, Week 5~6 검증 후 조정 필요)

프로젝트 목표인 "실제 공간 오차율 10% 이내 탐지"와 연결해, `distortion.area_diff_percent`가 10% 이내면 왜곡 관련 감점이 없도록 하는 방향을 제안합니다. 아래 매핑은 초기값이며 실측 데이터로 보정이 필요합니다.

|trust_score|grade|grade_label|
|---|---|---|
|90~100|A|안전|
|70~89|B|양호|
|50~69|C|주의|
|30~49|D|위험|
|0~29|F|매우 위험|

### 7-2. 상태값 정의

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

### 7-3. Rate Limiting (제안)

- `POST /images/{image_id}/analysis`: 사용자당 분당 10회
- 초과 시 `429 TOO_MANY_REQUESTS`

### 7-4. 향후 고려사항

- 분석 완료 알림을 polling 대신 WebSocket/SSE로 전환하면 서버 부하를 줄이고 실시간성을 높일 수 있습니다. 다만 7주 MVP 범위에서는 polling으로 충분합니다.
- 배포 환경 헬스체크용 `GET /health` 엔드포인트 추가 추천 (인증 불필요, 단순 200 OK 응답 — Week 6 배포 안정화 작업 시 유용)
- FastAPI는 라우터만 정의하면 `/docs`에서 Swagger UI가 자동 생성되므로, 이 명세서의 필드를 Pydantic 모델로 옮기면 문서와 코드가 항상 일치하게 유지할 수 있습니다.

### 변경 이력

| 버전  | 날짜         | 내용                                              |
| --- | ---------- | ----------------------------------------------- |
| v1  | 2026-07-09 | 최초 작성 (Week 1~5 로드맵 기준 매물/이미지/분석/리포트/채광 API 설계) |
