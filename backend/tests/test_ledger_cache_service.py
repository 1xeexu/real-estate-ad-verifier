import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.ledger_cache import LedgerCache
from app.services.ledger_cache_service import (
    build_ledger_cache_key,
    get_ledger_data_with_cache,
)
from app.services.ledger_service import LedgerExternalApiError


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


class LedgerCacheServiceTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
        )

        Base.metadata.create_all(bind=self.engine)

        TestingSessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
        )

        self.db = TestingSessionLocal()

        self.params = {
            "sigungu_code": "41135",
            "bjdong_code": "11000",
            "bun": "542",
            "ji": "0",
            "plat_gb_cd": "0",
            "dong_ho": "105동 503호",
        }

    def tearDown(self):
        self.db.close()
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    @patch(
        "app.services.ledger_cache_service.get_ledger_data"
    )
    def test_cache_miss_calls_api_and_saves_result(
        self,
        mock_get_ledger_data,
    ):
        mock_get_ledger_data.return_value = NORMAL_RESULT

        result = get_ledger_data_with_cache(
            self.db,
            **self.params,
        )

        self.assertEqual(result, NORMAL_RESULT)
        mock_get_ledger_data.assert_called_once_with(
            **self.params,
        )

        cache = self.db.query(LedgerCache).one()

        self.assertEqual(
            cache.ledger_json,
            NORMAL_RESULT,
        )

    @patch(
        "app.services.ledger_cache_service.get_ledger_data"
    )
    def test_cache_hit_does_not_call_api(
        self,
        mock_get_ledger_data,
    ):
        cache_key = build_ledger_cache_key(
            **self.params,
        )

        cached_result = {
            **NORMAL_RESULT,
            "building_name": "캐시된 아파트",
        }

        self.db.add(
            LedgerCache(
                address_key=cache_key,
                ledger_json=cached_result,
                fetched_at=datetime.utcnow(),
            )
        )
        self.db.commit()

        result = get_ledger_data_with_cache(
            self.db,
            **self.params,
        )

        self.assertEqual(result, cached_result)
        mock_get_ledger_data.assert_not_called()

    @patch(
        "app.services.ledger_cache_service.get_ledger_data"
    )
    def test_expired_cache_calls_api_and_updates_result(
        self,
        mock_get_ledger_data,
    ):
        cache_key = build_ledger_cache_key(
            **self.params,
        )

        old_result = {
            **NORMAL_RESULT,
            "building_name": "오래된 캐시",
        }

        self.db.add(
            LedgerCache(
                address_key=cache_key,
                ledger_json=old_result,
                fetched_at=(
                    datetime.utcnow()
                    - timedelta(hours=25)
                ),
            )
        )
        self.db.commit()

        mock_get_ledger_data.return_value = NORMAL_RESULT

        result = get_ledger_data_with_cache(
            self.db,
            **self.params,
            ttl_hours=24,
        )

        self.assertEqual(result, NORMAL_RESULT)
        mock_get_ledger_data.assert_called_once_with(
            **self.params,
        )

        caches = self.db.query(LedgerCache).all()

        self.assertEqual(len(caches), 1)
        self.assertEqual(
            caches[0].ledger_json,
            NORMAL_RESULT,
        )

    def test_different_unit_uses_different_cache_key(self):
        key_503 = build_ledger_cache_key(
            **self.params,
        )

        other_params = {
            **self.params,
            "dong_ho": "105동 603호",
        }

        key_603 = build_ledger_cache_key(
            **other_params,
        )

        self.assertNotEqual(key_503, key_603)

    @patch(
        "app.services.ledger_cache_service.get_ledger_data"
    )
    def test_api_error_is_not_cached(
        self,
        mock_get_ledger_data,
    ):
        mock_get_ledger_data.side_effect = (
            LedgerExternalApiError()
        )

        with self.assertRaises(
            LedgerExternalApiError
        ):
            get_ledger_data_with_cache(
                self.db,
                **self.params,
            )

        cache_count = (
            self.db.query(LedgerCache).count()
        )

        self.assertEqual(cache_count, 0)


if __name__ == "__main__":
    unittest.main()