"""Interactive processing with prompts for unstructured data."""
import cv2
import numpy as np
from pathlib import Path
from typing import Optional, Dict, Any
import sys
sys.path.append(str(Path(__file__).parent.parent))

from core import WhiteBalancer, ExposureCorrector, LUTHandler, LogConverter, ProfileManager
from core.white_balance import WhiteBalanceMethod
from core.log_converter import LogFormat


class InteractiveProcessor:
    """Interactive processor with prompts for each decision."""

    def __init__(self):
        """Initialize interactive processor."""
        self.white_balancer = WhiteBalancer()
        self.exposure_corrector = ExposureCorrector()
        self.lut_handler = LUTHandler()
        self.log_converter = LogConverter()
        self.profile_manager = ProfileManager()

    def process_with_prompts(self, input_path: Path, output_path: Path):
        """Process image with interactive prompts.

        Args:
            input_path: Input image path
            output_path: Output image path
        """
        # Load image
        print(f"\nLoading image: {input_path}")
        image = cv2.imread(str(input_path), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"Failed to load image: {input_path}")

        # Show basic info
        height, width = image.shape[:2]
        print(f"Image size: {width}x{height}")

        # Build settings through prompts
        settings = self._prompt_for_settings()

        # Preview option
        if self._prompt_yes_no("\nShow preview of changes?", default=True):
            self._show_preview(image, settings)

        # Apply processing
        print("\nApplying processing...")
        result = self._apply_pipeline(image, settings)

        # Save
        output_path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(output_path), result)
        print(f"Saved to: {output_path}")

    def _prompt_for_settings(self) -> Dict[str, Any]:
        """Prompt user for all processing settings.

        Returns:
            Dictionary of settings
        """
        settings = {}

        # Camera profile
        print("\n=== Camera Profile ===")
        if self._prompt_yes_no("Use a camera profile?", default=True):
            profile_name = self._prompt_profile_selection()
            if profile_name:
                profile = self.profile_manager.get_profile(profile_name)
                settings['log_format'] = profile.log_format
                settings['white_balance_method'] = profile.white_balance_method
                settings['saturation'] = profile.default_saturation
                settings['exposure_compensation'] = profile.default_exposure_compensation
                print(f"Loaded profile: {profile.name}")

        # Log format (if not set by profile)
        if 'log_format' not in settings:
            print("\n=== Log Format ===")
            settings['log_format'] = self._prompt_log_format()

        # White balance
        print("\n=== White Balance ===")
        settings['white_balance_method'] = self._prompt_white_balance()

        # Exposure
        print("\n=== Exposure ===")
        if self._prompt_yes_no("Auto exposure correction?", default=True):
            settings['auto_exposure'] = True
        else:
            compensation = self._prompt_float(
                "Manual exposure compensation (EV stops, e.g., +0.5, -1.0)",
                default=0.0
            )
            settings['exposure_compensation'] = compensation

        # Saturation
        if 'saturation' not in settings:
            print("\n=== Saturation ===")
            settings['saturation'] = self._prompt_float(
                "Saturation multiplier (1.0=normal, >1=more saturated)",
                default=1.0
            )

        # LUT
        print("\n=== LUT ===")
        if self._prompt_yes_no("Apply a LUT?", default=False):
            lut_path = input("Enter LUT file path (.cube): ").strip()
            if lut_path and Path(lut_path).exists():
                settings['lut_path'] = lut_path

        # Histogram equalization
        print("\n=== Equalization ===")
        settings['equalize'] = self._prompt_yes_no(
            "Apply histogram equalization (CLAHE)?",
            default=False
        )

        return settings

    def _prompt_profile_selection(self) -> Optional[str]:
        """Prompt user to select a camera profile.

        Returns:
            Profile name or None
        """
        profiles = self.profile_manager.list_profiles()

        print("\nAvailable profiles:")
        profile_list = list(profiles.keys())
        for i, profile_name in enumerate(profile_list, 1):
            profile = profiles[profile_name]
            print(f"  {i}. {profile.name}")

        choice = input(f"\nSelect profile (1-{len(profile_list)}) or Enter to skip: ").strip()

        if not choice:
            return None

        try:
            idx = int(choice) - 1
            if 0 <= idx < len(profile_list):
                return profile_list[idx]
        except ValueError:
            pass

        return None

    def _prompt_log_format(self) -> LogFormat:
        """Prompt for log format selection.

        Returns:
            Selected LogFormat
        """
        formats = list(LogFormat)

        print("\nLog formats:")
        for i, fmt in enumerate(formats, 1):
            print(f"  {i}. {fmt.value}")

        choice = input(f"\nSelect format (1-{len(formats)}) [default: none]: ").strip()

        if not choice:
            return LogFormat.NONE

        try:
            idx = int(choice) - 1
            if 0 <= idx < len(formats):
                return formats[idx]
        except ValueError:
            pass

        return LogFormat.NONE

    def _prompt_white_balance(self) -> WhiteBalanceMethod:
        """Prompt for white balance method.

        Returns:
            Selected WhiteBalanceMethod
        """
        methods = list(WhiteBalanceMethod)

        print("\nWhite balance methods:")
        for i, method in enumerate(methods, 1):
            print(f"  {i}. {method.value}")

        choice = input(f"\nSelect method (1-{len(methods)}) [default: auto]: ").strip()

        if not choice:
            return WhiteBalanceMethod.AUTO

        try:
            idx = int(choice) - 1
            if 0 <= idx < len(methods):
                return methods[idx]
        except ValueError:
            pass

        return WhiteBalanceMethod.AUTO

    def _prompt_yes_no(self, question: str, default: bool = True) -> bool:
        """Prompt for yes/no answer.

        Args:
            question: Question to ask
            default: Default answer

        Returns:
            True for yes, False for no
        """
        suffix = " [Y/n]: " if default else " [y/N]: "
        answer = input(question + suffix).strip().lower()

        if not answer:
            return default

        return answer in ['y', 'yes']

    def _prompt_float(self, question: str, default: float = 0.0) -> float:
        """Prompt for float value.

        Args:
            question: Question to ask
            default: Default value

        Returns:
            Float value
        """
        answer = input(f"{question} [default: {default}]: ").strip()

        if not answer:
            return default

        try:
            return float(answer)
        except ValueError:
            print(f"Invalid value, using default: {default}")
            return default

    def _apply_pipeline(self, image: np.ndarray, settings: Dict[str, Any]) -> np.ndarray:
        """Apply processing pipeline (same as batch processor)."""
        from .batch_processor import BatchProcessor
        processor = BatchProcessor()
        return processor._apply_pipeline(image, settings)

    def _show_preview(self, image: np.ndarray, settings: Dict[str, Any]):
        """Show before/after preview (basic implementation)."""
        try:
            # Apply processing
            processed = self._apply_pipeline(image, settings)

            # Resize for display if too large
            max_dim = 800
            h, w = image.shape[:2]
            if max(h, w) > max_dim:
                scale = max_dim / max(h, w)
                new_size = (int(w * scale), int(h * scale))
                image = cv2.resize(image, new_size)
                processed = cv2.resize(processed, new_size)

            # Create side-by-side comparison
            comparison = np.hstack([image, processed])

            # Add text labels
            cv2.putText(comparison, "Before", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            cv2.putText(comparison, "After", (w + 10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

            # Show
            cv2.imshow("Preview (press any key to close)", comparison)
            cv2.waitKey(0)
            cv2.destroyAllWindows()

        except Exception as e:
            print(f"Preview failed: {e}")
