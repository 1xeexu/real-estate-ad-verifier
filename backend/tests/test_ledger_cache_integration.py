import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models.ledger_cache import LedgerCache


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


class LedgerCacheIntegrationTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        TestingSessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
        )

        Base.metadata.create_all(bind=self.engine)

        def override_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db

        self.TestingSessionLocal = TestingSessionLocal
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()

        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    @patch(
        "app.services.ledger_cache_service.get_ledger_data"
    )
    def test_second_request_uses_database_cache(
        self,
        mock_get_ledger_data,
    ):
        mock_get_ledger_data.return_value = NORMAL_RESULT

        params = {
            "sigungu_code": "41135",
            "bjdong_code": "11000",
            "bun": "542",
            "ji": "0",
            "plat_gb_cd": "0",
            "dong_ho": "105동 503호",
        }

        first_response = self.client.get(
            "/api/v1/ledger",
            params=params,
        )

        second_response = self.client.get(
            "/api/v1/ledger",
            params=params,
        )

        
        self.assertEqual(
            first_response.status_code,
            200,
        )
        self.assertEqual(
            second_response.status_code,
            200,
        )

        self.assertTrue(
            first_response.json()["success"]
        )
        self.assertTrue(
            second_response.json()["success"]
        )

        # 첫 번째 요청에서만 실제 API를 호출해야 한다.
        mock_get_ledger_data.assert_called_once()

        db = self.TestingSessionLocal()

        try:
            caches = db.query(LedgerCache).all()

            self.assertEqual(len(caches), 1)
            self.assertEqual(
                caches[0].ledger_json,
                NORMAL_RESULT,
            )
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()