import json
import unittest
from unittest.mock import MagicMock, patch

from fastapi.responses import JSONResponse

from app.routers.ledger import get_ledger
from app.services.ledger_service import (
    LedgerExternalApiError,
    LedgerNotFoundError,
)


NORMAL_RESULT = {
    "jibun_address": "경기도 성남시 분당구 백현동 542번지",
    "road_address": "경기도 성남시 분당구 동판교로 123",
    "building_name": "테스트 아파트",
    "exclusive_areas": [
        {
            "dong_ho": "105동 503호",
            "exclusive_area_m2": 117.5193,
            "common_area_m2": 108.4156,
            "floor": "5층",
        }
    ],
    "building_info": {
        "dong": "105동",
        "main_purpose": "공동주택",
        "detail_purpose": "아파트",
        "approval_date": "2011-07-28",
        "total_floors_above": 24,
        "total_floors_below": 0,
    },
    "warnings": [],
}


class LedgerRouterTest(unittest.TestCase):
    @patch("app.routers.ledger.get_ledger_data_with_cache")
    def test_get_ledger_success(
        self,
        mock_get_ledger_data_with_cache,
    ):
        mock_db = MagicMock()

        mock_get_ledger_data_with_cache.return_value = NORMAL_RESULT

        response = get_ledger(
            sigungu_code="41135",
            bjdong_code="11000",
            bun="542",
            ji="0",
            plat_gb_cd="0",
            dong_ho="105동 503호",
            db=mock_db,
        )

        self.assertTrue(response["success"])
        self.assertEqual(
            response["data"]["building_info"]["dong"],
            "105동",
        )

        mock_get_ledger_data_with_cache.assert_called_once_with(
            mock_db,
            sigungu_code="41135",
            bjdong_code="11000",
            bun="542",
            ji="0",
            plat_gb_cd="0",
            dong_ho="105동 503호",
        )

    @patch("app.routers.ledger.get_ledger_data_with_cache")
    def test_ledger_not_found_returns_404(
        self,
        mock_get_ledger_data_with_cache,
    ):
        mock_db = MagicMock()

        mock_get_ledger_data_with_cache.side_effect = (
            LedgerNotFoundError()
        )

        response = get_ledger(
            sigungu_code="41135",
            bjdong_code="11000",
            bun="9999",
            ji="0",
            db=mock_db,
        )

        self.assertIsInstance(response, JSONResponse)
        self.assertEqual(response.status_code, 404)

        body = json.loads(response.body)

        self.assertFalse(body["success"])
        self.assertEqual(
            body["error"]["code"],
            "LEDGER_NOT_FOUND",
        )

    @patch("app.routers.ledger.get_ledger_data_with_cache")
    def test_unit_not_identifiable_returns_422(
        self,
        mock_get_ledger_data_with_cache,
    ):
        mock_db = MagicMock()

        mock_get_ledger_data_with_cache.return_value = {
            **NORMAL_RESULT,
            "exclusive_areas": [],
            "warnings": [
                {
                    "code": "UNIT_NOT_IDENTIFIABLE",
                    "message": "호실을 찾을 수 없습니다.",
                }
            ],
        }

        response = get_ledger(
            sigungu_code="41135",
            bjdong_code="11000",
            bun="542",
            ji="0",
            dong_ho="105동 999호",
            db=mock_db,
        )

        self.assertIsInstance(response, JSONResponse)
        self.assertEqual(response.status_code, 422)

        body = json.loads(response.body)

        self.assertEqual(
            body["error"]["code"],
            "UNIT_NOT_IDENTIFIABLE",
        )

    @patch("app.routers.ledger.get_ledger_data_with_cache")
    def test_external_api_error_returns_502(
        self,
        mock_get_ledger_data_with_cache,
    ):
        mock_db = MagicMock()

        mock_get_ledger_data_with_cache.side_effect = (
            LedgerExternalApiError()
        )

        response = get_ledger(
            sigungu_code="41135",
            bjdong_code="11000",
            bun="542",
            ji="0",
            db=mock_db,
        )

        self.assertIsInstance(response, JSONResponse)
        self.assertEqual(response.status_code, 502)

        body = json.loads(response.body)

        self.assertEqual(
            body["error"]["code"],
            "EXTERNAL_API_ERROR",
        )


if __name__ == "__main__":
    unittest.main()