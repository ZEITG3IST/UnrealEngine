"""Exposure analysis and correction."""
import cv2
import numpy as np
from typing import Optional, Tuple, Dict
from enum import Enum


class ExposureLevel(Enum):
    """Exposure level assessment."""
    SEVERELY_UNDEREXPOSED = "severely_underexposed"
    UNDEREXPOSED = "underexposed"
    CORRECT = "correct"
    OVEREXPOSED = "overexposed"
    SEVERELY_OVEREXPOSED = "severely_overexposed"


class ExposureCorrector:
    """Exposure analysis and correction for images."""

    def __init__(self):
        """Initialize exposure corrector."""
        self.histogram_cache = {}

    def analyze(self, image: np.ndarray) -> Dict:
        """Analyze image exposure.

        Args:
            image: Input image in BGR format

        Returns:
            Dictionary with exposure analysis:
                - level: ExposureLevel
                - mean_brightness: float (0-255)
                - histogram: dict with percentiles
                - clipped_highlights: float (% of pixels > 250)
                - clipped_shadows: float (% of pixels < 5)
                - suggested_compensation: float (EV stops)
        """
        # Convert to grayscale for luminance analysis
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image

        # Calculate statistics
        mean_brightness = np.mean(gray)

        # Calculate histogram
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        total_pixels = gray.size

        # Calculate percentiles
        percentiles = {
            'p01': np.percentile(gray, 1),
            'p10': np.percentile(gray, 10),
            'p50': np.percentile(gray, 50),
            'p90': np.percentile(gray, 90),
            'p99': np.percentile(gray, 99)
        }

        # Calculate clipping
        clipped_highlights = (np.sum(gray > 250) / total_pixels) * 100
        clipped_shadows = (np.sum(gray < 5) / total_pixels) * 100

        # Determine exposure level
        level = self._assess_exposure_level(mean_brightness, clipped_highlights, clipped_shadows)

        # Suggest compensation (in EV stops)
        target_brightness = 128  # Middle gray
        suggested_compensation = np.log2((target_brightness / max(mean_brightness, 1)))

        return {
            'level': level,
            'mean_brightness': float(mean_brightness),
            'percentiles': percentiles,
            'clipped_highlights': float(clipped_highlights),
            'clipped_shadows': float(clipped_shadows),
            'suggested_compensation': float(suggested_compensation)
        }

    def _assess_exposure_level(self, mean_brightness: float,
                               highlights: float, shadows: float) -> ExposureLevel:
        """Assess exposure level based on statistics.

        Args:
            mean_brightness: Mean brightness value
            highlights: Percentage of clipped highlights
            shadows: Percentage of clipped shadows

        Returns:
            ExposureLevel assessment
        """
        if mean_brightness < 60 or shadows > 50:
            return ExposureLevel.SEVERELY_UNDEREXPOSED
        elif mean_brightness < 100 or shadows > 20:
            return ExposureLevel.UNDEREXPOSED
        elif mean_brightness > 200 or highlights > 50:
            return ExposureLevel.SEVERELY_OVEREXPOSED
        elif mean_brightness > 160 or highlights > 20:
            return ExposureLevel.OVEREXPOSED
        else:
            return ExposureLevel.CORRECT

    def correct(self, image: np.ndarray,
                stops: Optional[float] = None,
                auto: bool = True,
                preserve_highlights: bool = True) -> np.ndarray:
        """Correct image exposure.

        Args:
            image: Input image in BGR format
            stops: Manual exposure compensation in EV stops (e.g., +1.0, -0.5)
            auto: Use automatic exposure correction
            preserve_highlights: Try to preserve highlight detail

        Returns:
            Exposure corrected image
        """
        if stops is None and auto:
            analysis = self.analyze(image)
            stops = analysis['suggested_compensation']
            # Limit auto correction to avoid overcorrection
            stops = np.clip(stops, -2.0, 2.0)
        elif stops is None:
            return image.copy()

        # Apply exposure compensation
        if preserve_highlights:
            return self._correct_with_highlight_preservation(image, stops)
        else:
            return self._correct_simple(image, stops)

    def _correct_simple(self, image: np.ndarray, stops: float) -> np.ndarray:
        """Simple exposure correction using multiplication.

        Args:
            image: Input image
            stops: EV stops to adjust

        Returns:
            Corrected image
        """
        # Convert stops to multiplier (2^stops)
        multiplier = 2 ** stops

        # Apply correction
        corrected = image.astype(np.float32) * multiplier
        return np.clip(corrected, 0, 255).astype(np.uint8)

    def _correct_with_highlight_preservation(self, image: np.ndarray,
                                            stops: float) -> np.ndarray:
        """Exposure correction with highlight preservation using LAB.

        Args:
            image: Input image in BGR format
            stops: EV stops to adjust

        Returns:
            Corrected image
        """
        # Convert to LAB
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB).astype(np.float32)
        l, a, b = cv2.split(lab)

        # Apply correction to L channel with S-curve for highlight rolloff
        multiplier = 2 ** stops

        if stops > 0:
            # Brightening - use curve to preserve highlights
            l_normalized = l / 255.0
            l_corrected = self._highlight_preserving_curve(l_normalized, multiplier)
            l = l_corrected * 255.0
        else:
            # Darkening - simple multiplication is fine
            l = l * multiplier

        # Clip and merge
        l = np.clip(l, 0, 255)
        lab = cv2.merge([l, a, b]).astype(np.uint8)

        return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

    @staticmethod
    def _highlight_preserving_curve(x: np.ndarray, gain: float) -> np.ndarray:
        """Apply S-curve for highlight preservation.

        Args:
            x: Normalized input (0-1)
            gain: Brightness gain

        Returns:
            Corrected values with soft highlight rolloff
        """
        # Simple highlight compression curve
        adjusted = x * gain
        compressed = adjusted / (adjusted + (gain - 1) * x * (1 - x))
        return np.clip(compressed, 0, 1)

    def equalize(self, image: np.ndarray, method: str = 'clahe') -> np.ndarray:
        """Histogram equalization for contrast enhancement.

        Args:
            image: Input image in BGR format
            method: 'simple' or 'clahe' (Contrast Limited Adaptive Histogram Equalization)

        Returns:
            Equalized image
        """
        if method == 'simple':
            return self._simple_equalize(image)
        elif method == 'clahe':
            return self._clahe_equalize(image)
        else:
            raise ValueError(f"Unknown equalization method: {method}")

    def _simple_equalize(self, image: np.ndarray) -> np.ndarray:
        """Simple histogram equalization."""
        # Convert to YUV
        yuv = cv2.cvtColor(image, cv2.COLOR_BGR2YUV)

        # Equalize Y channel
        yuv[:, :, 0] = cv2.equalizeHist(yuv[:, :, 0])

        # Convert back
        return cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR)

    def _clahe_equalize(self, image: np.ndarray,
                        clip_limit: float = 2.0,
                        tile_size: Tuple[int, int] = (8, 8)) -> np.ndarray:
        """CLAHE histogram equalization.

        Args:
            image: Input image
            clip_limit: CLAHE clip limit
            tile_size: Grid size for CLAHE

        Returns:
            Equalized image
        """
        # Convert to LAB
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)

        # Apply CLAHE to L channel
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_size)
        lab[:, :, 0] = clahe.apply(lab[:, :, 0])

        # Convert back
        return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
