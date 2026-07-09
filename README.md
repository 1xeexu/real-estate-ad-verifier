## Fake Estate AI
> **AI 기반 부동산 허위 매물 사진 분석 시스템**

광각 렌즈에 의한 공간 왜곡, AI 생성 이미지, 편집을 통한 결함 은폐 등을 탐지하여 사용자가 보다 신뢰성 있게 부동산 매물을 확인할 수 있도록 지원하는 AI 기반 분석 서비스입니다.

---

## 주요 기능

#### 1. 광각 렌즈 왜곡 보정

* OpenCV 기반 카메라 왜곡 보정
* 문틀, 타일 등 규격화된 객체를 인식하여 실제 공간 크기 추정
* 공간 과장 영역 시각화

#### 2. 편집 흔적 탐지

* ELA(Error Level Analysis)를 활용한 편집 영역 분석
* 곰팡이, 벽지 손상 등의 인위적 수정 흔적 하이라이트

#### 3. AI 생성 이미지 탐지 (optional)

* CNN 기반 실사 / AI 생성 이미지 이진 분류
* 텍스처 반복, 조명 불일치, 창문 왜곡 등의 특징 분석

#### 4. 채광 시뮬레이션 (optional)

* Google Maps API 기반 위경도 분석
* 날짜 및 시간에 따른 실제 채광 상태 시뮬레이션

#### 5. 통합 리포트

* 왜곡률 / 편집 흔적 / AI 생성 확률 / 채광 정보를 종합하여 허위 매물 가능성 등급을 제공

---

## 기술 스택

| 영역 | 스택 |
|---|---|
| Backend | FastAPI, SQLAlchemy, MySQL |
| AI | PyTorch, OpenCV, NumPy, Scikit-learn |
| Frontend | React, Vite |
| 외부 API | Google Maps API |
| 인증 |JWT |

---

## 프로젝트 구조

```text
fake-estate-ai/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── routers/          # API 엔드포인트
│   │   ├── models/           # SQLAlchemy 모델
│   │   ├── schemas/          # Pydantic 스키마
│   │   └── services/         # 비즈니스 로직 (AI 모듈 호출 등)
│   ├── requirements.txt
│   └── .env.example
│
├── ai/
│   ├── distortion/           # 왜곡 보정 + 실면적 역산
│   ├── gan_detection/        # GAN 생성 이미지 탐지 (optional)
│   ├── ela/                  # Error Level Analysis
│   └── sunlight/             # 채광 시뮬레이션 (optional)
│
├── frontend/
│   └── .env.example
│
├── docs/
│   └── api-specification.md  # API 명세서
│
├── dataset/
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
* 백엔드 실행 중에는 Swagger UI도 함께 확인 가능: `https://localhost:8000/docs`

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

## 목표

#### 1차 성과발표 (8월 22일)

* 광각 왜곡 보정 데모
* 실면적 역산
* ELA 편집 흔적 탐지
* 통합 리포트 출력
* Backend API 연동 완료
* (optional) CNN 기반 AI 생성 이미지 탐지
* (optional) 채광 시뮬레이션

---

## 협업 규칙

* 하루 최소 1회 Commit
* 기능 완료 시 Pull Request 생성
* 코드 리뷰 후 Merge
* main 브랜치는 항상 실행 가능한 상태 유지
* API 변경 시 `docs/api-specification.md`도 함께 수정

---

## 팀 구성

| 역할                  | 담당   |
| ------------------- | ---- |
| PM / 기획 / 발표        | 길유림 |
| Backend             | 진주영  |
| AI 1 - 왜곡 보정 / GAN 탐지 | 팀원 A |
| AI 2 - ELA / 채광 시뮬레이션 | 팀원 B |
