import unittest

from app.services.ledger_risk_service import (
    analyze_ledger_risk,
    detect_multifamily_house,
    detect_non_residential_use,
)


class LedgerRiskServiceTest(unittest.TestCase):
    def test_detect_neighborhood_living_facility(self):
        building_info = {
            "main_purpose": "제2종근린생활시설",
            "detail_purpose": "근린생활시설",
        }

        result = detect_non_residential_use(building_info)

        self.assertIsNotNone(result)
        self.assertEqual(
            result["code"],
            "NON_RESIDENTIAL_USE",
        )

    def test_detect_education_research_facility(self):
        building_info = {
            "main_purpose": "교육연구시설",
            "detail_purpose": None,
        }

        result = detect_non_residential_use(building_info)

        self.assertIsNotNone(result)

    def test_detect_lodging_facility(self):
        building_info = {
            "main_purpose": "숙박시설",
            "detail_purpose": None,
        }

        result = detect_non_residential_use(building_info)

        self.assertIsNotNone(result)

    def test_officetel_is_not_flagged_as_non_residential(self):
        building_info = {
            "main_purpose": "업무시설",
            "detail_purpose": "오피스텔",
        }

        result = detect_non_residential_use(building_info)

        self.assertIsNone(result)

    def test_detect_multifamily_house(self):
        building_info = {
            "main_purpose": "단독주택",
            "detail_purpose": "다가구주택",
        }

        result = detect_multifamily_house(building_info)

        self.assertIsNotNone(result)
        self.assertEqual(
            result["code"],
            "MULTIFAMILY_HOUSE",
        )

    def test_normal_apartment_has_no_signal(self):
        ledger_data = {
            "building_info": {
                "main_purpose": "공동주택",
                "detail_purpose": "아파트",
            }
        }

        result = analyze_ledger_risk(ledger_data)

        self.assertEqual(result["signals"], [])
        self.assertEqual(result["signal_count"], 0)
        self.assertFalse(result["has_check_required"])
        self.assertEqual(result["status"],"available",)

    def test_multifamily_returns_signal(self):
        ledger_data = {
            "building_info": {
                "main_purpose": "단독주택",
                "detail_purpose": "다가구주택",
            }
        }

        result = analyze_ledger_risk(ledger_data)

        codes = {
            signal["code"]
            for signal in result["signals"]
        }

        self.assertIn("MULTIFAMILY_HOUSE", codes)

    def test_residential_main_use_with_neighborhood_facility_not_flagged(self):
        building_info = {
            "main_purpose": "단독주택",
            "detail_purpose": "단독주택[9가구],근린생활시설",
        }

        result = detect_non_residential_use(
            building_info
        )

        self.assertIsNone(result)

    def test_apartment_with_neighborhood_facility_not_flagged(self):
        building_info = {
            "main_purpose": "공동주택",
            "detail_purpose": "공동주택, 근린생활시설",
        }

        result = detect_non_residential_use(
            building_info
        )

        self.assertIsNone(result)

    def test_non_residential_main_use_still_flagged(self):
        building_info = {
            "main_purpose": "제2종근린생활시설",
            "detail_purpose": "근린생활시설, 단독주택",
        }

        result = detect_non_residential_use(
            building_info
        )

        self.assertIsNotNone(result)
        self.assertEqual(
            result["code"],
            "NON_RESIDENTIAL_USE",
        )


if __name__ == "__main__":
    unittest.main()
