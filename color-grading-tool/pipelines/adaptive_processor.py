"""Adaptive processor for inconsistent/mixed datasets."""
import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional
from tqdm import tqdm
import sys
sys.path.append(str(Path(__file__).parent.parent))

try:
    import piexif
    EXIF_AVAILABLE = True
except ImportError:
    EXIF_AVAILABLE = False

from core import (
    WhiteBalancer, ExposureCorrector, LUTHandler,
    LogConverter, ProfileManager
)
from core.white_balance import WhiteBalanceMethod
from core.log_converter import LogFormat
from core.exposure import ExposureLevel


class AdaptiveProcessor:
    """Adaptively process images based on their characteristics."""

    def __init__(self):
        """Initialize adaptive processor."""
        self.white_balancer = WhiteBalancer()
        self.exposure_corrector = ExposureCorrector()
        self.lut_handler = LUTHandler()
        self.log_converter = LogConverter()
        self.profile_manager = ProfileManager()

    def process_directory(self,
                         input_dir: Path,
                         output_dir: Path,
                         detect_camera: bool = True,
                         analyze_exposure: bool = True,
                         recursive: bool = False) -> Dict[str, Any]:
        """Adaptively process all images in a directory.

        Args:
            input_dir: Input directory path
            output_dir: Output directory path
            detect_camera: Attempt to detect camera from EXIF
            analyze_exposure: Analyze and correct exposure individually
            recursive: Process subdirectories recursively

        Returns:
            Dictionary with processing statistics
        """
        input_dir = Path(input_dir)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Find all images
        image_files = self._find_images(input_dir, recursive)

        if not image_files:
            print(f"No images found in {input_dir}")
            return {'processed': 0, 'failed': 0}

        # Process each image adaptively
        stats = {
            'processed': 0,
            'failed': 0,
            'cameras_detected': {},
            'exposure_corrections': []
        }

        print(f"Adaptively processing {len(image_files)} images...")

        for img_path in tqdm(image_files):
            try:
                # Compute output path
                if recursive:
                    rel_path = img_path.relative_to(input_dir)
                    out_path = output_dir / rel_path
                else:
                    out_path = output_dir / img_path.name

                out_path.parent.mkdir(parents=True, exist_ok=True)

                # Adaptive processing
                self._process_image_adaptive(
                    img_path, out_path,
                    detect_camera, analyze_exposure,
                    stats
                )

                stats['processed'] += 1

            except Exception as e:
                print(f"\nError processing {img_path}: {e}")
                stats['failed'] += 1

        # Print summary
        self._print_summary(stats)

        return stats

    def _process_image_adaptive(self,
                                input_path: Path,
                                output_path: Path,
                                detect_camera: bool,
                                analyze_exposure: bool,
                                stats: Dict):
        """Adaptively process a single image.

        Args:
            input_path: Input image path
            output_path: Output image path
            detect_camera: Attempt camera detection
            analyze_exposure: Analyze exposure
            stats: Statistics dictionary to update
        """
        # Load image
        image = cv2.imread(str(input_path), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"Failed to load image")

        # Build adaptive settings
        settings = {}

        # 1. Detect camera from EXIF
        profile = None
        if detect_camera and EXIF_AVAILABLE:
            exif_data = self._extract_exif(input_path)
            if exif_data:
                profile_name = self.profile_manager.detect_profile_from_exif(exif_data)
                if profile_name:
                    profile = self.profile_manager.get_profile(profile_name)
                    stats['cameras_detected'][profile_name] = \
                        stats['cameras_detected'].get(profile_name, 0) + 1

        # 2. Apply profile settings if detected
        if profile:
            settings['log_format'] = profile.log_format
            settings['white_balance_method'] = profile.white_balance_method
            settings['saturation'] = profile.default_saturation
        else:
            # Use adaptive defaults
            settings['log_format'] = LogFormat.NONE
            settings['white_balance_method'] = WhiteBalanceMethod.AUTO
            settings['saturation'] = 1.0

        # 3. Analyze exposure
        if analyze_exposure:
            analysis = self.exposure_corrector.analyze(image)
            exposure_level = analysis['level']

            # Adjust based on exposure level
            if exposure_level in [ExposureLevel.SEVERELY_UNDEREXPOSED, ExposureLevel.UNDEREXPOSED]:
                settings['exposure_compensation'] = analysis['suggested_compensation']
                # Clamp to reasonable range
                settings['exposure_compensation'] = np.clip(
                    settings['exposure_compensation'], -2.0, 2.0
                )
                stats['exposure_corrections'].append({
                    'file': input_path.name,
                    'level': exposure_level.value,
                    'compensation': settings['exposure_compensation']
                })
            elif exposure_level in [ExposureLevel.OVEREXPOSED, ExposureLevel.SEVERELY_OVEREXPOSED]:
                settings['exposure_compensation'] = analysis['suggested_compensation']
                settings['exposure_compensation'] = np.clip(
                    settings['exposure_compensation'], -2.0, 2.0
                )
                stats['exposure_corrections'].append({
                    'file': input_path.name,
                    'level': exposure_level.value,
                    'compensation': settings['exposure_compensation']
                })
            else:
                settings['exposure_compensation'] = 0.0

        # 4. Apply processing
        result = self._apply_pipeline(image, settings)

        # 5. Save
        cv2.imwrite(str(output_path), result)

    def _apply_pipeline(self, image: np.ndarray, settings: Dict[str, Any]) -> np.ndarray:
        """Apply processing pipeline."""
        from .batch_processor import BatchProcessor
        processor = BatchProcessor()
        return processor._apply_pipeline(image, settings)

    def _find_images(self, directory: Path, recursive: bool) -> List[Path]:
        """Find all image files."""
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

    def _extract_exif(self, image_path: Path) -> Optional[Dict[str, Any]]:
        """Extract EXIF data from image.

        Args:
            image_path: Path to image

        Returns:
            Dictionary of EXIF data or None
        """
        if not EXIF_AVAILABLE:
            return None

        try:
            exif_dict = piexif.load(str(image_path))

            # Extract useful fields
            ifd0 = exif_dict.get('0th', {})
            exif_ifd = exif_dict.get('Exif', {})

            data = {}

            # Camera make/model
            if piexif.ImageIFD.Make in ifd0:
                data['Make'] = ifd0[piexif.ImageIFD.Make].decode('utf-8', errors='ignore')
            if piexif.ImageIFD.Model in ifd0:
                data['Model'] = ifd0[piexif.ImageIFD.Model].decode('utf-8', errors='ignore')

            # ISO
            if piexif.ExifIFD.ISOSpeedRatings in exif_ifd:
                data['ISO'] = exif_ifd[piexif.ExifIFD.ISOSpeedRatings]

            return data

        except Exception:
            return None

    def _print_summary(self, stats: Dict):
        """Print processing summary.

        Args:
            stats: Statistics dictionary
        """
        print("\n" + "="*50)
        print("PROCESSING SUMMARY")
        print("="*50)

        print(f"\nTotal processed: {stats['processed']}")
        print(f"Failed: {stats['failed']}")

        if stats['cameras_detected']:
            print("\nCameras detected:")
            for camera, count in stats['cameras_detected'].items():
                print(f"  {camera}: {count} images")

        if stats['exposure_corrections']:
            print(f"\nExposure corrections applied: {len(stats['exposure_corrections'])}")

            # Group by correction type
            underexposed = [c for c in stats['exposure_corrections']
                          if 'underexposed' in c['level']]
            overexposed = [c for c in stats['exposure_corrections']
                         if 'overexposed' in c['level']]

            if underexposed:
                print(f"  Underexposed images: {len(underexposed)}")
            if overexposed:
                print(f"  Overexposed images: {len(overexposed)}")
