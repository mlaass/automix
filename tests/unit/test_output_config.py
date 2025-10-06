"""Unit tests for OutputConfig validation.

These tests validate the OutputConfig data model and its validation rules.
"""

import pytest
from pathlib import Path
import tempfile

from automix.models.output import OutputConfig, AudioOutputConfig, VideoOutputConfig
from automix.models.enums import AudioFormat, VideoFormat


class TestOutputConfig:
    """Test OutputConfig validation behavior."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        self.valid_audio_config = AudioOutputConfig(
            format=AudioFormat.WAV,
            sample_rate=44100,
            bit_depth=16
        )
        
        self.valid_video_config = VideoOutputConfig(
            format=VideoFormat.MP4,
            resolution={"width": 1920, "height": 1080},
            fps=30
        )
    
    def test_output_config_creation_with_audio_only(self):
        """Test that OutputConfig can be created with audio output only."""
        # NOTE: This test MUST FAIL initially (models not implemented)
        config = OutputConfig(
            audio_output=self.valid_audio_config,
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        assert config.audio_output == self.valid_audio_config
        assert config.video_output is None
        assert config.output_directory == self.temp_dir
        assert config.base_filename == "test_output"
    
    def test_output_config_creation_with_video_only(self):
        """Test that OutputConfig can be created with video output only."""
        config = OutputConfig(
            video_output=self.valid_video_config,
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        assert config.video_output == self.valid_video_config
        assert config.audio_output is None
        assert config.output_directory == self.temp_dir
        assert config.base_filename == "test_output"
    
    def test_output_config_creation_with_both_outputs(self):
        """Test that OutputConfig can be created with both audio and video."""
        config = OutputConfig(
            audio_output=self.valid_audio_config,
            video_output=self.valid_video_config,
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        assert config.audio_output == self.valid_audio_config
        assert config.video_output == self.valid_video_config
    
    def test_output_config_requires_at_least_one_output(self):
        """Test that OutputConfig requires at least one output type."""
        with pytest.raises(ValueError) as exc_info:
            OutputConfig(
                audio_output=None,
                video_output=None,  # Both None - invalid
                output_directory=self.temp_dir,
                base_filename="test_output"
            )
        
        assert "at least one output" in str(exc_info.value).lower()
    
    def test_output_directory_must_exist(self):
        """Test that output directory must exist."""
        nonexistent_dir = Path("/nonexistent/directory")
        
        with pytest.raises(ValueError) as exc_info:
            config = OutputConfig(
                audio_output=self.valid_audio_config,
                output_directory=nonexistent_dir,
                base_filename="test_output"
            )
            config.validate()
        
        assert "directory" in str(exc_info.value).lower()
        assert "exist" in str(exc_info.value).lower()
    
    def test_output_directory_must_be_writable(self):
        """Test that output directory must be writable."""
        # Create a read-only directory
        readonly_dir = self.temp_dir / "readonly"
        readonly_dir.mkdir()
        readonly_dir.chmod(0o444)  # Read-only
        
        try:
            with pytest.raises(ValueError) as exc_info:
                config = OutputConfig(
                    audio_output=self.valid_audio_config,
                    output_directory=readonly_dir,
                    base_filename="test_output"
                )
                config.validate()
            
            assert "writable" in str(exc_info.value).lower()
        finally:
            # Restore permissions for cleanup
            readonly_dir.chmod(0o755)
    
    def test_base_filename_validation(self):
        """Test that base filename is validated."""
        # Empty filename should be invalid
        with pytest.raises(ValueError) as exc_info:
            OutputConfig(
                audio_output=self.valid_audio_config,
                output_directory=self.temp_dir,
                base_filename=""  # Empty - invalid
            )
        
        assert "filename" in str(exc_info.value).lower()
        
        # Filename with invalid characters should be invalid
        invalid_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
        for char in invalid_chars:
            with pytest.raises(ValueError):
                OutputConfig(
                    audio_output=self.valid_audio_config,
                    output_directory=self.temp_dir,
                    base_filename=f"invalid{char}name"
                )
    
    def test_metadata_output_config_defaults(self):
        """Test that metadata output config has sensible defaults."""
        config = OutputConfig(
            audio_output=self.valid_audio_config,
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        # Should have default metadata configuration
        metadata_config = config.metadata_output
        
        assert metadata_config.generate_cuesheet is True
        assert metadata_config.generate_tracklist is True
        assert metadata_config.generate_chapters is True
        assert metadata_config.generate_timestamps is True
        assert metadata_config.timestamp_format == "text"
        assert metadata_config.include_transitions is False
    
    def test_output_file_path_generation(self):
        """Test that output file paths are generated correctly."""
        config = OutputConfig(
            audio_output=self.valid_audio_config,
            video_output=self.valid_video_config,
            output_directory=self.temp_dir,
            base_filename="my_mix"
        )
        
        # Generate expected file paths
        audio_path = config.get_audio_output_path()
        video_path = config.get_video_output_path()
        
        assert audio_path == self.temp_dir / "my_mix.wav"
        assert video_path == self.temp_dir / "my_mix.mp4"
    
    def test_metadata_file_path_generation(self):
        """Test that metadata file paths are generated correctly."""
        config = OutputConfig(
            audio_output=self.valid_audio_config,
            output_directory=self.temp_dir,
            base_filename="my_mix"
        )
        
        # Generate metadata file paths
        cue_path = config.get_cuesheet_path()
        tracklist_path = config.get_tracklist_path()
        timestamp_path = config.get_timestamp_path()
        
        assert cue_path == self.temp_dir / "my_mix.cue"
        assert tracklist_path == self.temp_dir / "my_mix_tracklist.txt"
        assert timestamp_path == self.temp_dir / "my_mix_timestamps.txt"
    
    def test_estimated_output_size_calculation(self):
        """Test that estimated output file size can be calculated."""
        config = OutputConfig(
            audio_output=self.valid_audio_config,
            video_output=self.valid_video_config,
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        # Estimate size for 2-minute mix
        mix_duration = 120.0  # seconds
        estimated_size = config.estimate_total_size(mix_duration)
        
        assert estimated_size > 0
        assert isinstance(estimated_size, int)  # Size in bytes
    
    def test_disk_space_validation(self):
        """Test that available disk space is validated."""
        config = OutputConfig(
            audio_output=self.valid_audio_config,
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        # Should validate successfully with normal mix
        mix_duration = 120.0
        config.validate_disk_space(mix_duration)  # Should not raise
        
        # Should fail with impossibly large mix
        huge_duration = 1000000.0  # Very long mix
        with pytest.raises(ValueError) as exc_info:
            config.validate_disk_space(huge_duration)
        
        assert "disk space" in str(exc_info.value).lower()
    
    def test_output_config_serialization(self):
        """Test that OutputConfig can be serialized to/from dict."""
        config = OutputConfig(
            audio_output=self.valid_audio_config,
            video_output=self.valid_video_config,
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        # Serialize to dict
        config_dict = config.to_dict()
        
        # Verify structure
        assert "audio_output" in config_dict
        assert "video_output" in config_dict
        assert "output_directory" in config_dict
        assert "base_filename" in config_dict
        
        # Deserialize from dict
        restored_config = OutputConfig.from_dict(config_dict)
        
        assert restored_config.base_filename == config.base_filename
        assert restored_config.output_directory == config.output_directory
    
    def test_output_config_validation_comprehensive(self):
        """Test comprehensive validation of output configuration."""
        config = OutputConfig(
            audio_output=self.valid_audio_config,
            video_output=self.valid_video_config,
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        # Should validate successfully
        validation_result = config.validate()
        assert validation_result is True
        
        # Should return validation errors for invalid config
        invalid_config = OutputConfig(
            audio_output=None,
            video_output=None,
            output_directory=Path("/nonexistent"),
            base_filename=""
        )
        
        with pytest.raises(ValueError):
            invalid_config.validate()
    
    def test_output_config_copy_and_modify(self):
        """Test that OutputConfig can be copied and modified."""
        original_config = OutputConfig(
            audio_output=self.valid_audio_config,
            output_directory=self.temp_dir,
            base_filename="original"
        )
        
        # Create modified copy
        modified_config = original_config.copy(
            base_filename="modified",
            video_output=self.valid_video_config
        )
        
        assert modified_config.base_filename == "modified"
        assert modified_config.video_output == self.valid_video_config
        assert modified_config.audio_output == original_config.audio_output
        assert modified_config.output_directory == original_config.output_directory
