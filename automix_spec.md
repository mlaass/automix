# AutoMix System Specification v1.0

## Overview
AutoMix is a Python library for intelligent automatic music mixing. It analyzes audio files, determines optimal song ordering, and generates detailed mix plans that can be rendered into seamless audio/video mixes.

## Architecture

The system consists of two main modules:

1. **automix-planner** - Analysis and mix plan generation
2. **automix-renderer** - Mix plan execution and audio/video rendering

---

## Module 1: AutoMix Planner

### Purpose
Analyze audio files, determine optimal sequencing, and generate a JSON mix plan.

### Components

#### 1.1 Audio Analysis Engine

**Input:** Audio file path  
**Output:** Audio feature object

**Features to Extract:**

- **Global Features:**
  - Duration
  - Overall BPM (median/dominant tempo)
  - Overall key and mode (major/minor)
  - Genre classification (optional)
  - Overall loudness (LUFS)
  - Overall energy level (0-1 scale)

- **Segment Features (first 30s and last 30s separately):**
  - BPM (may differ from global for songs with tempo changes)
  - Key and mode
  - Energy level
  - Spectral centroid (brightness)
  - Spectral rolloff
  - Zero crossing rate
  - RMS energy
  - Beat positions (precise timing grid)
  - Dominant frequency ranges
  - Dynamic range
  - Presence of vocals vs instrumental

**Analysis Strategy:**
- Use librosa for tempo, beat tracking, spectral features
- Use essentia for key detection and advanced features
- Store both raw values and normalized (0-1) values for comparison

#### 1.2 Compatibility Analyzer

**Purpose:** Calculate compatibility scores between song endings and beginnings

**Compatibility Metrics:**

1. **BPM Compatibility (0-1 score)**
   - Perfect match: 1.0
   - Within 3 BPM: 0.9
   - Within 5 BPM: 0.7
   - Halftime/doubletime relationships: 0.8
   - Beyond 10 BPM difference: decreasing score

2. **Key Compatibility (0-1 score)**
   - Same key: 1.0
   - Perfect fifth: 0.9
   - Relative minor/major: 0.85
   - Adjacent keys (circle of fifths): 0.7
   - Compatible keys (Camelot wheel): 0.6-0.8
   - Incompatible keys: 0.3-0.5

3. **Energy Compatibility (0-1 score)**
   - Calculate energy delta between song_A.end and song_B.start
   - Small delta (< 0.1): high compatibility for gradual transition
   - Large delta (> 0.4): suggests sharp transition or poor match

4. **Spectral Compatibility (0-1 score)**
   - Compare frequency distributions
   - Similar spectral content = smoother blending potential

**Output:** Compatibility matrix (N×N for N songs)

#### 1.3 Sequencing Engine

**Purpose:** Determine optimal song order

**Algorithm Options:**

1. **Greedy Best-First**
   - Start with highest energy or user-specified song
   - Select next song with best compatibility score
   - Avoid already-used songs
   - Fast, good results for most cases

2. **Graph-Based Optimization**
   - Model songs as nodes, compatibility as weighted edges
   - Find path that maximizes total compatibility
   - Can use shortest path algorithms (Dijkstra) with inverted weights
   - Better global optimization

3. **Energy Curve Optimization**
   - Consider overall mix energy trajectory
   - Allow gradual builds and drops
   - Penalize random energy jumps
   - Create natural "journey" through the set

**Configurable Parameters:**
- Starting song preference
- Energy trajectory preference (build up, wind down, wave pattern)
- Minimum compatibility threshold
- Diversity vs flow balance (avoid too similar songs in sequence)

#### 1.4 Transition Classifier

**Purpose:** Determine transition type for each song pair

**Transition Classes:**

1. **GRADUAL_BLEND**
   - Long crossfade (8-16 beats)
   - Similar energy levels (delta < 0.15)
   - Good key compatibility (> 0.7)
   - Overlapping frequency content
   - Both songs beat-matched

2. **BEATMATCH_MIX**
   - Medium crossfade (4-8 beats)
   - BPM compatible (score > 0.7)
   - Energy delta < 0.3
   - Moderate key compatibility
   - Precise beat alignment

3. **ENERGY_TRANSITION**
   - Short crossfade (2-4 beats)
   - Significant energy change (delta 0.3-0.5)
   - Can handle key incompatibility
   - Uses EQ transition (cut/boost frequencies)
   - Maintains rhythm continuity

4. **SHARP_CUT**
   - Very short/no crossfade (0-1 beat)
   - Large energy jump (delta > 0.5)
   - Poor compatibility scores
   - Used for dramatic effect
   - On beat boundary or phrase boundary

**Decision Logic:**
```
if bpm_compat > 0.7 and key_compat > 0.7 and energy_delta < 0.15:
    → GRADUAL_BLEND
elif bpm_compat > 0.7 and energy_delta < 0.3:
    → BEATMATCH_MIX
elif energy_delta > 0.5 or (bpm_compat < 0.5 and key_compat < 0.5):
    → SHARP_CUT
else:
    → ENERGY_TRANSITION
```

#### 1.5 Mix Plan Generator

**Purpose:** Create detailed JSON specification for rendering

**Mix Plan Schema:**

```json
{
  "metadata": {
    "version": "1.0",
    "created_at": "ISO8601 timestamp",
    "total_duration": "seconds",
    "num_tracks": 5,
    "analysis_settings": {
      "segment_duration": 30
    }
  },
  "tracks": [
    {
      "id": "track_001",
      "file_path": "/path/to/song1.mp3",
      "title": "Song Title",
      "artist": "Artist Name",
      "duration": 245.5,
      "bpm": 128.0,
      "key": "Am",
      "energy": 0.75,
      "loudness_lufs": -8.5,
      "analysis": {
        "start_segment": {
          "bpm": 128.0,
          "key": "Am",
          "energy": 0.65,
          "spectral_centroid": 2500.0,
          "beat_grid": [0.0, 0.468, 0.937, ...]
        },
        "end_segment": {
          "bpm": 128.0,
          "key": "Am", 
          "energy": 0.80,
          "spectral_centroid": 2800.0,
          "beat_grid": [215.0, 215.468, 215.937, ...]
        }
      }
    }
  ],
  "sequence": [
    {
      "position": 0,
      "track_id": "track_001",
      "start_time": 0.0,
      "cue_in": 0.0,
      "cue_out": 245.5,
      "target_loudness": -14.0
    },
    {
      "position": 1,
      "track_id": "track_003",
      "start_time": 229.5,
      "cue_in": 8.0,
      "cue_out": 198.3,
      "target_loudness": -14.0
    }
  ],
  "transitions": [
    {
      "from_track": "track_001",
      "to_track": "track_003",
      "type": "BEATMATCH_MIX",
      "compatibility_scores": {
        "bpm": 0.85,
        "key": 0.75,
        "energy": 0.70,
        "spectral": 0.65,
        "overall": 0.74
      },
      "start_time": 229.5,
      "duration": 16.0,
      "parameters": {
        "crossfade_curve": "equal_power",
        "beat_align": true,
        "from_beat_offset": -16.0,
        "to_beat_offset": 8.0,
        "eq_transition": {
          "from_highpass": {"start": 0, "end": 200, "curve": "linear"},
          "to_lowpass": {"start": 8000, "end": 20000, "curve": "linear"}
        },
        "volume_automation": [
          {"time": 0.0, "from_level": 1.0, "to_level": 0.0},
          {"time": 8.0, "from_level": 0.5, "to_level": 0.5},
          {"time": 16.0, "from_level": 0.0, "to_level": 1.0}
        ]
      }
    }
  ]
}
```

### CLI Program: automix-plan

**Usage:**
```bash
# Basic usage
automix-plan /path/to/music/folder -o mixplan.json

# With options
automix-plan /path/to/music/folder \
  --output mixplan.json \
  --start-song "intro.mp3" \
  --energy-curve build \
  --min-compatibility 0.6 \
  --algorithm graph
  
# Analyze specific files
automix-plan song1.mp3 song2.mp3 song3.mp3 -o mixplan.json
```

**Options:**
- `--output, -o`: Output JSON file path (default: mixplan.json)
- `--start-song`: Specify starting track
- `--energy-curve`: build|wave|plateau|wind_down (default: auto)
- `--min-compatibility`: Minimum compatibility threshold (default: 0.5)
- `--algorithm`: greedy|graph|energy (default: greedy)
- `--target-duration`: Target mix duration in minutes
- `--analyze-only`: Only perform analysis, no sequencing
- `--verbose, -v`: Detailed output
- `--cache`: Cache analysis results for faster re-planning

---

## Module 2: AutoMix Renderer

### Purpose
Execute mix plan and render final audio or video output.

### Components

#### 2.1 Audio Loader
- Load audio files from mix plan
- Handle various formats (MP3, WAV, FLAC, etc.)
- Convert to common sample rate and bit depth
- Pre-load and buffer as needed

#### 2.2 Processing Engine

**Per-Track Processing:**

1. **Loudness Normalization**
   - Normalize to target LUFS from mix plan
   - Preserve dynamic range
   - Use pyloudnorm

2. **Beat Grid Alignment**
   - Use beat positions from analysis
   - Ensure precise synchronization
   - Sub-sample accuracy

**Transition Processing:**

1. **Volume Automation**
   - Apply volume curves from mix plan
   - Smooth automation (no clicks)
   - Support multiple curve types (linear, exponential, S-curve)

2. **EQ Transition**
   - High-pass/low-pass sweeps
   - Gradual frequency content shifts
   - Prevent mud during overlaps

3. **Crossfade Application**
   - Equal power, linear, or custom curves
   - Beat-aligned crossfades
   - Respect transition duration

4. **Beat Matching**
   - Align beat grids between tracks
   - Ensure phase coherence
   - No time-stretching (use compatible BPMs only)

#### 2.3 Mix Engine

**Process:**
1. Create timeline from sequence
2. Position tracks according to start_time
3. Apply cue points (in/out)
4. Apply per-track processing
5. Apply transitions with overlap
6. Mix down to stereo master
7. Apply master limiting (optional, -0.3dB ceiling)

#### 2.4 Video Renderer (Optional)

**For visual output:**
- Waveform visualization
- Track titles and transitions
- Energy/frequency spectrum
- Progress indicator
- Album art (if available)

**Output:** MP4 or other video format

#### 2.5 Metadata Handler

- Embed track information in output
- Create cue sheets
- Generate chapter markers
- Export tracklist as text

### CLI Program: automix-render

**Usage:**
```bash
# Render audio
automix-render mixplan.json -o output.wav

# Render with options
automix-render mixplan.json \
  --output mix.mp3 \
  --format mp3 \
  --bitrate 320k \
  --master-limiter \
  --normalize -14
  
# Render video
automix-render mixplan.json \
  --output mix.mp4 \
  --video \
  --video-style waveform \
  --resolution 1920x1080
```

**Options:**
- `--output, -o`: Output file path
- `--format`: wav|mp3|flac|ogg (default: wav)
- `--bitrate`: For compressed formats (default: 320k)
- `--sample-rate`: Output sample rate (default: 44100)
- `--master-limiter`: Apply master limiter
- `--normalize`: Target LUFS for master (default: -14)
- `--video`: Render video output
- `--video-style`: waveform|spectrum|minimal
- `--resolution`: Video resolution (default: 1920x1080)
- `--export-cuesheet`: Generate .cue file
- `--verbose, -v`: Show progress

---

## Library API Design

### Python Library Usage

```python
from automix import Analyzer, Sequencer, TransitionClassifier, MixPlanner
from automix.render import MixRenderer

# Analysis phase
analyzer = Analyzer()
tracks = analyzer.analyze_folder('/path/to/music')

# Sequencing
sequencer = Sequencer(algorithm='graph', energy_curve='build')
sequence = sequencer.optimize(tracks)

# Transition classification
classifier = TransitionClassifier()
transitions = classifier.classify(sequence)

# Generate mix plan
planner = MixPlanner()
mix_plan = planner.create_plan(tracks, sequence, transitions)
mix_plan.save('mixplan.json')

# Rendering
renderer = MixRenderer()
renderer.load_plan('mixplan.json')
renderer.render('output.wav', format='wav')
```

---

## Configuration Files

### .automixrc (User preferences)

```json
{
  "analysis": {
    "segment_duration": 30,
    "cache_enabled": true,
    "cache_path": "~/.automix/cache"
  },
  "sequencing": {
    "default_algorithm": "greedy",
    "min_compatibility": 0.5,
    "energy_curve": "auto"
  },
  "rendering": {
    "target_loudness": -14.0,
    "master_limiter": true,
    "limiter_threshold": -0.3,
    "default_format": "wav"
  }
}
```

---

## File Outputs

### 1. Mix Plan JSON
- Complete specification for rendering
- Human-readable and editable
- Versionable (can be committed to git)

### 2. Analysis Cache
- Stores audio features per file
- Keyed by file hash
- Speeds up re-planning

### 3. Rendered Audio
- Final mixed output
- Various format support

### 4. Metadata Outputs
- Tracklist.txt
- Cuesheet.cue
- JSON metadata

---

## Dependencies

### Core Libraries
- **librosa**: Audio analysis
- **essentia**: Advanced MIR features
- **soundfile**: Audio I/O
- **numpy**: Numerical operations
- **scipy**: Signal processing
- **pyloudnorm**: Loudness normalization

### Optional Libraries
- **madmom**: Advanced beat tracking (if needed)
- **networkx**: Graph-based sequencing
- **scikit-learn**: ML-based features
- **pydub**: Additional audio manipulation
- **moviepy** or **opencv**: Video rendering
- **matplotlib**: Visualizations

---

## Future Enhancements

### Phase 2 Features
- Real-time preview in planner
- Web-based GUI for mix plan editing
- Support for stems/multi-track mixing
- Effect plugins (reverb, delay on transitions)
- Harmonic mixing with key transposition
- Crowd/applause samples between tracks
- Voice-over support
- Learning from user edits (ML-based improvement)

### Advanced Analysis
- Phrase detection and phrase-aligned mixing
- Vocal vs instrumental detection for ducking
- Genre-specific transition rules
- Mood-based sequencing

---

## Testing Strategy

### Unit Tests
- Audio analysis accuracy
- Compatibility scoring
- Sequencing algorithms
- Transition classification logic

### Integration Tests
- End-to-end: folder → mix plan → rendered audio
- Format support
- Error handling

### Quality Tests
- Listening tests for transition quality
- Loudness consistency verification
- Beat alignment accuracy
- No audio artifacts (clicks, pops)

---

## Documentation Requirements

### User Documentation
- Installation guide
- Quick start tutorial
- CLI reference
- API reference
- Mix plan format specification
- Troubleshooting guide

### Developer Documentation
- Architecture overview
- Component APIs
- Adding new transition types
- Contributing guide

---

## License & Distribution

- Open source (MIT or Apache 2.0)
- PyPI distribution
- Docker container option
- Documentation on Read the Docs

---

## Implementation Priorities

### Phase 1 (MVP)
1. Audio analysis engine (basic features)
2. Simple greedy sequencer
3. Basic transition classifier (2-3 transition types)
4. Mix plan JSON generation
5. Basic renderer (crossfades + volume)
6. CLI programs for both modules

### Phase 2 (Enhanced)
1. Advanced analysis (key detection, energy curves)
2. Graph-based sequencing
3. All 4 transition types
4. EQ transitions
5. Beat-perfect alignment
6. Caching system

### Phase 3 (Advanced)
1. Video rendering
2. Web GUI for editing plans
3. ML-based improvements
4. Advanced features from future enhancements

---

## Error Handling & Edge Cases

### Analysis Failures
- **Cannot detect BPM**: Use manual override or skip track
- **Ambiguous key**: Store multiple key candidates, use most compatible
- **Very short tracks** (< 30s): Analyze entire track as both start/end
- **Silence or noise**: Flag track, warn user, allow manual curation

### Sequencing Issues
- **No compatible pairs**: Lower compatibility threshold or use SHARP_CUT
- **Isolated tracks**: Allow disconnected sequences or force connections
- **Circular dependencies**: Prevent in graph algorithm

### Rendering Issues
- **Missing files**: Clear error with track info
- **Format incompatibilities**: Auto-convert or warn
- **Memory constraints**: Stream processing for long mixes
- **Sample rate mismatches**: Resample to common rate

---

## Performance Considerations

### Analysis Optimization
- **Parallel processing**: Analyze multiple tracks concurrently
- **Caching**: Store analysis results, invalidate on file change
- **Lazy loading**: Only analyze segments needed for compatibility
- **Progressive analysis**: Show results as they complete

### Rendering Optimization
- **Streaming**: Process audio in chunks, don't load entire mix into memory
- **Batch processing**: Pre-calculate all transitions before rendering
- **GPU acceleration**: Use for certain DSP operations if available
- **Partial rendering**: Re-render only changed sections

---

## Security Considerations

- **File path validation**: Prevent directory traversal
- **Resource limits**: Cap analysis time, memory usage per track
- **Sanitize inputs**: Clean user-provided metadata
- **Safe deserialization**: Validate JSON structure before loading

---

## Extensibility Points

### Plugin System (Future)
Allow users to add:
- Custom transition types
- Additional analysis features
- Custom sequencing algorithms
- Effect processors
- Visualization styles

### Configuration Profiles
- Genre-specific presets (house, techno, hip-hop)
- Venue-specific settings (club, radio, podcast)
- User-saved templates

---

## Example Workflows

### Workflow 1: Quick DJ Mix
```bash
# Analyze and sequence in one step
automix-plan ~/Music/DJ_Set/ -o mix.json --energy-curve build

# Render immediately
automix-render mix.json -o "Saturday_Night_Mix.mp3" --format mp3
```

### Workflow 2: Curated Mix with Edits
```bash
# Analyze only, manual sequencing
automix-plan ~/Music/Playlist/ --analyze-only -o tracks.json

# Edit tracks.json manually to reorder

# Generate mix plan from edited sequence
automix-plan --from-sequence tracks.json -o final_mix.json

# Render
automix-render final_mix.json -o mix.wav
```

### Workflow 3: Video Mix for YouTube
```bash
# Plan with specific starting song
automix-plan ~/Sets/Summertime/ \
  -o summer_mix.json \
  --start-song "01_intro.mp3" \
  --energy-curve wave

# Render video with waveforms
automix-render summer_mix.json \
  -o "Summer_Vibes_2025.mp4" \
  --video \
  --video-style spectrum \
  --resolution 1920x1080
```

---

## Mix Plan Validation

Before rendering, validate:
- All referenced files exist
- No timing conflicts or overlaps
- Transition durations don't exceed track lengths
- Beat grids are valid
- All required parameters present
- JSON schema compliance

Provide clear error messages for validation failures.

---

## Logging & Debugging

### Log Levels
- **ERROR**: Critical failures
- **WARNING**: Potential issues (low compatibility, missing metadata)
- **INFO**: Progress updates, file processing
- **DEBUG**: Detailed analysis values, algorithm decisions

### Debug Outputs
- Compatibility matrices
- Decision trees for transitions
- Timeline visualization (ASCII art or simple plot)
- Feature extraction results per track

---

## Success Metrics

### Quality Metrics
- User satisfaction surveys
- A/B testing against manual mixes
- Artifact detection (automated testing)
- Beat alignment accuracy measurements

### Performance Metrics
- Analysis time per track
- Rendering time vs mix duration ratio
- Memory usage profiles
- Cache hit rates

---

## Community & Contribution

### Open Issues for Community
- Additional music genres support
- More transition algorithms
- Visualization improvements
- Platform-specific optimizations
- Translation/internationalization

### Contribution Guidelines
- Code style standards
- Test coverage requirements
- Documentation expectations
- Review process