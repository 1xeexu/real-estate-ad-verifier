from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
from PIL import Image, ImageOps


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def generate_ela(
    input_path: str,
    output_dir: str,
    jpeg_quality: int = 90,
    normalization_percentile: float = 99.5,
    highlight_percentile: float = 97.0,
    output_prefix: str | None = None,
) -> dict:
    """
    이미지에 ELA(Error Level Analysis)를 적용한다.

    처리 과정:
    1. EXIF 방향 보정
    2. JPEG 재압축
    3. 원본과 재압축본의 픽셀 차이 계산
    4. 픽셀 차이 맵 생성
    5. 컬러 heatmap 생성
    6. 차이가 큰 영역을 원본 위에 overlay

    Args:
        input_path: 분석할 이미지 경로
        output_dir: 결과를 저장할 폴더
        jpeg_quality: JPEG 재압축 품질
        normalization_percentile: 차이 맵 밝기 정규화 기준
        highlight_percentile: overlay에 표시할 상위 차이 영역 기준
        output_prefix: 결과 파일 이름 앞에 붙일 문자열

    Returns:
        생성된 결과 경로와 분석 정보를 담은 dictionary
    """

    start_time = perf_counter()

    input_file = Path(input_path)
    result_dir = Path(output_dir)

    if not input_file.exists():
        raise FileNotFoundError(
            f"이미지를 찾을 수 없습니다: {input_file}"
        )

    if input_file.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"지원하지 않는 이미지 형식입니다: {input_file.suffix}"
        )

    if not 1 <= jpeg_quality <= 100:
        raise ValueError("jpeg_quality는 1~100 사이여야 합니다.")

    if not 0 < normalization_percentile <= 100:
        raise ValueError(
            "normalization_percentile은 0~100 사이여야 합니다."
        )

    if not 0 < highlight_percentile <= 100:
        raise ValueError(
            "highlight_percentile은 0~100 사이여야 합니다."
        )

    result_dir.mkdir(parents=True, exist_ok=True)

    prefix = output_prefix or input_file.stem

    # 휴대폰 이미지의 EXIF 회전 정보를 실제 픽셀 방향에 반영한다.
    with Image.open(input_file) as opened_image:
        original_image = ImageOps.exif_transpose(
            opened_image
        ).convert("RGB")

    original_array = np.asarray(
        original_image,
        dtype=np.uint8,
    )

    recompressed_path = (
        result_dir / f"{prefix}_recompressed_q{jpeg_quality}.jpg"
    )

    # ELA 분석을 위한 JPEG 재압축본 생성
    original_image.save(
        recompressed_path,
        format="JPEG",
        quality=jpeg_quality,
        optimize=False,
    )

    with Image.open(recompressed_path) as opened_image:
        recompressed_image = opened_image.convert("RGB")

    if original_image.size != recompressed_image.size:
        raise ValueError(
            "원본 이미지와 재압축 이미지 크기가 다릅니다: "
            f"{original_image.size} != {recompressed_image.size}"
        )

    recompressed_array = np.asarray(
        recompressed_image,
        dtype=np.uint8,
    )

    # 픽셀별 절대 차이 계산
    difference_array = cv2.absdiff(
        original_array,
        recompressed_array,
    )

    # RGB 채널 중 가장 큰 차이값을 대표값으로 사용
    difference_gray = np.max(
        difference_array,
        axis=2,
    ).astype(np.float32)

    # 최대값 하나가 전체 밝기를 지배하지 않도록
    # 상위 백분위수 값을 기준으로 정규화
    reference_value = float(
        np.percentile(
            difference_gray,
            normalization_percentile,
        )
    )
    reference_value = max(reference_value, 1.0)

    normalized_difference = np.clip(
        difference_gray * (255.0 / reference_value),
        0,
        255,
    ).astype(np.uint8)

    # ① 픽셀 차이 맵 저장
    difference_map_path = (
        result_dir / f"{prefix}_difference_map.png"
    )

    Image.fromarray(
        normalized_difference,
        mode="L",
    ).save(difference_map_path)

    # ② 컬러 heatmap 생성
    heatmap_bgr = cv2.applyColorMap(
        normalized_difference,
        cv2.COLORMAP_JET,
    )

    heatmap_rgb = cv2.cvtColor(
        heatmap_bgr,
        cv2.COLOR_BGR2RGB,
    )

    heatmap_path = result_dir / f"{prefix}_heatmap.png"

    Image.fromarray(
        heatmap_rgb,
        mode="RGB",
    ).save(heatmap_path)

    # 실제 차이값 중 상위 영역만 overlay 대상으로 선택
    nonzero_values = difference_gray[difference_gray > 0]

    if nonzero_values.size > 0:
        highlight_threshold = float(
            np.percentile(
                nonzero_values,
                highlight_percentile,
            )
        )
    else:
        highlight_threshold = 0.0

    highlight_mask = (
        difference_gray >= max(highlight_threshold, 1.0)
    )

    # 작은 노이즈를 일부 줄이기 위한 morphology 처리
    mask_uint8 = (
        highlight_mask.astype(np.uint8) * 255
    )

    kernel = np.ones((3, 3), dtype=np.uint8)

    mask_uint8 = cv2.morphologyEx(
        mask_uint8,
        cv2.MORPH_OPEN,
        kernel,
    )

    highlight_mask = mask_uint8 > 0

    # ③ 원본 위에 heatmap overlay
    overlay_array = original_array.copy()

    blended_array = (
        original_array.astype(np.float32) * 0.60
        + heatmap_rgb.astype(np.float32) * 0.40
    )

    overlay_array[highlight_mask] = np.clip(
        blended_array[highlight_mask],
        0,
        255,
    ).astype(np.uint8)

    overlay_path = result_dir / f"{prefix}_overlay.png"

    Image.fromarray(
        overlay_array,
        mode="RGB",
    ).save(overlay_path)

    # 분석 참고용 간단한 수치
    highlighted_pixel_ratio = float(
        np.mean(highlight_mask) * 100
    )

    processing_time_ms = round(
        (perf_counter() - start_time) * 1000,
        2,
    )

    return {
        "status": "completed",
        "input_path": str(input_file),
        "recompressed_path": str(recompressed_path),
        "difference_map_path": str(difference_map_path),
        "heatmap_path": str(heatmap_path),
        "overlay_path": str(overlay_path),
        "width": original_image.width,
        "height": original_image.height,
        "jpeg_quality": jpeg_quality,
        "normalization_percentile": normalization_percentile,
        "highlight_percentile": highlight_percentile,
        "highlighted_pixel_ratio": round(
            highlighted_pixel_ratio,
            4,
        ),
        "processing_time_ms": processing_time_ms,
    }
