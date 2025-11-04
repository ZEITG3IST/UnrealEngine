"""LUT (Look-Up Table) handling for color grading."""
import numpy as np
import cv2
from pathlib import Path
from typing import Optional, Union
import re


class LUTHandler:
    """Handler for reading and applying color LUTs."""

    def __init__(self):
        """Initialize LUT handler."""
        self.lut_cache = {}

    def load_cube_lut(self, lut_path: Union[str, Path]) -> np.ndarray:
        """Load a .cube format LUT file.

        Args:
            lut_path: Path to .cube LUT file

        Returns:
            3D LUT as numpy array

        Raises:
            ValueError: If LUT file is invalid
        """
        lut_path = Path(lut_path)

        # Check cache
        if str(lut_path) in self.lut_cache:
            return self.lut_cache[str(lut_path)]

        if not lut_path.exists():
            raise FileNotFoundError(f"LUT file not found: {lut_path}")

        size = None
        lut_data = []

        with open(lut_path, 'r') as f:
            for line in f:
                line = line.strip()

                # Skip comments and empty lines
                if not line or line.startswith('#'):
                    continue

                # Parse LUT_3D_SIZE
                if line.startswith('LUT_3D_SIZE'):
                    size = int(line.split()[1])
                    continue

                # Parse title
                if line.startswith('TITLE'):
                    continue

                # Parse domain and range
                if line.startswith(('DOMAIN_MIN', 'DOMAIN_MAX', 'LUT_1D_SIZE')):
                    continue

                # Parse RGB values
                try:
                    values = [float(x) for x in line.split()]
                    if len(values) == 3:
                        lut_data.append(values)
                except ValueError:
                    continue

        if size is None:
            raise ValueError(f"Invalid CUBE file: LUT_3D_SIZE not found in {lut_path}")

        expected_entries = size ** 3
        if len(lut_data) != expected_entries:
            raise ValueError(
                f"Invalid CUBE file: Expected {expected_entries} entries, found {len(lut_data)}"
            )

        # Reshape to 3D LUT
        lut_3d = np.array(lut_data, dtype=np.float32).reshape(size, size, size, 3)

        # Cache and return
        self.lut_cache[str(lut_path)] = lut_3d
        return lut_3d

    def apply_lut(self, image: np.ndarray, lut: np.ndarray,
                  input_range: tuple = (0, 1)) -> np.ndarray:
        """Apply a 3D LUT to an image.

        Args:
            image: Input image (BGR, 0-255)
            lut: 3D LUT array
            input_range: Range of LUT input values (usually (0, 1))

        Returns:
            Image with LUT applied
        """
        size = lut.shape[0]

        # Normalize image to 0-1 if needed
        if image.max() > 1.0:
            img_normalized = image.astype(np.float32) / 255.0
        else:
            img_normalized = image.astype(np.float32)

        # Map to LUT indices
        # LUT is in RGB order, image is in BGR
        b, g, r = cv2.split(img_normalized)

        # Scale to LUT size
        r_idx = np.clip(r * (size - 1), 0, size - 1).astype(np.float32)
        g_idx = np.clip(g * (size - 1), 0, size - 1).astype(np.float32)
        b_idx = np.clip(b * (size - 1), 0, size - 1).astype(np.float32)

        # Trilinear interpolation for smooth results
        result = self._trilinear_interpolate(lut, r_idx, g_idx, b_idx)

        # Convert back to BGR and 0-255 range
        result_bgr = result[:, :, [2, 1, 0]]  # RGB to BGR
        return (np.clip(result_bgr, 0, 1) * 255).astype(np.uint8)

    def _trilinear_interpolate(self, lut: np.ndarray,
                               r: np.ndarray, g: np.ndarray, b: np.ndarray) -> np.ndarray:
        """Perform trilinear interpolation on 3D LUT.

        Args:
            lut: 3D LUT array
            r, g, b: Channel indices (float, for interpolation)

        Returns:
            Interpolated RGB values
        """
        size = lut.shape[0]

        # Get floor and ceil indices
        r0 = np.floor(r).astype(np.int32)
        r1 = np.minimum(r0 + 1, size - 1)
        g0 = np.floor(g).astype(np.int32)
        g1 = np.minimum(g0 + 1, size - 1)
        b0 = np.floor(b).astype(np.int32)
        b1 = np.minimum(b0 + 1, size - 1)

        # Get fractional parts
        r_frac = (r - r0).reshape(r.shape[0], r.shape[1], 1)
        g_frac = (g - g0).reshape(g.shape[0], g.shape[1], 1)
        b_frac = (b - b0).reshape(b.shape[0], b.shape[1], 1)

        # 8 corner values
        c000 = lut[r0, g0, b0]
        c001 = lut[r0, g0, b1]
        c010 = lut[r0, g1, b0]
        c011 = lut[r0, g1, b1]
        c100 = lut[r1, g0, b0]
        c101 = lut[r1, g0, b1]
        c110 = lut[r1, g1, b0]
        c111 = lut[r1, g1, b1]

        # Interpolate
        c00 = c000 * (1 - b_frac) + c001 * b_frac
        c01 = c010 * (1 - b_frac) + c011 * b_frac
        c10 = c100 * (1 - b_frac) + c101 * b_frac
        c11 = c110 * (1 - b_frac) + c111 * b_frac

        c0 = c00 * (1 - g_frac) + c01 * g_frac
        c1 = c10 * (1 - g_frac) + c11 * g_frac

        result = c0 * (1 - r_frac) + c1 * r_frac

        return result

    def create_identity_lut(self, size: int = 33) -> np.ndarray:
        """Create an identity (pass-through) LUT.

        Args:
            size: Size of the LUT (typically 17, 33, or 65)

        Returns:
            Identity 3D LUT
        """
        # Create linear ramp
        ramp = np.linspace(0, 1, size, dtype=np.float32)

        # Create 3D grid
        r, g, b = np.meshgrid(ramp, ramp, ramp, indexing='ij')

        # Stack to create LUT
        lut = np.stack([r, g, b], axis=-1)

        return lut

    def save_cube_lut(self, lut: np.ndarray, output_path: Union[str, Path],
                     title: str = "Generated LUT"):
        """Save a 3D LUT to .cube format.

        Args:
            lut: 3D LUT array
            output_path: Path to save .cube file
            title: Title for the LUT
        """
        output_path = Path(output_path)
        size = lut.shape[0]

        with open(output_path, 'w') as f:
            f.write(f"TITLE \"{title}\"\n")
            f.write(f"LUT_3D_SIZE {size}\n")
            f.write("DOMAIN_MIN 0.0 0.0 0.0\n")
            f.write("DOMAIN_MAX 1.0 1.0 1.0\n\n")

            # Write LUT data in RGB order
            for r in range(size):
                for g in range(size):
                    for b in range(size):
                        rgb = lut[r, g, b]
                        f.write(f"{rgb[0]:.6f} {rgb[1]:.6f} {rgb[2]:.6f}\n")

    def apply_saturation(self, image: np.ndarray, saturation: float) -> np.ndarray:
        """Apply saturation adjustment.

        Args:
            image: Input image in BGR format
            saturation: Saturation multiplier (1.0 = no change, <1 = desaturate, >1 = saturate)

        Returns:
            Image with adjusted saturation
        """
        if saturation == 1.0:
            return image.copy()

        # Convert to HSV
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV).astype(np.float32)

        # Adjust saturation
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * saturation, 0, 255)

        # Convert back
        return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
