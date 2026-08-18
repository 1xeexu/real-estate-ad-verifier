import unittest

from app.services.comparison_service import (
    normalize_main_use,
    parse_claimed_floor,
    parse_claimed_total_floors,
    flatten_ledger,
    normalize_main_use,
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

    def test_normalize_lodging_variants(self):
        self.assertEqual(
            normalize_main_use(
                "생활숙박시설"
            ),
            "숙박시설",
        )

        self.assertEqual(
            normalize_main_use(
                "생활형 숙박시설"
            ),
            "숙박시설",
        )

        self.assertEqual(
            normalize_main_use(
                "관광숙박시설(가족형호텔)"
            ),
            "숙박시설",
        )

    def test_normalize_urban_living_housing(self):
        self.assertEqual(
            normalize_main_use(
                "도시형생활주택"
            ),
            "공동주택",
        )

    def test_ledger_detail_purpose_detects_multifamily(self):
        ledger_data = {
            "building_info": {
                "main_purpose": "단독주택",
                "detail_purpose": (
                    "단독주택(다가구주택-6가구)"
                ),
                "approval_date": None,
                "total_floors_above": None,
            },
            "exclusive_areas": [],
        }

        flat = flatten_ledger(
            ledger_data
        )

        self.assertEqual(
            flat["main_use"],
            "단독주택",
        )

    def test_ledger_detail_purpose_detects_gosiwon(self):
        ledger_data = {
            "building_info": {
                "main_purpose": (
                    "제2종근린생활시설"
                ),
                "detail_purpose": (
                    "제2종근린생활시설(고시원)"
                ),
                "approval_date": None,
                "total_floors_above": None,
            },
            "exclusive_areas": [],
        }

        flat = flatten_ledger(
            ledger_data
        )

        self.assertEqual(
            flat["main_use"],
            "근린생활시설",
        )


    def test_normalize_multifamily_to_detached_house(self):
        self.assertEqual(
            normalize_main_use("다가구주택"),
            "단독주택",
        )


    def test_normalize_multiseed_to_multiunit_house(self):
        self.assertEqual(
            normalize_main_use("다세대주택"),
            "공동주택",
        )


    def test_generic_house_is_unverifiable(self):
        self.assertIsNone(
            normalize_main_use("주택")
        )

if __name__ == "__main__":
    unittest.main()
