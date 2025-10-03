# Research: AutoMix Planner Module & CLI

**Date**: 2025-10-03
**Feature**: AutoMix Planner Module & CLI

## Overview

This document captures research decisions for implementing the AutoMix Planner. Since all technical context items were specified (no NEEDS CLARIFICATION markers), this research focuses on best practices and implementation patterns for the chosen technologies.

---

## 1. Audio Analysis with librosa

**Decision**: Use librosa as primary audio analysis library

**Rationale**:
- Industry-standard Python library for music information retrieval (MIR)
- Comprehensive feature extraction: tempo, beat tracking, spectral features, key estimation
- Well-documented with extensive examples
- Active maintenance and large community
- Works with numpy/scipy ecosystem (already dependencies)

**Best Practices**:
- Use `librosa.load()` with `sr=None` to preserve original sample rate, resample only when needed
- For beat tracking: `librosa.beat.beat_track()` provides both tempo and beat frames
- For spectral features: `librosa.feature.*` family (spectral_centroid, spectral_rolloff, zero_crossing_rate, rms)
- Key estimation requires harmonic-percussive source separation: `librosa.effects.hpss()`
- Process audio in chunks for memory efficiency with large files

**Alternatives Considered**:
- **essentia**: More accurate for some features (key detection) but complex installation, C++ dependencies
- **madmom**: Excellent beat tracking but heavier dependency, less Python-friendly API
- **aubio**: Fast but less comprehensive feature set

**Implementation Notes**:
- Segment analysis (first/last 30s): `y[start_sample:end_sample]` slicing before analysis
- Normalize audio before analysis: `librosa.util.normalize(y)`
- Store sample rate with analysis results for beat grid timing accuracy

---

## 2. Key Detection Strategy

**Decision**: Use librosa + chromagram analysis with key template matching

**Rationale**:
- Pure Python solution maintains simple dependency chain
- Chromagram (pitch class profile) is standard for key detection
- Template matching against major/minor key profiles is well-established MIR technique
- Acceptable accuracy (70-80%) for DJ mixing use case

**Best Practices**:
- Extract chromagram: `librosa.feature.chroma_cqt()` (constant-Q transform for better pitch resolution)
- Correlate with Krumhansl-Schmuckler key profiles
- Return confidence scores to detect ambiguous keys
- For ambiguous cases: prefer relative major/minor as fallback

**Alternatives Considered**:
- **essentia KeyExtractor**: More accurate (80-85%) but adds complex dependency
- **ML-based approaches**: Overkill for MVP, violates YAGNI principle
- **Manual override file**: Complement automatic detection (future enhancement)

---

## 3. Compatibility Scoring Algorithm

**Decision**: Weighted linear combination of individual compatibility metrics

**Rationale**:
- Simple, interpretable, and testable
- Weights can be tuned based on user feedback
- Each metric (BPM, key, energy, spectral) normalized to 0-1 scale
- Overall score = weighted average allows easy threshold tuning

**Metric Scoring Functions**:

**BPM Compatibility**:
```
perfect_match (Δ=0): 1.0
within_3_bpm: 0.9
within_5_bpm: 0.7
halftime/doubletime (ratio=0.5 or 2.0): 0.8
beyond_10_bpm: max(0.3, 1.0 - |Δ|/20)
```

**Key Compatibility** (using circle of fifths):
```
same_key: 1.0
perfect_fifth (+7 semitones): 0.9
relative_major/minor (+3/-3 semitones): 0.85
adjacent_on_circle (+/-1 position): 0.7
compatible (Camelot wheel): 0.6-0.8
incompatible: 0.3-0.5
```

**Energy Compatibility**:
```
small_delta (<0.1): 0.9 (gradual)
medium_delta (0.1-0.3): 0.7 (smooth transition)
large_delta (0.3-0.5): 0.5 (energy shift)
very_large (>0.5): 0.3 (sharp cut)
```

**Spectral Compatibility**:
```
Use cosine similarity between spectral centroid vectors
Range: 0.0 (orthogonal) to 1.0 (identical)
```

**Default Weights**:
- BPM: 0.4 (most important for beatmatching)
- Key: 0.3 (harmonic compatibility)
- Energy: 0.2 (flow/pacing)
- Spectral: 0.1 (timbral similarity)

---

## 4. Greedy Sequencing Algorithm (MVP)

**Decision**: Best-first greedy algorithm with configurable starting point

**Rationale**:
- O(n²) time complexity acceptable for n<1000 tracks
- Simple to implement and test
- Produces good results for most cases (validated in DJ mixing literature)
- Easy to understand and debug

**Algorithm**:
```python
1. Start with user-specified track or highest-energy track
2. Mark current track as used
3. For each unused track:
   - Calculate compatibility with current track's end segment
4. Select track with highest compatibility score (above threshold)
5. If no track above threshold: select best available or stop
6. Repeat from step 2 until all tracks used
```

**Alternatives Considered**:
- **Graph-based (Dijkstra/A*)**: Better global optimization but Phase 2 enhancement
- **Genetic algorithms**: Overkill, non-deterministic, harder to test
- **Random with local optimization**: Less predictable results

---

## 5. Transition Classification Rules

**Decision**: Rule-based classifier using compatibility scores and thresholds

**Rationale**:
- Deterministic and testable
- Easy to understand and tune
- No training data required
- Matches constitution simplicity principle

**Classification Logic** (from spec):
```python
if bpm_compat > 0.7 and key_compat > 0.7 and energy_delta < 0.15:
    → GRADUAL_BLEND (8-16 beats crossfade)
elif bpm_compat > 0.7 and energy_delta < 0.3:
    → BEATMATCH_MIX (4-8 beats crossfade)
elif energy_delta > 0.5 or (bpm_compat < 0.5 and key_compat < 0.5):
    → SHARP_CUT (0-1 beat)
else:
    → ENERGY_TRANSITION (2-4 beats)
```

**Transition Parameters**:
- Crossfade duration in beats (precise timing using beat grids)
- Crossfade curve: equal_power (default), linear, or exponential
- Beat alignment offset (align bar/phrase boundaries)
- EQ transition parameters (frequency sweep for spectral blending)
- Volume automation points (fade in/out curves)

---

## 6. Mix Plan JSON Schema

**Decision**: JSON Schema v7 with strict validation

**Rationale**:
- JSON is human-readable, version-controllable, and language-agnostic
- JSON Schema enables contract testing and renderer compatibility
- Widely supported validation libraries (jsonschema Python package)
- Easy to inspect and manually edit if needed

**Schema Structure** (high-level):
```json
{
  "metadata": {
    "version": "1.0.0",
    "created_at": "ISO8601",
    "total_duration": float,
    "num_tracks": int
  },
  "tracks": [
    {
      "id": "track_001",
      "file_path": string,
      "analysis": { /* global + segment features */ }
    }
  ],
  "sequence": [
    {
      "position": int,
      "track_id": string,
      "start_time": float,
      "cue_in": float,
      "cue_out": float
    }
  ],
  "transitions": [
    {
      "from_track": string,
      "to_track": string,
      "type": enum,
      "compatibility_scores": { /*...*/ },
      "parameters": { /*...*/ }
    }
  ]
}
```

**Validation Strategy**:
- Schema file: `src/automix/schemas/mixplan_schema.json`
- Validate on write (FR-017)
- Version field enables migration/compatibility checks
- Contract tests validate schema compliance

---

## 7. Caching Strategy

**Decision**: File-based JSON cache with SHA-256 file hashing

**Rationale**:
- Simple implementation (no database setup)
- Cross-platform compatible
- Human-readable cache entries for debugging
- SHA-256 detects file changes reliably

**Cache Structure**:
```
~/.automix/cache/
└── <file_hash>.json  # Analysis results
```

**Cache Invalidation**:
- Hash file contents (not modification time) for change detection
- Optional `--no-cache` flag to force re-analysis
- Cache cleanup command (future enhancement)

**Alternatives Considered**:
- **SQLite**: More complex, overkill for key-value storage (Phase 2 if needed)
- **Pickle**: Not human-readable, Python-specific
- **msgpack**: Binary format, harder to debug

---

## 8. CLI Design Patterns

**Decision**: argparse for CLI, logging module for output

**Rationale**:
- argparse is stdlib, well-documented, sufficient for our needs
- logging module provides structured output (levels, formatting, multiple handlers)
- Separation of concerns: CLI (user interface) → Library (business logic)

**CLI Structure**:
```python
def main():
    args = parse_args()
    setup_logging(args.verbose)

    # Load files
    # Create Analyzer, Sequencer, Classifier
    # Generate MixPlan
    # Write JSON to stdout or file
    # Exit with status code
```

**Output Protocol** (constitutional requirement):
- Results → stdout (JSON or human-readable)
- Progress → stderr (or suppress if not --verbose)
- Errors → stderr with exit code != 0

**Alternatives Considered**:
- **click**: Nicer API but external dependency (YAGNI for MVP)
- **typer**: Modern but adds dependency
- **Custom parser**: Reinventing wheel, harder to test

---

## 9. Error Handling Strategy

**Decision**: Explicit exception hierarchy + graceful degradation

**Rationale**:
- Clear error messages aid debugging (observability principle)
- Graceful degradation: continue processing when possible
- Log warnings for non-fatal issues, errors for failures

**Exception Hierarchy**:
```python
AutoMixError (base)
├── AudioAnalysisError
│   ├── FileNotFoundError
│   ├── UnsupportedFormatError
│   └── BPMDetectionError
├── SequencingError
│   └── NoCompatibleTracksError
└── ValidationError
    └── SchemaValidationError
```

**Edge Case Handling** (from spec):
- Cannot detect BPM: Warn, allow manual override, or skip with clear message
- Short tracks (<30s): Analyze entire track as both start/end
- No compatible tracks: Lower threshold or warn user
- Corrupted files: Skip, log error, continue with other files
- Missing metadata: Extract from analysis, warn if absent

---

## 10. Testing Strategy

**Decision**: Three-tier testing per constitution

**Rationale**:
- Matches constitutional testing hierarchy
- Contract tests ensure renderer compatibility (critical)
- Integration tests validate full workflows
- Unit tests verify algorithm correctness

**Test Organization**:

**Contract Tests** (`tests/contract/`):
- `test_mixplan_schema.py`: JSON schema validation
- `test_track_schema.py`: Track entity schema
- `test_transition_schema.py`: Transition parameters schema

**Integration Tests** (`tests/integration/`):
- `test_full_workflow.py`: Folder → analysis → sequence → JSON
- `test_analyze_only.py`: --analyze-only flag
- `test_caching.py`: Cache hit/miss, invalidation
- `test_cli.py`: CLI argument parsing, exit codes, output format

**Unit Tests** (`tests/unit/`):
- Audio analysis functions (BPM, key, energy, spectral)
- Compatibility scoring functions
- Greedy sequencing algorithm
- Transition classification rules
- Data model methods

**Test Data**:
- Small synthetic audio files (silence, sine waves) for fast tests
- Pre-generated analysis fixtures (JSON) for sequencing tests
- Schema fixtures for validation tests

---

## 11. Performance Considerations

**Decision**: Lazy loading + parallel analysis (Phase 2)

**Rationale**:
- MVP: Sequential analysis acceptable for <100 tracks
- Phase 2: multiprocessing for analysis parallelization
- Stream audio processing prevents memory issues with large files

**Performance Targets** (from Technical Context):
- <5s analysis per 3-min track (librosa benchmarks: 2-3s on modern CPU)
- <10s total for 10-track sequencing with caching (dominated by I/O)

**Optimization Opportunities** (future):
- Parallel track analysis with `multiprocessing.Pool`
- Cached beat grid reuse for segment analysis
- NumPy vectorization for compatibility matrix computation
- Consider numba JIT for tight loops (measure first)

---

## Summary of Decisions

| Area | Decision | Phase |
|------|----------|-------|
| Audio Analysis | librosa + chromagram key detection | MVP |
| Sequencing | Greedy best-first algorithm | MVP |
| Transition Classification | Rule-based thresholds | MVP |
| Mix Plan Format | JSON + JSON Schema validation | MVP |
| Caching | File-based with SHA-256 hashing | MVP |
| CLI Framework | argparse + logging | MVP |
| Testing | Contract + Integration + Unit (pytest) | MVP |
| Error Handling | Exception hierarchy + graceful degradation | MVP |
| Performance | Sequential (parallel in Phase 2) | MVP |
| Key Detection | librosa (essentia in Phase 2 if needed) | MVP |

All decisions align with constitutional principles:
- ✅ Library-first (automix package)
- ✅ CLI-first (automix-plan CLI)
- ✅ TDD (contract tests first)
- ✅ Observability (logging, verbose mode)
- ✅ Simplicity (no premature optimization, defer complex features)
- ✅ Semantic versioning (schema version field)

---

**Status**: ✅ Research complete, no NEEDS CLARIFICATION remain
