"""White balance correction algorithms."""
import cv2
import numpy as np
from enum import Enum
from typing import Optional


class WhiteBalanceMethod(Enum):
    """Available white balance methods."""
    GRAY_WORLD = "gray_world"
    WHITE_PATCH = "white_patch"
    LEARNING_BASED = "learning_based"
    AUTO = "auto"
    NONE = "none"


class WhiteBalancer:
    """White balance correction for images."""

    def __init__(self, method: WhiteBalanceMethod = WhiteBalanceMethod.GRAY_WORLD):
        """Initialize white balancer.

        Args:
            method: White balance method to use
        """
        self.method = method

    def apply(self, image: np.ndarray, method: Optional[WhiteBalanceMethod] = None) -> np.ndarray:
        """Apply white balance correction to image.

        Args:
            image: Input image in BGR format
            method: Override method for this operation

        Returns:
            White balanced image
        """
        method = method or self.method

        if method == WhiteBalanceMethod.NONE:
            return image.copy()
        elif method == WhiteBalanceMethod.GRAY_WORLD:
            return self._gray_world(image)
        elif method == WhiteBalanceMethod.WHITE_PATCH:
            return self._white_patch(image)
        elif method == WhiteBalanceMethod.LEARNING_BASED:
            return self._learning_based(image)
        elif method == WhiteBalanceMethod.AUTO:
            return self._auto_balance(image)
        else:
            raise ValueError(f"Unknown white balance method: {method}")

    def _gray_world(self, image: np.ndarray) -> np.ndarray:
        """Gray World white balance algorithm.

        Assumes the average color in the scene is gray.

        Args:
            image: Input image in BGR format

        Returns:
            White balanced image
        """
        result = image.copy().astype(np.float32)

        # Calculate average for each channel
        avg_b = np.mean(result[:, :, 0])
        avg_g = np.mean(result[:, :, 1])
        avg_r = np.mean(result[:, :, 2])

        # Calculate gray value (average of all channels)
        gray = (avg_b + avg_g + avg_r) / 3

        # Scale each channel
        if avg_b > 0:
            result[:, :, 0] = np.clip(result[:, :, 0] * (gray / avg_b), 0, 255)
        if avg_g > 0:
            result[:, :, 1] = np.clip(result[:, :, 1] * (gray / avg_g), 0, 255)
        if avg_r > 0:
            result[:, :, 2] = np.clip(result[:, :, 2] * (gray / avg_r), 0, 255)

        return result.astype(np.uint8)

    def _white_patch(self, image: np.ndarray, percentile: float = 99.0) -> np.ndarray:
        """White Patch (Retinex) white balance algorithm.

        Assumes the brightest patch in the image is white.

        Args:
            image: Input image in BGR format
            percentile: Percentile to use for "brightest" (default 99th)

        Returns:
            White balanced image
        """
        result = image.copy().astype(np.float32)

        # Find the brightest values in each channel
        max_b = np.percentile(result[:, :, 0], percentile)
        max_g = np.percentile(result[:, :, 1], percentile)
        max_r = np.percentile(result[:, :, 2], percentile)

        # Scale each channel
        if max_b > 0:
            result[:, :, 0] = np.clip(result[:, :, 0] * (255.0 / max_b), 0, 255)
        if max_g > 0:
            result[:, :, 1] = np.clip(result[:, :, 1] * (255.0 / max_g), 0, 255)
        if max_r > 0:
            result[:, :, 2] = np.clip(result[:, :, 2] * (255.0 / max_r), 0, 255)

        return result.astype(np.uint8)

    def _learning_based(self, image: np.ndarray) -> np.ndarray:
        """Learning-based white balance using OpenCV's xphoto module.

        Args:
            image: Input image in BGR format

        Returns:
            White balanced image
        """
        try:
            # Try using OpenCV's learning-based white balance
            wb = cv2.xphoto.createLearningBasedWB()
            wb.extractSimpleFeatures(image)
            return wb.balanceWhite(image)
        except AttributeError:
            # Fallback to gray world if xphoto not available
            print("Warning: xphoto module not available, falling back to gray world")
            return self._gray_world(image)

    def _auto_balance(self, image: np.ndarray) -> np.ndarray:
        """Automatic white balance using LAB color space.

        Args:
            image: Input image in BGR format

        Returns:
            White balanced image
        """
        # Convert to LAB color space
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)

        # Split channels
        l, a, b = cv2.split(lab)

        # Apply CLAHE to L channel for better contrast
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        l = clahe.apply(l)

        # Balance A and B channels (remove color cast)
        a = self._balance_channel(a)
        b = self._balance_channel(b)

        # Merge and convert back
        lab = cv2.merge([l, a, b])
        return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

    @staticmethod
    def _balance_channel(channel: np.ndarray) -> np.ndarray:
        """Balance a single channel by centering its histogram.

        Args:
            channel: Single channel array

        Returns:
            Balanced channel
        """
        avg = np.mean(channel)
        centered = channel.astype(np.float32) - avg + 128
        return np.clip(centered, 0, 255).astype(np.uint8)
