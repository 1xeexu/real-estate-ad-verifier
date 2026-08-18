from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv


BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
OUTPUT_DIR = PROJECT_ROOT / "docs" / "results"

sys.path.insert(0, str(BACKEND_ROOT))

load_dotenv(BACKEND_ROOT / ".env")


from app.services.address_service import resolve_address_to_params
from app.services.comparison_service import run_structured_comparison
from app.services.ledger_risk_service import analyze_ledger_risk
from app.services.ledger_service import get_ledger_data
from app.services.listing_store import load_listings


CORE_FIELDS = (
    "total_floors",
    "approval_date",
    "main_use",
)

FIELD_LABELS = {
    "total_floors": "전체 층수",
    "approval_date": "사용승인일",
    "main_use": "주용도",
}


def percentage(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0

    return round(
        numerator / denominator * 100,
        1,
    )


def save_results(
    details: list[dict],
    summary: dict,
    limit: int | None,
) -> None:
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    suffix = (
        f"limit-{limit}"
        if limit is not None
        else "full"
    )

    csv_path = (
        OUTPUT_DIR
        / f"ledger-evaluation-details-{suffix}.csv"
    )

    json_path = (
        OUTPUT_DIR
        / f"ledger-evaluation-summary-{suffix}.json"
    )

    if details:
        with csv_path.open(
            "w",
            encoding="utf-8-sig",
            newline="",
        ) as f:
            writer = csv.DictWriter(
                f,
                fieldnames=details[0].keys(),
                lineterminator="\n",
            )

            writer.writeheader()
            writer.writerows(details)

    with json_path.open(
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(
            summary,
            f,
            ensure_ascii=False,
            indent=2,
        )

    print("\n[결과 파일]")
    print(f"상세 결과: {csv_path}")
    print(f"요약 결과: {json_path}")


def evaluate(
    limit: int | None,
    delay: float,
) -> None:
    listings = load_listings()

    if limit is not None:
        listings = listings[:limit]

    total = len(listings)

    # 대장 조회 대상 여부
    lookup_eligible = 0
    lookup_not_eligible = 0

    # 대장 조회
    ledger_attempted = 0
    ledger_success = 0
    ledger_failure = 0

    # 실제 외부 API 호출과 중복 주소 재사용 구분
    external_api_calls = 0
    memory_cache_reuse = 0

    # 대조
    comparison_success = 0
    comparison_failure = 0

    listings_with_mismatch = 0
    listings_with_unverifiable = 0
    listings_all_core_unverifiable = 0

    field_status_counts = Counter()
    risk_counts = Counter()
    error_counts = Counter()

    details = []

    # 동일 지번 매물이 여러 개 있는 경우 API 재호출 방지
    ledger_memory_cache = {}

    print(f"\n평가 대상 매물: {total}건")
    print("=" * 60)

    for index, listing in enumerate(
        listings,
        start=1,
    ):
        listing_id = listing.get(
            "listing_id",
            "UNKNOWN",
        )

        address = listing.get(
            "address",
            "",
        )

        detail = {
            "listing_id": listing_id,
            "address": address,

            "lookup_eligibility": "",
            "ledger_status": "",
            "ledger_source": "",
            "comparison_status": "",

            "total_floors_status": "",
            "total_floors_advertised": "",
            "total_floors_ledger": "",

            "approval_date_status": "",
            "approval_date_advertised": "",
            "approval_date_ledger": "",

            "main_use_status": "",
            "main_use_advertised": "",
            "main_use_ledger": "",

            "mismatch_fields": "",
            "unverifiable_fields": "",

            "risk_codes": "",
            "main_purpose": "",
            "detail_purpose": "",

            "error_type": "",
        }

        print(
            f"[{index:>3}/{total}] "
            f"{listing_id} - {address}",
            end=" ... ",
            flush=True,
        )

        # --------------------------------------------------
        # 1. 주소 → 대장 조회 파라미터
        # --------------------------------------------------
        params = resolve_address_to_params(
            address
        )

        if not params:
            lookup_not_eligible += 1

            detail["lookup_eligibility"] = (
                "not_eligible"
            )
            detail["ledger_status"] = (
                "not_attempted"
            )
            detail["comparison_status"] = (
                "not_attempted"
            )

            details.append(detail)

            print("조회 대상 제외 (지번 확인 불가)")
            continue

        lookup_eligible += 1
        ledger_attempted += 1

        detail["lookup_eligibility"] = (
            "eligible"
        )

        ledger_key = (
            params["sigungu_code"],
            params["bjdong_code"],
            params["bun"],
            params["ji"],
        )

        # --------------------------------------------------
        # 2. 건축물대장 조회
        # --------------------------------------------------
        if ledger_key in ledger_memory_cache:
            ledger_data = ledger_memory_cache[
                ledger_key
            ]

            ledger_success += 1
            memory_cache_reuse += 1

            detail["ledger_status"] = "success"
            detail["ledger_source"] = (
                "memory_cache"
            )

        else:
            try:
                external_api_calls += 1

                ledger_data = get_ledger_data(
                    sigungu_code=params[
                        "sigungu_code"
                    ],
                    bjdong_code=params[
                        "bjdong_code"
                    ],
                    bun=params["bun"],
                    ji=params["ji"],
                    dong_ho=None,
                )

                ledger_success += 1

                detail["ledger_status"] = (
                    "success"
                )
                detail["ledger_source"] = (
                    "public_api"
                )

                # 성공한 결과만 캐시
                ledger_memory_cache[
                    ledger_key
                ] = ledger_data

                if delay > 0:
                    time.sleep(delay)

            except Exception as exc:
                ledger_failure += 1

                error_type = type(exc).__name__
                error_counts[error_type] += 1

                detail["ledger_status"] = (
                    "failed"
                )
                detail["ledger_source"] = (
                    "public_api"
                )
                detail["comparison_status"] = (
                    "not_attempted"
                )
                detail["error_type"] = error_type

                details.append(detail)

                print(
                    f"대장 조회 실패 "
                    f"({error_type})"
                )

                if delay > 0:
                    time.sleep(delay)

                continue

        building_info = (
            ledger_data.get("building_info")
            or {}
        )

        detail["main_purpose"] = (
            building_info.get(
                "main_purpose"
            )
            or ""
        )

        detail["detail_purpose"] = (
            building_info.get(
                "detail_purpose"
            )
            or ""
        )

        # --------------------------------------------------
        # 3. 광고 ↔ 대장 대조
        # --------------------------------------------------
        try:
            comparison = (
                run_structured_comparison(
                    listing,
                    ledger_data,
                    dong_ho=None,
                )
            )

            comparison_success += 1

            detail["comparison_status"] = (
                "success"
            )

        except Exception as exc:
            comparison_failure += 1

            error_type = type(exc).__name__

            error_counts[
                f"comparison:{error_type}"
            ] += 1

            detail["comparison_status"] = (
                "failed"
            )

            detail["error_type"] = (
                error_type
            )

            details.append(detail)

            print(
                f"대조 실패 "
                f"({error_type})"
            )

            continue

        comparison_by_field = {
            item.get("field"): item
            for item
            in comparison.get(
                "comparisons",
                [],
            )
            if item.get("field")
        }

        mismatch_fields = []
        unverifiable_fields = []

        # 교수님 피드백 기준 핵심 3개 항목만 평가
        for field in CORE_FIELDS:
            item = comparison_by_field.get(
                field
            )

            if item is None:
                status = "unverifiable"
                advertised_value = ""
                ledger_value = ""
            else:
                status = (
                    item.get("match_status")
                    or "unverifiable"
                )

                advertised_value = item.get(
                    "advertised_value"
                )

                ledger_value = item.get(
                    "ledger_value"
                )

            field_status_counts[
                (field, status)
            ] += 1

            detail[
                f"{field}_status"
            ] = status

            detail[
                f"{field}_advertised"
            ] = (
                ""
                if advertised_value is None
                else advertised_value
            )

            detail[
                f"{field}_ledger"
            ] = (
                ""
                if ledger_value is None
                else ledger_value
            )

            if status == "mismatch":
                mismatch_fields.append(field)

            elif status == "unverifiable":
                unverifiable_fields.append(
                    field
                )

        if mismatch_fields:
            listings_with_mismatch += 1

        if unverifiable_fields:
            listings_with_unverifiable += 1

        if len(unverifiable_fields) == len(
            CORE_FIELDS
        ):
            listings_all_core_unverifiable += 1

        detail["mismatch_fields"] = ";".join(
            mismatch_fields
        )

        detail[
            "unverifiable_fields"
        ] = ";".join(
            unverifiable_fields
        )

        # --------------------------------------------------
        # 4. 대장 기반 위험정보
        # --------------------------------------------------
        ledger_risk = analyze_ledger_risk(
            ledger_data
        )

        signal_codes = sorted(
            {
                signal.get("code")
                for signal
                in ledger_risk.get(
                    "signals",
                    [],
                )
                if signal.get("code")
            }
        )

        detail["risk_codes"] = ";".join(
            signal_codes
        )

        for code in signal_codes:
            risk_counts[code] += 1

        details.append(detail)

        status_messages = []

        if mismatch_fields:
            status_messages.append(
                "불일치:"
                + ",".join(mismatch_fields)
            )

        if signal_codes:
            status_messages.append(
                "위험신호:"
                + ",".join(signal_codes)
            )

        if status_messages:
            print(
                "완료 / "
                + " / ".join(status_messages)
            )
        else:
            print("완료")

    # ------------------------------------------------------
    # 5. 결과 요약
    # ------------------------------------------------------
    field_breakdown = {}

    for field in CORE_FIELDS:
        field_breakdown[field] = {
            "label": FIELD_LABELS[field],
            "match": field_status_counts[
                (field, "match")
            ],
            "mismatch": field_status_counts[
                (field, "mismatch")
            ],
            "unverifiable": field_status_counts[
                (field, "unverifiable")
            ],
        }

    summary = {
        "dataset": {
            "total_listings": total,
        },

        "lookup_eligibility": {
            "eligible": lookup_eligible,
            "not_eligible": (
                lookup_not_eligible
            ),
            "eligible_rate_percent": percentage(
                lookup_eligible,
                total,
            ),
        },

        "ledger_lookup": {
            "attempted": ledger_attempted,
            "success": ledger_success,
            "failure": ledger_failure,

            # 분모는 조회 가능한 매물만 사용
            "coverage_percent": percentage(
                ledger_success,
                lookup_eligible,
            ),

            "external_api_calls": (
                external_api_calls
            ),

            "memory_cache_reuse": (
                memory_cache_reuse
            ),
        },

        "comparison": {
            "success_listings": (
                comparison_success
            ),
            "failure_listings": (
                comparison_failure
            ),

            "listings_with_mismatch": (
                listings_with_mismatch
            ),

            "listings_with_unverifiable": (
                listings_with_unverifiable
            ),

            "listings_all_core_unverifiable": (
                listings_all_core_unverifiable
            ),
        },

        "field_breakdown": (
            field_breakdown
        ),

        "ledger_risk": {
            "non_residential_use": (
                risk_counts[
                    "NON_RESIDENTIAL_USE"
                ]
            ),

            "multifamily_house": (
                risk_counts[
                    "MULTIFAMILY_HOUSE"
                ]
            ),
        },

        "errors": dict(error_counts),

        "notes": [
            (
                "핵심 대조 평가는 전체 층수, "
                "사용승인일, 주용도 3개 항목만 사용"
            ),
            (
                "전용면적과 해당 층은 호수 정보 "
                "부재 등으로 핵심 대조 평가에서 제외"
            ),
            (
                "지번이 없어 대장 조회가 불가능한 "
                "매물은 커버리지 분모에서 제외"
            ),
            (
                "위반건축물 여부는 광고 표시값이며 "
                "현재 공개 API로 독립 검증할 수 없어 "
                "자동 대조 및 ledger_risk에서 제외"
            ),
            (
                "본 결과는 조회 커버리지와 대조 결과 "
                "분포이며 정답 라벨 기반 정확도를 "
                "의미하지 않음"
            ),
        ],
    }

    # ------------------------------------------------------
    # 6. 콘솔 출력
    # ------------------------------------------------------
    print("\n")
    print("=" * 60)
    print("대장 조회/대조 평가 결과")
    print("=" * 60)

    print("\n[전체]")
    print(
        f"전체 평가 매물: "
        f"{total}건"
    )

    print("\n[대장 조회 대상]")
    print(
        f"조회 가능: "
        f"{lookup_eligible}건"
    )
    print(
        f"조회 불가: "
        f"{lookup_not_eligible}건"
    )
    print(
        "조회 가능 비율: "
        f"{percentage(lookup_eligible, total)}%"
    )

    print("\n[건축물대장 조회]")
    print(
        f"조회 시도: "
        f"{ledger_attempted}건"
    )
    print(
        f"조회 성공: "
        f"{ledger_success}건"
    )
    print(
        f"조회 실패: "
        f"{ledger_failure}건"
    )
    print(
        "조회 커버리지: "
        f"{percentage(ledger_success, lookup_eligible)}%"
    )
    print(
        f"실제 외부 API 호출: "
        f"{external_api_calls}회"
    )
    print(
        f"동일 지번 결과 재사용: "
        f"{memory_cache_reuse}건"
    )

    print("\n[핵심 광고-대장 대조]")
    print(
        "평가 항목: "
        "전체 층수 / 사용승인일 / 주용도"
    )
    print(
        f"대조 성공 매물: "
        f"{comparison_success}건"
    )
    print(
        f"대조 실패 매물: "
        f"{comparison_failure}건"
    )
    print(
        "불일치가 1개 이상 있는 매물: "
        f"{listings_with_mismatch}건"
    )
    print(
        "확인 불가 항목이 있는 매물: "
        f"{listings_with_unverifiable}건"
    )
    print(
        "핵심 3개가 모두 확인 불가인 매물: "
        f"{listings_all_core_unverifiable}건"
    )

    print("\n[항목별 대조 결과]")

    for field in CORE_FIELDS:
        counts = field_breakdown[field]

        print(
            f"{counts['label']}: "
            f"일치 {counts['match']} / "
            f"불일치 {counts['mismatch']} / "
            f"확인불가 {counts['unverifiable']}"
        )

    print("\n[대장 기반 위험정보]")
    print(
        "비주거/특수 용도: "
        f"{risk_counts['NON_RESIDENTIAL_USE']}건"
    )
    print(
        "다가구주택: "
        f"{risk_counts['MULTIFAMILY_HOUSE']}건"
    )

    if error_counts:
        print("\n[오류 유형]")

        for error_type, count in (
            error_counts.most_common()
        ):
            print(
                f"{error_type}: "
                f"{count}건"
            )

    print(
        "\n※ 위반건축물 여부는 광고 표시값이며 "
        "현재 공개 대장 API로 독립 검증할 수 없어 "
        "평가 대상에서 제외했습니다."
    )

    save_results(
        details=details,
        summary=summary,
        limit=limit,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "건축물대장 조회/대조 "
            "파이프라인 평가"
        )
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="앞에서부터 평가할 매물 수",
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=0.3,
        help=(
            "실제 외부 API 호출 후 "
            "대기 시간(초)"
        ),
    )

    args = parser.parse_args()

    evaluate(
        limit=args.limit,
        delay=args.delay,
    )


if __name__ == "__main__":
    main()
