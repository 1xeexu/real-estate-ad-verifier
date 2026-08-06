from __future__ import annotations

import unittest

from app.services.comparison import extract_listing_fields


class ListingExtractorTest(unittest.TestCase):
    def test_extract_basic_listing(self) -> None:
        ad_text = (
            "전용 84.5㎡, 10/25층 매물입니다. "
            "2020년 3월 2일 사용승인된 공동주택입니다."
        )

        result = extract_listing_fields(ad_text)

        self.assertEqual(
            result["exclusive_area_m2"],
            84.5,
        )
        self.assertEqual(result["floor"], 10)
        self.assertEqual(result["total_floors"], 25)
        self.assertEqual(
            result["approval_date"],
            "2020-03-02",
        )
        self.assertEqual(
            result["main_use"],
            "공동주택",
        )

    def test_extract_supply_area(self) -> None:
        ad_text = (
            "전용면적 59.8m2, 공급면적 84.1m², "
            "해당층: 7층, 사용승인일 2018.05.10, "
            "아파트 매물입니다."
        )

        result = extract_listing_fields(ad_text)

        self.assertEqual(
            result["exclusive_area_m2"],
            59.8,
        )
        self.assertEqual(
            result["supply_area_m2"],
            84.1,
        )
        self.assertEqual(result["floor"], 7)
        self.assertEqual(
            result["approval_date"],
            "2018-05-10",
        )

        # 광고의 아파트 표현은 공동주택으로 통일한다.
        self.assertEqual(
            result["main_use"],
            "공동주택",
        )

    def test_extract_basement_floor(self) -> None:
        ad_text = (
            "전용 32㎡, B1/5층, "
            "2021/01/03 준공 오피스텔입니다."
        )

        result = extract_listing_fields(ad_text)

        self.assertEqual(result["floor"], -1)
        self.assertEqual(result["total_floors"], 5)
        self.assertEqual(
            result["approval_date"],
            "2021-01-03",
        )
        self.assertEqual(
            result["main_use"],
            "오피스텔",
        )

    def test_extract_total_floor_expression(self) -> None:
        ad_text = (
            "전용 45㎡, 해당층 8층, "
            "전체 20층 공동주택입니다."
        )

        result = extract_listing_fields(ad_text)

        self.assertEqual(result["floor"], 8)
        self.assertEqual(result["total_floors"], 20)

    def test_return_only_existing_fields(self) -> None:
        ad_text = "전용 33.1㎡ 원룸 매물입니다."

        result = extract_listing_fields(ad_text)

        self.assertEqual(
            result,
            {
                "exclusive_area_m2": 33.1,
            },
        )

    def test_invalid_text_type(self) -> None:
        with self.assertRaises(TypeError):
            extract_listing_fields(123)  # type: ignore[arg-type]

    def test_empty_text(self) -> None:
        with self.assertRaises(ValueError):
            extract_listing_fields("   ")


if __name__ == "__main__":
    unittest.main()
