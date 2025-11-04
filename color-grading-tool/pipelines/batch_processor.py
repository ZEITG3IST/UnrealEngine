"""Batch processing pipeline for structured datasets."""
import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional
from tqdm import tqdm
import sys
sys.path.append(str(Path(__file__).parent.parent))

from core import (
    WhiteBalancer, ExposureCorrector, LUTHandler,
    LogConverter, CameraProfile, ProfileManager
)
from core.white_balance import WhiteBalanceMethod
from core.log_converter import LogFormat


class BatchProcessor:
    """Process multiple images with consistent settings."""

    def __init__(self, profile: Optional[CameraProfile] = None):
        """Initialize batch processor.

        Args:
            profile: Camera profile to use for all images
        """
        self.profile = profile
        self.white_balancer = WhiteBalancer()
        self.exposure_corrector = ExposureCorrector()
        self.lut_handler = LUTHandler()
        self.log_converter = LogConverter()

    def process_directory(self,
                         input_dir: Path,
                         output_dir: Path,
                         settings: Optional[Dict[str, Any]] = None,
                         file_pattern: str = '*.{jpg,jpeg,png,tiff,tif}',
                         recursive: bool = False) -> Dict[str, Any]:
        """Process all images in a directory.

        Args:
            input_dir: Input directory path
            output_dir: Output directory path
            settings: Processing settings dict (overrides profile defaults)
            file_pattern: File pattern to match
            recursive: Process subdirectories recursively

        Returns:
            Dictionary with processing statistics
        """
        input_dir = Path(input_dir)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Find all image files
        image_files = self._find_images(input_dir, file_pattern, recursive)

        if not image_files:
            print(f"No images found in {input_dir}")
            return {'processed': 0, 'failed': 0, 'skipped': 0}

        # Process settings
        settings = settings or {}
        settings = self._merge_settings_with_profile(settings)

        # Process images
        stats = {'processed': 0, 'failed': 0, 'skipped': 0}

        print(f"Processing {len(image_files)} images...")
        for img_path in tqdm(image_files):
            try:
                # Compute output path
                if recursive:
                    rel_path = img_path.relative_to(input_dir)
                    out_path = output_dir / rel_path
                else:
                    out_path = output_dir / img_path.name

                out_path.parent.mkdir(parents=True, exist_ok=True)

                # Process image
                self.process_image(img_path, out_path, settings)
                stats['processed'] += 1

            except Exception as e:
                print(f"\nError processing {img_path}: {e}")
                stats['failed'] += 1

        return stats

    def process_image(self,
                     input_path: Path,
                     output_path: Path,
                     settings: Dict[str, Any]):
        """Process a single image.

        Args:
            input_path: Input image path
            output_path: Output image path
            settings: Processing settings
        """
        # Load image
        image = cv2.imread(str(input_path), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"Failed to load image: {input_path}")

        # Apply processing pipeline
        processed = self._apply_pipeline(image, settings)

        # Save result
        cv2.imwrite(str(output_path), processed)

    def _apply_pipeline(self, image: np.ndarray, settings: Dict[str, Any]) -> np.ndarray:
        """Apply complete processing pipeline to image.

        Args:
            image: Input image
            settings: Processing settings

        Returns:
            Processed image
        """
        result = image.copy()

        # 1. Convert from log if needed
        if settings.get('log_format') and settings['log_format'] != LogFormat.NONE:
            result = self.log_converter.log_to_rec709(result, settings['log_format'])

        # 2. Apply white balance
        if settings.get('white_balance_method') and settings['white_balance_method'] != WhiteBalanceMethod.NONE:
            result = self.white_balancer.apply(result, settings['white_balance_method'])

        # 3. Apply exposure correction
        if settings.get('exposure_compensation') and settings['exposure_compensation'] != 0:
            result = self.exposure_corrector.correct(
                result,
                stops=settings['exposure_compensation'],
                auto=False
            )
        elif settings.get('auto_exposure'):
            result = self.exposure_corrector.correct(result, auto=True)

        # 4. Apply saturation
        if settings.get('saturation') and settings['saturation'] != 1.0:
            result = self.lut_handler.apply_saturation(result, settings['saturation'])

        # 5. Apply LUT if provided
        if settings.get('lut_path'):
            lut = self.lut_handler.load_cube_lut(settings['lut_path'])
            result = self.lut_handler.apply_lut(result, lut)

        # 6. Apply histogram equalization if requested
        if settings.get('equalize'):
            result = self.exposure_corrector.equalize(result, method='clahe')

        return result

    def _find_images(self, directory: Path, pattern: str, recursive: bool) -> List[Path]:
        """Find all image files in directory.

        Args:
            directory: Directory to search
            pattern: File pattern (supports multiple extensions in {})
            recursive: Search recursively

        Returns:
            List of image file paths
        """
        images = []
        extensions = ['jpg', 'jpeg', 'png', 'tiff', 'tif', 'bmp']

        if recursive:
            for ext in extensions:
                images.extend(directory.rglob(f'*.{ext}'))
                images.extend(directory.rglob(f'*.{ext.upper()}'))
        else:
            for ext in extensions:
                images.extend(directory.glob(f'*.{ext}'))
                images.extend(directory.glob(f'*.{ext.upper()}'))

        return sorted(images)

    def _merge_settings_with_profile(self, settings: Dict[str, Any]) -> Dict[str, Any]:
        """Merge user settings with profile defaults.

        Args:
            settings: User-provided settings

        Returns:
            Complete settings dictionary
        """
        if self.profile:
            defaults = {
                'log_format': self.profile.log_format,
                'white_balance_method': self.profile.white_balance_method,
                'saturation': self.profile.default_saturation,
                'exposure_compensation': self.profile.default_exposure_compensation,
                'lut_path': self.profile.lut_path
            }
            # User settings override profile defaults
            return {**defaults, **settings}
        return settings
