"""OpenCV image preprocessing used before OCR.

The pipeline turns a colour image into clean grayscale text:
grayscale -> deskew -> denoise -> (optional) adaptive threshold.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np


@dataclass
class PreprocessResult:
    image: np.ndarray  # grayscale uint8, ready for OCR
    angle: float = 0.0
    applied: list[str] = field(default_factory=list)


def ensure_gray(image: np.ndarray) -> np.ndarray:
    """Convert an RGB/BGR/gray image to grayscale."""
    if image is None or image.size == 0:
        raise ValueError("Empty image")
    if image.ndim == 2:
        return image
    if image.ndim == 3:
        if image.shape[2] == 4:
            return cv2.cvtColor(image, cv2.COLOR_RGBA2GRAY)
        return cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    raise ValueError(f"Unsupported image shape: {image.shape}")


def _estimate_angle(gray: np.ndarray) -> float:
    """Estimate the skew angle of a text block using min-area rectangle."""
    height, width = gray.shape
    scale = min(1.0, 1500.0 / max(height, width))
    small = gray if scale == 1.0 else cv2.resize(gray, None, fx=scale, fy=scale)

    binary = cv2.threshold(
        small, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU
    )[1]
    coords = np.column_stack(np.where(binary > 0))
    if coords.shape[0] < 200:  # not enough ink to estimate reliably
        return 0.0

    angle = cv2.minAreaRect(coords)[-1]
    # OpenCV returns angles in [-90, 0); normalise to [-45, 45]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    return float(angle)


def deskew(gray: np.ndarray, max_angle: float = 30.0) -> tuple[np.ndarray, float]:
    """Rotate a grayscale image so the text baseline is horizontal."""
    angle = _estimate_angle(gray)
    if abs(angle) < 0.5 or abs(angle) > max_angle:
        return gray, 0.0

    height, width = gray.shape
    matrix = cv2.getRotationMatrix2D((width / 2.0, height / 2.0), angle, 1.0)
    rotated = cv2.warpAffine(
        gray,
        matrix,
        (width, height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return rotated, angle


def denoise(gray: np.ndarray) -> np.ndarray:
    """Remove scanner noise while keeping character edges sharp."""
    pixels = gray.shape[0] * gray.shape[1]
    if pixels <= 6_000_000:
        return cv2.fastNlMeansDenoising(
            gray, None, h=10, templateWindowSize=7, searchWindowSize=21
        )
    return cv2.medianBlur(gray, 3)


def preprocess_image(
    image: np.ndarray,
    *,
    enhance: bool = True,
    apply_deskew: bool = True,
    apply_denoise: bool = True,
    apply_threshold: bool = False,
) -> PreprocessResult:
    """Convert an RGB image into clean grayscale suitable for Tesseract."""
    gray = ensure_gray(image)
    result = PreprocessResult(image=gray)

    if enhance and apply_deskew:
        gray, angle = deskew(gray)
        result.image = gray
        result.angle = angle
        if abs(angle) >= 0.5:
            result.applied.append(f"deskew ({angle:+.2f})")

    if enhance and apply_denoise:
        result.image = denoise(result.image)
        result.applied.append("denoise")

    if enhance and apply_threshold:
        result.image = cv2.adaptiveThreshold(
            result.image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 15
        )
        result.applied.append("adaptive threshold")

    return result