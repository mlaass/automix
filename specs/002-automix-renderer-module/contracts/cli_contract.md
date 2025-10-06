# CLI Contract: automix-render

## Command Structure

```bash
automix-render [OPTIONS] MIXPLAN_FILE
```

## Arguments

### Required Arguments

- `MIXPLAN_FILE`: Path to the mix plan JSON file to render

## Options

### Output Control
- `--output, -o PATH`: Output file path (default: derived from mix plan name)
- `--output-dir PATH`: Output directory (default: current directory)
- `--format FORMAT`: Output format - audio: wav|mp3|flac|ogg, video: mp4|avi|mov

### Rendering Mode
- `--audio`: Render audio output (default: true if no video specified)
- `--video`: Render video output
- `--both`: Render both audio and video (default if neither specified)

### Audio Options
- `--sample-rate RATE`: Audio sample rate (22050|44100|48000|88200|96000, default: 44100)
- `--bit-depth DEPTH`: Bit depth for uncompressed formats (16|24|32, default: 16)
- `--bitrate RATE`: Bitrate for compressed formats (64-320, default: 320)
- `--loudness TARGET`: Target loudness in LUFS (-30.0 to -12.0, default: -14.0)
- `--no-limiter`: Disable master limiter
- `--limiter-threshold DB`: Limiter threshold in dB (-3.0 to 0.0, default: -0.3)

### Video Options
- `--resolution WIDTHxHEIGHT`: Video resolution (default: 1920x1080)
- `--fps RATE`: Frame rate (24|25|30|50|60, default: 30)
- `--quality PROFILE`: Quality profile (high|balanced|web, default: web)
- `--visualization TYPE`: Visualization type (waveform|spectrum|custom, default: waveform)
- `--background PATH`: Background video file or image directory
- `--background-type TYPE`: Background type (video|image|image_sequence, auto-detected)
- `--loop-behavior MODE`: Background loop behavior (seamless|freeze|fade, default: seamless)
- `--scaling MODE`: Background scaling (fit|fill|stretch, default: fit)
- `--codec CODEC`: Video codec (h264|h265|vp9, default: h264)

### Metadata Options
- `--no-cuesheet`: Skip cue sheet generation
- `--no-tracklist`: Skip tracklist generation
- `--no-chapters`: Skip chapter markers
- `--no-timestamps`: Skip timestamp file
- `--timestamp-format FORMAT`: Timestamp format (text|markdown, default: text)
- `--include-transitions`: Include transition info in timestamps

### Progress and Logging
- `--verbose, -v`: Verbose output with detailed progress
- `--quiet, -q`: Minimal output (errors only)
- `--progress-format FORMAT`: Progress format (text|json, default: text)
- `--log-level LEVEL`: Log level (debug|info|warning|error, default: info)

### Performance
- `--chunk-size SIZE`: Audio processing chunk size in samples (default: 4096)
- `--cache-size SIZE`: Memory cache size in MB (default: 512)
- `--parallel-jobs N`: Number of parallel processing jobs (default: auto)

## Exit Codes

- `0`: Success - rendering completed without errors
- `1`: Invalid arguments or configuration
- `2`: Input file not found or unreadable
- `3`: Output directory not writable
- `4`: Audio processing error
- `5`: Video processing error
- `6`: Metadata generation error
- `7`: Insufficient disk space
- `8`: Memory allocation error

## Output Formats

### Standard Output (stdout)
```json
{
  "status": "completed",
  "job_id": "uuid",
  "output_files": [
    "/path/to/output.wav",
    "/path/to/output.mp4",
    "/path/to/output.cue"
  ],
  "duration": 1234.56,
  "render_time": 89.12,
  "performance_ratio": 13.9
}
```

### Progress Output (when --verbose)
```
[INFO] Loading mix plan: /path/to/mixplan.json
[INFO] Validating 5 tracks...
[INFO] Starting audio rendering...
[PROGRESS] Audio: 25% (Track 2/5: "Song Title")
[PROGRESS] Audio: 50% (Track 3/5: "Another Song")
[PROGRESS] Audio: 100% (Audio rendering complete)
[INFO] Starting video rendering...
[PROGRESS] Video: 30% (Generating waveform visualization)
[PROGRESS] Video: 100% (Video rendering complete)
[INFO] Generating metadata files...
[SUCCESS] Render completed in 89.12 seconds
```

### Error Output (stderr)
```
[ERROR] Mix plan validation failed:
  - Track not found: /path/to/missing.mp3
  - Invalid transition duration: 30.0s exceeds track length
[ERROR] Rendering aborted
```

## Environment Variables

- `AUTOMIX_CACHE_DIR`: Override default cache directory
- `AUTOMIX_LOG_LEVEL`: Override default log level
- `AUTOMIX_MAX_MEMORY`: Maximum memory usage in MB
- `AUTOMIX_TEMP_DIR`: Temporary file directory

## Configuration File Support

Optional configuration file: `~/.automixrc` or `./automix.config.json`

```json
{
  "render": {
    "default_format": "wav",
    "default_quality": "balanced",
    "cache_size_mb": 512,
    "chunk_size": 4096,
    "loudness_target": -14.0
  }
}
```

## Examples

### Basic audio rendering
```bash
automix-render mixplan.json -o output.wav
```

### High-quality audio with custom settings
```bash
automix-render mixplan.json \
  --format flac \
  --sample-rate 96000 \
  --bit-depth 24 \
  --loudness -16.0 \
  -o high_quality_mix.flac
```

### Video with custom background
```bash
automix-render mixplan.json \
  --video \
  --background /path/to/background.mp4 \
  --resolution 1920x1080 \
  --quality high \
  -o video_mix.mp4
```

### Both audio and video with metadata
```bash
automix-render mixplan.json \
  --both \
  --format wav \
  --video-format mp4 \
  --include-transitions \
  --timestamp-format markdown \
  -o complete_mix
```

### Quiet mode for scripting
```bash
automix-render mixplan.json --quiet -o output.wav
echo $? # Check exit code
```

## Input Validation

### Mix Plan Validation
- JSON schema validation against MixPlan specification
- All referenced audio files must exist and be readable
- Track timing and transition parameters must be valid
- Beat grid data must be present and consistent

### Configuration Validation
- Output directory must exist and be writable
- Audio/video format combinations must be valid
- Resolution dimensions must be even numbers (codec requirement)
- Sample rate and bit depth combinations must be supported
- Background files must exist and be in supported formats

### Resource Validation
- Sufficient disk space for estimated output size
- Memory requirements within system limits
- Audio file formats supported by processing libraries
- Video codec availability on target system

## Error Handling

### Graceful Degradation
- Continue processing if non-critical metadata generation fails
- Warn about unsupported features rather than failing completely
- Provide partial output when possible (e.g., audio-only if video fails)

### Error Recovery
- Detailed error messages with suggested fixes
- Context information (file paths, line numbers, parameter values)
- Validation errors reported before expensive processing begins
- Clean up temporary files on failure

### Logging Integration
- All CLI operations logged with appropriate levels
- Structured logging for machine consumption (JSON format)
- Human-readable progress for interactive use
- Debug logging includes full parameter dumps and processing decisions
