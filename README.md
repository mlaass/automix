# AutoMix

![AutoMix Logo](resources/automix_logo.png)

Intelligent automatic music mixing - analyze audio files, determine optimal sequencing, and generate seamless DJ mixes.

## Overview

AutoMix is a Python library for intelligent automatic music mixing. It analyzes audio files, determines optimal song ordering, and generates detailed mix plans that can be rendered into seamless audio/video mixes.

## Architecture

The system consists of two main modules:

1. **automix-planner** - Analysis and mix plan generation
2. **automix-renderer** - Mix plan execution and audio/video rendering

## Installation

```bash
# Install with uv
uv pip install -e .

# Install with dev dependencies
uv pip install -e ".[dev]"
```

## Quick Start

### Planning a Mix

```bash
# Analyze a folder and generate a mix plan
automix-plan /path/to/music/folder -o mixplan.json

# With options
automix-plan /path/to/music/folder \
  --output mixplan.json \
  --start-song "intro.mp3" \
  --energy-curve build \
  --min-compatibility 0.6 \
  --algorithm greedy
```

### Rendering a Mix

```bash
# Render audio from a mix plan (default: MP3 format)
automix-render mixplan.json --output-dir ./output

# Generate SVG visualization of the mix timeline (lane-based layout with start times)
automix-render mixplan.json --visualize

# Audio with specific format
automix-render mixplan.json --format wav --sample-rate 48000

# Render both audio and video
automix-render mixplan.json --both --output-dir ./output

# Video only with custom settings
automix-render mixplan.json --video --format mp4 --resolution 1920x1080 \
  --fps 30 --visualization waveform --background /path/to/background.mp4

# Full control with all options
automix-render mixplan.json \
  --both \
  --visualize \
  --output-dir ./output \
  --sample-rate 48000 \
  --bit-depth 24 \
  --loudness -14.0 \
  --resolution 1920x1080 \
  --fps 30 \
  --quality high \
  --visualization spectrum \
  --verbose
```

## Features

### AutoMix Renderer

- **Audio Processing**: Professional-grade audio mixing with crossfades, beat alignment, and loudness normalization
- **Video Generation**: Waveform and spectrum visualizations with custom backgrounds
- **SVG Visualization**: Generate compact timeline visualizations with lane-based layout, start times, and transition overlays
- **Multiple Formats**: Support for WAV, MP3 (default), FLAC, OGG audio and MP4, AVI, MOV video
- **Metadata Generation**: CUE sheets, tracklists, chapter markers, and timestamps
- **Real-time Progress**: Live progress tracking with 10-second update frequency
- **CLI Interface**: Full command-line interface with comprehensive options

### Technical Specifications

- **Audio Quality**: Up to 96kHz/32-bit audio processing
- **Loudness Standards**: ITU-R BS.1770-4 compliant LUFS normalization
- **Video Resolutions**: Support for HD, Full HD, and custom resolutions
- **Performance**: Optimized for real-time processing with streaming chunk processing
- **Memory Efficient**: Handles 8+ hour mixes within memory limits

## Project Status

**Current Phase**: Phase 2 - Renderer Implementation Complete

### AutoMix Planner (Phase 1)
- [x] Project initialization
- [ ] Audio analysis engine
- [ ] Compatibility analyzer
- [ ] Sequencing algorithms
- [ ] Transition classifier
- [ ] Mix plan generator
- [ ] CLI interface

### AutoMix Renderer (Phase 2)
- [x] Core rendering engine
- [x] Audio processing pipeline
- [x] Video generation pipeline
- [x] Metadata generation
- [x] Progress tracking system
- [x] CLI interface
- [x] Integration tests
- [x] Error handling system

## Development

```bash
# Run tests
uv run pytest

# Run linter
uv run ruff check .

# Run type checker
uv run mypy src/
```

## License

MIT
