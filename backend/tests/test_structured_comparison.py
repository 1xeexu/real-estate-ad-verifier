import unittest

from app.services.comparison_service import (
    normalize_main_use,
    parse_claimed_floor,
    parse_claimed_total_floors,
    run_structured_comparison,
)


class StructuredComparisonTest(unittest.TestCase):
    def test_parse_claimed_floor_and_total_floors(self):
        claimed_floor = "단일동 3층/7층"

        self.assertEqual(
            parse_claimed_floor(claimed_floor),
            3,
        )
        self.assertEqual(
            parse_claimed_total_floors(claimed_floor),
            7,
        )

    def test_parse_semibasement_and_total_floors(self):
        claimed_floor = "반지하/3층"

        self.assertEqual(
            parse_claimed_floor(claimed_floor),
            -1,
        )
        self.assertEqual(
            parse_claimed_total_floors(claimed_floor),
            3,
        )

    def test_parse_b1_and_total_floors(self):
        claimed_floor = "B1/5층"

        self.assertEqual(
            parse_claimed_floor(claimed_floor),
            -1,
        )
        self.assertEqual(
            parse_claimed_total_floors(claimed_floor),
            5,
        )

    def test_normalize_neighborhood_living_facility(self):
        self.assertEqual(
            normalize_main_use("제2종근린생활시설"),
            "근린생활시설",
        )
        self.assertEqual(
            normalize_main_use("근생"),
            "근린생활시설",
        )
        self.assertEqual(
            normalize_main_use("근린생활시설"),
            "근린생활시설",
        )

    def test_structured_comparison_uses_total_floor_and_normalized_use(self):
        listing = {
            "claimed_floor": "단일동 3층/7층",
            "building_type": "제2종근린생활시설",
        }

        ledger_data = {
            "exclusive_areas": [],
            "building_info": {
                "main_purpose": "근린생활시설",
                "total_floors_above": 7,
            },
        }

        result = run_structured_comparison(
            listing,
            ledger_data,
        )

        comparisons = {
            comparison["field"]: comparison
            for comparison in result["comparisons"]
        }

        self.assertEqual(
            comparisons["total_floors"]["match_status"],
            "match",
        )
        self.assertEqual(
            comparisons["main_use"]["match_status"],
            "match",
        )


if __name__ == "__main__":
    unittest.main()
