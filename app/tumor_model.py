from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np
from PIL import Image


class InvalidMRIImageError(ValueError):
    """Raised when the uploaded image does not resemble a brain MRI scan."""


def _edge_density(image_array: np.ndarray) -> float:
    gy, gx = np.gradient(image_array)
    grad = np.sqrt(gx**2 + gy**2)
    return float(np.mean(grad))


def _center_hotspot_strength(image_array: np.ndarray) -> float:
    height, width = image_array.shape
    # Focus on central 40% region to detect bright tumor hotspots
    y0 = int(height * 0.3)
    y1 = int(height * 0.7)
    x0 = int(width * 0.3)
    x1 = int(width * 0.7)

    center = image_array[y0:y1, x0:x1]
    if center.size == 0:
        return 0.0

    center_high = float(np.percentile(center, 97))
    center_med = float(np.percentile(center, 55))
    global_med = float(np.percentile(image_array, 60))

    hotspot = max(0.0, center_high - max(center_med, global_med))
    return float(np.clip(hotspot * 4.5, 0.0, 1.0))


StageCode = Literal["Stage I", "Stage II", "Stage III", "Stage IV"]

STAGE_INFO: tuple[tuple[StageCode, str], ...] = (
    ("Stage I", "Stage I – Localized (Low Grade)"),
    ("Stage II", "Stage II – Early Growth (Low Grade)"),
    ("Stage III", "Stage III – Regional Spread (Anaplastic)"),
    ("Stage IV", "Stage IV – Advanced (Glioblastoma)"),
)

STAGE_CENTERS = np.asarray([0.2, 0.4, 0.6, 0.8], dtype=np.float32)
SIGMA = 0.16


@dataclass(slots=True)
class StageBreakdown:
    code: StageCode
    label: str
    value: float


@dataclass(slots=True)
class PredictionResult:
    has_tumor: bool
    stage_code: StageCode | str
    stage_label: str
    confidence: float
    stage_scores: list[StageBreakdown]


class TumorStagePredictor:
    """Very small heuristic model used for demonstration purposes only."""

    def __init__(self) -> None:
        self._ready = True

    def predict_from_path(self, image_path: Path) -> PredictionResult:
        with Image.open(image_path) as image:
            rgb_image = image.convert("RGB")
            self._validate_mri_like(rgb_image)
            grayscale = rgb_image.convert("L")

        image_array = np.asarray(grayscale, dtype=np.float32) / 255.0

        brightness = float(np.mean(image_array))
        contrast = float(np.std(image_array))
        bright_ratio = float(np.mean(image_array > 0.72))
        dark_ratio = float(np.mean(image_array < 0.15))
        edge_strength = _edge_density(image_array)
        hotspot_strength = _center_hotspot_strength(image_array)

        contrast_norm = float(np.clip(contrast * 1.9, 0.0, 1.0))
        edge_norm = float(np.clip(edge_strength * 3.2, 0.0, 1.0))
        bright_norm = float(np.clip(bright_ratio * 2.4, 0.0, 1.0))

        tumor_signal = (
            0.55 * hotspot_strength
            + 0.25 * contrast_norm
            + 0.15 * edge_norm
            + 0.05 * bright_norm
        )
        tumor_signal = float(np.clip(tumor_signal, 0.0, 1.0))

        # Use tumor signal to drive stage distribution when applicable
        stage_focus = float(np.clip(0.2 + tumor_signal * 0.7 + brightness * 0.1, 0.0, 1.0))
        raw_scores = np.exp(-((stage_focus - STAGE_CENTERS) ** 2) / (2 * SIGMA**2))
        weights = raw_scores / float(np.sum(raw_scores))

        has_tumor = tumor_signal >= 0.46 and hotspot_strength >= 0.18 and contrast_norm >= 0.22

        if has_tumor:
            stage_scores = [
                StageBreakdown(code=code, label=label, value=float(weight))
                for (code, label), weight in zip(STAGE_INFO, weights)
            ]
            top_index = int(np.argmax(weights))
            top_code, top_label = STAGE_INFO[top_index]
            stage_code: StageCode | str = top_code
            stage_label = top_label
            confidence = tumor_signal
        else:
            stage_scores = [
                StageBreakdown(code=code, label=label, value=float(weight * tumor_signal))
                for (code, label), weight in zip(STAGE_INFO, weights)
            ]
            stage_code = "No Tumor"
            stage_label = "No tumor detected"
            confidence = tumor_signal

        return PredictionResult(has_tumor, stage_code, stage_label, confidence, stage_scores)

    def _validate_mri_like(self, image: Image.Image) -> None:
        np_image = np.asarray(image, dtype=np.float32)

        if np_image.ndim == 3:
            channel_mean = np.mean(np_image, axis=2, keepdims=True)
            color_variance = float(np.mean(np.abs(np_image - channel_mean)))
        else:
            color_variance = 0.0

        grayscale = image.convert("L")
        gray_array = np.asarray(grayscale, dtype=np.float32) / 255.0

        texture = float(np.std(gray_array))
        bright_fraction = float(np.mean(gray_array > 0.9))
        dark_fraction = float(np.mean(gray_array < 0.05))

        height, width = gray_array.shape
        aspect_ratio = max(height, width) / max(1, min(height, width))

        margin = max(4, int(0.08 * min(height, width)))
        border_mask = np.zeros_like(gray_array, dtype=bool)
        border_mask[:margin, :] = True
        border_mask[-margin:, :] = True
        border_mask[:, :margin] = True
        border_mask[:, -margin:] = True
        border_dark_fraction = float(np.mean(gray_array[border_mask] < 0.18))

        mid_fraction = float(np.mean((gray_array >= 0.18) & (gray_array <= 0.82)))

        min_dimension = min(gray_array.shape[:2]) if gray_array.ndim >= 2 else 0

        if min_dimension < 64:
            raise InvalidMRIImageError("Image is too small – upload a full MRI scan.")

        if color_variance > 16.0:
            raise InvalidMRIImageError("Image appears to be a natural photo. Please upload a grayscale brain MRI scan.")

        if texture < 0.035:
            raise InvalidMRIImageError("Image lacks MRI-like texture. Please upload a proper brain MRI scan.")

        if bright_fraction > 0.35 or dark_fraction > 0.7:
            raise InvalidMRIImageError("Image contrast is outside expected MRI range. Please upload a clear brain MRI scan.")

        if aspect_ratio > 1.45:
            raise InvalidMRIImageError("Image aspect ratio does not match brain MRI scans. Upload a square-ish MRI slice.")

        if border_dark_fraction < 0.35:
            raise InvalidMRIImageError("Image background does not look like an MRI field. Ensure the scan shows the dark circular border.")

        if mid_fraction < 0.22:
            raise InvalidMRIImageError("Image lacks mid-tone anatomy detail. Please upload a proper brain MRI scan.")


predictor = TumorStagePredictor()

