# Data Model: AutoMix Renderer Module

## Core Entities

### RenderJob
**Purpose**: Represents a complete rendering operation from mix plan to output files

**Fields**:
- `mix_plan`: MixPlan - The input mix plan JSON (shared with planner module)
- `output_config`: OutputConfig - Rendering configuration and file paths
- `progress`: ProgressTracker - Current rendering state and completion status
- `created_at`: datetime - When the render job was initiated
- `completed_at`: datetime | None - When rendering completed (None if in progress)
- `status`: RenderStatus - Current job status (pending, processing, completed, failed)

**Validation Rules**:
- mix_plan must be valid according to shared MixPlan schema
- output_config paths must be writable
- status transitions: pending → processing → (completed | failed)

**State Transitions**:
```
pending → processing (when rendering starts)
processing → completed (successful render)
processing → failed (error during render)
```

### OutputConfig
**Purpose**: Configuration for output files and quality settings

**Fields**:
- `audio_output`: AudioOutputConfig | None - Audio rendering settings
- `video_output`: VideoOutputConfig | None - Video rendering settings  
- `metadata_output`: MetadataOutputConfig - Metadata file settings
- `output_directory`: Path - Base directory for all output files
- `base_filename`: str - Base name for output files (without extension)

**Validation Rules**:
- At least one of audio_output or video_output must be specified
- output_directory must exist and be writable
- base_filename must be valid for target filesystem

### AudioOutputConfig
**Purpose**: Audio-specific rendering configuration

**Fields**:
- `format`: AudioFormat - Output format (WAV, MP3, FLAC, OGG)
- `sample_rate`: int - Target sample rate (44100, 48000, 96000)
- `bit_depth`: int - Bit depth for uncompressed formats (16, 24, 32)
- `bitrate`: int | None - Bitrate for compressed formats (128k, 320k)
- `loudness_target`: float - Target LUFS for normalization (-14.0, -16.0, -23.0)
- `apply_limiter`: bool - Whether to apply master limiter
- `limiter_threshold`: float - Limiter threshold in dB (-0.3, -1.0)

**Validation Rules**:
- sample_rate must be supported (22050, 44100, 48000, 88200, 96000)
- bit_depth only applies to uncompressed formats
- bitrate only applies to compressed formats
- loudness_target must be negative value (typical range: -12 to -30 LUFS)

### VideoOutputConfig
**Purpose**: Video-specific rendering configuration

**Fields**:
- `format`: VideoFormat - Output format (MP4, AVI, MOV)
- `resolution`: Resolution - Video dimensions (1920x1080, 1280x720, etc.)
- `fps`: int - Frames per second (24, 30, 60)
- `quality_profile`: VideoQualityProfile - Compression settings (high, balanced, web)
- `visualization_type`: VisualizationType - Waveform, spectrum, or custom
- `background`: VideoBackground | None - Background video or images
- `codec`: VideoCodec - Video codec (H264, H265, VP9)

**Validation Rules**:
- resolution dimensions must be even numbers (codec requirement)
- fps must be supported by target format
- background files must exist and be readable if specified

### VideoBackground
**Purpose**: Background content for video rendering

**Fields**:
- `type`: BackgroundType - VIDEO, IMAGE, IMAGE_SEQUENCE
- `source_path`: Path - Path to video file or image directory
- `loop_behavior`: LoopBehavior - How to handle content shorter than mix
- `scaling`: ScalingMode - How to fit background to output resolution

**Validation Rules**:
- source_path must exist and contain valid media files
- For IMAGE_SEQUENCE: directory must contain numbered image files
- Video backgrounds must be readable by video processing library

### MetadataOutputConfig
**Purpose**: Configuration for metadata file generation

**Fields**:
- `generate_cuesheet`: bool - Generate .cue file
- `generate_tracklist`: bool - Generate track listing text file
- `generate_chapters`: bool - Generate chapter markers
- `generate_timestamps`: bool - Generate timestamp file
- `timestamp_format`: TimestampFormat - TEXT or MARKDOWN
- `include_transitions`: bool - Include transition info in timestamps

**Validation Rules**:
- At least one metadata type must be enabled
- timestamp_format only relevant if generate_timestamps is True

### ProgressTracker
**Purpose**: Real-time progress reporting and status tracking

**Fields**:
- `current_phase`: RenderPhase - Current processing phase
- `phase_progress`: float - Progress within current phase (0.0 to 1.0)
- `overall_progress`: float - Overall completion percentage (0.0 to 1.0)
- `estimated_completion`: datetime | None - Estimated completion time
- `current_track`: str | None - Currently processing track name
- `messages`: List[ProgressMessage] - Status messages and warnings

**State Transitions**:
```
VALIDATION → AUDIO_PROCESSING → VIDEO_PROCESSING → METADATA_GENERATION → COMPLETED
```

### ProgressMessage
**Purpose**: Individual progress update or status message

**Fields**:
- `timestamp`: datetime - When message was generated
- `level`: LogLevel - INFO, WARNING, ERROR
- `message`: str - Human-readable message
- `context`: Dict[str, Any] - Additional structured data

### AudioProcessor
**Purpose**: Core audio processing engine

**Fields**:
- `chunk_size`: int - Audio processing chunk size in samples
- `crossfade_cache`: Dict[str, np.ndarray] - Cached crossfade segments
- `current_position`: float - Current playback position in seconds
- `sample_rate`: int - Working sample rate for processing

**Methods** (for validation):
- `load_track(file_path)` → AudioTrack
- `apply_crossfade(track_a, track_b, transition)` → np.ndarray
- `normalize_loudness(audio, target_lufs)` → np.ndarray

### VideoProcessor
**Purpose**: Video generation and composition engine

**Fields**:
- `frame_rate`: int - Target video frame rate
- `resolution`: Resolution - Video output dimensions
- `background_cache`: Dict[str, Any] - Cached background content
- `visualization_renderer`: VisualizationRenderer - Waveform/spectrum generator

**Methods** (for validation):
- `generate_visualization(audio_data, vis_type)` → VideoFrame
- `composite_background(frame, background)` → VideoFrame
- `render_frame_sequence(audio_chunk, timestamp)` → List[VideoFrame]

## Enumerations

### RenderStatus
- PENDING: Job created but not started
- PROCESSING: Currently rendering
- COMPLETED: Successfully finished
- FAILED: Error occurred during processing

### RenderPhase
- VALIDATION: Validating input files and configuration
- AUDIO_PROCESSING: Processing audio tracks and transitions
- VIDEO_PROCESSING: Generating video content
- METADATA_GENERATION: Creating metadata files
- COMPLETED: All processing finished

### AudioFormat
- WAV: Uncompressed PCM audio
- MP3: MPEG-1 Audio Layer III
- FLAC: Free Lossless Audio Codec
- OGG: Ogg Vorbis compressed audio

### VideoFormat
- MP4: MPEG-4 container
- AVI: Audio Video Interleave
- MOV: QuickTime movie format

### VideoQualityProfile
- HIGH: Minimal compression, large files
- BALANCED: Moderate compression, medium files
- WEB: High compression, small files for web distribution

### VisualizationType
- WAVEFORM: Traditional waveform display
- SPECTRUM: Frequency spectrum visualization
- CUSTOM: User-provided visualization logic

### BackgroundType
- VIDEO: Single video file to loop
- IMAGE: Static image background
- IMAGE_SEQUENCE: Sequence of images to animate

### LoopBehavior
- SEAMLESS: Loop from beginning when content ends
- FREEZE: Hold last frame/image when content ends
- FADE: Fade out and restart when content ends

### ScalingMode
- FIT: Scale to fit within resolution, maintain aspect ratio
- FILL: Scale to fill resolution, may crop content
- STRETCH: Stretch to exact resolution, may distort

### TimestampFormat
- TEXT: Plain text format with timestamps
- MARKDOWN: Markdown formatted with headers and links

## Relationships

### RenderJob → OutputConfig (1:1)
Each render job has exactly one output configuration

### RenderJob → ProgressTracker (1:1)  
Each render job has exactly one progress tracker

### OutputConfig → AudioOutputConfig (1:0..1)
Output config may have audio settings

### OutputConfig → VideoOutputConfig (1:0..1)
Output config may have video settings

### VideoOutputConfig → VideoBackground (1:0..1)
Video config may have background content

### ProgressTracker → ProgressMessage (1:many)
Progress tracker contains multiple status messages

## Validation Rules Summary

### Cross-Entity Validation
- If VideoOutputConfig specifies background, VideoBackground must be valid
- Audio and video output sample rates should match for synchronization
- Total estimated output file size should not exceed available disk space
- Mix plan track files must be accessible before starting render job

### Business Rules
- Sequential rendering: audio processing must complete before video processing
- Progress updates must be emitted at least every 10 seconds during processing
- Failed renders must preserve partial output for debugging
- Metadata files are generated after successful audio/video rendering
