from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import unquote

import requests
from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

SERVICE_KEY = os.getenv("BUILDING_LEDGER_API_KEY", "").strip()

if not SERVICE_KEY:
    raise RuntimeError(
        "BUILDING_LEDGER_API_KEY가 없습니다. backend/.env를 확인하세요."
    )

BASE_URL = (
    "https://apis.data.go.kr/"
    "1613000/BldRgstHubService"
)

ENDPOINTS = {
    "표제부": "getBrTitleInfo",
    "층별개요": "getBrFlrOulnInfo",
    "전유부": "getBrExposInfo",
    "전유공용면적": "getBrExposPubuseAreaInfo",
}

COMMON_PARAMS = {
    "serviceKey": unquote(SERVICE_KEY),
    "pageNo": "1",
    "numOfRows": "5",
    "sigunguCd": "41135",
    "bjdongCd": "11000",
    "platGbCd": "0",
    "bun": "0542",
    "ji": "0000",
    "_type": "json",
}

IMPORTANT_KEYS = [
    "platPlc",
    "newPlatPlc",
    "bldNm",
    "dongNm",
    "hoNm",
    "mgmBldrgstPk",
    "mgmUpBldrgstPk",
    "mainPurpsCdNm",
    "etcPurps",
    "useAprDay",
    "grndFlrCnt",
    "ugrndFlrCnt",
    "flrGbCdNm",
    "flrNo",
    "flrNoNm",
    "exposPubuseGbCdNm",
    "area",
]


def extract_items(payload: dict) -> tuple[list[dict], int]:
    response_data = payload.get("response", {})
    header = response_data.get("header", {})
    body = response_data.get("body", {})

    result_code = str(header.get("resultCode", ""))
    result_message = header.get("resultMsg")

    if result_code != "00":
        raise RuntimeError(
            f"API 오류: {result_code} / {result_message}"
        )

    total_count = int(body.get("totalCount") or 0)
    items_wrapper = body.get("items")

    if not items_wrapper or not isinstance(items_wrapper, dict):
        return [], total_count

    items = items_wrapper.get("item", [])

    if isinstance(items, dict):
        items = [items]

    if not isinstance(items, list):
        return [], total_count

    return items, total_count


def inspect_endpoint(label: str, endpoint: str) -> None:
    url = f"{BASE_URL}/{endpoint}"

    response = requests.get(
        url,
        params=COMMON_PARAMS,
        timeout=30,
    )
    response.raise_for_status()

    try:
        payload = response.json()
    except requests.JSONDecodeError as exc:
        print(f"\n[{label}] JSON 파싱 실패")
        print(response.text[:500])
        raise RuntimeError(
            f"{label} 응답이 JSON이 아닙니다."
        ) from exc

    items, total_count = extract_items(payload)

    print("\n" + "=" * 70)
    print(f"[{label}]")
    print("HTTP 상태:", response.status_code)
    print("전체 데이터 수:", total_count)
    print("현재 페이지 데이터 수:", len(items))

    if not items:
        print("조회된 데이터가 없습니다.")
        return

    first = items[0]

    print("\n첫 번째 행의 주요 값:")
    for key in IMPORTANT_KEYS:
        if key in first:
            print(f"- {key}: {first.get(key)!r}")

    print("\n전체 컬럼:")
    print(sorted(first.keys()))


def main() -> None:
    for label, endpoint in ENDPOINTS.items():
        try:
            inspect_endpoint(label, endpoint)

        except requests.HTTPError as exc:
            # exc를 직접 출력하면 serviceKey가 포함된 URL이
            # 함께 노출될 수 있으므로 상태 코드만 출력한다.
            response = exc.response

            if response is not None:
                status_code = response.status_code
            else:
                status_code = "unknown"

            print("\n" + "=" * 70)
            print(f"[{label}] 조회 실패: HTTP {status_code}")

        except requests.RequestException as exc:
            # 요청 URL이나 예외 메시지는 출력하지 않고
            # 오류 종류만 출력한다.
            print("\n" + "=" * 70)
            print(
                f"[{label}] 통신 실패: "
                f"{type(exc).__name__}"
            )

        except Exception as exc:
            # 예상하지 못한 오류도 오류 종류만 출력한다.
            print("\n" + "=" * 70)
            print(
                f"[{label}] 처리 실패: "
                f"{type(exc).__name__}"
            )


if __name__ == "__main__":
    main()