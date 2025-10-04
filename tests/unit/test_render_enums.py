"""Unit tests for render enumeration types.

These tests validate all enumeration types used in the render module
and their validation behavior.
"""

import pytest

from automix.models.enums import (
    RenderStatus, RenderPhase, AudioFormat, VideoFormat, 
    VideoQualityProfile, VisualizationType, BackgroundType,
    LoopBehavior, ScalingMode, TimestampFormat, VideoCodec
)


class TestRenderEnums:
    """Test render enumeration types."""
    
    def test_render_status_enum(self):
        """Test RenderStatus enumeration values."""
        # NOTE: This test MUST FAIL initially (enums not implemented)
        assert RenderStatus.PENDING == "pending"
        assert RenderStatus.PROCESSING == "processing"
        assert RenderStatus.COMPLETED == "completed"
        assert RenderStatus.FAILED == "failed"
        
        # Verify all expected values are present
        expected_statuses = {"pending", "processing", "completed", "failed"}
        actual_statuses = {status.value for status in RenderStatus}
        assert actual_statuses == expected_statuses
    
    def test_render_phase_enum(self):
        """Test RenderPhase enumeration values."""
        assert RenderPhase.VALIDATION == "validation"
        assert RenderPhase.AUDIO_PROCESSING == "audio_processing"
        assert RenderPhase.VIDEO_PROCESSING == "video_processing"
        assert RenderPhase.METADATA_GENERATION == "metadata_generation"
        assert RenderPhase.COMPLETED == "completed"
        
        # Verify all expected phases are present
        expected_phases = {
            "validation", "audio_processing", "video_processing", 
            "metadata_generation", "completed"
        }
        actual_phases = {phase.value for phase in RenderPhase}
        assert actual_phases == expected_phases
    
    def test_audio_format_enum(self):
        """Test AudioFormat enumeration values."""
        assert AudioFormat.WAV == "wav"
        assert AudioFormat.MP3 == "mp3"
        assert AudioFormat.FLAC == "flac"
        assert AudioFormat.OGG == "ogg"
        
        # Verify all expected formats are present
        expected_formats = {"wav", "mp3", "flac", "ogg"}
        actual_formats = {fmt.value for fmt in AudioFormat}
        assert actual_formats == expected_formats
    
    def test_video_format_enum(self):
        """Test VideoFormat enumeration values."""
        assert VideoFormat.MP4 == "mp4"
        assert VideoFormat.AVI == "avi"
        assert VideoFormat.MOV == "mov"
        
        # Verify all expected formats are present
        expected_formats = {"mp4", "avi", "mov"}
        actual_formats = {fmt.value for fmt in VideoFormat}
        assert actual_formats == expected_formats
    
    def test_video_quality_profile_enum(self):
        """Test VideoQualityProfile enumeration values."""
        assert VideoQualityProfile.HIGH == "high"
        assert VideoQualityProfile.BALANCED == "balanced"
        assert VideoQualityProfile.WEB == "web"
        
        # Verify all expected profiles are present
        expected_profiles = {"high", "balanced", "web"}
        actual_profiles = {profile.value for profile in VideoQualityProfile}
        assert actual_profiles == expected_profiles
    
    def test_visualization_type_enum(self):
        """Test VisualizationType enumeration values."""
        assert VisualizationType.WAVEFORM == "waveform"
        assert VisualizationType.SPECTRUM == "spectrum"
        assert VisualizationType.CUSTOM == "custom"
        
        # Verify all expected types are present
        expected_types = {"waveform", "spectrum", "custom"}
        actual_types = {vis_type.value for vis_type in VisualizationType}
        assert actual_types == expected_types
    
    def test_background_type_enum(self):
        """Test BackgroundType enumeration values."""
        assert BackgroundType.VIDEO == "video"
        assert BackgroundType.IMAGE == "image"
        assert BackgroundType.IMAGE_SEQUENCE == "image_sequence"
        
        # Verify all expected types are present
        expected_types = {"video", "image", "image_sequence"}
        actual_types = {bg_type.value for bg_type in BackgroundType}
        assert actual_types == expected_types
    
    def test_loop_behavior_enum(self):
        """Test LoopBehavior enumeration values."""
        assert LoopBehavior.SEAMLESS == "seamless"
        assert LoopBehavior.FREEZE == "freeze"
        assert LoopBehavior.FADE == "fade"
        
        # Verify all expected behaviors are present
        expected_behaviors = {"seamless", "freeze", "fade"}
        actual_behaviors = {behavior.value for behavior in LoopBehavior}
        assert actual_behaviors == expected_behaviors
    
    def test_scaling_mode_enum(self):
        """Test ScalingMode enumeration values."""
        assert ScalingMode.FIT == "fit"
        assert ScalingMode.FILL == "fill"
        assert ScalingMode.STRETCH == "stretch"
        
        # Verify all expected modes are present
        expected_modes = {"fit", "fill", "stretch"}
        actual_modes = {mode.value for mode in ScalingMode}
        assert actual_modes == expected_modes
    
    def test_timestamp_format_enum(self):
        """Test TimestampFormat enumeration values."""
        assert TimestampFormat.TEXT == "text"
        assert TimestampFormat.MARKDOWN == "markdown"
        
        # Verify all expected formats are present
        expected_formats = {"text", "markdown"}
        actual_formats = {fmt.value for fmt in TimestampFormat}
        assert actual_formats == expected_formats
    
    def test_video_codec_enum(self):
        """Test VideoCodec enumeration values."""
        assert VideoCodec.H264 == "h264"
        assert VideoCodec.H265 == "h265"
        assert VideoCodec.VP9 == "vp9"
        
        # Verify all expected codecs are present
        expected_codecs = {"h264", "h265", "vp9"}
        actual_codecs = {codec.value for codec in VideoCodec}
        assert actual_codecs == expected_codecs
    
    def test_enum_string_conversion(self):
        """Test that enums can be converted to/from strings."""
        # Test AudioFormat string conversion
        assert str(AudioFormat.WAV) == "wav"
        assert AudioFormat("wav") == AudioFormat.WAV
        
        # Test VideoFormat string conversion
        assert str(VideoFormat.MP4) == "mp4"
        assert VideoFormat("mp4") == VideoFormat.MP4
        
        # Test RenderStatus string conversion
        assert str(RenderStatus.PROCESSING) == "processing"
        assert RenderStatus("processing") == RenderStatus.PROCESSING
    
    def test_enum_invalid_values(self):
        """Test that invalid enum values raise appropriate errors."""
        # Invalid AudioFormat
        with pytest.raises(ValueError):
            AudioFormat("invalid_format")
        
        # Invalid VideoFormat
        with pytest.raises(ValueError):
            VideoFormat("invalid_format")
        
        # Invalid RenderStatus
        with pytest.raises(ValueError):
            RenderStatus("invalid_status")
        
        # Invalid RenderPhase
        with pytest.raises(ValueError):
            RenderPhase("invalid_phase")
    
    def test_enum_case_sensitivity(self):
        """Test that enum values are case-sensitive."""
        # Should work with correct case
        assert AudioFormat("wav") == AudioFormat.WAV
        
        # Should fail with incorrect case
        with pytest.raises(ValueError):
            AudioFormat("WAV")  # Uppercase
        
        with pytest.raises(ValueError):
            AudioFormat("Wav")  # Mixed case
    
    def test_enum_iteration(self):
        """Test that enums can be iterated over."""
        # Test AudioFormat iteration
        audio_formats = list(AudioFormat)
        assert len(audio_formats) == 4
        assert AudioFormat.WAV in audio_formats
        assert AudioFormat.MP3 in audio_formats
        
        # Test RenderPhase iteration
        render_phases = list(RenderPhase)
        assert len(render_phases) == 5
        assert RenderPhase.VALIDATION in render_phases
        assert RenderPhase.COMPLETED in render_phases
    
    def test_enum_comparison(self):
        """Test that enum values can be compared correctly."""
        # Equality comparison
        assert AudioFormat.WAV == AudioFormat.WAV
        assert AudioFormat.WAV != AudioFormat.MP3
        
        # String comparison
        assert AudioFormat.WAV == "wav"
        assert AudioFormat.WAV != "mp3"
        
        # Identity comparison
        assert AudioFormat.WAV is AudioFormat.WAV
        assert AudioFormat.WAV is not AudioFormat.MP3
    
    def test_enum_serialization(self):
        """Test that enums can be serialized to JSON-compatible values."""
        import json
        
        # Test that enum values are JSON serializable
        data = {
            "audio_format": AudioFormat.FLAC.value,
            "video_format": VideoFormat.MP4.value,
            "render_status": RenderStatus.COMPLETED.value,
            "quality_profile": VideoQualityProfile.HIGH.value
        }
        
        # Should serialize without error
        json_str = json.dumps(data)
        parsed_data = json.loads(json_str)
        
        # Should be able to reconstruct enums
        assert AudioFormat(parsed_data["audio_format"]) == AudioFormat.FLAC
        assert VideoFormat(parsed_data["video_format"]) == VideoFormat.MP4
        assert RenderStatus(parsed_data["render_status"]) == RenderStatus.COMPLETED
        assert VideoQualityProfile(parsed_data["quality_profile"]) == VideoQualityProfile.HIGH
    
    def test_enum_hash_behavior(self):
        """Test that enums can be used as dictionary keys."""
        # Test using enums as dictionary keys
        format_extensions = {
            AudioFormat.WAV: ".wav",
            AudioFormat.MP3: ".mp3",
            AudioFormat.FLAC: ".flac",
            AudioFormat.OGG: ".ogg"
        }
        
        assert format_extensions[AudioFormat.WAV] == ".wav"
        assert format_extensions[AudioFormat.MP3] == ".mp3"
        
        # Test using enums in sets
        supported_formats = {AudioFormat.WAV, AudioFormat.MP3, AudioFormat.FLAC}
        assert AudioFormat.WAV in supported_formats
        assert AudioFormat.OGG not in supported_formats
    
    def test_enum_default_values(self):
        """Test that enums have appropriate default values where specified."""
        # Some enums should have default values in their usage contexts
        # This tests the enum definitions themselves, not their usage
        
        # Verify that all enum values are defined (no missing values)
        assert hasattr(VideoQualityProfile, 'WEB')  # Default quality
        assert hasattr(VisualizationType, 'WAVEFORM')  # Default visualization
        assert hasattr(LoopBehavior, 'SEAMLESS')  # Default loop behavior
        assert hasattr(ScalingMode, 'FIT')  # Default scaling
        assert hasattr(TimestampFormat, 'TEXT')  # Default timestamp format
        assert hasattr(VideoCodec, 'H264')  # Default codec
