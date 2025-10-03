# AutoMix

![AutoMix Logo](resources/automix_logo.png)

Intelligent automatic music mixing - analyze audio files, determine optimal sequencing, and generate seamless DJ mixes.

## Overview

AutoMix is a Python library for intelligent automatic music mixing. It analyzes audio files, determines optimal song ordering, and generates detailed mix plans that can be rendered into seamless audio/video mixes.

## Architecture

The system consists of two main modules:

1. **automix-planner** - Analysis and mix plan generation
2. **automix-renderer** - Mix plan execution and audio/video rendering (planned)

## Installation

```bash
# Install with uv
uv pip install -e .

# Install with dev dependencies
uv pip install -e ".[dev]"
```

## Quick Start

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

## Project Status

**Current Phase**: Phase 1 - MVP Development

- [x] Project initialization
- [ ] Audio analysis engine
- [ ] Compatibility analyzer
- [ ] Sequencing algorithms
- [ ] Transition classifier
- [ ] Mix plan generator
- [ ] CLI interface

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
