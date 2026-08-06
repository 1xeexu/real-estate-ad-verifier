# 합성 라벨 평가셋 — 대조 엔진 정확도 리포트

생성 스크립트: `scripts/generate_synthetic_eval_set.py`  
대조 엔진: `comparison.compare_listing_with_ledger` (조현호)  
평가셋: `dataset/raw/listings.csv` 34건 기반 합성 생성 (random.seed=42, 재현 가능)

## 왜 '합성' 라벨인가

실제 허위매물 확정 라벨은 공개 데이터로 존재하지 않고, 임의로 붙이면 명예훼손
리스크가 있다(README 표현 가이드라인). 대신 우리가 수집한 매물의 표시값을
'정답(장부값)'으로 가정하고, 실제 허위매물 1순위 유형(면적 부풀리기·층수
오기재·신축 과장)을 알고 있는 크기만큼 주입해 '광고값'을 만들었다. 라벨은
우리가 주입했으므로 100% 확실하다 — 대조 엔진이 이 주입값을 정확히 잡아내는지
측정한다.

## 전체 정확도

**204 / 204 건 정답 (100.0%)**

## 케이스 유형별 정확도

| 케이스 유형 | 건수 | 정답 | 정확도 |
| --- | --- | --- | --- |
| genuine | 34 | 34 | 100.0% |
| area_inflation | 34 | 34 | 100.0% |
| area_boundary_under_tolerance | 34 | 34 | 100.0% |
| area_boundary_over_tolerance | 34 | 34 | 100.0% |
| floor_mismatch | 34 | 34 | 100.0% |
| approval_date_exaggeration | 34 | 34 | 100.0% |

## 틀린 케이스

없음 — 전체 케이스 정답.

## 참고

- 상세 케이스별 원자료(원본 주소 포함)는 `dataset/eval/synthetic_eval_set.csv`에 있음(gitignore, 공유 필요 시 팀 드라이브로 전달)
- 이 리포트는 대조 엔진(규칙 기반)의 정확도를 측정한 것. LLM 텍스트 추출과의
  비교는 동일한 평가셋에 추출 단계를 추가해 별도로 측정 예정.
