"""
실거래가 조회 서비스 — 광고가 vs 인근 지역 실거래 중앙값 대조

담당: 임윤수 (AI1)
API 계약: docs/api-specification.md 4-2 `price_comparison`,
          docs/team-weekly-plan.md 2절 "임윤수 → 시스템" 스키마와 1:1로 맞춤.
          이 서비스는 라우터가 아니라 순수 함수만 제공한다 — 라우터에서 호출해
          그대로 응답 필드에 넣으면 됨 (API 경계 규칙: 외부 API는 service 계층 소관).

데이터 출처: 국토교통부 실거래가 공개시스템 (data.go.kr), PublicDataReader 사용
  - 단독/다가구 전월세: https://www.data.go.kr/data/15126472/openapi.do
  - 오피스텔 전월세:    https://www.data.go.kr/data/15126475/openapi.do
  - 연립다세대 전월세:  https://www.data.go.kr/data/15126473/openapi.do

의존성: pip install PublicDataReader pandas
환경변수: REAL_TRANSACTION_PRICE_API_KEY (data.go.kr에서 발급받은 서비스 키.
          .env.example의 BUILDING_LEDGER_API_KEY와 이름 규칙을 맞춤 — 실제로는
          같은 data.go.kr 계정 키를 재사용해도 되지만, 대장 API와 실거래가 API는
          별도 활용신청 건이라 변수는 분리해둠)
"""
from __future__ import annotations

import os
import statistics
from datetime import date
from pathlib import Path
from typing import Optional

import pandas as pd
from dotenv import load_dotenv
from PublicDataReader import TransactionPrice

# main.py/ledger_service.py/llm_extractor.py와 동일하게, 이 모듈 단독으로
# import되는 경우(스크립트 직접 실행, 테스트 등)에도 .env가 로드되도록 함.
# FastAPI 앱 경유로 쓰일 때는 main.py에서 이미 로드된 값이 있어 아무 효과 없음(안전).
load_dotenv(Path(__file__).parent.parent.parent / ".env")


class PriceServiceConfigError(RuntimeError):
    """실거래가 조회에 필요한 설정(환경변수 등)이 없을 때."""


class PriceServiceDataError(RuntimeError):
    """실거래가 API 응답 형태가 예상과 다를 때 (컬럼명 변경 등)."""


# 수원시 4개 구 시군구코드 (행정표준코드관리시스템 code.go.kr 기준)
SUWON_SIGUNGU_CODE = {
    "장안구": "41111",
    "권선구": "41113",
    "팔달구": "41115",
    "영통구": "41117",
}

# 원룸이 주로 속하는 건축물 유형. 셋을 합쳐서 "동네 소형주택 시세"로 본다.
RENTAL_PROPERTY_TYPES = ["단독다가구", "오피스텔", "연립다세대"]

SOURCE_NAME = "국토교통부 실거래가 공개시스템"

# 원룸 스케일이 아닌 거래(넓은 연립·다세대 등)가 중앙값을 왜곡하지 않도록
# 기본적으로 이 면적 이하만 비교 대상에 포함한다. 우리 dataset/raw/listings.csv
# 수집 결과 기준으로도 대부분 14~30㎡ 사이였음.
DEFAULT_MAX_AREA_M2 = 40.0


def _get_api() -> TransactionPrice:
    service_key = os.environ.get("REAL_TRANSACTION_PRICE_API_KEY")
    if not service_key:
        raise PriceServiceConfigError(
            "REAL_TRANSACTION_PRICE_API_KEY 환경변수가 설정되지 않았습니다. "
            "backend/.env에 data.go.kr에서 발급받은 실거래가 API 키를 추가하세요 "
            "(backend/.env.example 참고)."
        )
    return TransactionPrice(service_key)


def _recent_year_months(months_back: int = 6) -> tuple[str, str]:
    """오늘 기준 최근 months_back개월의 (start_year_month, end_year_month) 문자열 반환."""
    today = date.today()
    end = f"{today.year}{today.month:02d}"
    y, m = today.year, today.month - (months_back - 1)
    while m <= 0:
        m += 12
        y -= 1
    start = f"{y}{m:02d}"
    return start, end


def fetch_nearby_transactions(
    sigungu_code: str,
    bjdong_name: Optional[str] = None,
    months_back: int = 6,
    min_area_m2: Optional[float] = None,
    max_area_m2: Optional[float] = DEFAULT_MAX_AREA_M2,
    property_types: Optional[list[str]] = None,
    trade_type: Optional[str] = None,
) -> pd.DataFrame:
    """시군구코드 기준 최근 N개월 전월세 실거래를 모아 반환.

    bjdong_name을 주면 그 법정동으로 추가 필터링(같은 동네끼리만 비교하기 위함).
    max_area_m2를 주면 그 이하 면적만 남긴다(원룸 스케일 비교 목적, None이면 미적용).
    """
    api = _get_api()
    start_ym, end_ym = _recent_year_months(months_back)
    
    # 조회할 유형: 지정 없으면 전체
    types_to_fetch = property_types if property_types else RENTAL_PROPERTY_TYPES
    
    frames = []
    for property_type in types_to_fetch:
        try:
            df = api.get_data(
                property_type=property_type,
                trade_type="전월세",
                sigungu_code=sigungu_code,
                start_year_month=start_ym,
                end_year_month=end_ym,
            )
        except Exception:
            # 해당 유형 데이터가 없거나 API 일시 오류인 경우 건너뛰고 나머지로 계속
            continue
        if df is not None and not df.empty:
            frames.append(df)

    if not frames:
        return pd.DataFrame()

    result = pd.concat(frames, ignore_index=True)

    if bjdong_name:
        if "법정동" not in result.columns:
            raise PriceServiceDataError(
                f"실거래가 API 응답에 '법정동' 컬럼이 없습니다. 실제 컬럼: {list(result.columns)}. "
                "data.go.kr 응답 스키마가 바뀌었을 수 있습니다 — price_service.py의 컬럼명을 확인하세요."
            )
        result = result[result["법정동"].astype(str).str.strip() == bjdong_name.strip()]

    if max_area_m2 is not None and "전용면적" in result.columns:
        area = pd.to_numeric(result["전용면적"], errors="coerce")
        result = result[area <= max_area_m2]
        
    if trade_type and "월세금액" in result.columns:
        rent = pd.to_numeric(result["월세금액"], errors="coerce").fillna(0)
        if trade_type == "월세":
            result = result[rent > 0]
        elif trade_type == "전세":
            result = result[rent == 0]
            
    return result


def get_price_comparison(
    sigungu_code: str,
    advertised_deposit_krw: int,
    advertised_monthly_rent_krw: int,
    bjdong_name: Optional[str] = None,
    months_back: int = 6,
    min_area_m2: Optional[float] = None,
    max_area_m2: Optional[float] = DEFAULT_MAX_AREA_M2,
    property_types: Optional[list[str]] = None,
    trade_type: Optional[str] = None,
) -> dict:
    """api-specification.md 4-2 `price_comparison` 스키마와 동일한 dict 반환.

    라우터(verification.py 등)에서 그대로 응답 필드에 넣으면 됨.
    """
    df = fetch_nearby_transactions(
        sigungu_code, bjdong_name, months_back,
        min_area_m2, max_area_m2, property_types, trade_type,
    )

    if df.empty:
        return {
            "advertised_deposit_krw": advertised_deposit_krw,
            "advertised_monthly_rent_krw": advertised_monthly_rent_krw,
            "nearby_transactions_count": 0,
            "nearby_median_deposit_krw": None,
            "nearby_median_monthly_rent_krw": None,
            "source": SOURCE_NAME,
            "note": f"최근 {months_back}개월간 인근 실거래 없음",
        }

    missing_cols = [c for c in ("보증금액", "월세금액") if c not in df.columns]
    if missing_cols:
        raise PriceServiceDataError(
            f"실거래가 API 응답에 예상한 컬럼이 없습니다: {missing_cols}. 실제 컬럼: {list(df.columns)}. "
            "data.go.kr 응답 스키마가 바뀌었을 수 있습니다 — price_service.py의 컬럼명을 확인하세요."
        )

    # PublicDataReader는 보증금/월세를 만원 단위로 반환하므로 원 단위로 환산
    deposits_krw = pd.to_numeric(df["보증금액"], errors="coerce").dropna() * 10_000
    rents_krw = pd.to_numeric(df["월세금액"], errors="coerce").dropna() * 10_000

    note = f"인근 {'동일 법정동' if bjdong_name else '동일 시군구'} 원룸 최근 {months_back}개월 실거래 기준"

    return {
        "advertised_deposit_krw": advertised_deposit_krw,
        "advertised_monthly_rent_krw": advertised_monthly_rent_krw,
        "nearby_transactions_count": int(len(df)),
        "nearby_median_deposit_krw": int(statistics.median(deposits_krw)) if len(deposits_krw) else None,
        "nearby_median_monthly_rent_krw": int(statistics.median(rents_krw)) if len(rents_krw) else None,
        "source": SOURCE_NAME,
        "note": note,
    }


def is_bait_signal(comparison: dict, threshold_percent: float = 30.0) -> bool:
    """광고 월세가 인근 중앙값보다 threshold_percent% 이상 저렴하면 미끼매물 의심 신호.

    README 표현 가이드라인에 따라 "판정"용이 아니라 내부 신호로만 쓴다.
    이 함수의 반환값을 그대로 "허위매물"이라고 표시하지 않는다.
    """
    median = comparison.get("nearby_median_monthly_rent_krw")
    advertised = comparison.get("advertised_monthly_rent_krw")
    if not median or not advertised:
        return False
    diff_percent = (median - advertised) / median * 100
    return diff_percent >= threshold_percent


if __name__ == "__main__":
    # 수동 테스트: REAL_TRANSACTION_PRICE_API_KEY 환경변수 설정 후
    #   cd backend && python -m app.services.price_service
    sample = get_price_comparison(
        sigungu_code=SUWON_SIGUNGU_CODE["영통구"],
        bjdong_name="원천동",
        advertised_deposit_krw=5_000_000,
        advertised_monthly_rent_krw=400_000,
    )
    print(sample)
    print("미끼매물 의심 신호:", is_bait_signal(sample))
