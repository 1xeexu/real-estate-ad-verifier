from __future__ import annotations

import io
import json
import math
import time
from pathlib import Path
from typing import Any, Iterable, Sequence

import cv2
import numpy as np
from PIL import Image, ImageOps


SUPPORTED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"
}


def _validate_qualities(qualities: Iterable[int]) -> tuple[int, ...]:
    validated = tuple(sorted(set(int(q) for q in qualities)))
    if not validated:
        raise ValueError("jpeg_qualities에는 하나 이상의 품질값이 필요합니다.")
    invalid = [q for q in validated if q < 1 or q > 100]
    if invalid:
        raise ValueError(f"JPEG 품질은 1~100이어야 합니다: {invalid}")
    return validated


def _load_rgb_image(image_path: Path) -> tuple[Image.Image, str | None]:
    if not image_path.exists():
        raise FileNotFoundError(f"이미지 파일을 찾을 수 없습니다: {image_path}")
    if image_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"지원하지 않는 이미지 형식입니다: {image_path.suffix}")

    with Image.open(image_path) as opened:
        source_format = opened.format
        image = ImageOps.exif_transpose(opened).convert("RGB")
    return image, source_format


def _jpeg_recompress(image: Image.Image, quality: int) -> Image.Image:
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=quality, optimize=True)
    buffer.seek(0)
    with Image.open(buffer) as recompressed:
        return recompressed.convert("RGB").copy()


def _compute_difference(original: Image.Image, recompressed: Image.Image) -> np.ndarray:
    original_array = np.asarray(original, dtype=np.int16)
    recompressed_array = np.asarray(recompressed, dtype=np.int16)
    absolute_difference = np.abs(original_array - recompressed_array)
    return absolute_difference.max(axis=2).astype(np.float32)


def _percentile_normalize(
    difference: np.ndarray,
    percentile: float,
) -> tuple[np.ndarray, float]:
    positive = difference[difference > 0]
    if positive.size == 0:
        return np.zeros_like(difference, dtype=np.uint8), 0.0

    scale = float(np.percentile(positive, percentile))
    if scale <= 1e-8:
        return np.zeros_like(difference, dtype=np.uint8), scale

    normalized = np.clip(difference / scale * 255.0, 0, 255)
    return normalized.astype(np.uint8), scale


def _build_quality_mask(
    normalized_map: np.ndarray,
    threshold_percentile: float,
    minimum_intensity: int,
) -> tuple[np.ndarray, float]:
    smoothed = cv2.GaussianBlur(normalized_map, (5, 5), 0)
    positive = smoothed[smoothed > 0]
    if positive.size == 0:
        return np.zeros_like(normalized_map, dtype=np.uint8), 255.0

    percentile_threshold = float(np.percentile(positive, threshold_percentile))
    threshold = max(percentile_threshold, float(minimum_intensity))
    mask = (smoothed >= threshold).astype(np.uint8) * 255
    return mask, threshold


def _adaptive_kernel_size(height: int, width: int) -> int:
    estimated = int(round(min(height, width) * 0.0015))
    estimated = max(3, min(7, estimated))
    if estimated % 2 == 0:
        estimated += 1
    return estimated


def _clean_and_extract_regions(
    raw_mask: np.ndarray,
    intensity_map: np.ndarray,
    min_component_area_ratio: float,
    max_regions: int,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    height, width = raw_mask.shape
    total_pixels = height * width
    min_area = max(16, int(total_pixels * min_component_area_ratio))

    kernel_size = _adaptive_kernel_size(height, width)
    open_kernel = np.ones((kernel_size, kernel_size), np.uint8)
    close_kernel = np.ones((kernel_size + 2, kernel_size + 2), np.uint8)

    cleaned = cv2.morphologyEx(raw_mask, cv2.MORPH_OPEN, open_kernel)
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, close_kernel)

    component_count, labels, stats, _ = cv2.connectedComponentsWithStats(
        cleaned, connectivity=8
    )

    candidates: list[dict[str, Any]] = []
    for component_id in range(1, component_count):
        x, y, box_width, box_height, area = stats[component_id]
        if int(area) < min_area:
            continue

        component_pixels = labels == component_id
        mean_intensity = float(intensity_map[component_pixels].mean())
        max_intensity = int(intensity_map[component_pixels].max())

        candidates.append(
            {
                "component_id": int(component_id),
                "x": int(x),
                "y": int(y),
                "width": int(box_width),
                "height": int(box_height),
                "area_pixels": int(area),
                "area_ratio_percent": round(area / total_pixels * 100.0, 6),
                "mean_intensity": round(mean_intensity, 2),
                "max_intensity": max_intensity,
                "normalized_box": {
                    "x": round(x / width, 6),
                    "y": round(y / height, 6),
                    "width": round(box_width / width, 6),
                    "height": round(box_height / height, 6),
                },
            }
        )

    candidates.sort(
        key=lambda region: (region["area_pixels"], region["mean_intensity"]),
        reverse=True,
    )
    selected = candidates[:max_regions]

    filtered_mask = np.zeros_like(cleaned)
    selected_ids = {region["component_id"] for region in selected}
    for component_id in selected_ids:
        filtered_mask[labels == component_id] = 255

    for index, region in enumerate(selected, start=1):
        region["region_id"] = index
        region.pop("component_id", None)

    return filtered_mask, selected


def _calculate_heuristic_score(
    mask: np.ndarray,
    consensus_map: np.ndarray,
    vote_map: np.ndarray,
    quality_count: int,
    regions: Sequence[dict[str, Any]],
) -> tuple[float, str, dict[str, float]]:
    suspicious_pixels = mask > 0
    suspicious_count = int(suspicious_pixels.sum())
    total_pixels = int(mask.size)

    if suspicious_count == 0:
        components = {
            "coverage": 0.0,
            "intensity": 0.0,
            "quality_consistency": 0.0,
            "largest_region_concentration": 0.0,
        }
        return 0.0, "low", components

    suspicious_ratio_percent = suspicious_count / total_pixels * 100.0
    mean_intensity = float(consensus_map[suspicious_pixels].mean())
    mean_consistency = float((vote_map[suspicious_pixels] / quality_count).mean())

    largest_area = max((int(region["area_pixels"]) for region in regions), default=0)
    largest_region_concentration = largest_area / suspicious_count

    # 편집 확률이 아니라 ELA 결과를 요약하는 설명용 휴리스틱 점수이다.
    coverage_component = min(suspicious_ratio_percent / 1.0, 1.0) * 30.0
    intensity_component = min(mean_intensity / 255.0, 1.0) * 25.0
    consistency_component = min(mean_consistency, 1.0) * 25.0
    concentration_component = min(largest_region_concentration / 0.6, 1.0) * 20.0

    score = round(
        coverage_component
        + intensity_component
        + consistency_component
        + concentration_component,
        2,
    )

    if score >= 60:
        risk_level = "high"
    elif score >= 30:
        risk_level = "medium"
    else:
        risk_level = "low"

    components = {
        "coverage": round(coverage_component, 2),
        "intensity": round(intensity_component, 2),
        "quality_consistency": round(consistency_component, 2),
        "largest_region_concentration": round(concentration_component, 2),
    }
    return score, risk_level, components


def _save_gray_or_bgr_image(image: np.ndarray, path: Path) -> None:
    if not cv2.imwrite(str(path), image):
        raise OSError(f"이미지를 저장하지 못했습니다: {path}")


def _make_overlay(
    original: Image.Image,
    heatmap_bgr: np.ndarray,
    mask: np.ndarray,
    regions: Sequence[dict[str, Any]],
) -> np.ndarray:
    original_rgb = np.asarray(original)
    original_bgr = cv2.cvtColor(original_rgb, cv2.COLOR_RGB2BGR)

    blended = cv2.addWeighted(original_bgr, 0.62, heatmap_bgr, 0.38, 0)
    overlay = original_bgr.copy()
    selected = mask > 0
    overlay[selected] = blended[selected]

    for region in regions:
        x = int(region["x"])
        y = int(region["y"])
        width = int(region["width"])
        height = int(region["height"])
        region_id = int(region["region_id"])

        cv2.rectangle(
            overlay,
            (x, y),
            (x + width, y + height),
            (0, 255, 255),
            2,
        )
        cv2.putText(
            overlay,
            f"R{region_id}",
            (x, max(18, y - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )

    return overlay


def analyze_ela(
    image_path: str | Path,
    output_dir: str | Path = "ai/ela/results",
    *,
    output_prefix: str | None = None,
    jpeg_qualities: Sequence[int] = (85, 90, 95),
    normalization_percentile: float = 99.5,
    threshold_percentile: float = 97.0,
    minimum_mask_intensity: int = 40,
    min_quality_votes: int | None = None,
    min_component_area_ratio: float = 0.00005,
    max_regions: int = 15,
    save_recompressed: bool = True,
    save_per_quality_maps: bool = False,
) -> dict[str, Any]:
    """
    여러 JPEG 품질의 ELA 결과를 결합하여 차이 맵, heatmap, mask,
    bounding box overlay 및 휴리스틱 이상 점수를 생성한다.

    ela_anomaly_score는 편집 확률이나 정확도가 아니다.
    JPEG 재압축 오차의 크기, 품질별 일관성, 영역 집중도를
    정리한 설명용 휴리스틱 점수이다.
    """
    started_at = time.perf_counter()

    image_path = Path(image_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    qualities = _validate_qualities(jpeg_qualities)

    if not 90.0 <= normalization_percentile <= 100.0:
        raise ValueError("normalization_percentile은 90~100이어야 합니다.")
    if not 50.0 <= threshold_percentile <= 100.0:
        raise ValueError("threshold_percentile은 50~100이어야 합니다.")
    if not 0 <= minimum_mask_intensity <= 255:
        raise ValueError("minimum_mask_intensity는 0~255이어야 합니다.")
    if min_component_area_ratio < 0:
        raise ValueError("min_component_area_ratio는 0 이상이어야 합니다.")
    if max_regions < 1:
        raise ValueError("max_regions는 1 이상이어야 합니다.")

    if min_quality_votes is None:
        min_quality_votes = math.floor(len(qualities) / 2) + 1
    if min_quality_votes < 1 or min_quality_votes > len(qualities):
        raise ValueError("min_quality_votes는 1 이상 JPEG 품질 개수 이하여야 합니다.")

    original, source_format = _load_rgb_image(image_path)
    width, height = original.size
    prefix = output_prefix or image_path.stem

    normalized_maps: list[np.ndarray] = []
    quality_masks: list[np.ndarray] = []
    quality_results: list[dict[str, Any]] = []

    for quality in qualities:
        recompressed = _jpeg_recompress(original, quality)
        difference = _compute_difference(original, recompressed)
        normalized, normalization_scale = _percentile_normalize(
            difference, normalization_percentile
        )
        quality_mask, quality_threshold = _build_quality_mask(
            normalized, threshold_percentile, minimum_mask_intensity
        )

        normalized_maps.append(normalized)
        quality_masks.append(quality_mask)

        quality_entry: dict[str, Any] = {
            "quality": quality,
            "mean_raw_difference": round(float(difference.mean()), 4),
            "max_raw_difference": round(float(difference.max()), 4),
            "normalization_scale": round(normalization_scale, 4),
            "mask_threshold": round(quality_threshold, 4),
            "raw_highlighted_ratio_percent": round(
                float((quality_mask > 0).mean() * 100.0), 6
            ),
        }

        if save_recompressed:
            recompressed_path = output_dir / f"{prefix}_recompressed_q{quality}.jpg"
            recompressed.save(recompressed_path)
            quality_entry["recompressed_path"] = str(recompressed_path)

        if save_per_quality_maps:
            quality_map_path = output_dir / f"{prefix}_difference_q{quality}.png"
            _save_gray_or_bgr_image(normalized, quality_map_path)
            quality_entry["difference_map_path"] = str(quality_map_path)

        quality_results.append(quality_entry)

    normalized_stack = np.stack(normalized_maps, axis=0)
    consensus_map = np.mean(normalized_stack, axis=0).astype(np.uint8)
    vote_map = np.sum(
        np.stack([mask > 0 for mask in quality_masks], axis=0), axis=0
    ).astype(np.uint8)

    detection_map = cv2.GaussianBlur(consensus_map, (5, 5), 0)
    positive_consensus = detection_map[detection_map > 0]
    if positive_consensus.size == 0:
        consensus_threshold = 255.0
    else:
        consensus_threshold = max(
            float(np.percentile(positive_consensus, threshold_percentile)),
            float(minimum_mask_intensity),
        )

    raw_consensus_mask = (
        (vote_map >= min_quality_votes) & (detection_map >= consensus_threshold)
    ).astype(np.uint8) * 255

    filtered_mask, regions = _clean_and_extract_regions(
        raw_consensus_mask,
        consensus_map,
        min_component_area_ratio,
        max_regions,
    )

    suspicious_pixel_ratio = round(float((filtered_mask > 0).mean() * 100.0), 6)
    heatmap = cv2.applyColorMap(consensus_map, cv2.COLORMAP_JET)
    overlay = _make_overlay(original, heatmap, filtered_mask, regions)

    difference_map_path = output_dir / f"{prefix}_difference_map.png"
    heatmap_path = output_dir / f"{prefix}_heatmap.png"
    mask_path = output_dir / f"{prefix}_mask.png"
    overlay_path = output_dir / f"{prefix}_overlay.png"
    json_path = output_dir / f"{prefix}_analysis.json"

    _save_gray_or_bgr_image(consensus_map, difference_map_path)
    _save_gray_or_bgr_image(heatmap, heatmap_path)
    _save_gray_or_bgr_image(filtered_mask, mask_path)
    _save_gray_or_bgr_image(overlay, overlay_path)

    score, risk_level, score_components = _calculate_heuristic_score(
        filtered_mask,
        consensus_map,
        vote_map,
        len(qualities),
        regions,
    )

    processing_time_ms = round((time.perf_counter() - started_at) * 1000.0, 2)

    warnings: list[str] = [
        "ELA 강조 영역은 편집 확정 영역이 아니라 JPEG 압축 오차 후보 영역입니다.",
        "ela_anomaly_score는 편집 확률이나 모델 정확도가 아닌 휴리스틱 이상 점수입니다.",
    ]
    if source_format and source_format.upper() != "JPEG":
        warnings.append(
            f"입력 형식이 {source_format}이므로 JPEG 변환 영향이 결과에 포함됩니다."
        )

    result: dict[str, Any] = {
        "status": "completed",
        "input_path": str(image_path),
        "source_format": source_format,
        "width": width,
        "height": height,
        "jpeg_qualities": list(qualities),
        "min_quality_votes": min_quality_votes,
        "normalization_percentile": normalization_percentile,
        "threshold_percentile": threshold_percentile,
        "consensus_threshold": round(consensus_threshold, 4),
        "suspicious_pixel_ratio_percent": suspicious_pixel_ratio,
        # 이전 코드와의 호환을 위한 별칭
        "highlighted_pixel_ratio": suspicious_pixel_ratio,
        "suspicious_region_count": len(regions),
        "suspicious_regions": regions,
        "ela_anomaly_score": score,
        "risk_level": risk_level,
        "score_components": score_components,
        "score_interpretation": "heuristic_anomaly_score_not_edit_probability",
        "processing_time_ms": processing_time_ms,
        "quality_results": quality_results,
        "paths": {
            "difference_map": str(difference_map_path),
            "heatmap": str(heatmap_path),
            "mask": str(mask_path),
            "overlay": str(overlay_path),
            "analysis_json": str(json_path),
        },
        "warnings": warnings,
    }

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)

    return result
