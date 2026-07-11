# 카메라 캘리브레이션 · 렌즈 왜곡 보정 조사 정리

작성 범위: Week 1 (AI1) — 광각 왜곡 보정 + 실면적 역산의 이론 배경 정리
최종 수정: 2026-07-11

---

## 0. 우리 문제 정의

부동산 매물 사진은 방을 넓어 보이게 하려고 **광각/초광각 렌즈**로 찍는 경우가 많다.
광각 렌즈는 화면 가장자리를 늘려 공간을 실제보다 넓게 보이게 만든다(배럴 왜곡).

AI1의 목표는 두 단계다.

1. **왜곡 보정(undistortion)**: 휘어진 직선을 펴서 기하학적으로 올바른 이미지로 복원
2. **실면적 역산**: 보정된 이미지에서 크기를 아는 기준 사물로 실제 면적(m²) 추정

핵심 난점: 사진 한 장(단안, monocular)에서 절대 크기를 구하는 것은 **근본적으로
스케일 모호성(scale ambiguity)** 을 갖는다. 기준(reference)이 없으면 픽셀→실측 매핑이
결정되지 않는다. 그래서 "크기를 아는 기준 사물"이 반드시 필요하다.

---

## 1. 렌즈 왜곡 모델

### 1-1. Brown–Conrady 모델 (일반 카메라 표준)

가장 널리 쓰이는 모델. OpenCV 기본 왜곡 모델이기도 하다.
왜곡을 광축 중심으로부터의 거리에 대한 다항식으로 표현한다.

- **방사 왜곡(radial)**: 렌즈가 완벽한 구면이 아니라서 생김 → 직선이 휨(배럴/핀쿠션).
  계수 `k1, k2, k3`.
- **접선 왜곡(tangential)**: 렌즈와 센서가 완벽히 평행하지 않아서 생김. 계수 `p1, p2`.
- 총 5개 파라미터: `(k1, k2, k3, p1, p2)`.

부동산 사진의 "공간 과장"은 주로 **radial(배럴) 왜곡**이 원인이다.

### 1-2. Division 모델

Brown–Conrady의 다항식 대신 분수 형태로 왜곡을 표현. 강한 왜곡을 **적은
계수(때로 1개)** 로 잘 근사해서, 단일 이미지 자동 보정 연구에서 자주 쓰인다.

### 1-3. Fisheye(어안) 모델 — 등거리(equidistant) 투영

FOV가 매우 큰(때로 180° 초과) 어안 렌즈는 일반 다항식 모델이 무너진다.
OpenCV는 3.0부터 별도 `cv2.fisheye` 모듈(파라미터 K, D)을 제공한다.
→ **부동산 초광각 사진이 어안급이면 `cv2.fisheye`를, 일반 광각이면 표준 모델을 쓴다.**
Week 2에 실제 데이터로 어느 모델이 맞는지 판단할 것.

---

## 2. 캘리브레이션 방법

### 2-1. Zhang's Method (2000) — 체커보드 기반 표준

Zhengyou Zhang, *A Flexible New Technique for Camera Calibration*, IEEE TPAMI 2000.

- 평면 패턴(체커보드)을 **2장 이상** 서로 다른 각도로 찍어 관찰만 하면 됨.
  카메라나 패턴을 자유롭게 움직여도 되고, 그 움직임을 알 필요가 없다.
- 방사 왜곡을 모델링하며, **닫힌 해(closed-form) → 비선형 정밀화(MLE)** 2단계.
- 오늘날 가장 널리 구현된 방법. OpenCV `calibrateCamera`가 이 방식.

### 2-2. ⚠️ 우리 프로젝트의 현실 문제

Zhang 방식은 **체커보드 이미지가 있어야** intrinsic/왜곡계수를 구한다.
그런데 **크롤링한 부동산 사진에는 체커보드가 없다.** 카메라 기종도 제각각이다.
→ 매물 사진마다 캘리브레이션을 새로 할 수 없다. 이게 이 프로젝트 최대 리스크.

**대응 전략 (Week 1 결론):**

- (A) **단일 이미지 자동 왜곡 보정**: 체커보드 없이 사진 1장에서 왜곡을 추정.
  - 고전적 접근: 사진 속 **직선(직선이어야 할 문틀/창틀/타일 경계)** 이 펴지도록
    왜곡계수를 최적화(line-based rectification).
  - 딥러닝 접근: CNN이 사진 1장에서 왜곡계수(및 초점거리)를 회귀 추정.
    합성 왜곡 데이터로 학습(ImageNet/실내 이미지에 왜곡을 인위 적용해 GT 확보).
- (B) **합성 데이터로 파이프라인 검증**: 정상 실내 사진에 known 왜곡을 적용하면
    "정답 왜곡계수 + 정답 면적"이 있으므로 정확도(오차율)를 정량 측정 가능. → 데모/발표에 유리.

MVP 권장: **(A)의 line-based + (B) 합성 데이터 검증**으로 시작하고,
딥러닝 보정은 시간이 남으면 확장. (딥러닝 단일이미지 보정은 under-constrained라 난이도 높음.)

---

## 3. OpenCV 도구 정리

| 목적 | 함수 |
|---|---|
| 체커보드 코너 검출 | `cv2.findChessboardCorners`, `cv2.cornerSubPix` |
| 캘리브레이션(표준) | `cv2.calibrateCamera` → `K`(내부행렬), `dist`(왜곡계수) |
| 보정 맵 생성 | `cv2.getOptimalNewCameraMatrix`, `cv2.initUndistortRectifyMap` |
| 보정 적용 | `cv2.undistort` 또는 `cv2.remap` |
| 어안 캘리브레이션 | `cv2.fisheye.calibrate` → `K`, `D` |
| 어안 보정 | `cv2.fisheye.initUndistortRectifyMap` + `cv2.remap` |

주의: 보정 시 `balance`/`alpha` 파라미터로 잘려나가는 픽셀 양과 결과 크기가 달라진다.
보정에 쓴 이미지와 실제 입력의 해상도가 다르면 K를 스케일링해야 한다.

---

## 4. 실면적 역산 (pixels-per-metric)

### 4-1. 기본 원리

크기를 아는 **기준 사물**을 이용해 "픽셀당 실측 길이(pixels-per-metric)" 비율을 구한다.

```
scale (cm/px) = 기준사물_실제폭(cm) / 기준사물_픽셀폭(px)
```

이 scale로 방의 픽셀 크기를 실측(cm)으로 환산 → 면적(m²) 추정.

### 4-2. 기준 사물 후보

부동산 실내에서 **규격이 표준화된** 것:

- **문틀(door frame)**: 표준 폭 약 90cm (계획서·API 명세 가정값과 일치)
- **바닥/벽 타일**: 30cm, 60cm 등 규격
- (보조) 콘센트, 스위치, 표준 문 높이(약 200~210cm)

Week 2~3: YOLO 등 Object Detection으로 문틀/타일을 자동 검출 → bbox 픽셀폭 측정.

### 4-3. 한계와 방어 논리 (발표 대비)

- 스케일 모호성: 기준 사물이 **안 보이면 면적 계산 불가** → `NO_REFERENCE_OBJECT_DETECTED`.
- 원근/기울기: 기준 사물이 카메라 정면이 아니면 픽셀폭이 왜곡됨 → 보정 후 측정 전제.
- 따라서 정확도는 **"기준 사물이 보이고 정면에 가까운 사진"** 조건에서 오차율 X%로 제시.
  발표 Q&A("탐지 정확도 근거")는 이 조건을 명시해 방어한다.

---

## 5. Week 1 결론 (팀 공유용 3줄)

1. 왜곡 모델은 **일반 광각=Brown-Conrady, 초광각=fisheye** 둘 다 준비, 실데이터로 택1.
2. 매물 사진엔 체커보드가 없으므로 **단일 이미지(line-based) 보정 + 합성 데이터 검증**으로 간다.
3. 실면적은 **문틀(≈90cm) 등 기준 사물의 pixels-per-metric** 으로 역산, 기준 없으면 "측정 불가".

---

## 참고 자료

- [Zhang, Z. (2000) A Flexible New Technique for Camera Calibration, IEEE TPAMI](https://www.scirp.org/reference/referencespapers?referenceid=2900735)
- [A Flexible New Technique for Camera Calibration (PDF, Semantic Scholar)](https://pdfs.semanticscholar.org/5008/2ed133aaaf35908889f60392d9515cae286a.pdf)
- [The Innovative Brown-Conrady Model — Tangram Vision](https://www.tangramvision.com/blog/the-innovative-brown-conrady-model)
- [Camera Models Explained — calib.io](https://calib.io/blogs/knowledge-base/camera-models)
- [A Comprehensive Overview of Fish-Eye Camera Distortion Correction Methods (arXiv)](https://arxiv.org/html/2401.00442v2)
- [Deep Single Image Camera Calibration with Radial Distortion (CVPR 2019)](https://openaccess.thecvf.com/content_CVPR_2019/papers/Lopez_Deep_Single_Image_Camera_Calibration_With_Radial_Distortion_CVPR_2019_paper.pdf)
- [Blind Geometric Distortion Correction on Images Through Deep Learning (CVPR 2019)](https://arxiv.org/pdf/1909.03459)
- [Measuring size of objects in an image with OpenCV — PyImageSearch](https://pyimagesearch.com/2016/03/28/measuring-size-of-objects-in-an-image-with-opencv/)
- [Calibrate fisheye lens using OpenCV — Kenneth Jiang](https://medium.com/@kennethjiang/calibrate-fisheye-lens-using-opencv-333b05afa0b0)
- [Camera calibration With OpenCV — OpenCV Documentation](https://vovkos.github.io/doxyrest-showcase/opencv/sphinx_rtd_theme/page_tutorial_camera_calibration.html)
