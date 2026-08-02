import unittest
from unittest.mock import patch

from app.services.ledger_service import (
    LedgerNotFoundError,
    get_ledger_data,
)


TITLE_ROWS = [
    {
        "platPlc": "경기도 성남시 분당구 백현동 542번지",
        "newPlatPlc": "경기도 성남시 분당구 동판교로 123",
        "bldNm": "테스트 아파트",
        "dongNm": "105동",
        "mainAtchGbCdNm": "주건축물",
        "mainPurpsCdNm": "공동주택",
        "etcPurps": "아파트",
        "useAprDay": "20110728",
        "grndFlrCnt": 24,
        "ugrndFlrCnt": 0,
    }
]

FLOOR_ROWS = [
    {
        "dongNm": "105동",
        "flrNo": 5,
        "flrNoNm": "5층",
        "flrGbCdNm": "지상",
        "mainPurpsCdNm": "공동주택",
        "etcPurps": "아파트",
        "area": 500.0,
    }
]

UNIT_ROWS = [
    {
        "dongNm": "105동",
        "hoNm": "503",
        "flrNo": 5,
        "flrGbCdNm": "지상",
    }
]

AREA_ROWS = [
    {
        "dongNm": "105동",
        "hoNm": "503",
        "flrNoNm": "5층",
        "exposPubuseGbCdNm": "전유",
        "area": 117.5193,
    },
    {
        "dongNm": "105동",
        "hoNm": "503",
        "flrNoNm": "5층",
        "exposPubuseGbCdNm": "공용",
        "area": 80.0,
    },
    {
        "dongNm": "105동",
        "hoNm": "503",
        "flrNoNm": "5층",
        "exposPubuseGbCdNm": "공용",
        "area": 28.4156,
    },
]

MULTIFAMILY_TITLE_ROWS = [
    {
        "platPlc": (
            "경기도 성남시 분당구 "
            "테스트동 100번지"
        ),
        "newPlatPlc": (
            "경기도 성남시 분당구 "
            "테스트로 10"
        ),
        "bldNm": "테스트 다가구주택",
        "dongNm": "105동",
        "mainAtchGbCdNm": "주건축물",
        "mainPurpsCdNm": "단독주택",
        "etcPurps": "다가구주택",
        "useAprDay": "20190510",
        "grndFlrCnt": 4,
        "ugrndFlrCnt": 0,
    }
]

class LedgerServiceTest(unittest.TestCase):
    @patch("app.services.ledger_service._request_all")
    def test_get_ledger_data(self, mock_request_all):
        mock_request_all.side_effect = [
            TITLE_ROWS,
            FLOOR_ROWS,
            UNIT_ROWS,
            AREA_ROWS,
        ]

        result = get_ledger_data(
            sigungu_code="41135",
            bjdong_code="11000",
            bun="542",
            ji="0",
            plat_gb_cd="0",
            dong_ho="105동 503호",
        )

        info = result["building_info"]
        area = result["exclusive_areas"][0]

        self.assertEqual(info["dong"], "105동")
        self.assertEqual(info["main_purpose"], "공동주택")
        self.assertEqual(info["approval_date"], "2011-07-28")
        self.assertEqual(info["total_floors_above"], 24)

        self.assertEqual(area["dong_ho"], "105동 503호")
        self.assertEqual(area["exclusive_area_m2"], 117.5193)
        self.assertEqual(area["common_area_m2"], 108.4156)
        self.assertEqual(area["floor"], "5층")
        self.assertEqual(result["warnings"], [])

        self.assertEqual(mock_request_all.call_count, 4)

    @patch("app.services.ledger_service._request_all")
    def test_unit_not_identifiable(self, mock_request_all):
        mock_request_all.side_effect = [
            TITLE_ROWS,
            FLOOR_ROWS,
            UNIT_ROWS,
            AREA_ROWS,
        ]

        result = get_ledger_data(
            sigungu_code="41135",
            bjdong_code="11000",
            bun="542",
            ji="0",
            plat_gb_cd="0",
            dong_ho="105동 999호",
        )

        self.assertEqual(result["exclusive_areas"], [])
        self.assertEqual(
            result["warnings"][0]["code"],
            "UNIT_NOT_IDENTIFIABLE",
        )

    @patch("app.services.ledger_service._request_all")
    def test_without_dong_ho_skips_unit_api(
        self,
        mock_request_all,
    ):
        mock_request_all.side_effect = [
            TITLE_ROWS,
            FLOOR_ROWS,
        ]

        result = get_ledger_data(
            sigungu_code="41135",
            bjdong_code="11000",
            bun="542",
            ji="0",
            plat_gb_cd="0",
            dong_ho=None,
        )

        self.assertEqual(mock_request_all.call_count, 2)
        self.assertEqual(result["exclusive_areas"], [])
        self.assertEqual(
            result["warnings"][0]["code"],
            "UNIT_NOT_SPECIFIED",
        )

    @patch(
        "app.services.ledger_service._request_all"
    )
    def test_multifamily_unit_area_not_registered(
        self,
        mock_request_all,
    ):
        mock_request_all.side_effect = [
            MULTIFAMILY_TITLE_ROWS,
            FLOOR_ROWS,
            [],
            [],
        ]

        result = get_ledger_data(
            sigungu_code="41135",
            bjdong_code="11000",
            bun="100",
            ji="0",
            plat_gb_cd="0",
            dong_ho="105동 503호",
        )

        self.assertEqual(
            result["exclusive_areas"],
            [],
        )
        self.assertEqual(
            result["building_info"][
                "detail_purpose"
            ],
            "다가구주택",
        )
        self.assertEqual(
            result["warnings"][0]["code"],
            (
                "MULTIFAMILY_UNIT_"
                "NOT_REGISTERED"
            ),
        )

    @patch(
        "app.services.ledger_service._request_all"
    )
    def test_multifamily_wrong_unit_when_units_exist(
        self,
        mock_request_all,
    ):
        mock_request_all.side_effect = [
            MULTIFAMILY_TITLE_ROWS,
            FLOOR_ROWS,
            UNIT_ROWS,
            AREA_ROWS,
        ]

        result = get_ledger_data(
            sigungu_code="41135",
            bjdong_code="11000",
            bun="100",
            ji="0",
            plat_gb_cd="0",
            dong_ho="105동 999호",
        )

        self.assertEqual(
            result["exclusive_areas"],
            [],
        )
        self.assertEqual(
            result["warnings"][0]["code"],
            "UNIT_NOT_IDENTIFIABLE",
        )

    @patch("app.services.ledger_service._request_all")
    def test_ledger_not_found(self, mock_request_all):
        mock_request_all.return_value = []

        with self.assertRaises(LedgerNotFoundError):
            get_ledger_data(
                sigungu_code="41135",
                bjdong_code="11000",
                bun="9999",
                ji="0",
            )


if __name__ == "__main__":
    unittest.main()