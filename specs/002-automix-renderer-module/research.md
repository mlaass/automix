# Research: AutoMix Renderer Module

## Audio Processing Libraries

### Decision: librosa + soundfile + scipy
**Rationale**: 
- librosa: Industry standard for music analysis and processing, excellent for beat tracking and spectral analysis
- soundfile: Fast, reliable audio I/O with support for multiple formats (WAV, FLAC, OGG)
- scipy: Robust signal processing functions for filtering, resampling, and mathematical operations
- All three libraries are well-maintained, have extensive documentation, and integrate seamlessly

**Alternatives considered**:
- pydub: Simpler API but slower performance and limited precision for professional audio
- essentia: More advanced MIR features but heavier dependency and steeper learning curve
- Raw FFmpeg bindings: Maximum control but complex implementation and platform dependencies

## Loudness Normalization

### Decision: pyloudnorm
**Rationale**:
- Implements ITU-R BS.1770-4 standard for broadcast loudness measurement
- Provides both integrated and momentary LUFS measurement
- Essential for professional audio output consistency
- Lightweight and focused on single responsibility

**Alternatives considered**:
- Manual implementation: Reinventing the wheel, prone to errors in complex psychoacoustic calculations
- FFmpeg filters: External dependency, harder to integrate with Python processing pipeline

## Video Processing

### Decision: moviepy for basic video, OpenCV for advanced features
**Rationale**:
- moviepy: Pythonic API, good for basic video composition and simple effects
- OpenCV: When needed for advanced image processing, frame manipulation
- Start simple with moviepy, add OpenCV only when complexity demands it (YAGNI principle)

**Alternatives considered**:
- FFmpeg-python: More powerful but complex API, harder error handling
- PIL/Pillow only: Limited video capabilities, would require manual frame sequencing

## Audio Streaming and Memory Management

### Decision: Chunk-based processing with numpy arrays
**Rationale**:
- Process audio in configurable chunks (e.g., 4096 samples) to control memory usage
- Use numpy arrays for efficient numerical operations
- Implement smart caching for frequently accessed segments (crossfade regions)
- Stream processing enables handling of very long mixes without memory exhaustion

**Alternatives considered**:
- Load entire mix into memory: Simple but fails for large mixes, violates performance requirements
- File-based temporary storage: Slower I/O, more complex cleanup, potential disk space issues

## Crossfade Algorithms

### Decision: Equal power crossfading with configurable curves
**Rationale**:
- Equal power maintains perceived loudness during transitions
- Support linear, exponential, and S-curve shapes for different musical contexts
- Mathematically simple, computationally efficient
- Industry standard approach used in professional DAWs

**Alternatives considered**:
- Linear crossfading: Causes perceived volume dip in the middle of transition
- Complex spectral morphing: Computationally expensive, may introduce artifacts

## Beat Alignment Strategy

### Decision: Sample-accurate alignment using beat grid interpolation
**Rationale**:
- Use beat grids from planner analysis for precise timing
- Interpolate between beat positions for sub-sample accuracy
- No time-stretching (maintains audio quality, aligns with constitutional simplicity)
- Validate alignment tolerance and fail gracefully if beats don't align

**Alternatives considered**:
- Time-stretching for perfect alignment: Complex, may introduce audio artifacts
- Quantized alignment only: Less precise, may cause noticeable timing errors

## Progress Reporting

### Decision: Event-based progress system with structured logging
**Rationale**:
- Emit progress events at key processing milestones
- Use structured logging (JSON) for machine consumption
- Human-readable progress for CLI users
- Enables integration with external monitoring systems

**Alternatives considered**:
- Simple percentage completion: Less informative, harder to debug issues
- No progress reporting: Poor user experience for long renders

## Error Handling Strategy

### Decision: Fail-fast with detailed error context
**Rationale**:
- Stop immediately on audio processing errors (aligned with clarified requirements)
- Provide specific error messages with file paths, timestamps, and suggested fixes
- Log full context for debugging (input parameters, processing state)
- Validate inputs early to catch errors before expensive processing

**Alternatives considered**:
- Continue on errors: Unpredictable output quality, harder to debug
- Silent failures: Poor user experience, hidden problems

## CLI Architecture

### Decision: Click framework with subcommand structure
**Rationale**:
- Click provides excellent CLI building blocks with type validation
- Consistent with modern Python CLI best practices
- Easy to test and extend
- Good integration with logging and progress reporting

**Alternatives considered**:
- argparse: More verbose, less feature-rich
- Custom CLI parsing: Reinventing the wheel, more bugs

## Testing Strategy

### Decision: Layered testing with synthetic audio generation
**Rationale**:
- Contract tests: Validate mix plan JSON schema compatibility
- Integration tests: End-to-end rendering with known inputs and expected outputs
- Unit tests: Individual audio processing functions with synthetic test signals
- Use existing AudioTestManager from planner module for consistent test audio

**Alternatives considered**:
- Real audio files only: Licensing issues, large test fixtures, inconsistent results
- Mock-heavy testing: Misses real audio processing bugs, less confidence in output quality

## Performance Optimization

### Decision: Profile-guided optimization with benchmarking
**Rationale**:
- Measure actual performance before optimizing (avoid premature optimization)
- Focus on bottlenecks: file I/O, audio processing, memory allocation
- Use cProfile and memory_profiler for systematic analysis
- Set up continuous benchmarking for performance regression detection

**Alternatives considered**:
- Upfront optimization: Violates YAGNI, may optimize wrong things
- No performance monitoring: Risk of missing performance regressions
