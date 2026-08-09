import os
import re
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.ledger_cache import LedgerCache
from app.services.ledger_service import get_ledger_data


DEFAULT_CACHE_TTL_HOURS = 24


def _normalize_dong_ho(dong_ho: str | None) -> str:
    if not dong_ho:
        return ""

    # 캐시 키에서는 공백 차이를 무시한다.
    # 예: "105동 503호" == "105동503호"
    return re.sub(r"\s+", "", dong_ho.strip())


def build_ledger_cache_key(
    sigungu_code: str,
    bjdong_code: str,
    bun: str,
    ji: str,
    plat_gb_cd: str = "0",
    dong_ho: str | None = None,
) -> str:
    """
    같은 건축물대장 요청을 식별하기 위한 캐시 키를 만든다.

    예:
    41135:11000:0:0542:0000:105동503호
    """
    return ":".join(
        [
            sigungu_code.zfill(5),
            bjdong_code.zfill(5),
            plat_gb_cd,
            bun.zfill(4),
            ji.zfill(4),
            _normalize_dong_ho(dong_ho),
        ]
    )


def _get_cache_ttl_hours() -> float:
    raw_value = os.getenv(
        "LEDGER_CACHE_TTL_HOURS",
        str(DEFAULT_CACHE_TTL_HOURS),
    )

    try:
        value = float(raw_value)
    except (TypeError, ValueError):
        return float(DEFAULT_CACHE_TTL_HOURS)

    if value < 0:
        return float(DEFAULT_CACHE_TTL_HOURS)

    return value


def _is_cache_valid(
    cache: LedgerCache,
    ttl_hours: float,
) -> bool:
    if cache.fetched_at is None:
        return False

    expires_at = cache.fetched_at + timedelta(
        hours=ttl_hours,
    )

    return datetime.utcnow() < expires_at


def get_ledger_data_with_cache(
    db: Session,
    *,
    sigungu_code: str,
    bjdong_code: str,
    bun: str,
    ji: str,
    plat_gb_cd: str = "0",
    dong_ho: str | None = None,
    ttl_hours: float | None = None,
) -> dict:
    """
    건축물대장을 캐시 우선으로 조회한다.

    1. 유효한 캐시가 있으면 캐시 반환
    2. 캐시가 없거나 만료됐으면 실제 API 호출
    3. API 호출 성공 시 결과를 저장 또는 갱신
    """
    cache_key = build_ledger_cache_key(
        sigungu_code=sigungu_code,
        bjdong_code=bjdong_code,
        bun=bun,
        ji=ji,
        plat_gb_cd=plat_gb_cd,
        dong_ho=dong_ho,
    )

    cache = (
        db.query(LedgerCache)
        .filter(LedgerCache.address_key == cache_key)
        .one_or_none()
    )

    effective_ttl_hours = (
        _get_cache_ttl_hours()
        if ttl_hours is None
        else ttl_hours
    )

    if (
        cache is not None
        and _is_cache_valid(
            cache,
            effective_ttl_hours,
        )
    ):
        return cache.ledger_json

    # 캐시가 없거나 만료된 경우에만 실제 공공데이터 API 호출
    result = get_ledger_data(
        sigungu_code=sigungu_code,
        bjdong_code=bjdong_code,
        bun=bun,
        ji=ji,
        plat_gb_cd=plat_gb_cd,
        dong_ho=dong_ho,
    )

    now = datetime.utcnow()

    if cache is None:
        cache = LedgerCache(
            address_key=cache_key,
            ledger_json=result,
            fetched_at=now,
        )
        db.add(cache)
    else:
        cache.ledger_json = result
        cache.fetched_at = now

    db.commit()

    return result