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
# Quick start: analyze a folder and generate a mix plan
automix-plan /path/to/music/folder -o mixplan.json

# With greedy algorithm (fast, good results)
automix-plan /path/to/music/folder \
  --output mixplan.json \
  --algorithm greedy \
  --start-song "intro.mp3" \
  --energy-curve build \
  --min-compatibility 0.6

# With 2-opt optimization (slower, globally optimized sequence)
automix-plan /path/to/music/folder \
  --output mixplan.json \
  --algorithm 2opt \
  --energy-curve auto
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

### AutoMix Planner

- **Audio Analysis**: BPM detection, key detection, energy analysis, and spectral features using librosa
- **Compatibility Scoring**: Multi-metric compatibility analysis (BPM, key, energy, spectral similarity)
- **Sequencing Algorithms**:
  - **Greedy**: Fast local optimization (O(n²)) - best for quick mixes
  - **2-Opt**: Global optimization minimizing total transition cost - best for high-quality mixes
- **Adaptive Transition Durations**: Automatically adjusts crossfade lengths based on audio complexity:
  - Shortens transitions for busy/rhythmic content (prevents jarring overlaps)
  - Extends transitions for sparse/ambient content (smoother blends)
- **Transition Classification**: Rule-based classifier for GRADUAL_BLEND, BEATMATCH_MIX, SHARP_CUT, and ENERGY_TRANSITION
- **Analysis Caching**: SHA-256 file-based caching for instant re-analysis
- **Energy Curves**: Support for build, wind_down, and auto energy trajectory preferences

### AutoMix Renderer

- **Audio Processing**: Professional-grade audio mixing with crossfades, beat alignment, and loudness normalization
- **Fixed Track Sequencing**: Each track plays exactly once at the correct position (no duplicates or wrong offsets)
- **Video Generation**: Waveform and spectrum visualizations with custom backgrounds
- **SVG Visualization**: Generate compact timeline visualizations with lane-based layout, start times, and transition overlays
- **Multiple Formats**: Support for WAV, MP3 (default), FLAC, OGG audio and MP4, AVI, MOV video
- **Metadata Generation**: CUE sheets, tracklists, chapter markers, and timestamps
- **Real-time Progress**: Live progress tracking with 10-second update frequency
- **CLI Interface**: Full command-line interface with comprehensive options

### How It Works

**Sequencing Algorithms:**

1. **Greedy Algorithm** - Selects the most compatible next track at each step
   - Fast and reliable for most use cases
   - Time complexity: O(n²)
   - Best for: Quick mixes, <50 tracks

2. **2-Opt Optimization** - Globally optimizes the entire sequence
   - Starts with greedy solution, then iteratively improves
   - Tries reversing track segments to reduce total incompatibility
   - Converges when no more improvements found
   - Best for: High-quality mixes where overall flow matters

**Adaptive Transition Durations:**

Automatically calculates audio complexity at transition points:
```
Complexity = 0.4 × zero_crossing_rate     (rhythmic content)
           + 0.3 × spectral_rolloff       (harmonic complexity)
           + 0.3 × rms_energy             (intensity)
```

- **High complexity** (>0.65): Shortens transition by 50% (prevents muddy overlaps)
- **Medium complexity** (0.5-0.65): Shortens by 30%
- **Low complexity** (<0.35): Extends by 15% (allows smoother blends)

### Technical Specifications

- **Audio Quality**: Up to 96kHz/32-bit audio processing
- **Loudness Standards**: ITU-R BS.1770-4 compliant LUFS normalization
- **Video Resolutions**: Support for HD, Full HD, and custom resolutions
- **Performance**: Optimized for real-time processing with streaming chunk processing
- **Memory Efficient**: Handles 8+ hour mixes within memory limits

## Project Status

**Current Phase**: Phase 1 & 2 Complete - Production Ready

### AutoMix Planner (Phase 1) ✅
- [x] Project initialization
- [x] Audio analysis engine (librosa-based)
- [x] Compatibility analyzer (BPM, key, energy, spectral)
- [x] Sequencing algorithms (greedy, 2-opt)
- [x] Transition classifier (adaptive durations)
- [x] Mix plan generator
- [x] CLI interface
- [x] Analysis caching system

### AutoMix Renderer (Phase 2) ✅
- [x] Core rendering engine
- [x] Audio processing pipeline (fixed track sequencing)
- [x] Video generation pipeline
- [x] SVG visualization (lane-based layout)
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
