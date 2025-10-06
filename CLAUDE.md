# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Common Commands

### Development Commands
```bash
# Run all tests
uv run pytest

# Run single test file
uv run pytest tests/unit/test_render_job.py

# Run specific test
uv run pytest tests/unit/test_render_job.py::TestRenderJob::test_creation

# Run with coverage
uv run pytest --cov=src/automix --cov-report=html

# Linting
uv run ruff check .

# Type checking
uv run mypy src/

# Install dependencies
uv pip install -e .
uv pip install -e ".[dev]"
```

### Using the CLI Tools
```bash
# Plan a mix (planner module - in development)
automix-plan /path/to/music/folder -o mixplan.json

# Render a mix (renderer module - defaults to audio only, MP3 format)
automix-render mixplan.json --output-dir ./output

# Generate SVG visualization of mix timeline (shows tracks in lanes with start times)
automix-render mixplan.json --visualize

# Render both audio and video with visualization
automix-render mixplan.json --both --visualize --output-dir ./output

# Audio with specific format
automix-render mixplan.json --format wav --sample-rate 48000

# Video only with custom settings
automix-render mixplan.json --video --resolution 1920x1080 --fps 30
```

## Architecture Overview

### Two-Module System
AutoMix is split into two independent modules:

1. **automix-planner** (Phase 1 - in development): Analyzes audio files and generates mix plans
   - Audio analysis (tempo, key, energy, beat grids)
   - Compatibility scoring between tracks
   - Sequencing algorithms (greedy algorithm)
   - Transition classification
   - Outputs: Mix plan JSON

2. **automix-renderer** (Phase 2 - complete): Executes mix plans to create final output
   - Audio processing with crossfades and loudness normalization
   - Video generation with visualizations
   - Metadata generation (CUE sheets, tracklists, timestamps)
   - Outputs: Audio files, video files, metadata files

### Key Design Pattern: Mix Plan as Contract
The **MixPlan JSON** (defined in `src/automix/models/mixplan.py`) is the interface contract between planner and renderer. It contains:
- Metadata (version, duration, track count)
- Track definitions (file paths, analysis data)
- Sequence (ordering with timestamps)
- Transitions (crossfade parameters)

This separation allows the planner and renderer to evolve independently as long as the JSON schema is maintained.

### Directory Structure
```
src/automix/
├── analysis/       # Audio analysis (planner)
├── sequencing/     # Track sequencing algorithms (planner)
├── transitions/    # Transition classification (planner)
├── render/         # Rendering engine (renderer)
│   ├── engine.py   # Orchestrates rendering phases
│   ├── audio.py    # Audio processing
│   ├── video.py    # Video generation
│   ├── metadata.py # Metadata generation
│   └── progress.py # Progress tracking
├── models/         # Shared data models
│   ├── mixplan.py  # Mix plan (contract)
│   ├── track.py    # Track definition
│   ├── transition.py # Transition definition
│   ├── render.py   # RenderJob
│   ├── output.py   # Output configurations
│   └── enums.py    # Enumerations
├── cli/            # CLI interfaces
│   ├── plan.py     # automix-plan command
│   └── render.py   # automix-render command
└── schemas/        # JSON schema validation
```

### Rendering Pipeline (Sequential)
The RenderEngine (`src/automix/render/engine.py`) processes in strict sequential order:

1. **Validation Phase**: Mix plan validation, output config validation, disk space check
2. **Audio Processing**: Load tracks → Apply crossfades/transitions → Master processing → Export
3. **Video Processing**: Generate visualizations → Process backgrounds → Compose → Export
4. **Metadata Generation**: CUE sheets, tracklists, chapter markers, timestamps

Each phase must complete before the next begins. Audio data from phase 2 feeds into video visualization in phase 3.

## Constitutional Principles

This project follows strict principles defined in `.specify/memory/constitution.md`:

### Test-Driven Development (MANDATORY)
- Write tests first, before implementation
- Follow Red-Green-Refactor cycle strictly
- No exceptions to TDD discipline
- Contract tests verify all API boundaries
- Integration tests cover full workflows

### Library-First, CLI-First
- Every feature starts as a standalone library
- Every library exposes CLI interface
- CLIs use JSON for machine consumption, human-readable for debugging
- Output of one CLI can pipe to another

### Error Handling
All exceptions inherit from `AutoMixError` (see `src/automix/exceptions.py`):
- `ValidationError`: Input/config validation failures
- `AudioProcessingError`: Audio processing failures
- `VideoProcessingError`: Video processing failures
- `MetadataError`: Metadata generation failures
- `SystemError`: System-level issues (disk, memory)

Each error includes:
- Human-readable message
- Standardized error code (e.g., "VALIDATION_001")
- Context dict with suggested actions

### Semantic Versioning
- MAJOR: Breaking changes to mix plan schema or APIs
- MINOR: New features, backward-compatible
- PATCH: Bug fixes

## Code Style

- **Type hints required**: All function signatures must have type hints
- **Docstrings required**: All public functions and classes
- **Line length**: 100 characters (configured in pyproject.toml)
- **Python version**: 3.11+
- **Strict mypy**: `strict = true` in pyproject.toml

## Testing Structure

```
tests/
├── contract/       # API/schema contract tests
├── integration/    # End-to-end workflow tests
├── unit/          # Component unit tests
└── utils/         # Test utilities
```

Test organization:
- Contract tests validate schemas and CLI interfaces
- Integration tests cover full rendering pipelines
- Unit tests cover individual components in isolation

## Important Files

- `src/automix/models/mixplan.py`: Mix plan contract and validation
- `src/automix/render/engine.py`: Core rendering orchestration
- `src/automix/schemas/mixplan_schema.json`: JSON schema for mix plans
- `.specify/memory/constitution.md`: Project development principles
