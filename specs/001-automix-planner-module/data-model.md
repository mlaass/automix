# Data Model: AutoMix Planner Module & CLI

**Date**: 2025-10-03
**Feature**: AutoMix Planner Module & CLI

## Overview

This document defines the core data entities for the AutoMix Planner, their fields, relationships, validation rules, and state transitions. These entities map directly to the Key Entities specified in the feature specification.

---

## Entity 1: Track

**Purpose**: Represents a single audio file with metadata and analyzed musical features.

### Fields

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `id` | string | Yes | Unique identifier (e.g., "track_001") | Pattern: `^track_\d{3}$` |
| `file_path` | string | Yes | Absolute path to audio file | Must be valid file path, file must exist |
| `title` | string | No | Song title (from metadata or filename) | Max 200 chars |
| `artist` | string | No | Artist name (from metadata) | Max 200 chars |
| `duration` | float | Yes | Track duration in seconds | > 0, typically 30-600 |
| `bpm` | float | Yes | Detected tempo (beats per minute) | 60-200 (typical range) |
| `key` | string | Yes | Musical key (e.g., "Am", "C#", "Gmaj") | Valid key notation |
| `mode` | string | Yes | Major or minor | Enum: ["major", "minor"] |
| `energy` | float | Yes | Overall energy level | 0.0-1.0 (normalized) |
| `loudness_lufs` | float | Yes | Integrated loudness in LUFS | Typically -30 to 0 |

### Relationships
- Has one `AudioAnalysis` (composition)
- Referenced by `Sequence` entries
- Referenced by `Transition` entries

### Validation Rules
- `file_path` must point to readable audio file in supported format (MP3/WAV/FLAC/OGG)
- `duration` must match actual audio file duration (within 0.1s tolerance)
- `bpm` detection confidence should be logged; manual override supported if confidence < 0.5
- `key` and `mode` should have confidence scores; if ambiguous, log warning

---

## Entity 2: AudioAnalysis

**Purpose**: Contains detailed analysis results for a track, including both global and segment-specific features.

### Fields

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `track_id` | string | Yes | Reference to Track | Must exist in Track collection |
| `global_features` | object | Yes | Whole-track analysis | See GlobalFeatures schema |
| `start_segment` | object | Yes | First 30s analysis | See SegmentFeatures schema |
| `end_segment` | object | Yes | Last 30s analysis | See SegmentFeatures schema |

### GlobalFeatures Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `bpm` | float | Yes | Median BPM across track |
| `key` | string | Yes | Dominant key |
| `mode` | string | Yes | Major/minor |
| `energy` | float | Yes | Mean energy (0-1) |
| `loudness_lufs` | float | Yes | Integrated loudness |
| `spectral_centroid_mean` | float | Yes | Mean brightness |

### SegmentFeatures Schema

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `bpm` | float | Yes | Segment-specific tempo | 60-200 |
| `key` | string | Yes | Segment-specific key | Valid key notation |
| `energy` | float | Yes | Segment energy | 0.0-1.0 |
| `spectral_centroid` | float | Yes | Brightness (Hz) | > 0 |
| `spectral_rolloff` | float | Yes | Spectral rolloff (Hz) | > 0 |
| `zero_crossing_rate` | float | Yes | ZCR (0-1) | 0.0-1.0 |
| `rms_energy` | float | Yes | RMS amplitude | > 0 |
| `beat_grid` | array[float] | Yes | Beat positions (seconds) | Sorted ascending, > 0 |

### Validation Rules
- `start_segment.beat_grid` timestamps must be within first 30s
- `end_segment.beat_grid` timestamps must be within last 30s
- Spectral features must be positive values
- Energy values normalized to 0-1 range

### Relationships
- Belongs to one `Track` (composition)
- Used by `CompatibilityMatrix` for scoring

---

## Entity 3: CompatibilityMatrix

**Purpose**: Stores compatibility scores between all track pairs.

### Fields

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `matrix` | array[array[CompatibilityScore]] | Yes | N×N matrix of scores | Square matrix, N = num tracks |

### CompatibilityScore Schema

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `from_track_id` | string | Yes | Source track | Must exist |
| `to_track_id` | string | Yes | Destination track | Must exist |
| `bpm_score` | float | Yes | BPM compatibility | 0.0-1.0 |
| `key_score` | float | Yes | Key compatibility | 0.0-1.0 |
| `energy_score` | float | Yes | Energy compatibility | 0.0-1.0 |
| `spectral_score` | float | Yes | Spectral compatibility | 0.0-1.0 |
| `overall_score` | float | Yes | Weighted average | 0.0-1.0 |

### Validation Rules
- All individual scores must be in [0.0, 1.0] range
- `overall_score` must equal weighted sum of individual scores (validate weights sum to 1.0)
- Diagonal elements (same track) should be excluded or marked invalid

### Relationships
- References multiple `Track` entities
- Used by `Sequencer` to determine optimal ordering

---

## Entity 4: Sequence

**Purpose**: Ordered list of tracks with positioning and timing information.

### Fields

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `entries` | array[SequenceEntry] | Yes | Ordered track list | Length ≥ 1 |

### SequenceEntry Schema

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `position` | int | Yes | Zero-based index | 0 to N-1 |
| `track_id` | string | Yes | Track reference | Must exist |
| `start_time` | float | Yes | Mix timeline position (s) | ≥ 0, increasing |
| `cue_in` | float | Yes | Track start point (s) | 0 ≤ cue_in < duration |
| `cue_out` | float | Yes | Track end point (s) | cue_in < cue_out ≤ duration |
| `target_loudness` | float | Yes | Normalization target (LUFS) | Typically -14.0 |

### Validation Rules
- `position` values must be sequential (0, 1, 2, ...)
- Each `track_id` must appear exactly once (no duplicates)
- `start_time` must be non-decreasing (allowing overlaps for transitions)
- `cue_out - cue_in` must be > 0 (non-zero playback duration)
- `start_time[i+1]` should be ≤ `start_time[i] + (cue_out[i] - cue_in[i])` to allow transitions

### State Transitions
1. **Empty** → **Building**: Add first track
2. **Building** → **Building**: Add subsequent tracks
3. **Building** → **Complete**: All tracks added, validated

### Relationships
- References multiple `Track` entities (in order)
- Used by `MixPlan` to define playback sequence
- Used by `Transition` to determine adjacent track pairs

---

## Entity 5: Transition

**Purpose**: Specification of how two adjacent tracks blend together.

### Fields

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `from_track` | string | Yes | Source track ID | Must exist |
| `to_track` | string | Yes | Destination track ID | Must exist, different from source |
| `type` | string | Yes | Transition classification | Enum: [GRADUAL_BLEND, BEATMATCH_MIX, ENERGY_TRANSITION, SHARP_CUT] |
| `compatibility_scores` | object | Yes | Scores used for classification | See CompatibilityScore |
| `start_time` | float | Yes | Transition start (mix timeline) | ≥ 0 |
| `duration` | float | Yes | Transition length (seconds) | ≥ 0 |
| `parameters` | object | Yes | Transition-specific params | See TransitionParameters |

### TransitionParameters Schema

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `crossfade_curve` | string | Yes | Fade curve type | Enum: [equal_power, linear, exponential] |
| `beat_align` | boolean | Yes | Use beat grid alignment | true/false |
| `from_beat_offset` | float | No | Offset in beats (source track) | Integer or half-integer |
| `to_beat_offset` | float | No | Offset in beats (dest track) | Integer or half-integer |
| `eq_transition` | object | No | EQ sweep parameters | See EQTransition |
| `volume_automation` | array[object] | Yes | Volume curve points | See VolumePoint |

### EQTransition Schema (optional)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `from_highpass` | object | No | HPF sweep on source |
| `to_lowpass` | object | No | LPF sweep on destination |

Each filter object:
- `start`: frequency in Hz
- `end`: frequency in Hz
- `curve`: "linear" or "exponential"

### VolumePoint Schema

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `time` | float | Yes | Time offset within transition (s) | 0 ≤ time ≤ duration |
| `from_level` | float | Yes | Source track volume | 0.0-1.0 |
| `to_level` | float | Yes | Destination track volume | 0.0-1.0 |

### Validation Rules
- `from_track` and `to_track` must be adjacent in `Sequence`
- `duration` must fit within track overlap (validate against sequence timing)
- `crossfade_curve` default: "equal_power"
- `volume_automation` must have at least 2 points (start and end)
- Volume levels must sum to ≤ 1.0 at each point (no clipping)
- If `beat_align` is true, `from_beat_offset` and `to_beat_offset` must be provided

### Classification Rules (from research.md)
```
if bpm_compat > 0.7 and key_compat > 0.7 and energy_delta < 0.15:
    type = GRADUAL_BLEND, duration = 8-16 beats
elif bpm_compat > 0.7 and energy_delta < 0.3:
    type = BEATMATCH_MIX, duration = 4-8 beats
elif energy_delta > 0.5 or (bpm_compat < 0.5 and key_compat < 0.5):
    type = SHARP_CUT, duration = 0-1 beat
else:
    type = ENERGY_TRANSITION, duration = 2-4 beats
```

### Relationships
- References two `Track` entities
- Used by `MixPlan` to define transitions list

---

## Entity 6: MixPlan

**Purpose**: Complete specification document containing all information needed to render the final mix.

### Fields

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `metadata` | object | Yes | Plan metadata | See Metadata schema |
| `tracks` | array[Track] | Yes | All tracks in mix | Length ≥ 1 |
| `sequence` | object | Yes | Track ordering | See Sequence |
| `transitions` | array[Transition] | Yes | Transition specs | Length = num_tracks - 1 |

### Metadata Schema

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `version` | string | Yes | Schema version | Semver format (e.g., "1.0.0") |
| `created_at` | string | Yes | Creation timestamp | ISO 8601 format |
| `total_duration` | float | Yes | Mix duration (seconds) | > 0 |
| `num_tracks` | int | Yes | Track count | ≥ 1, match tracks array length |
| `analysis_settings` | object | No | Analysis parameters | See AnalysisSettings |

### AnalysisSettings Schema

| Field | Type | Description |
|-------|------|-------------|
| `segment_duration` | int | Segment analysis length (seconds) |
| `min_compatibility` | float | Minimum compatibility threshold |
| `algorithm` | string | Sequencing algorithm used |
| `energy_curve` | string | Energy trajectory preference |

### Validation Rules
- `metadata.version` must match current schema version for contract tests
- `metadata.created_at` must be valid ISO 8601 timestamp
- `metadata.num_tracks` must equal `len(tracks)`
- `len(transitions)` must equal `num_tracks - 1`
- All track IDs in `sequence` must exist in `tracks` array
- All track IDs in `transitions` must exist in `tracks` array
- `total_duration` should equal last sequence entry's `start_time + (cue_out - cue_in)`
- No duplicate track IDs in `tracks` array

### State Transitions
1. **Empty** → **Building**: Add metadata
2. **Building** → **Building**: Add tracks, sequence, transitions
3. **Building** → **Validating**: Run schema validation
4. **Validating** → **Complete**: Validation passed
5. **Validating** → **Invalid**: Validation failed (errors reported)

### Relationships
- Contains multiple `Track` entities (composition)
- Contains one `Sequence` (composition)
- Contains multiple `Transition` entities (composition)
- Entire structure validated against JSON Schema (FR-017)

---

## JSON Schema Contract

All entities will be validated against a JSON Schema file:
- Location: `src/automix/schemas/mixplan_schema.json`
- Version: 1.0.0 (matches constitution semver requirement)
- Validation library: `jsonschema` (Python)

Contract tests will ensure:
- Schema validates valid mix plans
- Schema rejects invalid mix plans (missing fields, wrong types, constraint violations)
- Backward compatibility for schema changes (MAJOR version bump if breaking)

---

## Summary

| Entity | Purpose | Key Validation | Relationships |
|--------|---------|----------------|---------------|
| Track | Audio file metadata + features | File exists, valid BPM/key | Has AudioAnalysis |
| AudioAnalysis | Detailed feature extraction | Normalized values, beat grids | Belongs to Track |
| CompatibilityMatrix | Pair-wise compatibility | Scores in [0,1], valid weights | References Tracks |
| Sequence | Ordered playback list | No duplicates, valid timing | References Tracks |
| Transition | Blend specification | Adjacent tracks, valid params | References 2 Tracks |
| MixPlan | Complete mix specification | Schema compliance, consistency | Contains all above |

All entities support JSON serialization for the mix plan output format.
