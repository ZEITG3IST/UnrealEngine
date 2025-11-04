# Color Grading Tool

A professional command-line tool for automated color grading and correction of images. Designed for photographers and videographers working with log footage, mixed lighting conditions, and inconsistent camera settings.

## Features

- **Log to Rec.709 Conversion**: Support for major camera log formats (S-Log2/3, C-Log/2/3, V-Log, ARRI LogC, REDLog)
- **White Balance Correction**: Multiple algorithms (Gray World, White Patch, Auto, Learning-based)
- **Exposure Analysis & Correction**: Automatic exposure detection and compensation with highlight preservation
- **LUT Support**: Read and apply .cube format 3D LUTs
- **Camera Profiles**: Pre-configured profiles for popular cinema cameras
- **Saturation Control**: Adjust color saturation for different camera outputs
- **Batch Processing**: Process entire directories with consistent settings
- **Interactive Mode**: Step-by-step prompts for unstructured datasets
- **Adaptive Processing**: Automatically detect camera and adjust settings per-image

## Installation

### Requirements

- Python 3.8+
- pip

### Install Dependencies

```bash
cd color-grading-tool
pip install -r requirements.txt
```

### Make CLI Executable (Linux/Mac)

```bash
chmod +x colorgrade.py
```

## Quick Start

### 1. Batch Processing with Camera Profile

Process a directory of Sony S-Log3 footage:

```bash
python colorgrade.py batch ./raw_footage ./output --profile sony_a7s3_slog3
```

### 2. Interactive Mode

Process a single image with step-by-step prompts:

```bash
python colorgrade.py interactive ./image.jpg ./output.jpg
```

### 3. Adaptive Processing

Automatically detect cameras and adjust exposure:

```bash
python colorgrade.py adaptive ./mixed_images ./output --detect-camera --analyze-exposure
```

### 4. Analyze Image Exposure

Get detailed exposure analysis:

```bash
python colorgrade.py analyze ./image.jpg
```

## Usage Guide

### Batch Processing

Process multiple images with consistent settings:

```bash
python colorgrade.py batch INPUT_DIR OUTPUT_DIR [OPTIONS]
```

**Options:**

- `--profile, -p`: Camera profile name (e.g., `sony_a7s3_slog3`)
- `--log-format, -l`: Log format (slog2, slog3, clog, vlog, etc.)
- `--white-balance, -w`: White balance method (gray_world, white_patch, auto, none)
- `--exposure, -e`: Manual exposure compensation in EV stops (e.g., `+0.5`, `-1.0`)
- `--auto-exposure`: Automatically correct exposure
- `--saturation, -s`: Saturation multiplier (1.0=normal, >1=more saturated)
- `--lut`: Path to .cube LUT file
- `--equalize`: Apply CLAHE histogram equalization
- `--recursive, -r`: Process subdirectories recursively
- `--config`: Path to YAML config file

**Examples:**

```bash
# Canon C-Log with +0.5 EV and increased saturation
python colorgrade.py batch ./footage ./output \
  --log-format clog3 \
  --exposure +0.5 \
  --saturation 1.2

# Apply a LUT to all images
python colorgrade.py batch ./images ./output \
  --lut ./luts/cinematic.cube

# Use config file for complex settings
python colorgrade.py batch ./images ./output --config my_config.yaml

# Process all subdirectories recursively
python colorgrade.py batch ./project ./output --recursive --profile sony_a7s3_slog3
```

### Interactive Mode

Best for unstructured data where each image needs different treatment:

```bash
python colorgrade.py interactive INPUT_IMAGE OUTPUT_IMAGE
```

You'll be prompted for:
- Camera profile selection
- Log format
- White balance method
- Exposure correction (auto or manual)
- Saturation adjustment
- LUT application
- Histogram equalization
- Preview option

### Adaptive Processing

Automatically detect and adapt to each image's characteristics:

```bash
python colorgrade.py adaptive INPUT_DIR OUTPUT_DIR [OPTIONS]
```

**Options:**

- `--detect-camera`: Attempt to detect camera from EXIF data (default: on)
- `--analyze-exposure`: Analyze and correct exposure per-image (default: on)
- `--recursive, -r`: Process subdirectories recursively

This mode is perfect for:
- Mixed camera shoots
- Inconsistent exposure across images
- Unknown or varying log formats
- Wedding/event photography with mixed lighting

**Example:**

```bash
python colorgrade.py adaptive ./wedding_photos ./output \
  --detect-camera \
  --analyze-exposure \
  --recursive
```

### Camera Profiles

List all available camera profiles:

```bash
python colorgrade.py profiles
```

**Built-in Profiles:**

- **Sony**: `sony_a7s3_slog2`, `sony_a7s3_slog3`
- **Canon**: `canon_r5_clog`, `canon_r5_clog3`
- **Panasonic**: `panasonic_gh5_vlog`
- **ARRI**: `arri_alexa_logc`
- **RED**: `red_komodo_redlog`
- **Generic**: `generic_rec709` (for standard images)

### Configuration Files

Generate a template config file:

```bash
python colorgrade.py config-template -o my_config.yaml
```

Example config file:

```yaml
log_format: slog3
white_balance_method: gray_world
exposure_compensation: 0.5
auto_exposure: false
saturation: 1.2
lut_path: ./luts/rec709.cube
equalize: false
```

Use with batch processing:

```bash
python colorgrade.py batch ./input ./output --config my_config.yaml
```

## Supported Formats

### Input Formats

- JPEG (.jpg, .jpeg)
- PNG (.png)
- TIFF (.tif, .tiff)
- BMP (.bmp)

### Log Formats

- **Sony S-Log2**: `slog2`
- **Sony S-Log3**: `slog3`
- **Canon C-Log**: `clog`
- **Canon C-Log2**: `clog2`
- **Canon C-Log3**: `clog3`
- **Panasonic V-Log**: `vlog`
- **ARRI LogC**: `log3g10`
- **RED Log**: `redlog`

### LUT Formats

- .cube (3D LUT format)

## White Balance Methods

- **Gray World**: Assumes average scene color is gray (fast, works well for most scenes)
- **White Patch**: Assumes brightest patch is white (good for scenes with known white reference)
- **Auto**: LAB color space balancing with CLAHE (balanced approach)
- **Learning-based**: OpenCV's learning-based algorithm (requires opencv-contrib)
- **None**: Skip white balance correction

## Advanced Features

### Exposure Analysis

Get detailed exposure statistics for any image:

```bash
python colorgrade.py analyze ./image.jpg
```

Output includes:
- Exposure level assessment
- Mean brightness
- Histogram percentiles
- Highlight/shadow clipping percentage
- Suggested EV compensation

### Custom Camera Profiles

Create custom profiles by editing `config/*.yaml` files:

```yaml
name: "My Custom Camera"
manufacturer: "MyBrand"
log_format: slog3
white_balance_method: gray_world
default_saturation: 1.15
default_exposure_compensation: 0.0
lut_path: ./luts/my_lut.cube
notes: "Custom profile for MyBrand camera"
```

### LUT Application

Apply creative or technical LUTs:

```bash
# Apply film emulation LUT
python colorgrade.py batch ./images ./output --lut ./luts/kodak_2383.cube

# Combine profile with LUT
python colorgrade.py batch ./images ./output \
  --profile sony_a7s3_slog3 \
  --lut ./luts/cinematic.cube \
  --saturation 1.1
```

## Workflow Examples

### Workflow 1: Controlled Studio Shoot

All images shot with Sony A7S III in S-Log3:

```bash
python colorgrade.py batch ./studio_raw ./studio_output \
  --profile sony_a7s3_slog3 \
  --saturation 1.2
```

### Workflow 2: Mixed Camera Wedding

Multiple cameras, varying exposure:

```bash
python colorgrade.py adaptive ./wedding_raw ./wedding_output \
  --detect-camera \
  --analyze-exposure \
  --recursive
```

### Workflow 3: Manual Color Grading

Fine-tune each image individually:

```bash
# Process each hero shot interactively
python colorgrade.py interactive ./hero_001.jpg ./graded/hero_001.jpg
python colorgrade.py interactive ./hero_002.jpg ./graded/hero_002.jpg
```

### Workflow 4: Documentary Footage

Canon C-Log with exposure variations:

```bash
python colorgrade.py batch ./doc_footage ./doc_output \
  --profile canon_r5_clog3 \
  --auto-exposure \
  --saturation 1.1 \
  --recursive
```

### Workflow 5: Cinema Production

ARRI footage with custom LUT:

```bash
python colorgrade.py batch ./raw ./final \
  --profile arri_alexa_logc \
  --lut ./luts/production_lut.cube \
  --exposure +0.3
```

## Troubleshooting

### Issue: Colors look incorrect after processing

- Verify the correct log format is selected
- Try different white balance methods
- Check if a LUT is being applied correctly

### Issue: Images are too bright/dark

- Use `--analyze` to check exposure statistics
- Adjust `--exposure` manually
- Try `--auto-exposure` for adaptive correction

### Issue: Camera profile not detected

- EXIF data may be missing or incomplete
- Manually specify profile with `--profile`
- Use interactive mode to configure manually

### Issue: LUT not applying correctly

- Ensure LUT file is in .cube format
- Check LUT was designed for the correct color space (Rec.709 output)
- Verify log-to-linear conversion happened before LUT

## Architecture

```
color-grading-tool/
├── core/                       # Core processing modules
│   ├── white_balance.py       # White balance algorithms
│   ├── exposure.py            # Exposure analysis & correction
│   ├── lut_handler.py         # LUT reading & application
│   ├── log_converter.py       # Log-to-linear conversion
│   └── camera_profiles.py     # Camera profile management
├── pipelines/                  # Processing pipelines
│   ├── batch_processor.py     # Batch processing
│   ├── interactive_processor.py  # Interactive mode
│   └── adaptive_processor.py  # Adaptive processing
├── config/                     # Configuration files
├── luts/                       # LUT files (.cube)
├── examples/                   # Example images & configs
├── colorgrade.py              # Main CLI interface
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

## Technical Details

### Processing Pipeline

1. **Load Image**: Read image from disk
2. **Log Conversion**: Convert from camera log to linear (if applicable)
3. **White Balance**: Apply white balance correction
4. **Exposure**: Adjust exposure compensation
5. **Saturation**: Adjust color saturation
6. **LUT Application**: Apply 3D LUT transformation (if specified)
7. **Equalization**: Apply histogram equalization (if requested)
8. **Save**: Write Rec.709 output to disk

### Color Space Handling

- Input: Camera log or Rec.709
- Processing: Linear or Rec.709
- Output: Rec.709 (standard display)

### LUT Interpolation

Uses trilinear interpolation for smooth color transformations, supporting any LUT size (typically 17x17x17, 33x33x33, or 65x65x65).

## Contributing

Contributions welcome! Areas for improvement:

- Additional camera profiles
- More log format support
- GPU acceleration
- RAW image support
- Batch LUT generation
- Machine learning-based color matching

## License

MIT License - See LICENSE file for details

## Credits

Built with:
- OpenCV for image processing
- Click for CLI interface
- NumPy for numerical operations
- Colour Science for color transformations

## Support

For issues, questions, or feature requests, please open an issue on the repository.

---

**Happy Grading! 🎨**
