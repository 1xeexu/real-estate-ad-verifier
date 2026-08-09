from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from fastapi.responses import JSONResponse

from app.core.database import get_db
from app.core.response import fail, ok
from app.services.ledger_cache_service import get_ledger_data_with_cache
from app.services.ledger_service import (
    LedgerExternalApiError,
    LedgerNotFoundError,
    LedgerServiceError,
)


router = APIRouter(
    prefix="/ledger",
    tags=["ledger"],
)


@router.get("")
def get_ledger(
    sigungu_code: str,
    bjdong_code: str,
    bun: str,
    ji: str,
    plat_gb_cd: str = "0",
    dong_ho: str | None = None,
    db: Session = Depends(get_db),
):
    try:
        result = get_ledger_data_with_cache(
            db,
            sigungu_code=sigungu_code,
            bjdong_code=bjdong_code,
            bun=bun,
            ji=ji,
            plat_gb_cd=plat_gb_cd,
            dong_ho=dong_ho,
        )

    except LedgerNotFoundError:
        return JSONResponse(
            status_code=404,
            content=fail(
                "LEDGER_NOT_FOUND",
                "해당 주소의 건축물대장을 찾을 수 없습니다.",
            ),
        )

    except LedgerExternalApiError:
        return JSONResponse(
            status_code=502,
            content=fail(
                "EXTERNAL_API_ERROR",
                "건축물대장 외부 API 조회에 실패했습니다.",
            ),
        )

    except LedgerServiceError:
        return JSONResponse(
            status_code=500,
            content=fail(
                "LEDGER_SERVICE_ERROR",
                "건축물대장 조회 서비스에서 오류가 발생했습니다.",
            ),
        )

    warning_codes = {
        warning.get("code")
        for warning in result.get("warnings", [])
    }

    # 잘못된 동·호 또는 여러 동에서 같은 호수가 검색된 경우
    if warning_codes & {
        "UNIT_NOT_IDENTIFIABLE",
        "UNIT_AMBIGUOUS",
    }:
        return JSONResponse(
            status_code=422,
            content=fail(
                "UNIT_NOT_IDENTIFIABLE",
                "입력한 동·호의 전용면적을 확인할 수 없습니다.",
            ),
        )

    # UNIT_NOT_SPECIFIED 등의 경고는 데이터와 함께 정상 반환한다.
    return ok(result)