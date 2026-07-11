# 광각 왜곡 데이터셋 수집 조사

작성 범위: Week 1 (AI1)
최종 수정: 2026-07-11

---

## 0. 우리가 필요한 데이터

| 조건 | 이유 |
|---|---|
| 광각/초광각 왜곡이 있는 **실내(부동산) 사진** | 보정 대상 |
| **기준 사물(문틀·타일)** 이 보이는 사진 | 실면적 역산용 |
| 가능하면 **정답(GT)**: 실제 면적 또는 왜곡계수 | 정확도(오차율) 정량 평가용 |

현실: "부동산 광각 사진 + 실면적 정답"을 함께 갖춘 공개 데이터셋은 사실상 없다.
그래서 아래 **3가지 경로를 병행**한다.

---

## 1. 경로 A — 합성 데이터 (권장, 정답이 있음) ⭐

정상(왜곡 적은) 실내 이미지에 **known 왜곡을 인위적으로 적용**해서 만든다.

- 장점: 왜곡계수·원본이 정답으로 존재 → **보정 정확도/오차율을 정량 측정** 가능(발표에 강력).
- 방법: 표준 실내 이미지에 Brown-Conrady/division 모델로 배럴 왜곡을 씌움
  (딥러닝 단일이미지 보정 연구들도 ImageNet/실내 이미지에 합성 왜곡을 적용해 학습함).
- 소스가 될 정상 실내 이미지:
  - 공개 실내 장면 데이터셋(예: 실내 인식/레이아웃용 공개 데이터셋)에서 왜곡 적은 이미지 선별
  - 팀이 직접 촬영한 방 사진(정면·정상 화각)

> Week 2 `src/undistort.py`에 합성 왜곡 생성 유틸을 추가해 이 데이터셋을 만들 예정.

## 2. 경로 B — 부동산 플랫폼 크롤링 (실제 분포, 정답 없음)

실제 매물 광각 사진의 분포를 확보한다. **단, 정답 면적은 대부분 없음** → 정성 평가용.

- 대상: 국내 부동산 앱/사이트(직방, 다방, 네이버 부동산 등)의 매물 사진.
- ⚠️ **저작권·이용약관(ToS) 리스크**:
  - 대부분 사이트는 ToS에서 자동 수집을 금지한다. `robots.txt`도 확인 필요.
  - 캡스톤(연구·교육) 목적 + **비공개·소규모** 사용으로 한정하고, 데이터셋을 레포에 올리지 않는다
    (`data/`는 `.gitignore` 처리).
  - 발표/보고서에는 원본 이미지 대량 게시 대신 **소수 예시 + 출처 표기**로.
  - 가능하면 각 사이트의 **공개 API/오픈 데이터** 유무를 먼저 확인.
- 팀 합의 필요 사항(길유림 PM / 진주영 Backend와):
  - 어느 사이트를, 몇 장, 어떤 방식으로 모을지
  - 개인정보(집주소·전화번호가 사진/워터마크에 있는지) 제거 방침

## 3. 경로 C — 팀 직접 촬영 (정답 확보 최선)

팀원 자취방/기숙사/강의실을 **광각으로 촬영 + 실측(줄자)** 한다.

- 장점: **실제 면적 정답**이 있어 오차율 검증에 가장 확실. 저작권 문제 없음.
- 세트 구성 예: 같은 방을 (1)일반 화각 (2)광각 으로 각각 촬영 + 실제 가로/세로 실측 기록.
- 문틀/타일이 프레임에 들어오도록 촬영.
- 체커보드를 몇 장 같이 찍어두면 그 카메라의 캘리브레이션 정답도 확보(경로 A 소스로도 활용).

---

## 4. 수집 체크리스트 (Week 1~2)

- [ ] 합성 데이터: 정상 실내 이미지 소스 50~100장 확보 → 합성 왜곡 적용 파이프라인 준비
- [ ] 직접 촬영: 방 3~5개 × (일반/광각) + 실측값 기록 (정답셋)
- [ ] 크롤링: 팀 합의 후 소규모 수집, `data/`에 저장(git 미추적), 출처 메모
- [ ] `data/` 폴더 구조 정리: `data/synthetic/`, `data/captured/`, `data/crawled/`, `data/calib/`
- [ ] 데이터 현황을 W1 "산출물 체크"(데이터셋 수집 현황 공유)로 팀에 보고

---

## 5. 라이선스/윤리 메모

- 크롤링 이미지는 **연구·교육용, 비배포** 범위로만 사용.
- 최종 레포·발표자료에는 저작권 안전한 것(직접 촬영·합성·CC 라이선스)을 우선 사용.
- 데이터셋 원본은 git에 커밋하지 않는다(`data/` 미추적).

---

## 참고 자료

- [Automatic Distortion Rectification of Wide-Angle Images (Sensors 2020)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7039389/)
- [Evaluating the Impact of Wide-Angle Lens Distortion on Learning-Based Depth (CVPRW 2021)](https://openaccess.thecvf.com/content/CVPR2021W/OmniCV/papers/Buquet_Evaluating_the_Impact_of_Wide-Angle_Lens_Distortion_on_Learning-Based_Depth_CVPRW_2021_paper.pdf)
- [Blind Geometric Distortion Correction on Images Through Deep Learning (합성 왜곡 학습 예)](https://arxiv.org/pdf/1909.03459)
- [Measuring size of objects in an image with OpenCV — PyImageSearch](https://pyimagesearch.com/2016/03/28/measuring-size-of-objects-in-an-image-with-opencv/)
