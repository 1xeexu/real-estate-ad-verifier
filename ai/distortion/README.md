# [보류] 광각 왜곡 보정 · 실면적 역산

> ⚠️ **2026-07-12: 지도교수 1차 피드백에 따라 이 모듈은 1차 발표(8/22) 범위에서 보류되었습니다.**
> 사유: (1) 플랫폼 업로드 시 EXIF(초점거리 등)가 대부분 제거되어 왜곡 보정에 필요한
> 렌즈 정보를 확보하기 어렵고, (2) 문틀·타일은 실제로 규격이 제각각이라 기준 사물로
> 불안정하며, (3) 무엇보다 국토교통부 건축물대장에 전유면적이 법적으로 확정된 값(오차 0%)
> 으로 이미 존재해 API 한 번으로 조회 가능함. 사진 기반 10% 오차 목표를 감수할 이유가
> 없다는 판단. **폐기가 아니라 보류**이며, 아래 조사·코드는 그대로 남겨둔다.
> 프로젝트 새 방향은 [`docs/team-weekly-plan.md`](../../docs/team-weekly-plan.md) 참고.
> AI1(임윤수)의 새 담당 업무는 `ai/gan_detection/`(이미지 합성 판별, 범위 축소)이다.

---

Fake Estate AI 프로젝트의 (보류된) 광각 왜곡 보정 모듈. 광각 렌즈로 과장된 부동산 사진을 보정하고,
사진 속 **기준 사물(문틀·타일)** 을 이용해 실제 공간 면적을 역산한다.

## 이 모듈이 만드는 것

| 출력 필드 | 설명 | API 명세 위치 |
|---|---|---|
| `distortion_coefficient` | 추정 왜곡 계수 | api-specification.md 4-2 |
| `estimated_area_m2` | 역산한 실제 면적 | 〃 |
| `claimed_area_m2` | 매물이 주장한 면적 | 〃 |
| `area_diff_percent` | 과장률(%) | 〃 |
| `exaggerated_regions` | 면적 부풀림 영역 bbox | 〃 |

> 출력 JSON은 **반드시** `docs/api-specification.md`의 4-2절 스키마를 따른다.
> 기준 사물을 못 찾으면 `NO_REFERENCE_OBJECT_DETECTED` 실패로 처리한다(정상 시나리오).

## 폴더 구조

```text
ai/distortion/
├── README.md                        # 이 파일
├── requirements.txt                 # 의존성
├── research/
│   ├── camera-calibration-notes.md  # 논문·왜곡보정 모델 조사 (Week 1 산출물)
│   └── dataset-survey.md            # 데이터셋 수집 조사 (Week 1 산출물)
├── src/
│   ├── undistort.py                 # OpenCV 캘리브레이션 + 왜곡 보정 스타터
│   └── measure.py                   # 기준 사물 기반 실면적 역산 데모
└── data/                            # 수집 이미지 (git 미추적, .gitkeep만 포함)
```

## 주차별 로드맵 (계획서 기준)

- **Week 1 (지금)**: 데이터셋 수집 + 논문/모델 조사 정리 ← `research/` 2개 문서
- **Week 2**: OpenCV `calibrateCamera`/`undistort` 1차 구현 + YOLO 기준사물 후보 선정
- **Week 3**: 픽셀↔실측 역산 로직 완성, 왜곡보정+면적 파이프라인 통합, 정확도 검증 착수
- **Week 4~5**: 오차율 10% 이내로 개선, 실패 케이스 분석
- **Week 6**: 다수 샘플 최종 검증(정확도 표/그래프)
- GAN 탐지 CNN은 **optional** — 핵심(왜곡·역산) 안정화 후 여유 있을 때만

## 실행 (Week 2부터 본격 사용)

```bash
cd ai/distortion
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 체커보드 캘리브레이션 이미지가 있을 때
python src/undistort.py --calib-dir data/calib --input data/sample.jpg --out out.jpg

# 기준 사물 폭(cm)을 알 때 면적 역산 데모
python src/measure.py --input out.jpg --ref-width-cm 90
```
