# Feature Specification: AutoMix Planner Module & CLI

**Feature Branch**: `001-automix-planner-module`
**Created**: 2025-10-03
**Status**: Draft
**Input**: User description: "AutoMix Planner Module & CLI"

## User Scenarios & Testing

### Primary User Story

A DJ or music producer has a folder of audio files (songs) they want to mix together into a seamless DJ set. They run the planner which analyzes each song's musical characteristics (tempo, key, energy), determines the optimal playback order, classifies what type of transition to use between each pair of songs, and outputs a detailed mix plan file that specifies exactly how to render the final mix.

### Acceptance Scenarios

1. **Given** a folder containing 5 audio files (MP3/WAV/FLAC), **When** the user runs `automix-plan /path/to/folder -o mixplan.json`, **Then** the system analyzes all 5 files, determines an optimal sequence, generates transitions between each pair, and outputs a valid JSON mix plan file.

2. **Given** a mix plan has been generated, **When** the user inspects the JSON file, **Then** they can see each song's detected BPM, key, energy level, the chosen sequence order, and the transition type/parameters for each song pair.

3. **Given** the user wants to start with a specific song, **When** they run `automix-plan /path/to/folder --start-song "intro.mp3" -o mixplan.json`, **Then** the generated sequence begins with that song and sequences the remaining tracks optimally from that starting point.

4. **Given** songs with very different tempos and keys, **When** the planner calculates compatibility, **Then** incompatible pairs receive low compatibility scores and are assigned appropriate transition types (e.g., SHARP_CUT for large energy jumps).

5. **Given** the user specifies an energy trajectory preference, **When** they run `automix-plan /path/to/folder --energy-curve build -o mixplan.json`, **Then** the sequence builds energy progressively from lower to higher energy tracks.

6. **Given** the user wants only analysis without sequencing, **When** they run `automix-plan /path/to/folder --analyze-only -o tracks.json`, **Then** the system outputs only the audio analysis results for each track without generating a sequence or transitions.

7. **Given** previously analyzed tracks, **When** the user re-runs the planner with `--cache` enabled, **Then** the system reuses cached analysis results for unchanged files, significantly reducing processing time.

### Edge Cases

- What happens when the system cannot detect BPM or key for a track? → System should warn the user, allow manual override via configuration, or skip the track with clear error messaging.
- How does the system handle very short tracks (under 30 seconds)? → Analyze the entire track as both start and end segment since there's insufficient audio for separate segment analysis.
- What if all songs are highly incompatible (no good matches)? → System should either lower the compatibility threshold automatically, use more forgiving transition types (SHARP_CUT), or warn the user that manual curation may be needed.
- How does the system handle file format incompatibilities or corrupted files? → Clear error messages specifying which file failed and why, continue processing other files if possible.
- What if the folder contains thousands of audio files? → System should process files in parallel where possible and provide progress updates; consider memory constraints and streaming approaches.
- How does the system handle audio files with missing or incorrect metadata? → Extract metadata from audio analysis rather than relying on file tags; warn if metadata is absent.

## Requirements

### Functional Requirements

- **FR-001**: System MUST analyze audio files to extract global features (duration, BPM, key, mode, genre, loudness, energy)
- **FR-002**: System MUST analyze the first 30 seconds and last 30 seconds of each track separately to extract segment-specific features (BPM, key, energy, spectral characteristics, beat positions)
- **FR-003**: System MUST calculate compatibility scores between all song pairs based on BPM, key, energy, and spectral compatibility
- **FR-004**: System MUST generate an optimal song sequence using configurable algorithms (greedy, graph-based, or energy curve optimization)
- **FR-005**: System MUST classify transition types for each song pair (GRADUAL_BLEND, BEATMATCH_MIX, ENERGY_TRANSITION, SHARP_CUT) based on compatibility scores and musical characteristics
- **FR-006**: System MUST generate a detailed mix plan in JSON format containing track metadata, analysis results, sequence order, and transition specifications with timing and parameters
- **FR-007**: System MUST validate that all referenced audio files exist and are readable before generating the mix plan
- **FR-008**: System MUST provide a CLI program `automix-plan` that accepts audio file paths or folder paths and outputs a mix plan JSON file
- **FR-009**: CLI MUST support options for starting song selection, energy curve preference (build/wave/plateau/wind_down), minimum compatibility threshold, and algorithm selection
- **FR-010**: CLI MUST support an `--analyze-only` mode that outputs only audio analysis without sequencing
- **FR-011**: System MUST support caching of analysis results keyed by file hash to speed up re-planning
- **FR-012**: System MUST provide verbose logging mode showing detailed analysis values, compatibility scores, and sequencing decisions
- **FR-013**: System MUST handle audio files in common formats (MP3, WAV, FLAC, OGG) with automatic format detection
- **FR-014**: System MUST generate beat grids with precise timing for both start and end segments of each track
- **FR-015**: System MUST normalize feature values to 0-1 scale for compatibility calculations while storing raw values for reference
- **FR-016**: System MUST include transition timing (start time, duration) and parameters (crossfade curve, beat alignment, EQ settings, volume automation) in the mix plan
- **FR-017**: System MUST validate the generated mix plan schema before outputting to ensure renderer compatibility
- **FR-018**: System MUST support target duration constraints where the mix aims for a specific total length
- **FR-019**: CLI MUST output errors to stderr and results/progress to stdout following CLI-first principles
- **FR-020**: System MUST provide progress updates during analysis and sequencing for user feedback

### Key Entities

- **Track**: Represents a single audio file with global metadata (title, artist, duration, file path) and analyzed musical features (BPM, key, energy, loudness)
- **AudioAnalysis**: Contains both global analysis and segment analysis (start/end) for a track, including spectral features, beat grids, and normalized comparison values
- **CompatibilityMatrix**: N×N matrix storing compatibility scores between all track pairs, broken down by BPM compatibility, key compatibility, energy compatibility, and spectral compatibility
- **Sequence**: Ordered list of tracks with positioning information (cue in/out points, start times, target loudness levels)
- **Transition**: Specification of how two tracks blend together, including transition type classification, compatibility scores, timing parameters, and processing parameters (crossfade curves, EQ transitions, volume automation points)
- **MixPlan**: Complete specification document containing metadata (version, creation time, total duration, track count), all tracks with their analysis, the sequence order, and all transitions with full parameters

---

## Review & Acceptance Checklist

### Content Quality
- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

### Requirement Completeness
- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

---

## Execution Status

- [x] User description parsed
- [x] Key concepts extracted
- [x] Ambiguities marked
- [x] User scenarios defined
- [x] Requirements generated
- [x] Entities identified
- [x] Review checklist passed

---
