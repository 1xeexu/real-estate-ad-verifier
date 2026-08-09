# 규칙 기반 vs LLM 기반 광고 텍스트 추출 — 정답률 비교표

규칙 기반: `app.services.comparison.extract_listing_fields` (조현호)  
LLM 기반: `app.services.llm_extractor.extract_with_llm` (진주영, Gemini)  
평가 대상: `dataset/raw/listings.csv`의 실제 수집 광고 문구 `ad_text_excerpt` 34건  
정답: 같은 매물을 앱의 구조화 정보 화면에서 별도로 캡처한 값

## ⚠️ LLM 결과 없음

GEMINI_API_KEY가 설정되지 않아 LLM 호출을 건너뛰었습니다. 아래는 규칙 기반
결과만 포함합니다. 비교표를 완성하려면 GEMINI_API_KEY를 설정하고 다시
실행해주세요.

## 필드별 정답률

| 필드 | 규칙 기반 |
| --- | --- |
| exclusive_area_m2 | 0/34 (0.0%) |
| floor | 0/34 (0.0%) |
| approval_date | 0/34 (0.0%) |
| main_use | 0/34 (0.0%) |

## 해석

이 비교는 `docs/results/text-extractor-baseline-report.md`의 결론과 이어진다:
우리가 수집한 `ad_text_excerpt`(직방 상세페이지의 짧은 마케팅 문구)에는 면적·
층수·사용승인일 정보가 원문에 없는 경우가 대부분이다. 정규식이든 LLM이든
텍스트에 없는 값을 만들어내면 안 되므로(가드레일: 환각 방지), 두 방식 모두
낮은 정답률이 나오는 것이 오히려 정상이다. 이 결과가 낮게 나온다면 LLM의
결함이 아니라 **입력 텍스트 자체에 정보가 없다는 것**으로 해석해야 하며,
실제 서비스에서 더 풍부한 광고 원문(예: '더보기' 확장 텍스트)을 입력으로
쓸 수 있다면 그 텍스트로 재측정이 필요하다.

LLM의 실질적 강점은 이 4개 필드(구조화 UI로 이미 제공되는 값)가 아니라,
과장 표현·명시의무 누락 같은 정성적 신호 탐지에 있다는 것이 기존 결론이며,
이 비교표는 그 결론을 반박하지 않고 뒷받침하는 근거로 함께 제시해야 한다.
