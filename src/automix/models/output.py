"""Output configuration models.

This module defines configuration classes for audio, video, and metadata output
settings used during rendering operations.
"""

import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass

from .enums import (
    AudioFormat, VideoFormat, VideoQualityProfile, VisualizationType,
    BackgroundType, LoopBehavior, ScalingMode, TimestampFormat, VideoCodec
)


@dataclass
class AudioOutputConfig:
    """Configuration for audio output settings."""
    
    format: AudioFormat
    sample_rate: int = 44100
    bit_depth: Optional[int] = None
    bitrate: Optional[int] = None
    loudness_target: float = -14.0
    apply_limiter: bool = True
    limiter_threshold: float = -0.3
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        self._validate_sample_rate()
        self._validate_format_specific_settings()
        self._validate_loudness_settings()
        self._validate_limiter_settings()
    
    def _validate_sample_rate(self) -> None:
        """Validate sample rate is supported."""
        valid_rates = [22050, 44100, 48000, 88200, 96000]
        if self.sample_rate not in valid_rates:
            raise ValueError(f"Unsupported sample rate: {self.sample_rate}. Valid rates: {valid_rates}")
    
    def _validate_format_specific_settings(self) -> None:
        """Validate format-specific settings."""
        if self.format in [AudioFormat.WAV, AudioFormat.FLAC]:
            # Uncompressed formats require bit depth
            if self.bit_depth is None:
                self.bit_depth = 16  # Default
            
            valid_depths = [16, 24, 32]
            if self.bit_depth not in valid_depths:
                raise ValueError(f"Invalid bit depth for {self.format.value}: {self.bit_depth}. Valid: {valid_depths}")
            
            # Bitrate not applicable for uncompressed
            self.bitrate = None
            
        elif self.format in [AudioFormat.MP3, AudioFormat.OGG]:
            # Compressed formats require bitrate
            if self.bitrate is None:
                self.bitrate = 320  # Default
            
            valid_bitrates = list(range(64, 321, 32))  # 64, 96, 128, ..., 320
            if self.bitrate not in valid_bitrates:
                raise ValueError(f"Invalid bitrate for {self.format.value}: {self.bitrate}. Range: 64-320 kbps")
            
            # Bit depth not applicable for compressed
            self.bit_depth = None
    
    def _validate_loudness_settings(self) -> None:
        """Validate loudness normalization settings."""
        if not -30.0 <= self.loudness_target <= -12.0:
            raise ValueError(f"Loudness target must be between -30.0 and -12.0 LUFS, got {self.loudness_target}")
    
    def _validate_limiter_settings(self) -> None:
        """Validate limiter settings."""
        if not -3.0 <= self.limiter_threshold <= 0.0:
            raise ValueError(f"Limiter threshold must be between -3.0 and 0.0 dB, got {self.limiter_threshold}")
    
    def estimate_file_size(self, duration: float) -> int:
        """Estimate output file size in bytes.
        
        Args:
            duration: Audio duration in seconds
            
        Returns:
            Estimated file size in bytes
        """
        if self.format == AudioFormat.WAV:
            # Uncompressed: sample_rate * bit_depth * channels * duration / 8
            bytes_per_sample = self.bit_depth // 8
            channels = 2  # Stereo
            return int(self.sample_rate * bytes_per_sample * channels * duration)
        
        elif self.format == AudioFormat.FLAC:
            # FLAC compression ~50-70% of WAV
            wav_size = self.estimate_file_size(duration) if self.format != AudioFormat.FLAC else 0
            # Recalculate for FLAC
            bytes_per_sample = self.bit_depth // 8
            channels = 2
            uncompressed_size = int(self.sample_rate * bytes_per_sample * channels * duration)
            return int(uncompressed_size * 0.6)  # ~60% compression
        
        elif self.format in [AudioFormat.MP3, AudioFormat.OGG]:
            # Compressed: bitrate * duration / 8
            return int(self.bitrate * 1000 * duration / 8)
        
        return 0
    
    def copy(self, **kwargs) -> 'AudioOutputConfig':
        """Create a copy with modified parameters.
        
        Args:
            **kwargs: Parameters to override
            
        Returns:
            New AudioOutputConfig instance
        """
        params = {
            'format': self.format,
            'sample_rate': self.sample_rate,
            'bit_depth': self.bit_depth,
            'bitrate': self.bitrate,
            'loudness_target': self.loudness_target,
            'apply_limiter': self.apply_limiter,
            'limiter_threshold': self.limiter_threshold
        }
        params.update(kwargs)
        return AudioOutputConfig(**params)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            'format': self.format.value,
            'sample_rate': self.sample_rate,
            'bit_depth': self.bit_depth,
            'bitrate': self.bitrate,
            'loudness_target': self.loudness_target,
            'apply_limiter': self.apply_limiter,
            'limiter_threshold': self.limiter_threshold
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AudioOutputConfig':
        """Deserialize from dictionary."""
        return cls(
            format=AudioFormat(data['format']),
            sample_rate=data['sample_rate'],
            bit_depth=data.get('bit_depth'),
            bitrate=data.get('bitrate'),
            loudness_target=data.get('loudness_target', -14.0),
            apply_limiter=data.get('apply_limiter', True),
            limiter_threshold=data.get('limiter_threshold', -0.3)
        )


@dataclass
class VideoBackground:
    """Configuration for video background settings."""

    type: BackgroundType
    source_path: Path
    loop_behavior: LoopBehavior = LoopBehavior.LOOP
    scaling: ScalingMode = ScalingMode.FIT
    video_cooldown: int = 3  # Number of videos to wait before reusing (for VIDEO_DIRECTORY)

    def __post_init__(self):
        """Validate background configuration."""
        if self.type in [BackgroundType.VIDEO, BackgroundType.IMAGE]:
            if not self.source_path.exists():
                raise ValueError(f"Background source does not exist: {self.source_path}")

        elif self.type == BackgroundType.IMAGE_SEQUENCE:
            if not self.source_path.is_dir():
                raise ValueError(f"Image sequence path must be a directory: {self.source_path}")

        elif self.type == BackgroundType.VIDEO_DIRECTORY:
            if not self.source_path.exists():
                raise ValueError(f"Video directory does not exist: {self.source_path}")
            if not self.source_path.is_dir():
                raise ValueError(f"Video directory path must be a directory: {self.source_path}")
            if self.video_cooldown < 0:
                raise ValueError(f"Video cooldown must be non-negative, got {self.video_cooldown}")


@dataclass
class VideoOutputConfig:
    """Configuration for video output settings."""
    
    format: VideoFormat
    resolution: Dict[str, int] = None
    fps: int = 30
    quality_profile: VideoQualityProfile = VideoQualityProfile.WEB
    visualization_type: VisualizationType = VisualizationType.WAVEFORM
    background: Optional[VideoBackground] = None
    codec: VideoCodec = VideoCodec.H264
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        if self.resolution is None:
            self.resolution = {"width": 1920, "height": 1080}
        
        self._validate_resolution()
        self._validate_fps()
        self._validate_codec_compatibility()
    
    def _validate_resolution(self) -> None:
        """Validate video resolution."""
        width = self.resolution["width"]
        height = self.resolution["height"]
        
        # Most codecs require even dimensions
        if width % 2 != 0 or height % 2 != 0:
            raise ValueError(f"Video resolution must have even dimensions, got {width}x{height}")
        
        # Reasonable bounds
        if width < 320 or height < 240:
            raise ValueError(f"Video resolution too small: {width}x{height}")
        
        if width > 7680 or height > 4320:  # 8K limit
            raise ValueError(f"Video resolution too large: {width}x{height}")
    
    def _validate_fps(self) -> None:
        """Validate frame rate."""
        valid_fps = [24, 25, 30, 50, 60]
        if self.fps not in valid_fps:
            raise ValueError(f"Unsupported frame rate: {self.fps}. Valid rates: {valid_fps}")
    
    def _validate_codec_compatibility(self) -> None:
        """Validate codec compatibility with format."""
        # H264 and H265 work with MP4 and MOV
        if self.codec in [VideoCodec.H264, VideoCodec.H265]:
            if self.format not in [VideoFormat.MP4, VideoFormat.MOV]:
                raise ValueError(f"Codec {self.codec.value} not compatible with format {self.format.value}")
        
        # Set default codec based on format
        if self.format == VideoFormat.MP4 and self.codec == VideoCodec.H264:
            pass  # Default is fine
        elif self.format == VideoFormat.AVI:
            # AVI typically uses older codecs, but we'll allow H264
            pass
    
    def estimate_file_size(self, duration: float) -> int:
        """Estimate output file size in bytes.
        
        Args:
            duration: Video duration in seconds
            
        Returns:
            Estimated file size in bytes
        """
        width = self.resolution["width"]
        height = self.resolution["height"]
        
        # Base bitrate estimation based on resolution and quality
        pixel_count = width * height
        
        if self.quality_profile == VideoQualityProfile.WEB:
            # Lower bitrate for web delivery
            if pixel_count <= 640 * 480:  # SD
                bitrate_kbps = 1000
            elif pixel_count <= 1280 * 720:  # HD
                bitrate_kbps = 2500
            elif pixel_count <= 1920 * 1080:  # Full HD
                bitrate_kbps = 5000
            else:  # 4K+
                bitrate_kbps = 10000
        
        elif self.quality_profile == VideoQualityProfile.BALANCED:
            # Medium bitrate
            if pixel_count <= 640 * 480:
                bitrate_kbps = 2000
            elif pixel_count <= 1280 * 720:
                bitrate_kbps = 5000
            elif pixel_count <= 1920 * 1080:
                bitrate_kbps = 8000
            else:
                bitrate_kbps = 20000
        
        else:  # HIGH quality
            # Higher bitrate for quality
            if pixel_count <= 640 * 480:
                bitrate_kbps = 4000
            elif pixel_count <= 1280 * 720:
                bitrate_kbps = 8000
            elif pixel_count <= 1920 * 1080:
                bitrate_kbps = 15000
            else:
                bitrate_kbps = 40000
        
        # Adjust for frame rate
        if self.fps > 30:
            bitrate_kbps = int(bitrate_kbps * (self.fps / 30))
        
        # Convert to bytes
        return int(bitrate_kbps * 1000 * duration / 8)
    
    def validate(self) -> bool:
        """Validate the complete configuration.
        
        Returns:
            True if valid
            
        Raises:
            ValueError: If configuration is invalid
        """
        self._validate_resolution()
        self._validate_fps()
        self._validate_codec_compatibility()
        
        if self.background:
            # Background validation is handled in VideoBackground.__post_init__
            pass
        
        return True
    
    def copy(self, **kwargs) -> 'VideoOutputConfig':
        """Create a copy with modified parameters."""
        params = {
            'format': self.format,
            'resolution': self.resolution.copy(),
            'fps': self.fps,
            'quality_profile': self.quality_profile,
            'visualization_type': self.visualization_type,
            'background': self.background,
            'codec': self.codec
        }
        params.update(kwargs)
        return VideoOutputConfig(**params)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            'format': self.format.value,
            'resolution': self.resolution,
            'fps': self.fps,
            'quality_profile': self.quality_profile.value,
            'visualization_type': self.visualization_type.value,
            'background': self.background.__dict__ if self.background else None,
            'codec': self.codec.value
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'VideoOutputConfig':
        """Deserialize from dictionary."""
        background = None
        if data.get('background'):
            bg_data = data['background']
            background = VideoBackground(
                type=BackgroundType(bg_data['type']),
                source_path=Path(bg_data['source_path']),
                loop_behavior=LoopBehavior(bg_data.get('loop_behavior', 'seamless')),
                scaling=ScalingMode(bg_data.get('scaling', 'fit')),
                video_cooldown=bg_data.get('video_cooldown', 3)
            )
        
        return cls(
            format=VideoFormat(data['format']),
            resolution=data['resolution'],
            fps=data['fps'],
            quality_profile=VideoQualityProfile(data['quality_profile']),
            visualization_type=VisualizationType(data['visualization_type']),
            background=background,
            codec=VideoCodec(data['codec'])
        )


@dataclass
class MetadataOutputConfig:
    """Configuration for metadata output settings."""
    
    generate_cuesheet: bool = True
    generate_tracklist: bool = True
    generate_chapters: bool = True
    generate_timestamps: bool = True
    timestamp_format: TimestampFormat = TimestampFormat.TEXT
    include_transitions: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            'generate_cuesheet': self.generate_cuesheet,
            'generate_tracklist': self.generate_tracklist,
            'generate_chapters': self.generate_chapters,
            'generate_timestamps': self.generate_timestamps,
            'timestamp_format': self.timestamp_format.value,
            'include_transitions': self.include_transitions
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MetadataOutputConfig':
        """Deserialize from dictionary."""
        return cls(
            generate_cuesheet=data.get('generate_cuesheet', True),
            generate_tracklist=data.get('generate_tracklist', True),
            generate_chapters=data.get('generate_chapters', True),
            generate_timestamps=data.get('generate_timestamps', True),
            timestamp_format=TimestampFormat(data.get('timestamp_format', 'text')),
            include_transitions=data.get('include_transitions', False)
        )


class OutputConfig:
    """Main output configuration combining audio, video, and metadata settings."""
    
    def __init__(
        self,
        audio_output: Optional[AudioOutputConfig] = None,
        video_output: Optional[VideoOutputConfig] = None,
        metadata_output: Optional[MetadataOutputConfig] = None,
        output_directory: Path = Path.cwd(),
        base_filename: str = "automix_output"
    ):
        """Initialize output configuration.
        
        Args:
            audio_output: Audio output configuration
            video_output: Video output configuration  
            metadata_output: Metadata output configuration
            output_directory: Directory for output files
            base_filename: Base name for output files
            
        Raises:
            ValueError: If configuration is invalid
        """
        if audio_output is None and video_output is None:
            raise ValueError("At least one output type (audio or video) must be specified")
        
        self.audio_output = audio_output
        self.video_output = video_output
        self.metadata_output = metadata_output or MetadataOutputConfig()
        self.output_directory = Path(output_directory)
        self.base_filename = base_filename
        
        self._validate_base_filename()
    
    def _validate_base_filename(self) -> None:
        """Validate base filename."""
        if not self.base_filename:
            raise ValueError("Base filename cannot be empty")
        
        # Check for invalid characters
        invalid_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
        for char in invalid_chars:
            if char in self.base_filename:
                raise ValueError(f"Base filename contains invalid character: {char}")
    
    def validate(self) -> bool:
        """Validate the complete output configuration.
        
        Returns:
            True if valid
            
        Raises:
            ValueError: If configuration is invalid
        """
        # Validate directory exists and is writable
        if not self.output_directory.exists():
            raise ValueError(f"Output directory does not exist: {self.output_directory}")
        
        if not self.output_directory.is_dir():
            raise ValueError(f"Output path is not a directory: {self.output_directory}")
        
        # Test write permissions
        if not os.access(self.output_directory, os.W_OK):
            raise ValueError(f"Output directory is not writable: {self.output_directory}")
        
        # Validate individual configs
        if self.audio_output:
            # Audio validation is handled in AudioOutputConfig.__post_init__
            pass
        
        if self.video_output:
            self.video_output.validate()
        
        return True
    
    def validate_disk_space(self, mix_duration: float) -> bool:
        """Validate available disk space for estimated output.
        
        Args:
            mix_duration: Duration of mix in seconds
            
        Returns:
            True if sufficient space
            
        Raises:
            ValueError: If insufficient disk space
        """
        total_estimated_size = self.estimate_total_size(mix_duration)
        
        # Get available disk space
        stat = shutil.disk_usage(self.output_directory)
        available_bytes = stat.free
        
        # Require 20% buffer
        required_bytes = int(total_estimated_size * 1.2)
        
        if available_bytes < required_bytes:
            available_mb = available_bytes / 1024 / 1024
            required_mb = required_bytes / 1024 / 1024
            raise ValueError(
                f"Insufficient disk space: {available_mb:.1f}MB available, "
                f"{required_mb:.1f}MB required"
            )
        
        return True
    
    def estimate_total_size(self, mix_duration: float) -> int:
        """Estimate total size of all output files.
        
        Args:
            mix_duration: Duration of mix in seconds
            
        Returns:
            Estimated total size in bytes
        """
        total_size = 0
        
        if self.audio_output:
            total_size += self.audio_output.estimate_file_size(mix_duration)
        
        if self.video_output:
            total_size += self.video_output.estimate_file_size(mix_duration)
        
        # Add small amount for metadata files
        total_size += 1024 * 100  # ~100KB for metadata
        
        return total_size
    
    def get_audio_output_path(self) -> Optional[Path]:
        """Get the audio output file path."""
        if not self.audio_output:
            return None
        
        extension = f".{self.audio_output.format.value}"
        return self.output_directory / f"{self.base_filename}{extension}"
    
    def get_video_output_path(self) -> Optional[Path]:
        """Get the video output file path."""
        if not self.video_output:
            return None
        
        extension = f".{self.video_output.format.value}"
        return self.output_directory / f"{self.base_filename}{extension}"
    
    def get_cuesheet_path(self) -> Path:
        """Get the CUE sheet file path."""
        return self.output_directory / f"{self.base_filename}.cue"
    
    def get_tracklist_path(self) -> Path:
        """Get the tracklist file path."""
        return self.output_directory / f"{self.base_filename}_tracklist.txt"
    
    def get_timestamp_path(self) -> Path:
        """Get the timestamp file path."""
        extension = ".md" if self.metadata_output.timestamp_format == TimestampFormat.MARKDOWN else ".txt"
        return self.output_directory / f"{self.base_filename}_timestamps{extension}"
    
    def copy(self, **kwargs) -> 'OutputConfig':
        """Create a copy with modified parameters."""
        params = {
            'audio_output': self.audio_output,
            'video_output': self.video_output,
            'metadata_output': self.metadata_output,
            'output_directory': self.output_directory,
            'base_filename': self.base_filename
        }
        params.update(kwargs)
        return OutputConfig(**params)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            'audio_output': self.audio_output.to_dict() if self.audio_output else None,
            'video_output': self.video_output.to_dict() if self.video_output else None,
            'metadata_output': self.metadata_output.to_dict(),
            'output_directory': str(self.output_directory),
            'base_filename': self.base_filename
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'OutputConfig':
        """Deserialize from dictionary."""
        audio_output = None
        if data.get('audio_output'):
            audio_output = AudioOutputConfig.from_dict(data['audio_output'])
        
        video_output = None
        if data.get('video_output'):
            video_output = VideoOutputConfig.from_dict(data['video_output'])
        
        metadata_output = MetadataOutputConfig.from_dict(data['metadata_output'])
        
        return cls(
            audio_output=audio_output,
            video_output=video_output,
            metadata_output=metadata_output,
            output_directory=Path(data['output_directory']),
            base_filename=data['base_filename']
        )
