from __future__ import annotations

import unittest

from app.services.comparison import compare_listing_with_ledger


class ListingComparatorTest(unittest.TestCase):
    def test_same_values_with_different_formats(self) -> None:
        advertised = {
            "exclusive_area_m2": "84.5㎡",
            "floor": "10층",
            "approval_date": "2020.03.02",
            "main_use": "공동 주택",
        }

        ledger = {
            "exclusive_area_m2": 84.23,
            "floor": 10,
            "approval_date": "2020-03-02",
            "main_use": "공동주택",
        }

        result = compare_listing_with_ledger(
            advertised,
            ledger,
            area_tolerance_m2=0.5,
        )

        self.assertEqual(result["overall_status"], "match")
        self.assertEqual(result["summary"]["mismatch_count"], 0)
        self.assertEqual(result["summary"]["match_count"], 4)

    def test_area_mismatch(self) -> None:
        advertised = {
            "exclusive_area_m2": "84.5㎡",
        }

        ledger = {
            "exclusive_area_m2": 82.0,
        }

        result = compare_listing_with_ledger(
            advertised,
            ledger,
            area_tolerance_m2=0.5,
        )

        self.assertEqual(result["overall_status"], "mismatch")
        self.assertEqual(result["summary"]["mismatch_count"], 1)

        comparison = result["comparisons"][0]

        self.assertEqual(
            comparison["match_status"],
            "mismatch",
        )
        self.assertEqual(
            comparison["difference"],
            2.5,
        )
        self.assertEqual(
            comparison["advertised_value"],
            "84.5㎡",
        )
        self.assertEqual(
            comparison["ledger_value"],
            82.0,
        )

        self.assertNotIn("advertised", comparison)
        self.assertNotIn("official", comparison)
        self.assertNotIn("status", comparison)

    def test_floor_mismatch(self) -> None:
        advertised = {
            "floor": "10층",
        }

        ledger = {
            "floor": 9,
        }

        result = compare_listing_with_ledger(
            advertised,
            ledger,
        )

        self.assertEqual(result["overall_status"], "mismatch")
        self.assertEqual(
            result["comparisons"][0]["match_status"],
            "mismatch",
        )

    def test_missing_official_value(self) -> None:
        advertised = {
            "approval_date": "2020-03-02",
        }

        ledger = {}

        result = compare_listing_with_ledger(
            advertised,
            ledger,
        )

        self.assertEqual(
            result["overall_status"],
            "unverifiable",
        )
        self.assertEqual(
            result["summary"]["unverifiable_count"],
            1,
        )
        self.assertEqual(
            result["comparisons"][0]["match_status"],
            "unverifiable",
        )

    def test_basement_floor(self) -> None:
        advertised = {
            "floor": "지하 1층",
        }

        ledger = {
            "floor": -1,
        }

        result = compare_listing_with_ledger(
            advertised,
            ledger,
        )

        self.assertEqual(result["overall_status"], "match")


if __name__ == "__main__":
    unittest.main()