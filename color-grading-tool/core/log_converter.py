"""Log to linear conversion for various camera formats."""
import numpy as np
from enum import Enum
from typing import Optional


class LogFormat(Enum):
    """Supported log formats."""
    SLOG2 = "slog2"  # Sony S-Log2
    SLOG3 = "slog3"  # Sony S-Log3
    CLOG = "clog"    # Canon C-Log
    CLOG2 = "clog2"  # Canon C-Log2
    CLOG3 = "clog3"  # Canon C-Log3
    VLOG = "vlog"    # Panasonic V-Log
    LOG3G10 = "log3g10"  # ARRI Log C
    REDLOG = "redlog"  # RED Log
    NONE = "none"    # Linear/no conversion


class LogConverter:
    """Convert between log and linear color spaces."""

    def __init__(self):
        """Initialize log converter."""
        pass

    def log_to_linear(self, image: np.ndarray, log_format: LogFormat) -> np.ndarray:
        """Convert log image to linear.

        Args:
            image: Input image in log format (0-255 or 0-1)
            log_format: Log format to convert from

        Returns:
            Linear image (0-1 range)
        """
        # Normalize to 0-1 if needed
        if image.max() > 1.0:
            img_normalized = image.astype(np.float32) / 255.0
        else:
            img_normalized = image.astype(np.float32)

        if log_format == LogFormat.NONE:
            return img_normalized

        # Apply appropriate conversion
        if log_format == LogFormat.SLOG2:
            return self._slog2_to_linear(img_normalized)
        elif log_format == LogFormat.SLOG3:
            return self._slog3_to_linear(img_normalized)
        elif log_format == LogFormat.CLOG:
            return self._clog_to_linear(img_normalized)
        elif log_format == LogFormat.CLOG2:
            return self._clog2_to_linear(img_normalized)
        elif log_format == LogFormat.CLOG3:
            return self._clog3_to_linear(img_normalized)
        elif log_format == LogFormat.VLOG:
            return self._vlog_to_linear(img_normalized)
        elif log_format == LogFormat.LOG3G10:
            return self._log3g10_to_linear(img_normalized)
        elif log_format == LogFormat.REDLOG:
            return self._redlog_to_linear(img_normalized)
        else:
            raise ValueError(f"Unsupported log format: {log_format}")

    def linear_to_rec709(self, linear: np.ndarray, gamma: float = 2.4) -> np.ndarray:
        """Convert linear to Rec.709 (standard display).

        Args:
            linear: Linear image (0-1 range)
            gamma: Gamma value for display (default 2.4 for Rec.709)

        Returns:
            Rec.709 image (0-255 range)
        """
        # Apply Rec.709 transfer function
        rec709 = np.where(
            linear < 0.018,
            4.5 * linear,
            1.099 * np.power(linear, 0.45) - 0.099
        )

        return (np.clip(rec709, 0, 1) * 255).astype(np.uint8)

    def log_to_rec709(self, image: np.ndarray, log_format: LogFormat) -> np.ndarray:
        """Direct conversion from log to Rec.709.

        Args:
            image: Input image in log format
            log_format: Log format to convert from

        Returns:
            Rec.709 image (0-255 range)
        """
        linear = self.log_to_linear(image, log_format)
        return self.linear_to_rec709(linear)

    # Sony S-Log2
    def _slog2_to_linear(self, slog2: np.ndarray) -> np.ndarray:
        """Convert Sony S-Log2 to linear."""
        linear = np.where(
            slog2 >= 0.0 / 1023.0,
            (np.power(10, ((slog2 - 0.616596 - 0.03) / 0.432699)) - 0.037584) * 0.9,
            (slog2 - 0.030001222851889303) / 5.0 * 0.9
        )
        return np.clip(linear, 0, 1)

    # Sony S-Log3
    def _slog3_to_linear(self, slog3: np.ndarray) -> np.ndarray:
        """Convert Sony S-Log3 to linear."""
        linear = np.where(
            slog3 >= 171.2102946929 / 1023.0,
            np.power(10, ((slog3 - 0.41058816378) / 0.26316966532)) - 0.01,
            (slog3 - 0.030001222851889303) / 5.0
        )
        return np.clip(linear, 0, 1)

    # Canon C-Log
    def _clog_to_linear(self, clog: np.ndarray) -> np.ndarray:
        """Convert Canon C-Log to linear."""
        linear = np.where(
            clog > 0.0,
            (np.power(10, (clog - 0.529136) / 0.28668) - 1) / 10.1596,
            0.0
        )
        return np.clip(linear, 0, 1)

    # Canon C-Log2
    def _clog2_to_linear(self, clog2: np.ndarray) -> np.ndarray:
        """Convert Canon C-Log2 to linear."""
        linear = (np.power(10, (clog2 - 0.0730597) / 0.281863) - 1) / 87.099375
        return np.clip(linear, 0, 1)

    # Canon C-Log3
    def _clog3_to_linear(self, clog3: np.ndarray) -> np.ndarray:
        """Convert Canon C-Log3 to linear."""
        linear = np.where(
            clog3 >= 0.097465473,
            (np.power(10, (clog3 - 0.36878) / 0.24136) - 1) / 14.98325,
            (clog3 / 0.42889912 - 0.071592) / 2.83368
        )
        return np.clip(linear, 0, 1)

    # Panasonic V-Log
    def _vlog_to_linear(self, vlog: np.ndarray) -> np.ndarray:
        """Convert Panasonic V-Log to linear."""
        cut_b = 0.00873
        cut_a = 0.241514
        c = 0.241514
        b = 0.00873
        d = 0.598206

        linear = np.where(
            vlog < cut_a,
            (vlog - 0.125) / 5.6,
            np.power(10, (vlog - d) / c) - b
        )
        return np.clip(linear, 0, 1)

    # ARRI Log C (Log3G10)
    def _log3g10_to_linear(self, logc: np.ndarray) -> np.ndarray:
        """Convert ARRI LogC (Log3G10) to linear."""
        cut = 0.010591
        a = 5.555556
        b = 0.052272
        c = 0.247190
        d = 0.385537
        e = 5.367655
        f = 0.092809

        linear = np.where(
            logc > cut,
            (np.power(10, (logc - d) / c) - b) / a,
            (logc - f) / e
        )
        return np.clip(linear, 0, 1)

    # RED Log
    def _redlog_to_linear(self, redlog: np.ndarray) -> np.ndarray:
        """Convert RED Log to linear."""
        linear = (np.power(10, redlog * 3.0) - 1) / 1023.0
        return np.clip(linear, 0, 1)
