# Quick Start Guide

## Installation

```bash
cd color-grading-tool
pip install -r requirements.txt
```

## Example 1: Sony S-Log3 Footage

You shot a video project with Sony A7S III in S-Log3:

```bash
python colorgrade.py batch ./raw_footage ./output \
  --profile sony_a7s3_slog3
```

This will:
- Convert S-Log3 to Rec.709
- Apply gray world white balance
- Add 1.2x saturation for natural look

## Example 2: Mixed Camera Wedding

You have photos from multiple cameras with varying exposure:

```bash
python colorgrade.py adaptive ./wedding_photos ./output \
  --detect-camera \
  --analyze-exposure \
  --recursive
```

This will:
- Automatically detect camera models from EXIF
- Analyze each image's exposure individually
- Apply appropriate corrections per image
- Process all subdirectories

## Example 3: Single Image with Preview

You want to carefully grade one hero shot:

```bash
python colorgrade.py interactive ./hero.jpg ./hero_graded.jpg
```

You'll be prompted for:
- Camera profile (or manual settings)
- White balance method
- Exposure adjustment
- Saturation
- LUT application
- Preview before saving

## Example 4: Batch with Custom Settings

You need specific settings for all images:

```bash
python colorgrade.py batch ./images ./output \
  --log-format clog3 \
  --white-balance gray_world \
  --exposure +0.5 \
  --saturation 1.15 \
  --recursive
```

## Example 5: Using Config File

Create a config file (my_settings.yaml):

```yaml
log_format: slog3
white_balance_method: gray_world
exposure_compensation: 0.3
saturation: 1.2
lut_path: ./luts/cinematic.cube
```

Then use it:

```bash
python colorgrade.py batch ./footage ./output --config my_settings.yaml
```

## Example 6: Check Exposure First

Before processing, analyze exposure:

```bash
python colorgrade.py analyze ./image.jpg
```

Output shows:
- Exposure level (underexposed, correct, overexposed)
- Histogram statistics
- Suggested compensation

Then process with correction:

```bash
python colorgrade.py batch ./images ./output --auto-exposure
```

## Common Workflows

### Studio Photography (Controlled Lighting)
```bash
python colorgrade.py batch ./studio ./output \
  --white-balance gray_world \
  --saturation 1.1
```

### Event Photography (Mixed Lighting)
```bash
python colorgrade.py adaptive ./event ./output \
  --analyze-exposure
```

### Cinema Production (Log Footage)
```bash
python colorgrade.py batch ./footage ./output \
  --profile arri_alexa_logc \
  --lut ./luts/production_lut.cube
```

### Documentary (Varying Conditions)
```bash
python colorgrade.py adaptive ./doc_footage ./output \
  --detect-camera \
  --analyze-exposure \
  --recursive
```

## Tips

1. **Always backup originals** - This tool overwrites output files
2. **Test on one image first** - Use interactive mode to find best settings
3. **Use profiles when possible** - They're optimized for each camera
4. **Check exposure analysis** - Use `analyze` command before batch processing
5. **Apply LUTs last** - Let the tool handle log conversion and basic corrections first

## Getting Help

```bash
# General help
python colorgrade.py --help

# Command-specific help
python colorgrade.py batch --help
python colorgrade.py interactive --help
python colorgrade.py adaptive --help

# List all camera profiles
python colorgrade.py profiles
```
