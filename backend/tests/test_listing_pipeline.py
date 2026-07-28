from __future__ import annotations

import unittest

from app.services.comparison import verify_listing


class ListingPipelineTest(unittest.TestCase):
    def test_verify_all_matching_fields(self) -> None:
        ad_text = (
            "전용 84.5㎡, 10/25층 매물입니다. "
            "2020년 3월 2일 사용승인된 아파트입니다."
        )

        ledger_data = {
            "exclusive_area_m2": 84.23,
            "floor": 10,
            "total_floors": 25,
            "approval_date": "2020-03-02",
            "main_use": "공동주택",
        }

        result = verify_listing(
            ad_text,
            ledger_data,
        )

        self.assertEqual(
            result["overall_status"],
            "match",
        )
        self.assertEqual(
            result["summary"]["match_count"],
            5,
        )
        self.assertEqual(
            result["summary"]["mismatch_count"],
            0,
        )
        self.assertEqual(
            result["mismatched_fields"],
            [],
        )
        self.assertIn(
            "모두 일치합니다",
            result["summary_message"],
        )

    def test_verify_area_and_floor_mismatch(self) -> None:
        ad_text = (
            "전용 84.5㎡, 10/25층 매물입니다. "
            "2020년 3월 2일 사용승인된 공동주택입니다."
        )

        ledger_data = {
            "exclusive_area_m2": 72.0,
            "floor": 8,
            "total_floors": 25,
            "approval_date": "2020-03-02",
            "main_use": "공동주택",
        }

        result = verify_listing(
            ad_text,
            ledger_data,
        )

        self.assertEqual(
            result["overall_status"],
            "mismatch",
        )

        self.assertEqual(
            result["summary"]["mismatch_count"],
            2,
        )

        self.assertIn(
            "exclusive_area_m2",
            result["mismatched_fields"],
        )
        self.assertIn(
            "floor",
            result["mismatched_fields"],
        )

        self.assertIn(
            "2개가 일치하지 않습니다",
            result["summary_message"],
        )

    def test_verify_partial_result(self) -> None:
        ad_text = "전용 59.8㎡ 아파트 매물입니다."

        ledger_data = {
            "exclusive_area_m2": 59.8,
            "floor": 7,
            "main_use": "공동주택",
        }

        result = verify_listing(
            ad_text,
            ledger_data,
        )

        self.assertEqual(
            result["overall_status"],
            "partial",
        )
        self.assertEqual(
            result["summary"]["match_count"],
            2,
        )
        self.assertEqual(
            result["summary"]["unverifiable_count"],
            1,
        )
        self.assertIn(
            "floor",
            result["unverifiable_fields"],
        )

        floor_comparison = next(
            comparison
            for comparison in result["comparisons"]
            if comparison["field"] == "floor"
        )

        self.assertEqual(
            floor_comparison["match_status"],
            "unverifiable",
        )

    def test_verify_custom_area_tolerance(self) -> None:
        ad_text = "전용 84.5㎡ 공동주택 매물입니다."

        ledger_data = {
            "exclusive_area_m2": 84.0,
            "main_use": "공동주택",
        }

        strict_result = verify_listing(
            ad_text,
            ledger_data,
            area_tolerance_m2=0.1,
        )

        relaxed_result = verify_listing(
            ad_text,
            ledger_data,
            area_tolerance_m2=0.5,
        )

        self.assertEqual(
            strict_result["overall_status"],
            "mismatch",
        )
        self.assertEqual(
            relaxed_result["overall_status"],
            "match",
        )

    def test_verify_empty_ad_text(self) -> None:
        with self.assertRaises(ValueError):
            verify_listing(
                "   ",
                {
                    "floor": 10,
                },
            )

    def test_verify_invalid_ledger_type(self) -> None:
        with self.assertRaises(TypeError):
            verify_listing(
                "전용 84㎡",
                [],  # type: ignore[arg-type]
            )


if __name__ == "__main__":
    unittest.main()
