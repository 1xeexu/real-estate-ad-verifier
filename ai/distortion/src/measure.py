"""
기준 사물 기반 실면적 역산 데모 (pixels-per-metric)

원리 (연구 노트 4장):
  scale(cm/px) = 기준사물_실제폭(cm) / 기준사물_픽셀폭(px)
  이 scale로 방의 픽셀 크기를 실측(cm)으로 환산 -> 면적(m^2) 추정.

이 파일은 '개념 증명'용이다. Week 2~3에 기준 사물(문틀/타일) 검출을
YOLO 등으로 자동화하면, 아래 ref_width_px 를 검출 bbox 폭으로 대체하면 된다.

지금은 기준 사물의 픽셀폭을 (a) 인자로 직접 주거나 (b) 마우스로 두 점을
찍어 측정할 수 있게 했다.

사용 예:
  # 기준 사물(문틀) 실제폭 90cm, 픽셀폭 300px 을 알고 방 픽셀크기를 줄 때
  python src/measure.py --ref-width-cm 90 --ref-width-px 300 \
      --room-px 1200x800 --claimed-area 28
"""
from __future__ import annotations

import argparse


def estimate_area(
    ref_width_cm: float,
    ref_width_px: float,
    room_w_px: float,
    room_h_px: float,
) -> float:
    """기준 사물로 방의 실제 면적(m^2)을 추정."""
    if ref_width_px <= 0:
        raise ValueError("기준 사물 픽셀폭이 0 이하입니다 (검출 실패).")
    scale_cm_per_px = ref_width_cm / ref_width_px  # cm/px
    room_w_cm = room_w_px * scale_cm_per_px
    room_h_cm = room_h_px * scale_cm_per_px
    area_m2 = (room_w_cm / 100.0) * (room_h_cm / 100.0)
    return area_m2


def area_diff_percent(estimated: float, claimed: float) -> float:
    """주장 면적 대비 과장률(%). 양수면 주장이 실제보다 넓게 부풀려졌다는 뜻."""
    if estimated <= 0:
        raise ValueError("추정 면적이 0 이하입니다.")
    return (claimed - estimated) / estimated * 100.0


def main() -> None:
    ap = argparse.ArgumentParser(description="기준 사물 기반 실면적 역산 데모")
    ap.add_argument("--ref-width-cm", type=float, required=True,
                    help="기준 사물 실제 폭(cm). 예) 문틀 90")
    ap.add_argument("--ref-width-px", type=float, required=True,
                    help="기준 사물 픽셀 폭(px). Week2부터 YOLO bbox 폭으로 대체")
    ap.add_argument("--room-px", required=True,
                    help="방의 픽셀 크기 WxH. 예) 1200x800")
    ap.add_argument("--claimed-area", type=float, default=None,
                    help="매물이 주장한 면적(m^2). 주면 과장률도 출력")
    args = ap.parse_args()

    room_w_px, room_h_px = (float(v) for v in args.room_px.lower().split("x"))
    est = estimate_area(args.ref_width_cm, args.ref_width_px, room_w_px, room_h_px)
    print(f"[결과] 추정 실면적 = {est:.2f} m^2")

    if args.claimed_area is not None:
        diff = area_diff_percent(est, args.claimed_area)
        print(f"[결과] 주장 면적 = {args.claimed_area:.2f} m^2, 과장률 = {diff:+.1f}%")
        if abs(diff) <= 10:
            print("       -> 오차 10% 이내: 왜곡 관련 감점 없음(제안 기준)")
        else:
            print("       -> 오차 10% 초과: 공간 과장 의심")


if __name__ == "__main__":
    main()
