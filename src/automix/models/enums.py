"""Enumeration types for the render module.

This module defines all enumeration types used throughout the AutoMix
renderer for consistent type safety and validation.
"""

from enum import Enum


class CaseInsensitiveEnum(Enum):
    """Base enum class that supports case-insensitive value lookup."""

    @classmethod
    def _missing_(cls, value):
        """Handle case-insensitive lookup for string values."""
        if isinstance(value, str):
            for member in cls:
                if member.value.lower() == value.lower():
                    return member
        return None


class RenderStatus(CaseInsensitiveEnum):
    """Enumeration of render job statuses."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class AudioFormat(CaseInsensitiveEnum):
    """Enumeration of supported audio output formats."""
    WAV = "wav"
    MP3 = "mp3"
    FLAC = "flac"
    OGG = "ogg"


class VideoFormat(CaseInsensitiveEnum):
    """Enumeration of supported video output formats."""
    MP4 = "mp4"
    AVI = "avi"
    MOV = "mov"


class VideoQualityProfile(CaseInsensitiveEnum):
    """Enumeration of video quality profiles."""
    HIGH = "high"
    BALANCED = "balanced"
    WEB = "web"


class VisualizationType(CaseInsensitiveEnum):
    """Enumeration of visualization types for video output."""
    WAVEFORM = "waveform"
    SPECTRUM = "spectrum"
    CUSTOM = "custom"


class BackgroundType(CaseInsensitiveEnum):
    """Enumeration of background types for video output."""
    VIDEO = "video"
    IMAGE = "image"
    IMAGE_SEQUENCE = "image_sequence"
    VIDEO_DIRECTORY = "video_directory"


class LoopBehavior(CaseInsensitiveEnum):
    """Enumeration of loop behaviors for video backgrounds."""
    LOOP = "loop"
    FREEZE = "freeze"
    FADE = "fade"


class ScalingMode(CaseInsensitiveEnum):
    """Enumeration of scaling modes for video backgrounds."""
    FIT = "fit"
    FILL = "fill"
    STRETCH = "stretch"


class TimestampFormat(CaseInsensitiveEnum):
    """Enumeration of timestamp file formats."""
    TEXT = "text"
    MARKDOWN = "markdown"


class VideoCodec(CaseInsensitiveEnum):
    """Enumeration of video codecs."""
    H264 = "h264"
    H265 = "h265"
    VP9 = "vp9"


# Import RenderPhase from render.progress to avoid circular imports
# This will be defined in the render.progress module
class RenderPhase(CaseInsensitiveEnum):
    """Enumeration of rendering phases."""
    VALIDATION = "validation"
    AUDIO_PROCESSING = "audio_processing"
    VIDEO_PROCESSING = "video_processing"
    METADATA_GENERATION = "metadata_generation"
    COMPLETED = "completed"
