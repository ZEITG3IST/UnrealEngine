#!/usr/bin/env python3
"""
Color Grading Tool - Interactive CLI for image color correction and grading.

Supports log image conversion, white balance, exposure correction, LUTs, and more.
"""
import click
from pathlib import Path
import sys
import yaml

from core import ProfileManager, CameraProfile
from core.white_balance import WhiteBalanceMethod
from core.log_converter import LogFormat
from pipelines import BatchProcessor, InteractiveProcessor, AdaptiveProcessor


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """Color Grading Tool for professional image processing.

    Features:
    - Log to Rec.709 conversion (S-Log, C-Log, V-Log, etc.)
    - White balance correction (Gray World, White Patch, Auto)
    - Exposure analysis and correction
    - LUT application (.cube format)
    - Camera-specific profiles
    - Batch processing and interactive modes
    """
    pass


@cli.command()
@click.argument('input_dir', type=click.Path(exists=True))
@click.argument('output_dir', type=click.Path())
@click.option('--profile', '-p', type=str, help='Camera profile name')
@click.option('--log-format', '-l', type=click.Choice([f.value for f in LogFormat]),
              help='Log format (slog2, slog3, clog, vlog, etc.)')
@click.option('--white-balance', '-w', type=click.Choice([m.value for m in WhiteBalanceMethod]),
              help='White balance method')
@click.option('--exposure', '-e', type=float, help='Exposure compensation (EV stops)')
@click.option('--auto-exposure', is_flag=True, help='Auto exposure correction')
@click.option('--saturation', '-s', type=float, help='Saturation multiplier (1.0=normal)')
@click.option('--lut', type=click.Path(exists=True), help='Path to .cube LUT file')
@click.option('--equalize', is_flag=True, help='Apply histogram equalization (CLAHE)')
@click.option('--recursive', '-r', is_flag=True, help='Process subdirectories recursively')
@click.option('--config', type=click.Path(exists=True), help='YAML config file with settings')
def batch(input_dir, output_dir, profile, log_format, white_balance, exposure,
          auto_exposure, saturation, lut, equalize, recursive, config):
    """Batch process images with consistent settings.

    Example:
        colorgrade batch ./raw_images ./output --profile sony_a7s3_slog3 --saturation 1.2
    """
    # Load settings from config file if provided
    settings = {}
    if config:
        with open(config, 'r') as f:
            settings = yaml.safe_load(f)

    # Command line options override config file
    if log_format:
        settings['log_format'] = LogFormat(log_format)
    if white_balance:
        settings['white_balance_method'] = WhiteBalanceMethod(white_balance)
    if exposure is not None:
        settings['exposure_compensation'] = exposure
    if auto_exposure:
        settings['auto_exposure'] = True
    if saturation is not None:
        settings['saturation'] = saturation
    if lut:
        settings['lut_path'] = lut
    if equalize:
        settings['equalize'] = True

    # Load profile if specified
    camera_profile = None
    if profile:
        profile_manager = ProfileManager()
        camera_profile = profile_manager.get_profile(profile)
        if not camera_profile:
            click.echo(f"Error: Profile '{profile}' not found", err=True)
            click.echo(f"Available profiles: {', '.join(profile_manager.list_profiles().keys())}")
            sys.exit(1)

    # Create processor and run
    processor = BatchProcessor(profile=camera_profile)
    stats = processor.process_directory(
        Path(input_dir),
        Path(output_dir),
        settings=settings,
        recursive=recursive
    )

    # Print results
    click.echo(f"\nProcessed: {stats['processed']}")
    click.echo(f"Failed: {stats['failed']}")


@cli.command()
@click.argument('input_path', type=click.Path(exists=True))
@click.argument('output_path', type=click.Path())
def interactive(input_path, output_path):
    """Process image with interactive prompts.

    Example:
        colorgrade interactive ./image.jpg ./output.jpg
    """
    processor = InteractiveProcessor()
    processor.process_with_prompts(Path(input_path), Path(output_path))


@cli.command()
@click.argument('input_dir', type=click.Path(exists=True))
@click.argument('output_dir', type=click.Path())
@click.option('--detect-camera/--no-detect-camera', default=True,
              help='Attempt to detect camera from EXIF')
@click.option('--analyze-exposure/--no-analyze-exposure', default=True,
              help='Analyze and correct exposure individually')
@click.option('--recursive', '-r', is_flag=True, help='Process subdirectories recursively')
def adaptive(input_dir, output_dir, detect_camera, analyze_exposure, recursive):
    """Adaptively process images based on their characteristics.

    Automatically detects camera profiles and adjusts exposure per-image.
    Great for mixed/inconsistent datasets.

    Example:
        colorgrade adaptive ./mixed_images ./output --detect-camera --analyze-exposure
    """
    processor = AdaptiveProcessor()
    processor.process_directory(
        Path(input_dir),
        Path(output_dir),
        detect_camera=detect_camera,
        analyze_exposure=analyze_exposure,
        recursive=recursive
    )


@cli.command()
@click.argument('image_path', type=click.Path(exists=True))
def analyze(image_path):
    """Analyze image exposure and characteristics.

    Example:
        colorgrade analyze ./image.jpg
    """
    import cv2
    from core import ExposureCorrector

    image = cv2.imread(image_path)
    if image is None:
        click.echo(f"Error: Failed to load image {image_path}", err=True)
        sys.exit(1)

    corrector = ExposureCorrector()
    analysis = corrector.analyze(image)

    click.echo(f"\n{'='*50}")
    click.echo(f"EXPOSURE ANALYSIS: {Path(image_path).name}")
    click.echo(f"{'='*50}")
    click.echo(f"\nExposure Level: {analysis['level'].value}")
    click.echo(f"Mean Brightness: {analysis['mean_brightness']:.1f} / 255")
    click.echo(f"\nPercentiles:")
    click.echo(f"  1st:  {analysis['percentiles']['p01']:.1f}")
    click.echo(f"  10th: {analysis['percentiles']['p10']:.1f}")
    click.echo(f"  50th: {analysis['percentiles']['p50']:.1f}")
    click.echo(f"  90th: {analysis['percentiles']['p90']:.1f}")
    click.echo(f"  99th: {analysis['percentiles']['p99']:.1f}")
    click.echo(f"\nClipping:")
    click.echo(f"  Highlights: {analysis['clipped_highlights']:.2f}%")
    click.echo(f"  Shadows: {analysis['clipped_shadows']:.2f}%")
    click.echo(f"\nSuggested Compensation: {analysis['suggested_compensation']:+.2f} EV stops")


@cli.command()
def profiles():
    """List all available camera profiles.

    Example:
        colorgrade profiles
    """
    profile_manager = ProfileManager()
    all_profiles = profile_manager.list_profiles()

    click.echo(f"\n{'='*60}")
    click.echo("AVAILABLE CAMERA PROFILES")
    click.echo(f"{'='*60}\n")

    # Group by manufacturer
    by_manufacturer = {}
    for profile_name, profile in all_profiles.items():
        by_manufacturer.setdefault(profile.manufacturer, []).append((profile_name, profile))

    for manufacturer in sorted(by_manufacturer.keys()):
        click.echo(f"{manufacturer}:")
        for profile_name, profile in by_manufacturer[manufacturer]:
            click.echo(f"  {profile_name}")
            click.echo(f"    Name: {profile.name}")
            click.echo(f"    Log Format: {profile.log_format.value}")
            click.echo(f"    White Balance: {profile.white_balance_method.value}")
            click.echo(f"    Saturation: {profile.default_saturation}")
            if profile.notes:
                click.echo(f"    Notes: {profile.notes}")
            click.echo()


@cli.command()
@click.option('--output', '-o', type=click.Path(), default='./config_template.yaml',
              help='Output path for template file')
def config_template(output):
    """Generate a template configuration file.

    Example:
        colorgrade config-template -o my_config.yaml
    """
    template = {
        'log_format': 'slog3',
        'white_balance_method': 'gray_world',
        'exposure_compensation': 0.0,
        'auto_exposure': False,
        'saturation': 1.2,
        'lut_path': None,
        'equalize': False
    }

    with open(output, 'w') as f:
        yaml.dump(template, f, default_flow_style=False)

    click.echo(f"Template config saved to: {output}")
    click.echo("\nEdit this file and use with:")
    click.echo(f"  colorgrade batch INPUT OUTPUT --config {output}")


if __name__ == '__main__':
    cli()
