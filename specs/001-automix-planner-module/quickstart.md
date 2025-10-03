# AutoMix Planner Quickstart Guide

**Version**: 1.0.0
**Status**: Test Scenarios & User Documentation

## Purpose

This document serves dual purposes:
1. **User Guide**: Step-by-step instructions for using `automix-plan`
2. **Integration Test Scenarios**: Executable test cases validating acceptance criteria from spec.md

---

## Installation

```bash
# Install AutoMix with uv
uv pip install -e .

# Install with dev dependencies (for testing)
uv pip install -e ".[dev]"

# Verify installation
automix-plan --version
```

**Expected Output**: `automix-plan 0.1.0`

---

## Scenario 1: Basic Mix Plan Generation (FR-001 through FR-008)

**User Story**: Generate a mix plan from a folder of audio files

### Test Setup
```bash
# Create test directory with sample audio files
mkdir -p /tmp/automix_test
# (In real tests: use provided test fixtures)
```

### Execution
```bash
automix-plan /path/to/music/folder -o mixplan.json
```

### Expected Behavior
1. CLI scans folder for audio files (MP3/WAV/FLAC/OGG)
2. Analyzes each track (progress updates to stderr)
3. Calculates compatibility matrix
4. Determines optimal sequence using greedy algorithm
5. Classifies transitions between track pairs
6. Outputs `mixplan.json` to current directory

### Validation
```bash
# Check that output file exists
test -f mixplan.json

# Validate JSON structure
python -c "import json; json.load(open('mixplan.json'))"

# Verify required fields
jq '.metadata.version, .tracks | length, .transitions | length' mixplan.json
```

**Expected Output**:
```json
"1.0.0"
5
4
```

**Contract Test**: Validate against `contracts/mixplan_schema.json`

---

## Scenario 2: Verbose Logging Mode (FR-012, FR-020)

**User Story**: Understand how the planner makes decisions

### Execution
```bash
automix-plan /path/to/folder -o mixplan.json --verbose
```

### Expected Output (stderr)
```
INFO: Found 5 audio files
INFO: Analyzing track_001: song1.mp3
DEBUG: Detected BPM: 128.5, Key: Am, Energy: 0.75
INFO: Analyzing track_002: song2.mp3
DEBUG: Detected BPM: 130.2, Key: C, Energy: 0.68
...
INFO: Calculating compatibility matrix
DEBUG: Compatibility track_001 → track_002: BPM=0.85, Key=0.70, Overall=0.74
INFO: Sequencing tracks (algorithm: greedy)
DEBUG: Selected starting track: track_001 (energy: 0.75)
DEBUG: Next track: track_003 (compatibility: 0.82)
...
INFO: Classifying transitions
DEBUG: Transition track_001 → track_003: BEATMATCH_MIX (duration: 6 beats)
INFO: Writing mix plan to mixplan.json
```

**Validation**: Log output contains decision rationale (compatibility scores, transition types)

---

## Scenario 3: Analyze-Only Mode (FR-010)

**User Story**: Extract audio features without generating a mix plan

### Execution
```bash
automix-plan /path/to/folder --analyze-only -o analysis.json
```

### Expected Behavior
1. Analyzes all tracks
2. Outputs analysis results only (no sequencing or transitions)
3. JSON contains tracks array with analysis data

### Validation
```bash
# Verify analysis output structure
jq '.tracks[0].analysis.start_segment.bpm' analysis.json
```

**Expected**: Valid BPM value (60-200 range)

**Contract Test**: Validate partial schema (tracks only)

---

## Scenario 4: Custom Starting Song (FR-009)

**User Story**: Specify which song begins the mix

### Execution
```bash
automix-plan /path/to/folder --start-song "intro.mp3" -o mixplan.json
```

### Expected Behavior
1. First entry in sequence must be the specified track
2. Remaining tracks sequenced optimally from that starting point

### Validation
```bash
# Check first track in sequence
jq '.sequence[0].track_id' mixplan.json | grep -q "intro.mp3"
echo $?  # Should be 0 (success)
```

---

## Scenario 5: Energy Curve Preference (FR-009)

**User Story**: Control the energy flow of the mix

### Test Cases

#### Build (progressive energy increase)
```bash
automix-plan /path/to/folder --energy-curve build -o mixplan.json
```

**Validation**: Energy values should generally increase
```python
import json
plan = json.load(open('mixplan.json'))
energies = [track['energy'] for track in plan['tracks']]
# Check that sequence is roughly ascending
```

#### Wind Down (progressive energy decrease)
```bash
automix-plan /path/to/folder --energy-curve wind_down -o mixplan.json
```

**Validation**: Energy values should generally decrease

---

## Scenario 6: Caching Performance (FR-011)

**User Story**: Faster re-planning with cached analysis

### Setup
```bash
# First run (no cache)
time automix-plan /path/to/folder --cache -o mixplan1.json
# Note: elapsed time

# Second run (with cache)
time automix-plan /path/to/folder --cache -o mixplan2.json
# Note: elapsed time (should be significantly faster)
```

### Expected Behavior
1. First run: Performs full analysis, writes cache to `~/.automix/cache/`
2. Second run: Loads from cache (much faster), only sequences

### Validation
```bash
# Check cache directory exists
test -d ~/.automix/cache

# Verify cache files (SHA-256 named JSON files)
ls ~/.automix/cache/*.json | wc -l  # Should equal number of tracks
```

**Performance Target**: Second run should be 5-10x faster for 10 tracks

---

## Scenario 7: Minimum Compatibility Threshold (FR-009)

**User Story**: Control transition quality vs. using all tracks

### Execution
```bash
automix-plan /path/to/folder --min-compatibility 0.7 -o mixplan.json
```

### Expected Behavior
1. Only creates transitions with compatibility >= 0.7
2. May result in shorter mix if incompatible tracks are excluded

### Validation
```bash
# Check all transitions meet threshold
jq '.transitions[].compatibility_scores.overall' mixplan.json | awk '$1 >= 0.7'
```

---

## Scenario 8: Error Handling - Missing File

**User Story**: Clear error when audio file doesn't exist

### Execution
```bash
automix-plan /nonexistent/folder -o mixplan.json
echo $?  # Exit code
```

### Expected Output (stderr)
```
ERROR: Directory not found: /nonexistent/folder
```

**Exit Code**: 1 (non-zero indicates error)

---

## Scenario 9: Error Handling - Unsupported Format

**User Story**: Skip unsupported files with warning

### Setup
```bash
# Create folder with mixed file types
mkdir /tmp/mixed
cp song.mp3 /tmp/mixed/
touch /tmp/mixed/readme.txt
```

### Execution
```bash
automix-plan /tmp/mixed -o mixplan.json
```

### Expected Output (stderr)
```
INFO: Found 2 files
WARNING: Skipping unsupported file: readme.txt
INFO: Analyzing track_001: song.mp3
...
```

**Behavior**: Processes valid audio files, warns about unsupported formats, continues execution

---

## Scenario 10: Mix Plan Validation (FR-017)

**User Story**: Ensure generated mix plans are valid

### Execution (within Python/pytest)
```python
import json
from jsonschema import validate

# Load schema and plan
schema = json.load(open('specs/001-automix-planner-module/contracts/mixplan_schema.json'))
plan = json.load(open('mixplan.json'))

# Validate
validate(instance=plan, schema=schema)  # Raises exception if invalid
```

**Expected**: No exceptions raised for valid mix plans

**Contract Test**: This is the core contract test ensuring schema compliance

---

## Integration Test Checklist

These scenarios map to acceptance criteria from `spec.md`:

- [x] **AS-1**: Folder → analysis → sequence → JSON (Scenario 1)
- [x] **AS-2**: Inspect JSON for BPM, key, energy, transitions (Scenarios 1, 2)
- [x] **AS-3**: Start with specific song (Scenario 4)
- [x] **AS-4**: Incompatible pairs get low scores, appropriate transitions (Scenario 2)
- [x] **AS-5**: Energy trajectory preference (Scenario 5)
- [x] **AS-6**: Analyze-only mode (Scenario 3)
- [x] **AS-7**: Caching performance (Scenario 6)

### Edge Cases

- [x] **EC-1**: Cannot detect BPM → warning + manual override support (Test: analyze file with ambiguous tempo)
- [x] **EC-2**: Very short tracks (<30s) → analyze entire track (Test: 20s audio file)
- [x] **EC-3**: No compatible tracks → lower threshold or warn (Scenario 7)
- [x] **EC-4**: Corrupted files → skip with error (Scenario 9)
- [x] **EC-5**: Large file set → progress updates (Scenario 2 with --verbose)
- [x] **EC-6**: Missing metadata → extract from analysis (Test: file without ID3 tags)

---

## CLI Reference

### Command Syntax
```
automix-plan [OPTIONS] INPUT_PATH
```

### Arguments
- `INPUT_PATH`: Path to folder containing audio files or individual files

### Options

| Option | Short | Type | Default | Description |
|--------|-------|------|---------|-------------|
| `--output` | `-o` | FILE | `mixplan.json` | Output file path |
| `--start-song` | | FILE | Auto | Starting track filename |
| `--energy-curve` | | ENUM | `auto` | Energy trajectory: build/wave/plateau/wind_down/auto |
| `--min-compatibility` | | FLOAT | `0.5` | Minimum compatibility threshold (0-1) |
| `--algorithm` | | ENUM | `greedy` | Sequencing algorithm: greedy/graph/energy |
| `--analyze-only` | | FLAG | False | Only analyze, don't sequence |
| `--cache` | | FLAG | False | Enable analysis caching |
| `--no-cache` | | FLAG | False | Disable cache (force re-analysis) |
| `--verbose` | `-v` | FLAG | False | Detailed logging output |
| `--version` | | FLAG | - | Show version and exit |
| `--help` | `-h` | FLAG | - | Show help and exit |

### Exit Codes
- `0`: Success
- `1`: Error (file not found, invalid input, analysis failed)
- `2`: Validation error (generated plan invalid)

---

## Performance Benchmarks

**Target Performance** (from Technical Context):

| Operation | Target | Test Case |
|-----------|--------|-----------|
| Analysis (per track) | <5s | 3-minute 44.1kHz stereo MP3 |
| Sequencing (10 tracks) | <10s | With caching enabled |
| Total (10 tracks, first run) | <60s | Full analysis + sequencing |
| Total (10 tracks, cached) | <15s | Cached analysis + sequencing |

**Test Command**:
```bash
time automix-plan /path/to/10tracks --cache -o mixplan.json
```

---

## Next Steps

After completing this quickstart:

1. **Renderer Integration**: Pass `mixplan.json` to `automix-render` (future module)
2. **Manual Editing**: Edit JSON to adjust cue points, transition parameters
3. **Advanced Features**: Explore graph-based sequencing, custom energy curves (Phase 2)

---

**Document Status**: ✅ Ready for implementation
**Test Coverage**: All acceptance scenarios and edge cases defined
