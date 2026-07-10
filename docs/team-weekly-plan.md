# Fake Estate AI — 상세 실행 계획

버전: v1
최종 수정: 2026-07-10

---

## 0. 개요

* 파일 경로는 README의 프로젝트 구조(`backend/app/...`, `ai/distortion/...`, `ai/ela/...`, `ai/sunlight/...`, `ai/gan_detection/...`)를 그대로 따릅니다. 실제 구현 시 폴더명이 다르면 이 문서도 함꼐 업데이트해주세요.
* 표기된 라이브러리·알고리즘은 예시로, 변경할 경우 이 문서와 `api-specification.md`를 함께 업데이트해주세요.

---

## 1. 팀 구성

| 표기      | 역할                    | 담당  |
| ------- | --------------------- | --- |
| PM      | PM / 기획 / 발표          | 길유림 |
| Backend | Backend               | 진주영 |
| AI 1    | AI 1 — 왜곡 보정 · GAN 탐지 | 임윤수 |
| AI 2    | AI 2 — ELA · 채광 시뮬레이션 | 조현호 |

---

## 2. AI ↔ Backend 데이터

AI가 아래 스키마로 결과를 반환하면 Backend는 그대로 DB 저장 + API 응답에 사용합니다. (전체 응답 예시는 `api-specification.md` 4-2 참고)

**AI 1 → Backend (왜곡 보정 결과)**

```json
{
  "reference_image": "corrected",
  "distortion_coefficient": 0.42,
  "detected_reference_objects": [
    { "label": "door_frame", "bbox": { "x_min": 0.12, "y_min": 0.30, "x_max": 0.28, "y_max": 0.95 }, "assumed_real_width_cm": 90 }
  ],
  "estimated_area_m2": 24.3,
  "area_diff_percent": 13.2,
  "exaggerated_regions": [
    { "bbox": { "x_min": 0.55, "y_min": 0.10, "x_max": 0.95, "y_max": 0.60 }, "severity": "high" }
  ]
}
```

* `bbox`는 정규화 좌표(0.0~1.0, 좌상단 원점)로, 픽셀 좌표 아님에 주의.
* `reference_image`는 이 bbox가 원본(`original`) 기준인지 보정본 (`corrected`) 기준인지 명시.

**AI 2 → Backend (ELA 결과)**

```json
{
  "edit_score": 78,
  "edited_regions": [
    { "bbox": { "x_min": 0.40, "y_min": 0.05, "x_max": 0.60, "y_max": 0.25 }, "type": "wallpaper_defect_suspected", "confidence": 0.81 }
  ]
}
```

**AI 1(optional) → Backend (GAN 탐지 결과)**

```json
{ "ai_generated_probability": 0.12, "verdict": "real" }
```

**AI 2(optional) → Backend (채광 결과)**

```json
{ "sun_azimuth": 235.4, "sun_altitude": 52.1, "estimated_daylight_hours": 6.5, "visualization_url": "https://.../sunlight/xxx.png" }
```

---

## 3. Week 1 (7/6~7/12) — 사전 준비 & 아키텍처 확정

**공통**
- 기술스택 최종 확정
- Github 레포지토리 생성, 브랜치 전략(main/feature) 및 Commit Convention 확정
- Github Issues에 7주 로드맵 등록 (Week별 Milestones 생성)

**PM**
* 국토교통부 허위매물 모니터링 통계자료(2025.10, 대학가 10곳 대상, 1,100건 중 321건 허위·과장) 원문 확보 및 발표자료용 인용 형태로 정리 → `docs/research/problem-statement.md`

**AI 1**
- 광각 왜곡 이미지 데이터셋 수집 (부동산 플랫폼 크롤링/공개 데이터셋)
	- 소스: 직방/다방 등 플랫폼 공개 매물 사진(스크린샷 방식, 크롤링 시 저작권/이용약관 확인) 또는 공개 실내 이미지 데이터셋(예: Structured3D, LSUN bedroom/living room)으로 대체
	- 왜곡이 뚜렷한 사진(광각/어안 느낌) 위주로 선별, 파일명 규칙: `wd_0001.jpg`처럼 일련번호 부여
- 관련 논문/아론 조사: 카메라 캘리브레이션(Zhang's method), 렌즈 왜곡 보정 모델(`cv2.calibrateCamera`/`cv2.undistort`) 사용법 정리
	- 중요 이슈 미리 확인: Zhang's method는 체스보드 패턴 여러 장이 필요한데, 실제 서비스에서는 사용자가 매물 사진 1장만 업로드함 → 체스보드 캘리브레이션 불가능. Week2 착수 전 "표준 사물(문틀 90cm 등) 기반 단일 이미지 왜곡 추정" 대안 방식을 문서로 정리해둘 것
**산출물:** `dataset/raw/` (이미지), `dataset/raw/manifest.csv`(파일명, 출처, 왜곡정도 태그), `docs/research/distortion-methods.md`

**AI 2**
- ELA(Error Level Analysis) 원리 조사: JPEG 재압축 시 원본과의 픽셀 차이가 편집 영역에서 크게 나타나는 원리, 재압축 quality factor(70/90/95)별 결과 차이 비교
- 오픈소스 구현체 조사(예: `ELA` GitHub 레퍼런스 코드) — 원리만 참고, 직접 구현
- 테스트용 이미지 준비: 원본 vs 편집본(포토샵/GIMP로 곰팡이·벽지 손상 부위를 인위적으로 지운 버전) 최소 10쌍
**산출물:** `docs/research/ela-methods.md`, `dataset/ela_samples/{pair_id}_original.jpg`, `dataset/ela_samples/{pair_id}_edited.jpg`

**Backend**
- DB 스키마 설계: `users`, `properties`, `analysis_results` 3개 테이블 (컬럼 상세는 Week 2에서 SQLAlchemy 모델로 구체화)
- 이미지 저장 방식 결정: 로컬 저장 우선(`backend/uploads/`), 배포 단계에서 S3 전환
- `docs/api-specification.md` v1 작성 (인증/매물/이미지/분석/채광/리포트 6개 기능 단위)

---

## 4. Week 2 (7/13~7/19) — 핵심 알고리즘 구현 착수

**PM**
* 발표 스토리라인 초안(문제정의 → 기술접근 → 데모 → 성과지표) 뼈대 작성 → `docs/presentation/outline.md`

**AI 1**
- 렌즈 왜곡 보정 1차 구현 — `ai/distortion/calibration.py`
	- `cv2.calibrateCamera` / `cv2.undistort` 사용, 1주차 조사 결과에 따라 일반적인 스마트폰 광각 카메라 왜곡계수 프리셋으로 우선 구현 (표준 사물 기반 자동 추정은 Week3에서 처리)
- 표준 사물 인식 모델 후보 선정
	- 제안: YOLOv8n(`ultralytics` 패키지, `pip install ultralytics`)
	- COCO 사전학습 모델에는 "문틀(door_frame)" 클래스가 없으므로, 문(`door`)·가구 등 기존 클래스로 대체 인식할지, 소규모 커스텀 라벨링(Roboflow 등으로 50~100장 라벨링 후 fine-tuning)할지 Week3 시작 전 결정 필요 — 이 결정을 Week2 산출물 체크 때 팀 공유
- 왜곡 보정 전/후 비교 시각화 — `ai/distortion/visualize.py` (matplotlib으로 좌우 비교 이미지 생성)
**Definition of Done:** 임의 이미지 10장에 대해 보정 전/후 비교 이미지가 정상 출력됨
**산출물:** `ai/distortion/calibration.py`, `ai/distortion/visualize.py`, `docs/demo/week2/before_after_*.jpg`(10장 이상)

**AI 2**
- ELA 알고리즘 1차 구현 — `ai/ela/ela_core.py`
	- 절차: 원본 이미지를 quality=90으로 JPEG 재압축 저장 → 원본과 재압축본을 `cv2.absdiff`로 픽셀 차이 계산 → 차이값 정규화(0~255) → `cv2.applyColorMap(..., cv2.COLORMAP_JET)`로 heatmap 변환
- 편집 흔적 heatmap 시각화 — `ai/ela/visualize.py` (원본 위에 heatmap을 alpha blending으로 overlay)
**Definition of Done:** Week1에서 준비한 원본/편집본 10쌍에 대해 편집 부위가 heatmap에서 시각적으로 도드라짐을 육안으로로 확인
**산출물:** `ai/ela/ela_core.py`, `ai/ela/visualize.py`, `docs/demo/week2/heatmap_*.jpg`(10장 이상)

**Backend**
- 매물 CRUD API 구현 — `backend/app/routers/properties.py`
	- `POST /properties`, `GET /properties`, `GET /properties/{id}`, `PATCH /properties/{id}`, `DELETE /properties/{id}` (`api-specification.md` 2-1~2-5 참고)
	- SQLAlchemy 모델: `backend/app/models/property.py` (`property_id`, `title`, `address`, `latitude`, `longitude`, `claimed_area_m2`, `description`, `status`, `created_at`, `updated_at`)
- 이미지 업로드 API — `backend/app/routers/images.py`
	- `POST /properties/{property_id}/images` (multipart/form-data), 파일은 `backend/uploads/{image_id}.jpg`에 저장, DB에 `image_id`/`image_url`/`width`/`height` 기록
	- 검증: jpg/png만 허용, 10MB 초과 시 413, 800x600 미만 시 422 (`api-specification.md` 3-1 에러 케이스 참고)
- JWT 인증 — `backend/app/routers/auth.py`, `backend/app/services/auth_service.py`
	- `python-jose` 또는 `pyjwt` 사용, `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh` 구현
* Alembic 마이그레이션 초기 세팅 (`alembic init`, `alembic revision --autogenerate`, `alembic upgrade head`)
**Definition of Done:** Swagger UI(`/docs`)에서 매물 등록→조회→수정→삭제, 이미지 업로드가 전부 200/201/204로 응답
**산출물:** 위 라우터 파일들, Postman/curl 테스트 결과 캡처 또는 `backend/tests/test_properties.py`

---

## 5. Week 3 (7/20~7/26) — 알고리즘 고도화

**PM**
* Week2 산출물(보정 이미지, heatmap) 취합해 중간 공유자료 1페이지 작성 → `docs/presentation/midcheck-week3.md`
* 문제정의 근거자료(Week1 통계)에 팀 자체 목표 수치(공간오차 10% 이내, 사용자 신뢰도 80% 이상) 연결해 스토리라인 보강

**AI 1**
- 표준 사물 인식 → 실측 치수 역산 로직 완성 (픽셀 대 실제 비율 계산)
	- 문틀 표준 규격 가정(폭 약 90cm 또는 210cm 높이 등 실측 기준값 하나를 팀 내 통일), bbox 픽셀 너비 대비 실제 cm 비율 계산 → 이미지 전체의 픽셀-cm 스케일 팩터 도출
- 왜곡보정 + 실면적 계산 파이프라인 통합 — `ai/distortion/pipeline.py`
	- 순서: 이미지 입력 → `calibration.py`로 보정 → 객체 인식(bbox) → 스케일 계산 → 면적 추정
	- 출력은 반드시 본 문서 2번 섹션의 JSON 스키마 형식으로 (`distortion_coefficient`, `detected_reference_objects`, `estimated_area_m2`, `area_diff_percent`, `exaggerated_regions`)
- 과장 영역 하이라이트 구현: `claimed_area_m2`(사용자가 입력한 신고 면적) 대비 `estimated_area_m2` 차이가 10% 이상이면 해당 영역을 `exaggerated_regions`에 bbox로 기록
**Definition of Done:** 파이프라인 함수 하나 호출로 이미지 경로만 넣으면 위 JSON이 그대로 나옴 (Backend에 바로 넘길 수 있는 상태)
**산출물:** `ai/distortion/pipeline.py`, 오차율 1차 측정 결과(표), JSON 출력 샘플 3개 이상

**AI 2**
- ELA 탐지 로직 고도화 — `ai/ela/scorer.py`
	- Heatmap 임계값을 고정값 대신 **Otsu's method**(`cv2.threshold(..., cv2.THRESH_OTSU)`)로 자동 산출
	- `cv2.connectedComponents`로 임계값 초과 영역을 개별 영역으로 분리 → 각 영역의 bbox 추출
- ELA 스코어 수치화(0~100): 임계값 초과 픽셀 비율 또는 heatmap 평균 강도를 0~100으로 정규화하는 공식 정의 및 `docs/research/ela-methods.md`에 공식 기록
- 출력은 본 문서 2번 섹션 JSON 스키마로 (`edit_score`, `edited_regions[{bbox, type, confidence}]`)
**Definition of Done:** 임의 이미지 입력 시 `edit_score` 숫자와 `edited_regions` 리스트가 정상 반환
**산출물:** `ai/ela/scorer.py`, JSON 출력 샘플 3개 이상

**Backend**
- 분석 요청/조회 API stub 구현 — `backend/app/routers/analysis.py`
	- `POST /images/{image_id}/analysis` → 202 Accepted, `analysis_id` 발급, DB에 `status=pending` 레코드 생성 (`api-specification.md` 4-1 참고)
	- `GET /analysis/{analysis_id}` → polling용, 처음엔 AI 모듈이 없으므로 더미 응답고정된 샘플 JSON) 반환하도록 구현해 프론트/통합 테스트가 먼저 진행 가능하게 함
	- AI팀 결과 스키마(본 문서 2번 섹션)를 그대로 응답 필드로 고정 — 나중에 stub만 실제 함수 호출로 교체하면 되도록 설계
- 프론트엔드 연동 인터페이스 확정: polling 주기(예: 2초 간격) 문서화, `docs/api-specification.md`에 이미 반영된 내용 기준으로 PM과 회의
**Definition of Done:** `POST /images/{id}/analysis` 호출 후 `GET /analysis/{id}`를 반복 호출하면 `status`가 `pending→processing→completed`로 바뀌는 흐름이 더미 데이터로라도 재현됨
**산출물:** `analysis.py` stub, 더미 응답 JSON 샘플

**Optional — GAN 탐지 (AI 1)**
* CNN 모델 설계 착수: ResNet18(`torchvision.models.resnet18`, 마지막 FC layer만 2-class로 교체) fine-tuning 방식 제안
- 데이터셋 계획: real(Week1 수집 데이터셋 재사용) vs AI생성(Stable Diffusion/Midjourney 등으로 생성한 실내 이미지, 각 200장 이상 목표)

**Optional — 채광 시뮬레이션 (AI 2)**
* Google Maps API 기본 연동 테스트: Geocoding API로 주소 → 위경도 변환 확인 (API 키는 Backend `.env`의 `GOOGLE_MAPS_API_KEY` 공유받아 사용)
* 태양 위치 계산 라이브러리 조사: `pysolar` (`pysolar.solar.get_altitude`, `get_azimuth`) 사용 제안

---

## 6. Week 4 (7/27~8/2) — CNN 분류모델 + 통합 준비

**PM**
* 중간 성과(왜곡보정 오차율, ELA 정확도) 취합해 발표자료 초안용 그래프 요청사항 AI팀에 전달 (어떤 그래프가 필요한지 명세)
* Q&A 예상 질문 리스트 초안 작성 시작 → `docs/presentation/qna-draft.md`

**AI 1**
- 파이프라인 정확도 개선: 목표 오차율 **10% 이내**에 근접하도록 튜닝 (표준 사물 미인식 시 대체 로직, 스케일 계산 보정)
- 다양한 실제 이미지(최소 15~20장)로 테스트, 실패 케이스 표로 정리: `이미지 파일명 | 실패 원인(예: 문틀 미검출/원근왜곡 혼동) | 개선 방향`
**산출물:** `docs/results/distortion-failure-cases.md`, 개선된 `pipeline.py`

**AI 2**
- ELA 결과 JSON 스키마 최종 확정 (Backend와 필드명 재확인 — 이미 본 문서 2번 섹션과 일치하는지 크로스체크)
- 오탐(false positive) 감소 후처리: 최소 bbox 면적 필터링(너무 작은 노이즈성 영역 제외), JPEG 압축 아티팩트와 실제 편집 흔적을 구분하는 규칙 보완
**산출물:** 개선된 `scorer.py`, 오탐률 개선 전/후 비교표(`docs/results/ela-fp-improvement.md`)

**Backend**
- AI 모델 inference 결과 저장 API 완성
	- `analysis_results` 테이블에 `distortion`/`ela`/`gan_detection` 결과를 JSON 컬럼(MySQL 5.7+ `JSON` 타입) 또는 정규화 테이블로 저장하는 로직 완성
	- `POST /images/{id}/analysis`가 stub 대신 실제 AI 함수(`ai.distortion.pipeline`, `ai.ela.scorer`)를 호출하도록 연결 (동기 함수 호출 → FastAPI `BackgroundTasks`로 비동기 처리)
- 신뢰도 점수 산정 로직 — `backend/app/services/scoring_service.py`
	- 입력: `area_diff_percent`(왜곡), `edit_score`(ELA), 선택적으로 `ai_generated_probability`(GAN)
	- 출력: `trust_score`(0~100), `grade`(A~F) — 매핑 기준은 `api-specification.md` 8-1 등급표 사용 (A:90~100 ... F:0~29)
	- GAN 탐지 필드는 없으면 스킵, 있으면 감점 반영하는 방식으로 optional 확장 가능하게 설계
* 프론트엔드 최소 UI 뼈대: `frontend/src/pages/Upload.jsx`(업로드 폼), `frontend/src/pages/Result.jsx`(결과 페이지) — 스타일링은 이후 보완
**Definition of Done:** 실제 이미지 업로드 → 분석 요청 → polling → `trust_score`/`grade`가 포함된 완료 응답까지 한 번에 재현됨
**산출물:** `scoring_service.py`, 결과 저장 API 테스트 로그

**Optional — GAN 탐지 (AI 1)**
* 데이터셋 라벨링 완료(real/fake 폴더 분리, `torchvision.datasets.ImageFolder` 형식)
- 1차 학습: ResNet18 fine-tuning, 20 epoch 내외, `ai/gan_detection/train.py
**산출물:** 1차 학습 결과(accuracy, loss curve), `ai/gan_detection/model_v1.pth`

**Optional — 채광 시뮬레이션 (AI 2)**
* 채광 계산 로직 구현 — `ai/sunlight/calculator.py`: 위경도 + 날짜/시간 입력 → `pysolar`로 태양 고도각(altitude)/방위각(azimuth) 계산
**산출물:** `calculator.py`, 계산 결과 샘플

---

## 7. Week 5 (8/3~8/9) — 모델 고도화 + 백엔드-프론트 연결

**PM**
* E2E 데모 1차 성공 여부 확인 및 이슈 트래킹 (Backend와 함께 데모 시나리오 리허설 1회)

**AI 1**
- 왜곡보정 최종 검증: **20~30장** 샘플 대상 오차율 평균/표준편차 계산 (`pandas` + `matplotlib`)
**산출물:** `docs/results/distortion-accuracy-final.md` (표+그래프)

**AI 2**
- ELA 최종 검증: 다수 샘플 대상 탐지 정확도(precision/recall) 정리
**산출물:** `docs/results/ela-accuracy-final.md`

**Backend**
- 전체 파이프라인 E2E 연결: 업로드 → 왜곡보정 → ELA → 종합 리포트, stub 완전 제거
- 결과 시각화 API — `GET /properties/{property_id}/report` (`api-specification.md` 6-1), 프론트에서 바로 렌더링 가능한 구조로 응답
- 에러 핸들링: `NO_REFERENCE_OBJECT_DETECTED` 등 AI 실패 케이스를 `status: failed` + `error_detail`로 응답 (200 유지, `api-specification.md` 4-2 참고)
- 처리 대기시간 최적화: 이미지 1장당 전체 처리 시간 측정, 필요 시 이미지 리사이즈 전처리(예: 최대 변 1600px로 축소 후 처리)로 속도 개선
**Definition of Done:** 샘플 이미지 1장으로 업로드부터 통합 리포트 출력까지 에러 없이 1회 통과
**산출물:** E2E 데모 스크린 녹화 또는 스크린샷 시퀀스

**Optional — GAN 탐지 (AI 1)**
* 모델 튜닝 및 성능검증: confusion matrix, accuracy/precision/recall 산출

**Optional — 채광 시뮬레이션 (AI 2)**
* 시각화 완성: 시간대별 일사각을 그래프 또는 평면도 위 화살표로 표시, `visualization_url`로 이미지 저장 후 Backend에 optional 필드로 연동 (`api-specification.md` 5-1)

---

## 8. Week 6 (8/10~8/16) — 통합 테스트 & 발표 준비

**공통**
- 실제 부동산 플랫폼 매물 사진 최소 20~30장으로 전체 파이프라인 테스트
- 탐지 정확도/오차율 데이터 취합 → 목표치(공간오차 10% 이내) 대비 현황 정리
- 엣지케이스 처리: 저해상도 이미지, 세로/가로 방향 오류, 지원하지 않는 형식(webp 등) 등에 대한 예외처리 확인

**PM**
* PPT 초안 작성 시작: 문제정의 → 기술접근 → 데모 → 성과지표 구조로 슬라이드 뼈대 구성
* 팀원별 발표 파트 가배분 (Week7에 확정)

**AI 1 / AI 2**
- 발견된 오류 케이스 최종 보완
- 최종 성능 지표를 표/그래프로 정리(발표자료용 — PM에게 이미지 파일로 전달)
- Optional 기능(GAN탐지/채광) 완성도에 따라: 완성됐으면 통합, 미완성이면 PPT에 "향후 계획"으로 정리

**Backend**
- UI 최종 다듬기: 로딩 상태(스피너/progress bar), 결과 리포트 디자인 개선
- 배포 환경 세팅: 간단하게는 `uvicorn` 프로세스를 서버(또는 팀원 PC)에서 안정적으로 실행, 여유 있으면 `Dockerfile` + `docker-compose.yml`(backend+MySQL)로 컨테이너화
**산출물:** 배포된 데모 URL 또는 로컬 시연 환경(발표 노트북에 사전 세팅 완료)

---

## 9. Week 7 (8/17 ~ 8/22) — 최종 점검 & 발표

- **8/17~8/19**: 전체 시나리오 리허설 (Backend 서버 켜둔 상태로 실제 데모 흐름 반복 테스트)
- **8/20**: PPT 최종본 완성, 발표 스크립트를 팀원별로 배분 (PM 주도, 각자 담당 파트 검토)
- **8/21**: 리허설 최종 1회, Q&A 예상 질문 대비
    - "허위매물 탐지 정확도 근거" → AI 1(오차율 수치+그래프), AI 2(ELA precision/recall) 답변 준비
    - "실제 서비스화 가능성" → Backend가 확장성(DB 인덱싱, 비동기 처리 구조, S3 전환 계획 등) 관점에서 답변 준비
- **8/22**: 1차 성과발표회

---

## 10. Optional 트랙 요약 타임라인

| 주차     | GAN 탐지 (AI 1)                | 채광 시뮬레이션 (AI 2)                      |
| ------ | ---------------------------- | ------------------------------------ |
| Week 3 | CNN(ResNet18) 설계 착수, 데이터셋 계획 | Google Maps API 연동 테스트, `pysolar` 조사 |
| Week 4 | 데이터셋 라벨링 + 1차 학습             | 채광 계산 로직 구현 (`calculator.py`)        |
| Week 5 | 모델 튜닝 및 성능 검증                | 시각화 완성 + Backend optional 필드 연동      |
| Week 6 | 완성도에 따라 통합 또는 "향후 계획"으로 정리   | 완성도에 따라 통합 또는 "향후 계획"으로 정리           |

---

## 변경 이력

| 버전  | 날짜         | 내용                                               |
| --- | ---------- | ------------------------------------------------ |
| v1  | 2026-07-10 | 최초 작성 (원본 7주 계획을 역할별 구체 작업/산출물/JSON 스키마 단위로 상세화) |

