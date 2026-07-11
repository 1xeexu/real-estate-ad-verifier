"""
광각 렌즈 왜곡 보정 스타터 (OpenCV, Zhang's method 기반)

두 가지 사용 흐름을 담았다.
  1) calibrate(): 체커보드 이미지들로 카메라 내부행렬 K와 왜곡계수 dist를 구한다.
  2) undistort(): 구한 K/dist로 입력 이미지의 왜곡을 편다.

체커보드가 없는 실제 매물 사진은 Week 2~3에 '단일 이미지(line-based) 보정'을
별도로 붙일 예정(연구 노트 2-2 참고). 이 파일은 캘리브레이션 파이프라인의 뼈대다.

사용 예:
  # 체커보드 이미지가 data/calib/*.jpg 에 있을 때
  python src/undistort.py --calib-dir data/calib --input data/sample.jpg --out out.jpg
"""
from __future__ import annotations

import argparse
import glob
import os

import cv2
import numpy as np


def calibrate(calib_dir: str, board_size: tuple[int, int] = (9, 6)):
    """체커보드 이미지들로 (K, dist)를 추정한다.

    board_size: 내부 코너 개수 (가로, 세로). 예) 10x7칸 보드 -> (9, 6).
    """
    # 보드 좌표계에서의 3D 점 (z=0 평면). (0,0,0), (1,0,0), ...
    objp = np.zeros((board_size[0] * board_size[1], 3), np.float32)
    objp[:, :2] = np.mgrid[0 : board_size[0], 0 : board_size[1]].T.reshape(-1, 2)

    obj_points: list[np.ndarray] = []  # 3D 점
    img_points: list[np.ndarray] = []  # 2D 검출 코너

    paths = sorted(
        p
        for ext in ("*.jpg", "*.jpeg", "*.png")
        for p in glob.glob(os.path.join(calib_dir, ext))
    )
    if not paths:
        raise FileNotFoundError(f"체커보드 이미지를 찾을 수 없음: {calib_dir}")

    gray = None
    for path in paths:
        img = cv2.imread(path)
        if img is None:
            print(f"[skip] 읽기 실패: {path}")
            continue
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        found, corners = cv2.findChessboardCorners(gray, board_size, None)
        if not found:
            print(f"[skip] 코너 미검출: {path}")
            continue
        # 서브픽셀 정밀화
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
        corners = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)
        obj_points.append(objp)
        img_points.append(corners)

    if not obj_points:
        raise RuntimeError("유효한 체커보드 검출 이미지가 없음. board_size를 확인하세요.")

    # Zhang's method: 닫힌 해 + 비선형 정밀화 (OpenCV가 내부 수행)
    rms, K, dist, _rvecs, _tvecs = cv2.calibrateCamera(
        obj_points, img_points, gray.shape[::-1], None, None
    )
    print(f"[calib] 사용 이미지 {len(obj_points)}장, 재투영 RMS 오차 = {rms:.4f}px")
    return K, dist


def undistort(img: np.ndarray, K: np.ndarray, dist: np.ndarray) -> np.ndarray:
    """K/dist로 왜곡을 편다. 유효 화면만 crop해서 반환."""
    h, w = img.shape[:2]
    new_K, roi = cv2.getOptimalNewCameraMatrix(K, dist, (w, h), alpha=1, newImgSize=(w, h))
    corrected = cv2.undistort(img, K, dist, None, new_K)
    x, y, rw, rh = roi
    if rw > 0 and rh > 0:
        corrected = corrected[y : y + rh, x : x + rw]
    return corrected


def main() -> None:
    ap = argparse.ArgumentParser(description="광각 왜곡 보정 스타터")
    ap.add_argument("--calib-dir", required=True, help="체커보드 이미지 폴더")
    ap.add_argument("--input", required=True, help="보정할 입력 이미지")
    ap.add_argument("--out", default="undistorted.jpg", help="출력 경로")
    ap.add_argument("--board", default="9x6", help="체커보드 내부 코너 (가로x세로), 예: 9x6")
    args = ap.parse_args()

    cols, rows = (int(v) for v in args.board.lower().split("x"))
    K, dist = calibrate(args.calib_dir, (cols, rows))
    print("K =\n", K)
    print("dist =", dist.ravel())

    img = cv2.imread(args.input)
    if img is None:
        raise FileNotFoundError(f"입력 이미지를 읽을 수 없음: {args.input}")

    corrected = undistort(img, K, dist)
    cv2.imwrite(args.out, corrected)
    print(f"[done] 보정 결과 저장: {args.out}")


if __name__ == "__main__":
    main()
