"""AutoMix Renderer Module

This module provides functionality to render mix plans into audio and video files.
It handles audio processing, video generation, metadata creation, and progress tracking.

Key Components:
- RenderEngine: Core orchestration of rendering process
- AudioProcessor: Audio loading, crossfades, normalization, EQ transitions
- VideoProcessor: Video generation, waveform/spectrum visualizations
- MetadataGenerator: Cue sheets, tracklists, timestamps, chapter markers
- ProgressTracker: Real-time progress reporting with 10-second updates

Usage:
    from automix.render import RenderEngine
    from automix.models.output import OutputConfig
    
    engine = RenderEngine()
    result = engine.render(mix_plan_data, output_config)
"""

# Import core classes
from .engine import RenderEngine
from .audio import AudioProcessor
from .video import VideoProcessor
from .metadata import MetadataGenerator
from .progress import ProgressTracker, RenderPhase

# Import exceptions for error handling
from .exceptions import (
    RenderError,
    AudioProcessingError,
    VideoProcessingError,
    ValidationError,
)

__all__ = [
    # Core classes
    "RenderEngine",
    "AudioProcessor", 
    "VideoProcessor",
    "MetadataGenerator",
    "ProgressTracker",
    "RenderPhase",
    # Exceptions
    "RenderError",
    "AudioProcessingError", 
    "VideoProcessingError",
    "ValidationError",
]

__version__ = "1.0.0"
