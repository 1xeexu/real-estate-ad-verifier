from pathlib import Path
from pprint import pprint

from ela import generate_ela


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}

DATASET_ROOT = Path("dataset/ela")
RESULT_ROOT = Path("ai/ela/results")


def find_images(directory: Path) -> list[Path]:
    """지정한 폴더의 이미지 파일을 반환한다."""

    if not directory.exists():
        print(f"[경고] 폴더가 없습니다: {directory}")
        return []

    return sorted(
        path
        for path in directory.iterdir()
        if path.is_file()
        and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def run_test_group(
    group_name: str,
    directory: Path,
) -> None:
    images = find_images(directory)

    if not images:
        print(f"[경고] 이미지가 없습니다: {directory}")
        return

    print(
        f"\n===== {group_name.upper()} 분석 시작 "
        f"({len(images)}장) ====="
    )

    for image_path in images:
        output_prefix = f"{group_name}_{image_path.stem}"

        try:
            result = generate_ela(
                input_path=str(image_path),
                output_dir=str(RESULT_ROOT),
                jpeg_quality=90,
                normalization_percentile=99.5,
                highlight_percentile=97.0,
                output_prefix=output_prefix,
            )

            print(f"\n[성공] {image_path}")
            pprint(result)

        except Exception as error:
            print(f"\n[실패] {image_path}")
            print(f"오류: {error}")


def main() -> None:
    RESULT_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    run_test_group(
        group_name="original",
        directory=DATASET_ROOT / "original",
    )

    run_test_group(
        group_name="edited",
        directory=DATASET_ROOT / "edited",
    )


if __name__ == "__main__":
    main()
