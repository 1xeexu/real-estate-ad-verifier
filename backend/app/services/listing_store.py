# backend/app/services/listing_store.py

"""수집한 매물 CSV를 읽어 메모리에 로드 (DB 붙기 전 임시)"""

import csv
from pathlib import Path

CSV_PATH = Path(__file__).parent.parent.parent.parent / "dataset" / "raw" / "listings.csv"

def _to_float(v):
    try: return float(v)
    except (ValueError, TypeError): return None

def _to_int(v):
    try: return int(v)
    except (ValueError, TypeError): return None

def load_listings() -> list[dict]:
    listings = []
    with open(CSV_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            listings.append({
                "listing_id": row["listing_id"],
                "platform": row["platform"],
                "address": row["jibun_address"],
                "building_type": row["building_type"],
                "advertised_area_m2": _to_float(row["claimed_area_exclusive_m2"]),
                "claimed_floor": row["claimed_floor"],
                "claimed_built_date": row.get("claimed_built_date"),
                "deposit_krw": _to_int(row["deposit_krw"]),
                "monthly_rent_krw": _to_int(row["monthly_rent_krw"]),
                "maintenance_fee_krw": _to_int(row["maintenance_fee_krw"]),
                "ad_text": row["ad_text_excerpt"],
                "orientation": row["orientation"],
            })
    return listings

def get_listing(listing_id: str) -> dict | None:
    return next((l for l in load_listings() if l["listing_id"] == listing_id), None)