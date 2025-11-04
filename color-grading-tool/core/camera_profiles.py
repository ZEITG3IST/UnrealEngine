"""Camera-specific color grading profiles."""
from dataclasses import dataclass
from typing import Optional, Dict, Any
from pathlib import Path
import yaml
from .log_converter import LogFormat
from .white_balance import WhiteBalanceMethod


@dataclass
class CameraProfile:
    """Color grading profile for a specific camera."""

    name: str
    manufacturer: str
    log_format: LogFormat
    white_balance_method: WhiteBalanceMethod
    default_saturation: float = 1.0
    default_exposure_compensation: float = 0.0
    lut_path: Optional[str] = None
    iso_compensation: Dict[int, float] = None  # ISO -> exposure compensation
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert profile to dictionary."""
        return {
            'name': self.name,
            'manufacturer': self.manufacturer,
            'log_format': self.log_format.value if isinstance(self.log_format, LogFormat) else self.log_format,
            'white_balance_method': self.white_balance_method.value if isinstance(self.white_balance_method, WhiteBalanceMethod) else self.white_balance_method,
            'default_saturation': self.default_saturation,
            'default_exposure_compensation': self.default_exposure_compensation,
            'lut_path': self.lut_path,
            'iso_compensation': self.iso_compensation or {},
            'notes': self.notes
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CameraProfile':
        """Create profile from dictionary."""
        return cls(
            name=data['name'],
            manufacturer=data['manufacturer'],
            log_format=LogFormat(data['log_format']),
            white_balance_method=WhiteBalanceMethod(data['white_balance_method']),
            default_saturation=data.get('default_saturation', 1.0),
            default_exposure_compensation=data.get('default_exposure_compensation', 0.0),
            lut_path=data.get('lut_path'),
            iso_compensation=data.get('iso_compensation', {}),
            notes=data.get('notes', '')
        )


class ProfileManager:
    """Manage camera profiles."""

    def __init__(self, config_dir: Optional[Path] = None):
        """Initialize profile manager.

        Args:
            config_dir: Directory containing profile YAML files
        """
        self.config_dir = config_dir or Path(__file__).parent.parent / 'config'
        self.profiles: Dict[str, CameraProfile] = {}
        self._load_builtin_profiles()

    def _load_builtin_profiles(self):
        """Load built-in camera profiles."""
        # Sony cameras
        self.profiles['sony_a7s3_slog3'] = CameraProfile(
            name='Sony A7S III (S-Log3)',
            manufacturer='Sony',
            log_format=LogFormat.SLOG3,
            white_balance_method=WhiteBalanceMethod.GRAY_WORLD,
            default_saturation=1.2,
            default_exposure_compensation=0.0,
            notes='Sony A7S III shooting in S-Log3 mode'
        )

        self.profiles['sony_a7s3_slog2'] = CameraProfile(
            name='Sony A7S III (S-Log2)',
            manufacturer='Sony',
            log_format=LogFormat.SLOG2,
            white_balance_method=WhiteBalanceMethod.GRAY_WORLD,
            default_saturation=1.15,
            default_exposure_compensation=0.0,
            notes='Sony A7S III shooting in S-Log2 mode'
        )

        # Canon cameras
        self.profiles['canon_r5_clog3'] = CameraProfile(
            name='Canon EOS R5 (C-Log3)',
            manufacturer='Canon',
            log_format=LogFormat.CLOG3,
            white_balance_method=WhiteBalanceMethod.GRAY_WORLD,
            default_saturation=1.1,
            default_exposure_compensation=0.0,
            notes='Canon EOS R5 shooting in C-Log3 mode'
        )

        self.profiles['canon_r5_clog'] = CameraProfile(
            name='Canon EOS R5 (C-Log)',
            manufacturer='Canon',
            log_format=LogFormat.CLOG,
            white_balance_method=WhiteBalanceMethod.GRAY_WORLD,
            default_saturation=1.15,
            default_exposure_compensation=0.0,
            notes='Canon EOS R5 shooting in C-Log mode'
        )

        # Panasonic cameras
        self.profiles['panasonic_gh5_vlog'] = CameraProfile(
            name='Panasonic GH5 (V-Log)',
            manufacturer='Panasonic',
            log_format=LogFormat.VLOG,
            white_balance_method=WhiteBalanceMethod.GRAY_WORLD,
            default_saturation=1.2,
            default_exposure_compensation=0.0,
            notes='Panasonic GH5 shooting in V-Log mode'
        )

        # ARRI cameras
        self.profiles['arri_alexa_logc'] = CameraProfile(
            name='ARRI Alexa (LogC)',
            manufacturer='ARRI',
            log_format=LogFormat.LOG3G10,
            white_balance_method=WhiteBalanceMethod.WHITE_PATCH,
            default_saturation=1.0,
            default_exposure_compensation=0.0,
            notes='ARRI Alexa shooting in LogC mode'
        )

        # RED cameras
        self.profiles['red_komodo_redlog'] = CameraProfile(
            name='RED Komodo (REDLog)',
            manufacturer='RED',
            log_format=LogFormat.REDLOG,
            white_balance_method=WhiteBalanceMethod.WHITE_PATCH,
            default_saturation=1.0,
            default_exposure_compensation=0.0,
            notes='RED Komodo shooting in REDLog mode'
        )

        # Generic/Standard profiles
        self.profiles['generic_rec709'] = CameraProfile(
            name='Generic (Rec.709)',
            manufacturer='Generic',
            log_format=LogFormat.NONE,
            white_balance_method=WhiteBalanceMethod.AUTO,
            default_saturation=1.0,
            default_exposure_compensation=0.0,
            notes='Standard Rec.709 video or JPEG images'
        )

    def get_profile(self, profile_name: str) -> Optional[CameraProfile]:
        """Get a profile by name.

        Args:
            profile_name: Name of the profile

        Returns:
            CameraProfile or None if not found
        """
        return self.profiles.get(profile_name)

    def list_profiles(self) -> Dict[str, CameraProfile]:
        """Get all available profiles.

        Returns:
            Dictionary of profile_name -> CameraProfile
        """
        return self.profiles.copy()

    def add_profile(self, profile_name: str, profile: CameraProfile):
        """Add or update a profile.

        Args:
            profile_name: Name/key for the profile
            profile: CameraProfile instance
        """
        self.profiles[profile_name] = profile

    def save_profile(self, profile_name: str, output_path: Optional[Path] = None):
        """Save a profile to YAML file.

        Args:
            profile_name: Name of the profile to save
            output_path: Path to save to (defaults to config_dir/profile_name.yaml)
        """
        profile = self.profiles.get(profile_name)
        if not profile:
            raise ValueError(f"Profile not found: {profile_name}")

        if output_path is None:
            self.config_dir.mkdir(parents=True, exist_ok=True)
            output_path = self.config_dir / f"{profile_name}.yaml"

        with open(output_path, 'w') as f:
            yaml.dump(profile.to_dict(), f, default_flow_style=False)

    def load_profile(self, yaml_path: Path) -> CameraProfile:
        """Load a profile from YAML file.

        Args:
            yaml_path: Path to YAML profile file

        Returns:
            Loaded CameraProfile
        """
        with open(yaml_path, 'r') as f:
            data = yaml.safe_load(f)

        profile = CameraProfile.from_dict(data)
        # Auto-add to profiles dict
        profile_name = yaml_path.stem
        self.profiles[profile_name] = profile

        return profile

    def load_all_profiles(self):
        """Load all YAML profiles from config directory."""
        if not self.config_dir.exists():
            return

        for yaml_file in self.config_dir.glob('*.yaml'):
            try:
                self.load_profile(yaml_file)
            except Exception as e:
                print(f"Warning: Failed to load profile {yaml_file}: {e}")

    def detect_profile_from_exif(self, exif_data: Dict[str, Any]) -> Optional[str]:
        """Attempt to detect camera profile from EXIF data.

        Args:
            exif_data: Dictionary of EXIF tags

        Returns:
            Profile name if detected, None otherwise
        """
        # Extract camera info
        make = exif_data.get('Make', '').lower()
        model = exif_data.get('Model', '').lower()

        # Sony detection
        if 'sony' in make:
            if 'a7s' in model or 'a7siii' in model:
                # Would need to check picture profile from EXIF
                return 'sony_a7s3_slog3'  # Default guess

        # Canon detection
        elif 'canon' in make:
            if 'r5' in model or 'eos r5' in model:
                return 'canon_r5_clog3'  # Default guess

        # Panasonic detection
        elif 'panasonic' in make:
            if 'gh5' in model:
                return 'panasonic_gh5_vlog'

        # ARRI detection
        elif 'arri' in make:
            return 'arri_alexa_logc'

        # RED detection
        elif 'red' in make:
            if 'komodo' in model:
                return 'red_komodo_redlog'

        # Default to generic
        return 'generic_rec709'
