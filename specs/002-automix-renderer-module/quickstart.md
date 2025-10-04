# QuickStart: AutoMix Renderer

## Prerequisites

- Python 3.11+ installed
- AutoMix planner module installed (for mix plan generation)
- Audio files in supported formats (MP3, WAV, FLAC, OGG)

## Installation

```bash
# Install AutoMix with renderer module
pip install automix[render]

# Or install from source
git clone https://github.com/automix/automix
cd automix
pip install -e .[render]
```

## Basic Usage

### 1. Create a Mix Plan (using planner)

```bash
# Generate mix plan from audio files
automix-plan /path/to/music/folder -o my_mix.json
```

### 2. Render Audio Mix

```bash
# Basic audio rendering
automix-render my_mix.json -o my_mix.wav

# High-quality FLAC output
automix-render my_mix.json --format flac --bit-depth 24 -o my_mix.flac
```

### 3. Render Video Mix

```bash
# Video with waveform visualization
automix-render my_mix.json --video -o my_mix.mp4

# Video with custom background
automix-render my_mix.json --video --background /path/to/bg_video.mp4 -o my_mix.mp4
```

## Common Workflows

### DJ Mix for SoundCloud

```bash
# Generate mix plan with energy curve
automix-plan ~/Music/DJ_Set/ --energy-curve build -o dj_mix.json

# Render high-quality audio
automix-render dj_mix.json \
  --format mp3 \
  --bitrate 320 \
  --loudness -14.0 \
  -o "DJ_Mix_$(date +%Y%m%d).mp3"
```

### YouTube Video Mix

```bash
# Create video mix with background and metadata
automix-render my_mix.json \
  --video \
  --background ~/Videos/background_loop.mp4 \
  --resolution 1920x1080 \
  --quality balanced \
  --include-transitions \
  --timestamp-format markdown \
  -o youtube_mix.mp4
```

### Podcast Mix with Chapters

```bash
# Audio-only with detailed metadata
automix-render podcast_mix.json \
  --format mp3 \
  --bitrate 128 \
  --loudness -16.0 \
  --include-transitions \
  --timestamp-format text \
  -o podcast_episode.mp3
```

### High-Fidelity Archive Mix

```bash
# Maximum quality for archival
automix-render archive_mix.json \
  --format flac \
  --sample-rate 96000 \
  --bit-depth 24 \
  --no-limiter \
  --loudness -18.0 \
  -o archive_mix.flac
```

## Validation Tests

### Test 1: Basic Audio Rendering
**Objective**: Verify basic audio rendering functionality

```bash
# Create test mix plan
echo '{
  "metadata": {"version": "1.0", "total_duration": 120.0, "num_tracks": 2},
  "tracks": [
    {"id": "track_001", "file_path": "test_track1.wav", "duration": 60.0},
    {"id": "track_002", "file_path": "test_track2.wav", "duration": 60.0}
  ],
  "sequence": [
    {"position": 0, "track_id": "track_001", "start_time": 0.0},
    {"position": 1, "track_id": "track_002", "start_time": 50.0}
  ],
  "transitions": [
    {"from_track": "track_001", "to_track": "track_002", "type": "GRADUAL_BLEND", "duration": 10.0}
  ]
}' > test_mix.json

# Render and validate
automix-render test_mix.json -o test_output.wav --verbose

# Expected: WAV file created, no errors, proper duration
```

**Success Criteria**:
- ✅ Output file created with correct extension
- ✅ File duration matches expected total (120 seconds)
- ✅ No audio artifacts (clicks, pops)
- ✅ Transition applied correctly (crossfade audible)

### Test 2: Video Generation
**Objective**: Verify video rendering with visualization

```bash
# Render video with waveform
automix-render test_mix.json \
  --video \
  --visualization waveform \
  --resolution 1280x720 \
  -o test_video.mp4

# Expected: MP4 file with synchronized audio and waveform
```

**Success Criteria**:
- ✅ MP4 file created with correct resolution
- ✅ Audio and video synchronized
- ✅ Waveform visualization matches audio content
- ✅ Video duration matches audio duration

### Test 3: Metadata Generation
**Objective**: Verify metadata file creation

```bash
# Render with all metadata options
automix-render test_mix.json \
  --include-transitions \
  --timestamp-format markdown \
  -o test_with_metadata.wav

# Expected: Audio file plus metadata files
```

**Success Criteria**:
- ✅ Audio file created
- ✅ CUE sheet generated with correct track markers
- ✅ Tracklist file contains track names and times
- ✅ Timestamp file includes transition information
- ✅ Chapter markers align with track boundaries

### Test 4: Error Handling
**Objective**: Verify proper error handling and messages

```bash
# Test with missing audio file
echo '{
  "tracks": [{"id": "missing", "file_path": "nonexistent.wav"}],
  "sequence": [{"track_id": "missing"}]
}' > invalid_mix.json

automix-render invalid_mix.json -o should_fail.wav

# Expected: Clear error message, non-zero exit code
```

**Success Criteria**:
- ✅ Command exits with code 2 (file not found)
- ✅ Error message identifies missing file
- ✅ No partial output files created
- ✅ Helpful suggestion provided

### Test 5: Performance Validation
**Objective**: Verify performance requirements are met

```bash
# Time the rendering process
time automix-render large_mix.json -o performance_test.wav

# Expected: Faster than real-time for typical mixes
```

**Success Criteria**:
- ✅ Rendering completes faster than real-time (ratio > 1.0)
- ✅ Memory usage stays within reasonable bounds
- ✅ Progress updates appear regularly
- ✅ CPU usage is reasonable (not maxing out system)

## Troubleshooting

### Common Issues

**Issue**: "Mix plan validation failed"
```bash
# Solution: Check mix plan format
automix-render --validate-only mixplan.json
```

**Issue**: "Audio file not found"
```bash
# Solution: Verify file paths are absolute or relative to mix plan location
# Update mix plan with correct paths
```

**Issue**: "Insufficient disk space"
```bash
# Solution: Check available space
df -h .
# Clean up or choose different output directory
```

**Issue**: "Video rendering failed"
```bash
# Solution: Check video dependencies
python -c "import moviepy; print('MoviePy OK')"
# Install missing video codecs if needed
```

### Debug Mode

```bash
# Enable debug logging for troubleshooting
automix-render mixplan.json \
  --log-level debug \
  --verbose \
  -o debug_output.wav 2> debug.log

# Review debug.log for detailed processing information
```

### Performance Tuning

```bash
# Adjust chunk size for memory/performance trade-off
automix-render mixplan.json \
  --chunk-size 8192 \
  --cache-size 1024 \
  -o tuned_output.wav
```

## Integration Examples

### Shell Script Integration

```bash
#!/bin/bash
# batch_render.sh - Render multiple mix plans

for mixplan in *.json; do
    echo "Rendering $mixplan..."
    automix-render "$mixplan" \
        --format mp3 \
        --bitrate 320 \
        -o "rendered/$(basename "$mixplan" .json).mp3"
    
    if [ $? -eq 0 ]; then
        echo "✅ $mixplan completed"
    else
        echo "❌ $mixplan failed"
    fi
done
```

### Python Integration

```python
import subprocess
import json
from pathlib import Path

def render_mix(mixplan_path, output_path, **options):
    """Render mix plan with Python integration"""
    cmd = ["automix-render", str(mixplan_path), "-o", str(output_path)]
    
    # Add options
    for key, value in options.items():
        cmd.extend([f"--{key.replace('_', '-')}", str(value)])
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        # Parse JSON output
        return json.loads(result.stdout)
    else:
        raise RuntimeError(f"Rendering failed: {result.stderr}")

# Usage
result = render_mix("my_mix.json", "output.wav", format="wav", verbose=True)
print(f"Rendered in {result['render_time']:.2f} seconds")
```

## Next Steps

1. **Explore Advanced Features**: Try video backgrounds, custom visualizations
2. **Optimize Performance**: Experiment with chunk sizes and parallel processing
3. **Automate Workflows**: Create scripts for batch processing
4. **Quality Control**: Set up automated testing for your specific use cases
5. **Integration**: Connect with other audio tools and workflows

For more advanced usage, see the full documentation and API reference.
