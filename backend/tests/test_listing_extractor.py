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

    def test_extract_exclusive_pyeong(self) -> None:
        ad_text = (
            "전용 8.5평 원룸 매물입니다."
        )

        result = extract_listing_fields(ad_text)

        self.assertAlmostEqual(
            result["exclusive_area_m2"],
            28.0993,
            places=4,
        )

    def test_extract_supply_pyeong(self) -> None:
        ad_text = (
            "전용 10평, 공급면적 25평 "
            "아파트 매물입니다."
        )

        result = extract_listing_fields(ad_text)

        self.assertAlmostEqual(
            result["exclusive_area_m2"],
            33.058,
            places=4,
        )
        self.assertAlmostEqual(
            result["supply_area_m2"],
            82.645,
            places=4,
        )

    def test_square_meter_has_priority_over_pyeong(
        self,
    ) -> None:
        ad_text = (
            "전용 28㎡(8.5평) 원룸입니다."
        )

        result = extract_listing_fields(ad_text)

        self.assertEqual(
            result["exclusive_area_m2"],
            28.0,
        )

    def test_do_not_treat_informal_area_as_exclusive(
        self,
    ) -> None:
        ad_texts = (
            "실평수 7평의 깔끔한 원룸입니다.",
            "실면적 8평 원룸입니다.",
            "실사용면적 9평 원룸입니다.",
        )

        for ad_text in ad_texts:
            with self.subTest(ad_text=ad_text):
                result = extract_listing_fields(
                    ad_text
                )

                self.assertNotIn(
                    "exclusive_area_m2",
                    result,
                )


    def test_do_not_extract_pyeong_range_expression(
        self,
    ) -> None:
        result = extract_listing_fields(
            "전용 8평대 원룸입니다."
        )

        self.assertNotIn(
            "exclusive_area_m2",
            result,
        )


    def test_do_not_extract_non_area_pyeong_words(
        self,
    ) -> None:
        ad_text = (
            "평택시 원룸이며 평일 입주 가능합니다. "
            "1.5룸, 84A 타입입니다."
        )

        result = extract_listing_fields(ad_text)

        self.assertNotIn(
            "exclusive_area_m2",
            result,
        )
        self.assertNotIn(
            "supply_area_m2",
            result,
        )

    def test_invalid_text_type(self) -> None:
        with self.assertRaises(TypeError):
            extract_listing_fields(123)  # type: ignore[arg-type]

    def test_empty_text(self) -> None:
        with self.assertRaises(ValueError):
            extract_listing_fields("   ")


if __name__ == "__main__":
    unittest.main()
