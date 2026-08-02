from __future__ import annotations

import os
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")

BASE_URL = (
    "https://apis.data.go.kr/"
    "1613000/BldRgstHubService"
)

ENDPOINTS = {
    "title": "getBrTitleInfo",
    "floor": "getBrFlrOulnInfo",
    "unit": "getBrExposInfo",
    "area": "getBrExposPubuseAreaInfo",
}

PAGE_SIZE = 100
TIMEOUT_SECONDS = 30

MAX_RETRIES = 4
RETRY_BASE_SECONDS = 1.0
PAGE_DELAY_SECONDS = 0.2

RETRYABLE_STATUS_CODES = {
    429,
    500,
    502,
    503,
    504,
}

class LedgerServiceError(RuntimeError):
    """건축물대장 서비스 공통 오류."""


class LedgerNotFoundError(LedgerServiceError):
    """조회 주소에 건축물대장이 없는 경우."""


class LedgerExternalApiError(LedgerServiceError):
    """외부 건축물대장 API 호출 오류."""


def _get_service_key() -> str:
    service_key = os.getenv(
        "BUILDING_LEDGER_API_KEY",
        "",
    ).strip()

    if not service_key:
        raise LedgerServiceError(
            "BUILDING_LEDGER_API_KEY가 설정되지 않았습니다."
        )

    return unquote(service_key)


def _extract_items(
    payload: dict,
) -> tuple[list[dict], int]:
    response_data = payload.get("response", {})
    header = response_data.get("header", {})
    body = response_data.get("body", {})

    result_code = str(header.get("resultCode", ""))
    result_message = header.get("resultMsg", "")

    if result_code not in {"00", "000"}:
        raise LedgerExternalApiError(
            f"건축물대장 API 오류: "
            f"{result_code} / {result_message}"
        )

    total_count = int(body.get("totalCount") or 0)
    items_wrapper = body.get("items")

    if not isinstance(items_wrapper, dict):
        return [], total_count

    items = items_wrapper.get("item", [])

    if isinstance(items, dict):
        return [items], total_count

    if not isinstance(items, list):
        return [], total_count

    return items, total_count


def _request_all(
    endpoint: str,
    common_params: dict[str, str],
) -> list[dict]:
    """
    하나의 건축물대장 API를 모든 페이지에 걸쳐 조회한다.

    429, 500, 502, 503, 504 오류는 일시적인 외부 API
    문제일 수 있으므로 지수 백오프로 재시도한다.
    """
    service_key = _get_service_key()

    all_items: list[dict] = []
    page_no = 1

    while True:
        params = {
            "serviceKey": service_key,
            "pageNo": str(page_no),
            "numOfRows": str(PAGE_SIZE),
            "_type": "json",
            **common_params,
        }

        response: requests.Response | None = None

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = requests.get(
                    f"{BASE_URL}/{endpoint}",
                    params=params,
                    timeout=TIMEOUT_SECONDS,
                )

            except requests.RequestException as exc:
                if attempt >= MAX_RETRIES:
                    raise LedgerExternalApiError(
                        "건축물대장 API 통신에 실패했습니다. "
                        f"endpoint={endpoint}, "
                        f"page={page_no}, "
                        f"error={type(exc).__name__}"
                    ) from exc

                wait_seconds = (
                    RETRY_BASE_SECONDS
                    * (2 ** (attempt - 1))
                )
                time.sleep(wait_seconds)
                continue

            if response.status_code == 200:
                break

            if (
                response.status_code
                in RETRYABLE_STATUS_CODES
                and attempt < MAX_RETRIES
            ):
                wait_seconds = (
                    RETRY_BASE_SECONDS
                    * (2 ** (attempt - 1))
                )
                time.sleep(wait_seconds)
                continue

            # response.url이나 예외 객체 자체는 API 키를
            # 포함할 수 있으므로 출력하지 않는다.
            raise LedgerExternalApiError(
                "건축물대장 API가 오류를 반환했습니다. "
                f"endpoint={endpoint}, "
                f"page={page_no}, "
                f"HTTP {response.status_code}"
            )

        if response is None:
            raise LedgerExternalApiError(
                "건축물대장 API 응답을 받지 못했습니다. "
                f"endpoint={endpoint}, "
                f"page={page_no}"
            )

        if response.status_code != 200:
            raise LedgerExternalApiError(
                "건축물대장 API 재시도가 모두 실패했습니다. "
                f"endpoint={endpoint}, "
                f"page={page_no}, "
                f"HTTP {response.status_code}"
            )

        try:
            payload = response.json()
        except (requests.JSONDecodeError, ValueError) as exc:
            raise LedgerExternalApiError(
                "건축물대장 API 응답이 JSON이 아닙니다. "
                f"endpoint={endpoint}, "
                f"page={page_no}"
            ) from exc

        items, total_count = _extract_items(payload)
        all_items.extend(items)

        if (
            total_count == 0
            or not items
            or len(all_items) >= total_count
        ):
            break

        page_no += 1

        # 공공 API에 연속 요청을 너무 빠르게 보내지 않도록
        # 페이지 사이에 잠깐 대기한다.
        time.sleep(PAGE_DELAY_SECONDS)

    return all_items

def _normalize_dong(value: object) -> str:
    text = str(value or "").strip()
    text = re.sub(r"\s+", "", text)

    if text.endswith("동"):
        text = text[:-1]

    return text


def _normalize_ho(value: object) -> str:
    text = str(value or "").strip()
    text = re.sub(r"\s+", "", text)

    if text.endswith("호"):
        text = text[:-1]

    return text


def _parse_dong_ho(
    dong_ho: str | None,
) -> tuple[str | None, str | None]:
    if not dong_ho:
        return None, None

    text = re.sub(r"\s+", "", dong_ho)

    match = re.fullmatch(
        r"(?P<dong>.+?)동(?P<ho>.+?)호?",
        text,
    )

    if match:
        return (
            _normalize_dong(match.group("dong")),
            _normalize_ho(match.group("ho")),
        )

    # "503호" 또는 "503"처럼 호수만 입력된 경우
    return None, _normalize_ho(text)


def _format_date(value: object) -> str | None:
    digits = re.sub(r"\D", "", str(value or ""))

    if len(digits) != 8:
        return None

    return (
        f"{digits[:4]}-"
        f"{digits[4:6]}-"
        f"{digits[6:8]}"
    )


def _select_title(
    rows: list[dict],
    target_dong: str | None,
) -> dict | None:
    if not rows:
        return None

    if target_dong:
        for row in rows:
            if (
                _normalize_dong(row.get("dongNm"))
                == target_dong
            ):
                return row

        return None

    main_buildings = [
        row
        for row in rows
        if row.get("mainAtchGbCdNm") == "주건축물"
    ]

    return main_buildings[0] if main_buildings else rows[0]


def _floor_label(row: dict) -> str | None:
    if row.get("flrNoNm"):
        return str(row["flrNoNm"])

    floor_number = row.get("flrNo")
    floor_type = row.get("flrGbCdNm")

    if floor_number is None:
        return None

    if floor_type == "지하":
        return f"지하{floor_number}층"

    return f"{floor_number}층"


def _build_floor_overview(
    rows: list[dict],
    target_dong: str | None,
) -> list[dict]:
    result = []

    for row in rows:
        row_dong = _normalize_dong(row.get("dongNm"))

        if target_dong and row_dong != target_dong:
            continue

        result.append(
            {
                "dong": row.get("dongNm"),
                "floor": _floor_label(row),
                "main_purpose": (
                    row.get("etcPurps")
                    or row.get("mainPurpsCdNm")
                ),
                "area_m2": row.get("area"),
            }
        )

    return result


def _build_floor_map(
    unit_rows: list[dict],
) -> dict[tuple[str, str], str | None]:
    result = {}

    for row in unit_rows:
        key = (
            _normalize_dong(row.get("dongNm")),
            _normalize_ho(row.get("hoNm")),
        )
        result[key] = _floor_label(row)

    return result


def _is_multifamily_title(
    title: dict | None,
) -> bool:
    """
    표제부의 주용도 또는 세부 용도에서
    다가구주택 여부를 확인한다.
    """

    if not title:
        return False

    purpose_text = " ".join(
        str(title.get(field) or "")
        for field in (
            "mainPurpsCdNm",
            "etcPurps",
        )
    )

    normalized = re.sub(
        r"\s+",
        "",
        purpose_text,
    )

    return "다가구" in normalized


def _has_registered_exclusive_units(
    area_rows: list[dict],
    target_dong: str | None,
) -> bool:
    """
    대상 건물 또는 동에 호실별 전유면적 자료가
    하나라도 존재하는지 확인한다.
    """

    for row in area_rows:
        row_dong = _normalize_dong(
            row.get("dongNm")
        )

        if (
            target_dong
            and row_dong != target_dong
        ):
            continue

        row_ho = _normalize_ho(
            row.get("hoNm")
        )
        area_type = str(
            row.get("exposPubuseGbCdNm")
            or ""
        ).strip()

        if row_ho and area_type == "전유":
            return True

    return False
def _build_exclusive_areas(
    area_rows: list[dict],
    unit_rows: list[dict],
    target_dong: str | None,
    target_ho: str | None,
    is_multifamily: bool = False,
) -> tuple[list[dict], list[dict]]:
    warnings: list[dict] = []

    if not target_ho:
        warnings.append(
            {
                "code": "UNIT_NOT_SPECIFIED",
                "message": (
                    "동·호 정보가 없어 호실별 "
                    "전용면적을 선택하지 않았습니다."
                ),
            }
        )
        return [], warnings

    grouped: dict[tuple[str, str], dict] = {}
    floor_map = _build_floor_map(unit_rows)

    for row in area_rows:
        row_dong = _normalize_dong(row.get("dongNm"))
        row_ho = _normalize_ho(row.get("hoNm"))

        if row_ho != target_ho:
            continue

        if target_dong and row_dong != target_dong:
            continue

        key = (row_dong, row_ho)

        item = grouped.setdefault(
            key,
            {
                "dong_name": row.get("dongNm"),
                "ho_name": row.get("hoNm"),
                "exclusive_area_m2": 0.0,
                "common_area_m2": 0.0,
                "floor": (
                    row.get("flrNoNm")
                    or floor_map.get(key)
                ),
            },
        )

        try:
            area = float(row.get("area") or 0)
        except (TypeError, ValueError):
            continue

        area_type = str(
            row.get("exposPubuseGbCdNm") or ""
        ).strip()

        if area_type == "전유":
            item["exclusive_area_m2"] += area
        elif area_type == "공용":
            item["common_area_m2"] += area

    # 호수만 입력했는데 여러 동에서 같은 호수가 발견된 경우
    if target_dong is None and len(grouped) > 1:
        warnings.append(
            {
                "code": "UNIT_AMBIGUOUS",
                "message": (
                    "같은 호수가 여러 동에서 발견되었습니다. "
                    "동 정보를 함께 입력해야 합니다."
                ),
            }
        )
        return [], warnings

    if not grouped:
        has_registered_units = (
            _has_registered_exclusive_units(
                area_rows,
                target_dong,
            )
        )

        if (
            is_multifamily
            and not has_registered_units
        ):
            warnings.append(
                {
                    "code": (
                        "MULTIFAMILY_UNIT_"
                        "NOT_REGISTERED"
                    ),
                    "message": (
                        "다가구주택은 호실별 "
                        "전유면적이 건축물대장에 "
                        "개별 등재되지 않을 수 있어 "
                        "확인이 필요합니다."
                    ),
                }
            )
        else:
            warnings.append(
                {
                    "code": (
                        "UNIT_NOT_IDENTIFIABLE"
                    ),
                    "message": (
                        "입력한 동·호와 일치하는 "
                        "전유면적을 찾지 못했습니다."
                    ),
                }
            )

        return [], warnings

    result = []

    for item in grouped.values():
        dong_name = str(item["dong_name"] or "").strip()
        ho_name = str(item["ho_name"] or "").strip()

        if ho_name and not ho_name.endswith("호"):
            ho_name = f"{ho_name}호"

        dong_ho_value = " ".join(
            value
            for value in (dong_name, ho_name)
            if value
        )

        result.append(
            {
                "dong_ho": dong_ho_value,
                "exclusive_area_m2": round(
                    item["exclusive_area_m2"],
                    4,
                ),
                "common_area_m2": round(
                    item["common_area_m2"],
                    4,
                ),
                "floor": item["floor"],
            }
        )

    return result, warnings


def get_ledger_data(
    sigungu_code: str,
    bjdong_code: str,
    bun: str,
    ji: str,
    plat_gb_cd: str = "0",
    dong_ho: str | None = None,
    ) -> dict:
    common_params = {
        "sigunguCd": sigungu_code.zfill(5),
        "bjdongCd": bjdong_code.zfill(5),
        "platGbCd": plat_gb_cd,
        "bun": bun.zfill(4),
        "ji": ji.zfill(4),
    }

    title_rows = _request_all(
        ENDPOINTS["title"],
        common_params,
    )

    if not title_rows:
        raise LedgerNotFoundError(
            "해당 주소의 건축물대장을 찾을 수 없습니다."
        )

    target_dong, target_ho = _parse_dong_ho(dong_ho)

    floor_rows = _request_all(
        ENDPOINTS["floor"],
        common_params,
    )

    # 동·호가 입력된 경우에만 대용량 호실 데이터를 조회한다.
    if dong_ho:
        unit_rows = _request_all(
            ENDPOINTS["unit"],
            common_params,
        )
        area_rows = _request_all(
            ENDPOINTS["area"],
            common_params,
        )
    else:
        unit_rows = []
        area_rows = []

    warnings: list[dict] = []

    selected_title = _select_title(
        title_rows,
        target_dong,
    )

    is_multifamily = _is_multifamily_title(
        selected_title
    )

    if selected_title is None:
        warnings.append(
            {
                "code": "BUILDING_DONG_NOT_FOUND",
                "message": (
                    "입력한 동과 일치하는 "
                    "표제부를 찾지 못했습니다."
                ),
            }
        )
        building_info = {}
    else:
        building_info = {
            "dong": selected_title.get("dongNm"),
            "main_purpose": (
                selected_title.get("mainPurpsCdNm")
                or selected_title.get("etcPurps")
            ),
            "detail_purpose": selected_title.get(
                "etcPurps"
            ),
            "approval_date": _format_date(
                selected_title.get("useAprDay")
            ),
            "total_floors_above": selected_title.get(
                "grndFlrCnt"
            ),
            "total_floors_below": selected_title.get(
                "ugrndFlrCnt"
            ),
        }

    exclusive_areas, unit_warnings = _build_exclusive_areas(
        area_rows,
        unit_rows,
        target_dong,
        target_ho,
        is_multifamily,
    )
    warnings.extend(unit_warnings)

    # 첫 표제부는 주소와 건물명 등 공통 정보 추출에 사용한다.
    # 이 코드는 조건문 바깥에 있어야 한다.
    first_title = title_rows[0]

    return {
        "jibun_address": first_title.get("platPlc"),
        "road_address": first_title.get("newPlatPlc"),
        "building_name": first_title.get("bldNm"),
        "exclusive_areas": exclusive_areas,
        "floor_overview": _build_floor_overview(
            floor_rows,
            target_dong,
        ),
        "building_info": building_info,
        "fetched_at": datetime.now(
            ZoneInfo("Asia/Seoul")
        ).isoformat(timespec="seconds"),
        "source": (
            "국토교통부 건축HUB "
            "건축물대장정보 서비스"
        ),
        "warnings": warnings,
    }