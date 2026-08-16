import unittest

from fastapi.testclient import TestClient

from app.core.mock_store import store
from app.main import app


class VerificationLedgerRiskTest(unittest.TestCase):
    def setUp(self):
        store.clear()

        store["vrf_ledger_risk_test"] = {
            "listing_id": "RTEST",
            "status": "completed",
            "result": {
                "comparisons": [],
                "matched_count": 0,
                "mismatch_count": 0,
                "unverifiable_count": 0,
                "extraction_method": "structured",
                "price_comparison": None,
                "disclosure_check": None,
                "ledger_risk": {
                    "status": "available",
                    "signals": [
                        {
                            "code": "MULTIFAMILY_HOUSE",
                            "category": "contract_risk",
                            "status": "check_required",
                        }
                    ],
                    "signal_count": 1,
                    "has_check_required": True,
                },
            },
        }

        self.client = TestClient(app)

    def tearDown(self):
        store.clear()

    def test_verification_returns_ledger_risk(self):
        response = self.client.get(
            "/api/v1/verifications/vrf_ledger_risk_test"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()["data"]
        ledger_risk = data["ledger_risk"]

        self.assertEqual(
            ledger_risk["status"],
            "available",
        )
        self.assertEqual(
            ledger_risk["signal_count"],
            1,
        )
        self.assertTrue(
            ledger_risk["has_check_required"]
        )
        self.assertEqual(
            ledger_risk["signals"][0]["code"],
            "MULTIFAMILY_HOUSE",
        )


if __name__ == "__main__":
    unittest.main()
