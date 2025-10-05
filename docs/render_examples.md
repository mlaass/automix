# AutoMix Render Examples

This document provides comprehensive examples of using the AutoMix renderer to create professional-quality audio and video mixes from mix plans.

## Table of Contents

1. [Basic Usage](#basic-usage)
2. [Audio Rendering](#audio-rendering)
3. [Video Rendering](#video-rendering)
4. [Advanced Configuration](#advanced-configuration)
5. [Batch Processing](#batch-processing)
6. [Troubleshooting](#troubleshooting)

## Basic Usage

### Simple Audio Render

The most basic usage renders both audio and video with default settings:

```bash
automix-render my_mix.json
```

This will:
- Generate both audio (WAV) and video (MP4) output
- Use default quality settings (44.1kHz/16-bit audio, 1920x1080/30fps video)
- Create output files in the current directory
- Generate metadata files (CUE sheet, tracklist, timestamps)

### Specify Output Directory

```bash
automix-render my_mix.json --output-dir ./output
```

## Audio Rendering

### High-Quality Audio Production

For mastering-quality audio output:

```bash
automix-render my_mix.json \
  --audio \
  --format wav \
  --sample-rate 96000 \
  --bit-depth 32 \
  --loudness -14.0 \
  --output-dir ./masters
```

### Streaming/Web Audio

For web streaming or podcast distribution:

```bash
automix-render my_mix.json \
  --audio \
  --format mp3 \
  --sample-rate 44100 \
  --bitrate 320 \
  --loudness -16.0
```

### DJ/Club Audio

For DJ sets and club playback:

```bash
automix-render my_mix.json \
  --audio \
  --format wav \
  --sample-rate 48000 \
  --bit-depth 24 \
  --loudness -12.0 \
  --no-limiter
```

### Lossless Archive

For archival purposes:

```bash
automix-render my_mix.json \
  --audio \
  --format flac \
  --sample-rate 96000 \
  --bit-depth 24 \
  --loudness -14.0
```

## Video Rendering

### YouTube/Social Media

Optimized for YouTube and social media platforms:

```bash
automix-render my_mix.json \
  --video \
  --format mp4 \
  --resolution 1920x1080 \
  --fps 30 \
  --quality high \
  --visualization waveform
```

### Instagram/TikTok (Vertical)

For vertical video platforms:

```bash
automix-render my_mix.json \
  --video \
  --format mp4 \
  --resolution 1080x1920 \
  --fps 30 \
  --quality web \
  --visualization spectrum
```

### Live Stream/Broadcast

For live streaming and broadcast:

```bash
automix-render my_mix.json \
  --video \
  --format mp4 \
  --resolution 1280x720 \
  --fps 60 \
  --quality balanced \
  --visualization waveform
```

### Custom Background Video

Using a background video file:

```bash
automix-render my_mix.json \
  --video \
  --format mp4 \
  --resolution 1920x1080 \
  --fps 30 \
  --visualization spectrum \
  --background /path/to/background_video.mp4
```

### Image Slideshow Background

Using a directory of images as background:

```bash
automix-render my_mix.json \
  --video \
  --format mp4 \
  --resolution 1920x1080 \
  --fps 30 \
  --visualization waveform \
  --background /path/to/image_directory/
```

## Advanced Configuration

### Full Production Pipeline

Complete setup for professional music production:

```bash
automix-render my_mix.json \
  --both \
  --output-dir ./production \
  --sample-rate 48000 \
  --bit-depth 24 \
  --loudness -14.0 \
  --resolution 1920x1080 \
  --fps 30 \
  --quality high \
  --visualization spectrum \
  --background ./visuals/background.mp4 \
  --verbose
```

### Multiple Format Output

Create multiple versions in one command using shell scripting:

```bash
#!/bin/bash
MIX_PLAN="my_mix.json"
OUTPUT_BASE="./output"

# High-quality master
automix-render "$MIX_PLAN" \
  --audio --format wav --sample-rate 96000 --bit-depth 32 \
  --output-dir "$OUTPUT_BASE/master" --loudness -14.0

# Streaming version
automix-render "$MIX_PLAN" \
  --audio --format mp3 --bitrate 320 \
  --output-dir "$OUTPUT_BASE/streaming" --loudness -16.0

# Video version
automix-render "$MIX_PLAN" \
  --video --format mp4 --resolution 1920x1080 --fps 30 \
  --output-dir "$OUTPUT_BASE/video" --quality high
```

### Custom Output Filename

```bash
automix-render my_mix.json \
  --audio \
  --output ./custom_name.wav \
  --sample-rate 48000 \
  --bit-depth 24
```

## Batch Processing

### Process Multiple Mix Plans

```bash
#!/bin/bash
for mixplan in *.json; do
    echo "Processing $mixplan..."
    automix-render "$mixplan" \
      --both \
      --output-dir "./output/$(basename "$mixplan" .json)" \
      --sample-rate 48000 \
      --resolution 1920x1080 \
      --quiet
done
```

### Parallel Processing

For faster batch processing on multi-core systems:

```bash
#!/bin/bash
export -f process_mix
process_mix() {
    mixplan="$1"
    automix-render "$mixplan" \
      --both \
      --output-dir "./output/$(basename "$mixplan" .json)" \
      --quiet
}

find . -name "*.json" | parallel process_mix
```

## Progress Monitoring

### Verbose Progress

For detailed progress information:

```bash
automix-render my_mix.json --both --verbose
```

Output example:
```
✓ Mix plan loaded: my_mix.json
✓ Output directory: ./output
✓ Audio output: Yes
✓ Video output: Yes
Starting render process...
[████████████████████████████████████████] 45.2% | audio_processing | 02:15 | Track 3 of 8
INFO: Applying crossfade between tracks
[████████████████████████████████████████] 78.9% | video_processing | 04:32 | Generating waveform
✓ Rendering completed successfully!
Job ID: render-2024-01-01-123456
Duration: 3600.0s
Render time: 287.5s
Output files:
  - ./output/my_mix.wav
  - ./output/my_mix.mp4
  - ./output/my_mix.cue
  - ./output/my_mix_tracklist.txt
```

### Quiet Mode

For automated scripts (JSON output only):

```bash
automix-render my_mix.json --both --quiet
```

Output:
```json
{"status": "completed", "job_id": "render-123", "output_files": ["./my_mix.wav", "./my_mix.mp4"], "duration": 3600.0, "render_time": 287.5}
```

## Quality Settings Explained

### Audio Quality Profiles

| Use Case | Sample Rate | Bit Depth | Format | Loudness |
|----------|-------------|-----------|---------|----------|
| Mastering | 96kHz | 32-bit | WAV/FLAC | -14 LUFS |
| Production | 48kHz | 24-bit | WAV | -14 LUFS |
| Distribution | 44.1kHz | 16-bit | WAV/MP3 | -16 LUFS |
| Streaming | 44.1kHz | 320kbps | MP3 | -16 LUFS |
| Podcast | 44.1kHz | 128kbps | MP3 | -18 LUFS |

### Video Quality Profiles

| Profile | Resolution | FPS | Bitrate | Use Case |
|---------|------------|-----|---------|----------|
| High | 1920x1080+ | 60 | High | Professional/Broadcast |
| Balanced | 1920x1080 | 30 | Medium | YouTube/Vimeo |
| Web | 1280x720 | 30 | Low | Social Media/Web |

## Performance Optimization

### Memory Usage

For long mixes (8+ hours), use streaming processing:

```bash
# The renderer automatically uses streaming for long content
automix-render long_mix.json --both --verbose
```

### Render Speed

Expected performance benchmarks:
- **Startup Time**: < 30 seconds
- **Processing Speed**: > 1.0x real-time for mixes < 2 hours
- **Progress Updates**: Every 10 seconds
- **Memory Usage**: Optimized for 8+ hour mixes

## Error Handling

### Common Error Codes

| Exit Code | Error Type | Description |
|-----------|------------|-------------|
| 0 | Success | Rendering completed successfully |
| 1 | General Error | Unexpected error occurred |
| 2 | Validation Error | Invalid arguments or mix plan |
| 3 | File Not Found | Input files missing |
| 4 | Permission Error | Insufficient file permissions |
| 5 | Processing Error | Audio/video processing failed |

### Error Examples

**Validation Error:**
```bash
$ automix-render invalid_mix.json --audio
{"status": "failed", "error_type": "validation", "error_code": "CLI_006", "message": "Missing required key in mix plan: tracks"}
```

**File Not Found:**
```bash
$ automix-render missing.json --audio
{"status": "failed", "error_type": "file_not_found", "error_code": "FILE_001", "message": "Mix plan file not found: missing.json"}
```

## Troubleshooting

### Common Issues

**1. Audio files not found**
```bash
# Check file paths in mix plan
jq '.tracks[].file_path' my_mix.json
```

**2. Insufficient disk space**
```bash
# Check available space
df -h .
# Estimate required space (roughly 10MB per minute for WAV + MP4)
```

**3. Memory issues with long mixes**
```bash
# Monitor memory usage
automix-render long_mix.json --both --verbose &
watch -n 5 'ps aux | grep automix-render'
```

**4. Slow rendering performance**
```bash
# Check system resources
htop
# Consider reducing quality settings for faster processing
automix-render my_mix.json --both --quality web --resolution 1280x720
```

### Debug Mode

For detailed debugging information:

```bash
# Enable verbose logging
automix-render my_mix.json --both --verbose 2>&1 | tee render.log
```

### Getting Help

```bash
# Show all available options
automix-render --help

# Check version
automix-render --version
```

## Integration Examples

### Python API Usage

```python
from automix.render import RenderEngine
from automix.models.output import OutputConfig, AudioOutputConfig

# Load mix plan
with open('my_mix.json', 'r') as f:
    mix_plan = json.load(f)

# Create output configuration
output_config = OutputConfig(
    output_directory=Path('./output'),
    base_filename='my_mix',
    audio_output=AudioOutputConfig(
        format=AudioFormat.WAV,
        sample_rate=48000,
        bit_depth=24
    )
)

# Render with progress callback
def progress_callback(info):
    print(f"Progress: {info['overall_progress']*100:.1f}%")

engine = RenderEngine(progress_callback=progress_callback)
result = engine.render(mix_plan, output_config)

print(f"Render completed: {result.output_files}")
```

### CI/CD Integration

```yaml
# GitHub Actions example
name: Render Mix
on: [push]
jobs:
  render:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    - name: Setup Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.11'
    - name: Install AutoMix
      run: pip install -e .
    - name: Render Mix
      run: |
        automix-render mix_plan.json --both --output-dir ./output --quiet
        echo "Files created: $(ls -la ./output/)"
    - name: Upload Artifacts
      uses: actions/upload-artifact@v2
      with:
        name: rendered-mix
        path: ./output/
```

This completes the comprehensive render examples documentation with practical usage patterns, troubleshooting guides, and integration examples.
