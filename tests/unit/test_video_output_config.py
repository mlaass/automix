"""Unit tests for VideoOutputConfig validation.

These tests validate the VideoOutputConfig data model and codec compatibility
validation rules.
"""

import pytest
from pathlib import Path

from automix.models.output import VideoOutputConfig, VideoBackground
from automix.models.enums import (
    VideoFormat, VideoQualityProfile, VisualizationType, 
    BackgroundType, LoopBehavior, ScalingMode, VideoCodec
)


class TestVideoOutputConfig:
    """Test VideoOutputConfig validation behavior."""
    
    def test_mp4_format_configuration(self):
        """Test MP4 format configuration validation."""
        # NOTE: This test MUST FAIL initially (models not implemented)
        config = VideoOutputConfig(
            format=VideoFormat.MP4,
            resolution={"width": 1920, "height": 1080},
            fps=30
        )
        
        assert config.format == VideoFormat.MP4
        assert config.resolution["width"] == 1920
        assert config.resolution["height"] == 1080
        assert config.fps == 30
        assert config.codec == VideoCodec.H264  # Default for MP4
    
    def test_avi_format_configuration(self):
        """Test AVI format configuration validation."""
        config = VideoOutputConfig(
            format=VideoFormat.AVI,
            resolution={"width": 1280, "height": 720},
            fps=25
        )
        
        assert config.format == VideoFormat.AVI
        assert config.resolution["width"] == 1280
        assert config.resolution["height"] == 720
        assert config.fps == 25
    
    def test_mov_format_configuration(self):
        """Test MOV format configuration validation."""
        config = VideoOutputConfig(
            format=VideoFormat.MOV,
            resolution={"width": 3840, "height": 2160},
            fps=60
        )
        
        assert config.format == VideoFormat.MOV
        assert config.resolution["width"] == 3840
        assert config.resolution["height"] == 2160
        assert config.fps == 60
    
    def test_resolution_validation(self):
        """Test that video resolution is validated correctly."""
        # Valid resolutions (even dimensions)
        valid_resolutions = [
            {"width": 1920, "height": 1080},
            {"width": 1280, "height": 720},
            {"width": 3840, "height": 2160},
            {"width": 854, "height": 480}
        ]
        
        for resolution in valid_resolutions:
            config = VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution=resolution,
                fps=30
            )
            assert config.resolution == resolution
        
        # Invalid resolutions (odd dimensions - codec requirement)
        invalid_resolutions = [
            {"width": 1921, "height": 1080},  # Odd width
            {"width": 1920, "height": 1081},  # Odd height
            {"width": 1921, "height": 1081},  # Both odd
        ]
        
        for resolution in invalid_resolutions:
            with pytest.raises(ValueError) as exc_info:
                VideoOutputConfig(
                    format=VideoFormat.MP4,
                    resolution=resolution,
                    fps=30
                )
            
            assert "even" in str(exc_info.value).lower() or "dimension" in str(exc_info.value).lower()
    
    def test_fps_validation(self):
        """Test that frame rate is validated correctly."""
        valid_fps = [24, 25, 30, 50, 60]
        
        for fps in valid_fps:
            config = VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},
                fps=fps
            )
            assert config.fps == fps
        
        # Invalid frame rates
        invalid_fps = [15, 120, 240, 0, -30]
        
        for fps in invalid_fps:
            with pytest.raises(ValueError) as exc_info:
                VideoOutputConfig(
                    format=VideoFormat.MP4,
                    resolution={"width": 1920, "height": 1080},
                    fps=fps
                )
            
            assert "fps" in str(exc_info.value).lower() or "frame rate" in str(exc_info.value).lower()
    
    def test_quality_profile_configuration(self):
        """Test quality profile configuration."""
        profiles = [VideoQualityProfile.HIGH, VideoQualityProfile.BALANCED, VideoQualityProfile.WEB]
        
        for profile in profiles:
            config = VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},
                fps=30,
                quality_profile=profile
            )
            assert config.quality_profile == profile
        
        # Default should be WEB
        config_default = VideoOutputConfig(
            format=VideoFormat.MP4,
            resolution={"width": 1920, "height": 1080},
            fps=30
        )
        assert config_default.quality_profile == VideoQualityProfile.WEB
    
    def test_visualization_type_configuration(self):
        """Test visualization type configuration."""
        vis_types = [VisualizationType.WAVEFORM, VisualizationType.SPECTRUM, VisualizationType.CUSTOM]
        
        for vis_type in vis_types:
            config = VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},
                fps=30,
                visualization_type=vis_type
            )
            assert config.visualization_type == vis_type
        
        # Default should be WAVEFORM
        config_default = VideoOutputConfig(
            format=VideoFormat.MP4,
            resolution={"width": 1920, "height": 1080},
            fps=30
        )
        assert config_default.visualization_type == VisualizationType.WAVEFORM
    
    def test_codec_compatibility_validation(self):
        """Test that codec compatibility with format is validated."""
        # H264 should work with MP4
        config_h264_mp4 = VideoOutputConfig(
            format=VideoFormat.MP4,
            resolution={"width": 1920, "height": 1080},
            fps=30,
            codec=VideoCodec.H264
        )
        assert config_h264_mp4.codec == VideoCodec.H264
        
        # H265 should work with MP4
        config_h265_mp4 = VideoOutputConfig(
            format=VideoFormat.MP4,
            resolution={"width": 1920, "height": 1080},
            fps=30,
            codec=VideoCodec.H265
        )
        assert config_h265_mp4.codec == VideoCodec.H265
        
        # Some codec/format combinations might be invalid
        # (Implementation will define specific compatibility rules)
    
    def test_video_background_configuration(self):
        """Test video background configuration."""
        # Video background
        video_background = VideoBackground(
            type=BackgroundType.VIDEO,
            source_path=Path("/path/to/background.mp4"),
            loop_behavior=LoopBehavior.SEAMLESS,
            scaling=ScalingMode.FIT
        )
        
        config = VideoOutputConfig(
            format=VideoFormat.MP4,
            resolution={"width": 1920, "height": 1080},
            fps=30,
            background=video_background
        )
        
        assert config.background == video_background
        assert config.background.type == BackgroundType.VIDEO
        assert config.background.loop_behavior == LoopBehavior.SEAMLESS
    
    def test_image_background_configuration(self):
        """Test image background configuration."""
        # Static image background
        image_background = VideoBackground(
            type=BackgroundType.IMAGE,
            source_path=Path("/path/to/background.jpg"),
            scaling=ScalingMode.FILL
        )
        
        config = VideoOutputConfig(
            format=VideoFormat.MP4,
            resolution={"width": 1920, "height": 1080},
            fps=30,
            background=image_background
        )
        
        assert config.background.type == BackgroundType.IMAGE
        assert config.background.scaling == ScalingMode.FILL
    
    def test_image_sequence_background_configuration(self):
        """Test image sequence background configuration."""
        # Image sequence background
        sequence_background = VideoBackground(
            type=BackgroundType.IMAGE_SEQUENCE,
            source_path=Path("/path/to/images/"),
            loop_behavior=LoopBehavior.FADE,
            scaling=ScalingMode.STRETCH
        )
        
        config = VideoOutputConfig(
            format=VideoFormat.MP4,
            resolution={"width": 1920, "height": 1080},
            fps=30,
            background=sequence_background
        )
        
        assert config.background.type == BackgroundType.IMAGE_SEQUENCE
        assert config.background.loop_behavior == LoopBehavior.FADE
        assert config.background.scaling == ScalingMode.STRETCH
    
    def test_background_source_path_validation(self):
        """Test that background source paths are validated."""
        # File must exist for video/image backgrounds
        nonexistent_path = Path("/nonexistent/background.mp4")
        
        with pytest.raises(ValueError) as exc_info:
            background = VideoBackground(
                type=BackgroundType.VIDEO,
                source_path=nonexistent_path
            )
            
            config = VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},
                fps=30,
                background=background
            )
            config.validate()
        
        assert "exist" in str(exc_info.value).lower() or "path" in str(exc_info.value).lower()
    
    def test_estimated_file_size_calculation(self):
        """Test that estimated video file size can be calculated."""
        # Different quality profiles should produce different estimates
        base_config = {
            "format": VideoFormat.MP4,
            "resolution": {"width": 1920, "height": 1080},
            "fps": 30
        }
        
        duration = 120.0  # 2 minutes
        
        # High quality should be largest
        high_config = VideoOutputConfig(**base_config, quality_profile=VideoQualityProfile.HIGH)
        high_size = high_config.estimate_file_size(duration)
        
        # Balanced quality should be medium
        balanced_config = VideoOutputConfig(**base_config, quality_profile=VideoQualityProfile.BALANCED)
        balanced_size = balanced_config.estimate_file_size(duration)
        
        # Web quality should be smallest
        web_config = VideoOutputConfig(**base_config, quality_profile=VideoQualityProfile.WEB)
        web_size = web_config.estimate_file_size(duration)
        
        # Verify size ordering
        assert web_size < balanced_size < high_size
        assert all(size > 0 for size in [web_size, balanced_size, high_size])
    
    def test_resolution_scaling_validation(self):
        """Test that resolution scaling is appropriate for content."""
        # Very high resolution should warn about performance
        ultra_hd_config = VideoOutputConfig(
            format=VideoFormat.MP4,
            resolution={"width": 7680, "height": 4320},  # 8K
            fps=60
        )
        
        # Should validate but might include warnings
        validation_result = ultra_hd_config.validate()
        # Implementation may return warnings about performance
    
    def test_video_config_serialization(self):
        """Test that VideoOutputConfig can be serialized to/from dict."""
        background = VideoBackground(
            type=BackgroundType.VIDEO,
            source_path=Path("/path/to/bg.mp4"),
            loop_behavior=LoopBehavior.SEAMLESS
        )
        
        config = VideoOutputConfig(
            format=VideoFormat.MP4,
            resolution={"width": 1920, "height": 1080},
            fps=30,
            quality_profile=VideoQualityProfile.BALANCED,
            visualization_type=VisualizationType.SPECTRUM,
            background=background,
            codec=VideoCodec.H265
        )
        
        # Serialize to dict
        config_dict = config.to_dict()
        
        # Verify structure
        expected_fields = ["format", "resolution", "fps", "quality_profile", 
                          "visualization_type", "background", "codec"]
        for field in expected_fields:
            assert field in config_dict
        
        # Deserialize from dict
        restored_config = VideoOutputConfig.from_dict(config_dict)
        
        assert restored_config.format == config.format
        assert restored_config.resolution == config.resolution
        assert restored_config.fps == config.fps
        assert restored_config.quality_profile == config.quality_profile
    
    def test_video_config_defaults(self):
        """Test that VideoOutputConfig has sensible defaults."""
        # Minimal configuration should use defaults
        config = VideoOutputConfig(
            format=VideoFormat.MP4
        )
        
        assert config.resolution == {"width": 1920, "height": 1080}  # Default HD
        assert config.fps == 30  # Default frame rate
        assert config.quality_profile == VideoQualityProfile.WEB  # Default quality
        assert config.visualization_type == VisualizationType.WAVEFORM  # Default vis
        assert config.codec == VideoCodec.H264  # Default codec
        assert config.background is None  # No background by default
    
    def test_video_config_copy_and_modify(self):
        """Test that VideoOutputConfig can be copied and modified."""
        original_config = VideoOutputConfig(
            format=VideoFormat.MP4,
            resolution={"width": 1280, "height": 720},
            fps=25
        )
        
        # Create modified copy
        modified_config = original_config.copy(
            resolution={"width": 1920, "height": 1080},
            fps=60,
            quality_profile=VideoQualityProfile.HIGH
        )
        
        assert modified_config.resolution == {"width": 1920, "height": 1080}
        assert modified_config.fps == 60
        assert modified_config.quality_profile == VideoQualityProfile.HIGH
        assert modified_config.format == original_config.format  # Unchanged
