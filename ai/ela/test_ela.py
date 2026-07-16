from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from ela import analyze_ela


IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"
}


def find_images(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(
        path
        for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def print_result(category: str, image_path: Path, result: dict[str, Any]) -> None:
    print(f"\n[{category}] {image_path.name}")
    print(f"  status: {result['status']}")
    print(f"  size: {result['width']} x {result['height']}")
    print(f"  qualities: {result['jpeg_qualities']}")
    print(
        "  suspicious_pixel_ratio_percent: "
        f"{result['suspicious_pixel_ratio_percent']:.6f}%"
    )
    print(f"  suspicious_region_count: {result['suspicious_region_count']}")
    print(f"  ela_anomaly_score: {result['ela_anomaly_score']:.2f}")
    print(f"  risk_level: {result['risk_level']}")
    print(f"  processing_time_ms: {result['processing_time_ms']:.2f}")
    print(f"  overlay: {result['paths']['overlay']}")
    print(f"  json: {result['paths']['analysis_json']}")


def save_batch_summary(rows: list[dict[str, Any]], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "ela_batch_summary.csv"
    json_path = output_dir / "ela_batch_summary.json"

    fieldnames = [
        "category",
        "filename",
        "status",
        "width",
        "height",
        "jpeg_qualities",
        "suspicious_pixel_ratio_percent",
        "suspicious_region_count",
        "ela_anomaly_score",
        "risk_level",
        "processing_time_ms",
        "overlay_path",
        "analysis_json_path",
        "error",
    ]

    with csv_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(rows, file, ensure_ascii=False, indent=2)

    print("\n===== 일괄 분석 요약 =====")
    print(f"CSV: {csv_path}")
    print(f"JSON: {json_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="original/edited/test 폴더의 이미지를 다중 품질 ELA로 분석합니다."
    )
    parser.add_argument(
        "--qualities",
        nargs="+",
        type=int,
        default=[85, 90, 95],
        help="JPEG 재압축 품질 목록 (기본값: 85 90 95)",
    )
    parser.add_argument("--normalization-percentile", type=float, default=99.5)
    parser.add_argument("--threshold-percentile", type=float, default=97.0)
    parser.add_argument("--minimum-mask-intensity", type=int, default=40)
    parser.add_argument("--min-component-area-ratio", type=float, default=0.00005)
    parser.add_argument(
        "--save-per-quality-maps",
        action="store_true",
        help="각 품질별 차이 맵도 저장합니다.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    project_root = Path(__file__).resolve().parents[2]
    dataset_root = project_root / "dataset" / "ela"
    output_root = project_root / "ai" / "ela" / "results"

    categories = {
        "original": dataset_root / "original",
        "edited": dataset_root / "edited",
        "test": dataset_root / "test",
    }

    rows: list[dict[str, Any]] = []
    total_images = sum(len(find_images(path)) for path in categories.values())
    if total_images == 0:
        print(f"분석할 이미지가 없습니다: {dataset_root}")
        return

    print("===== 다중 품질 ELA 분석 시작 =====")
    print(f"qualities: {args.qualities}")

    for category, directory in categories.items():
        images = find_images(directory)
        if not images:
            continue

        print(f"\n===== {category.upper()} ({len(images)}장) =====")

        for image_path in images:
            output_prefix = f"{category}_{image_path.stem}"
            try:
                result = analyze_ela(
                    image_path,
                    output_root,
                    output_prefix=output_prefix,
                    jpeg_qualities=args.qualities,
                    normalization_percentile=args.normalization_percentile,
                    threshold_percentile=args.threshold_percentile,
                    minimum_mask_intensity=args.minimum_mask_intensity,
                    min_component_area_ratio=args.min_component_area_ratio,
                    save_per_quality_maps=args.save_per_quality_maps,
                )
                print_result(category, image_path, result)

                rows.append(
                    {
                        "category": category,
                        "filename": image_path.name,
                        "status": result["status"],
                        "width": result["width"],
                        "height": result["height"],
                        "jpeg_qualities": ",".join(
                            str(q) for q in result["jpeg_qualities"]
                        ),
                        "suspicious_pixel_ratio_percent": result[
                            "suspicious_pixel_ratio_percent"
                        ],
                        "suspicious_region_count": result[
                            "suspicious_region_count"
                        ],
                        "ela_anomaly_score": result["ela_anomaly_score"],
                        "risk_level": result["risk_level"],
                        "processing_time_ms": result["processing_time_ms"],
                        "overlay_path": result["paths"]["overlay"],
                        "analysis_json_path": result["paths"]["analysis_json"],
                        "error": "",
                    }
                )

            except Exception as error:
                print(f"\n[{category}] {image_path.name}")
                print(f"  ERROR: {error}")
                rows.append(
                    {
                        "category": category,
                        "filename": image_path.name,
                        "status": "failed",
                        "width": "",
                        "height": "",
                        "jpeg_qualities": ",".join(str(q) for q in args.qualities),
                        "suspicious_pixel_ratio_percent": "",
                        "suspicious_region_count": "",
                        "ela_anomaly_score": "",
                        "risk_level": "",
                        "processing_time_ms": "",
                        "overlay_path": "",
                        "analysis_json_path": "",
                        "error": str(error),
                    }
                )

    save_batch_summary(rows, output_root)


if __name__ == "__main__":
    main()
