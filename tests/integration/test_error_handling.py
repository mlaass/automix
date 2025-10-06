"""Integration tests for error handling.

These tests validate that the renderer handles various error conditions
gracefully and provides helpful error messages according to the error
formats specification.
"""

import pytest
from pathlib import Path
import tempfile
import json

from automix.render import RenderEngine
from automix.render.exceptions import (
    ValidationError, AudioProcessingError, VideoProcessingError,
    MetadataError, SystemError
)
from automix.models.output import OutputConfig, AudioOutputConfig, VideoOutputConfig
from automix.models.enums import AudioFormat, VideoFormat


class TestErrorHandling:
    """Test error handling integration."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Valid mix plan for comparison tests
        self.valid_mix_plan = {
            "metadata": {"version": "1.0", "total_duration": 60.0, "num_tracks": 1},
            "tracks": [
                {"id": "track_001", "file_path": "test.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0}
            ],
            "transitions": []
        }
    
    def test_missing_audio_file_error(self):
        """Test error handling when referenced audio files don't exist."""
        # NOTE: This test MUST FAIL initially (implementation not ready)
        mix_plan_missing_file = {
            "metadata": {"version": "1.0", "total_duration": 60.0, "num_tracks": 1},
            "tracks": [
                {"id": "track_001", "file_path": "nonexistent_file.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0}
            ],
            "transitions": []
        }
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="error_test"
        )
        
        engine = RenderEngine()
        
        with pytest.raises(ValidationError) as exc_info:
            engine.render(mix_plan_missing_file, output_config)
        
        error = exc_info.value
        
        # Verify error follows specification format
        assert error.error_code == "VALIDATION_002"
        assert "nonexistent_file.wav" in error.message
        assert "not found" in error.message.lower()
        assert "file_path" in error.context
        assert error.context["suggested_action"] is not None
    
    def test_invalid_mix_plan_schema_error(self):
        """Test error handling for invalid mix plan schema."""
        invalid_mix_plan = {
            "metadata": {"version": "1.0"},
            # Missing required fields: total_duration, num_tracks
            "tracks": [],
            "sequence": [],
            "transitions": []
        }
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="schema_error_test"
        )
        
        engine = RenderEngine()
        
        with pytest.raises(ValidationError) as exc_info:
            engine.render(invalid_mix_plan, output_config)
        
        error = exc_info.value
        
        # Verify error follows specification format
        assert error.error_code == "VALIDATION_001"
        assert "schema validation failed" in error.message.lower()
        assert "processing_phase" in error.context
        assert error.context["processing_phase"] == "validation"
    
    def test_invalid_track_reference_error(self):
        """Test error handling for invalid track references in sequence."""
        mix_plan_invalid_ref = {
            "metadata": {"version": "1.0", "total_duration": 60.0, "num_tracks": 1},
            "tracks": [
                {"id": "track_001", "file_path": "test.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "nonexistent_track", "start_time": 0.0}
            ],
            "transitions": []
        }
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="ref_error_test"
        )
        
        engine = RenderEngine()
        
        with pytest.raises(ValidationError) as exc_info:
            engine.render(mix_plan_invalid_ref, output_config)
        
        error = exc_info.value
        
        # Verify error contains track reference information
        assert "track reference" in error.message.lower() or "nonexistent_track" in error.message
        assert "track_id" in error.context or "sequence" in error.context
    
    def test_transition_duration_exceeds_track_length_error(self):
        """Test error handling for transitions longer than track duration."""
        mix_plan_long_transition = {
            "metadata": {"version": "1.0", "total_duration": 90.0, "num_tracks": 2},
            "tracks": [
                {"id": "track_001", "file_path": "short.wav", "duration": 30.0},
                {"id": "track_002", "file_path": "test.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0},
                {"position": 1, "track_id": "track_002", "start_time": 20.0}
            ],
            "transitions": [
                {
                    "from_track": "track_001",
                    "to_track": "track_002",
                    "type": "GRADUAL_BLEND",
                    "duration": 50.0  # Longer than track_001 duration (30s)
                }
            ]
        }
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="transition_error_test"
        )
        
        engine = RenderEngine()
        
        with pytest.raises(ValidationError) as exc_info:
            engine.render(mix_plan_long_transition, output_config)
        
        error = exc_info.value
        
        # Verify error follows specification format
        assert error.error_code == "VALIDATION_005"
        assert "transition duration" in error.message.lower()
        assert "50.0" in error.message and "30.0" in error.message  # Duration values
        assert error.context["suggested_action"] is not None
    
    def test_output_directory_not_writable_error(self):
        """Test error handling for non-writable output directory."""
        # Create read-only directory
        readonly_dir = self.temp_dir / "readonly"
        readonly_dir.mkdir()
        readonly_dir.chmod(0o444)  # Read-only
        
        try:
            output_config = OutputConfig(
                audio_output=AudioOutputConfig(format=AudioFormat.WAV),
                output_directory=readonly_dir,
                base_filename="readonly_test"
            )
            
            engine = RenderEngine()
            
            with pytest.raises(ValidationError) as exc_info:
                engine.render(self.valid_mix_plan, output_config)
            
            error = exc_info.value
            
            # Verify error follows specification format
            assert error.error_code == "VALIDATION_003"
            assert "not writable" in error.message.lower()
            assert str(readonly_dir) in error.message
            assert "output_dir" in error.context or "directory" in error.context
        
        finally:
            # Restore permissions for cleanup
            readonly_dir.chmod(0o755)
    
    def test_audio_processing_error_corrupted_file(self):
        """Test error handling for corrupted audio files."""
        # Create a corrupted audio file (invalid content)
        corrupted_file = self.temp_dir / "corrupted.wav"
        corrupted_file.write_bytes(b"INVALID_AUDIO_DATA")
        
        mix_plan_corrupted = {
            "metadata": {"version": "1.0", "total_duration": 60.0, "num_tracks": 1},
            "tracks": [
                {"id": "track_001", "file_path": str(corrupted_file), "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0}
            ],
            "transitions": []
        }
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="corrupted_test"
        )
        
        engine = RenderEngine()
        
        with pytest.raises(AudioProcessingError) as exc_info:
            engine.render(mix_plan_corrupted, output_config)
        
        error = exc_info.value
        
        # Verify error follows specification format
        assert error.error_code == "AUDIO_PROCESSING_001"
        assert "corrupted" in error.message.lower() or "unreadable" in error.message.lower()
        assert str(corrupted_file) in error.message
        assert "file_path" in error.context
        assert error.context["processing_phase"] == "audio_processing"
    
    def test_video_processing_error_invalid_resolution(self):
        """Test error handling for invalid video resolution."""
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1921, "height": 1081},  # Odd dimensions (invalid)
                fps=30
            ),
            output_directory=self.temp_dir,
            base_filename="resolution_error_test"
        )
        
        engine = RenderEngine()
        
        with pytest.raises(VideoProcessingError) as exc_info:
            engine.render(self.valid_mix_plan, output_config)
        
        error = exc_info.value
        
        # Verify error follows specification format
        assert error.error_code == "VIDEO_PROCESSING_003"
        assert "resolution" in error.message.lower()
        assert "1921x1081" in error.message
        assert "processing_phase" in error.context
        assert error.context["processing_phase"] == "video_processing"
    
    def test_video_processing_error_unsupported_format(self):
        """Test error handling for unsupported video formats."""
        # This test simulates an unsupported format scenario
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format="INVALID_FORMAT",  # This would be caught by enum validation
                resolution={"width": 1920, "height": 1080},
                fps=30
            ),
            output_directory=self.temp_dir,
            base_filename="format_error_test"
        )
        
        engine = RenderEngine()
        
        with pytest.raises((VideoProcessingError, ValueError)) as exc_info:
            engine.render(self.valid_mix_plan, output_config)
        
        # Should provide helpful error message about supported formats
        error_message = str(exc_info.value)
        assert "format" in error_message.lower()
    
    def test_insufficient_disk_space_error(self):
        """Test error handling for insufficient disk space."""
        # This test simulates insufficient disk space
        # Implementation would check available space before rendering
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="disk_space_test"
        )
        
        # Create a very long mix that would require more space than available
        huge_mix_plan = {
            "metadata": {"version": "1.0", "total_duration": 1000000.0, "num_tracks": 1},
            "tracks": [
                {"id": "track_001", "file_path": "huge.wav", "duration": 1000000.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0}
            ],
            "transitions": []
        }
        
        engine = RenderEngine()
        
        with pytest.raises(SystemError) as exc_info:
            engine.render(huge_mix_plan, output_config)
        
        error = exc_info.value
        
        # Verify error follows specification format
        assert error.error_code == "SYSTEM_001"
        assert "disk space" in error.message.lower()
        assert "available" in error.message and "required" in error.message
        assert error.context["suggested_action"] is not None
    
    def test_memory_allocation_error(self):
        """Test error handling for memory allocation failures."""
        # This test simulates memory allocation failure
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=192000,  # Very high sample rate
                bit_depth=32
            ),
            output_directory=self.temp_dir,
            base_filename="memory_test"
        )
        
        # Mix with unrealistic memory requirements
        memory_intensive_plan = {
            "metadata": {"version": "1.0", "total_duration": 36000.0, "num_tracks": 100},
            "tracks": [
                {"id": f"track_{i:03d}", "file_path": f"track_{i}.wav", "duration": 360.0}
                for i in range(100)
            ],
            "sequence": [
                {"position": i, "track_id": f"track_{i:03d}", "start_time": i * 360.0}
                for i in range(100)
            ],
            "transitions": []
        }
        
        engine = RenderEngine()
        
        with pytest.raises(SystemError) as exc_info:
            engine.render(memory_intensive_plan, output_config)
        
        error = exc_info.value
        
        # Verify error follows specification format
        assert error.error_code == "SYSTEM_002"
        assert "memory" in error.message.lower()
        assert error.context["suggested_action"] is not None
    
    def test_metadata_generation_error(self):
        """Test error handling for metadata generation failures."""
        # Create scenario where metadata generation might fail
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="metadata_error_test"
        )
        
        # Mix plan with problematic metadata (overlapping segments)
        problematic_mix_plan = {
            "metadata": {"version": "1.0", "total_duration": 60.0, "num_tracks": 2},
            "tracks": [
                {"id": "track_001", "file_path": "test1.wav", "duration": 60.0},
                {"id": "track_002", "file_path": "test2.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0},
                {"position": 1, "track_id": "track_002", "start_time": 30.0}  # Overlapping
            ],
            "transitions": []
        }
        
        engine = RenderEngine()
        
        with pytest.raises(MetadataError) as exc_info:
            engine.render(problematic_mix_plan, output_config)
        
        error = exc_info.value
        
        # Verify error follows specification format
        assert error.error_code == "METADATA_003"
        assert "overlapping" in error.message.lower()
        assert error.context["processing_phase"] == "metadata_generation"
    
    def test_error_context_information(self):
        """Test that errors include comprehensive context information."""
        mix_plan_missing_file = {
            "metadata": {"version": "1.0", "total_duration": 60.0, "num_tracks": 1},
            "tracks": [
                {"id": "track_001", "file_path": "missing.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0}
            ],
            "transitions": []
        }
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="context_test"
        )
        
        engine = RenderEngine()
        
        with pytest.raises(ValidationError) as exc_info:
            engine.render(mix_plan_missing_file, output_config)
        
        error = exc_info.value
        
        # Verify comprehensive context information
        assert "file_path" in error.context
        assert "track_id" in error.context
        assert "processing_phase" in error.context
        assert "suggested_action" in error.context
        
        # Context should contain specific values
        assert error.context["file_path"] == "missing.wav"
        assert error.context["track_id"] == "track_001"
        assert error.context["processing_phase"] == "validation"
        assert len(error.context["suggested_action"]) > 0
    
    def test_error_recovery_and_cleanup(self):
        """Test that errors result in proper cleanup of partial files."""
        mix_plan_will_fail = {
            "metadata": {"version": "1.0", "total_duration": 60.0, "num_tracks": 1},
            "tracks": [
                {"id": "track_001", "file_path": "will_fail.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0}
            ],
            "transitions": []
        }
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="cleanup_test"
        )
        
        engine = RenderEngine()
        
        with pytest.raises(Exception):
            engine.render(mix_plan_will_fail, output_config)
        
        # Verify no partial output files remain
        output_file = self.temp_dir / "cleanup_test.wav"
        temp_files = list(self.temp_dir.glob("cleanup_test*"))
        
        # Should not have created partial files
        assert not output_file.exists()
        # Any temporary files should be cleaned up
        for temp_file in temp_files:
            assert not temp_file.name.startswith(".")  # No hidden temp files
    
    def test_structured_error_logging(self):
        """Test that errors are logged in structured format."""
        mix_plan_invalid = {
            "metadata": {"version": "1.0"},
            "tracks": [],
            "sequence": [],
            "transitions": []
        }
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="logging_test"
        )
        
        # Capture log output
        log_entries = []
        
        def log_capture(entry):
            log_entries.append(entry)
        
        engine = RenderEngine(log_callback=log_capture)
        
        with pytest.raises(ValidationError):
            engine.render(mix_plan_invalid, output_config)
        
        # Verify structured logging occurred
        assert len(log_entries) > 0
        
        # Find error log entry
        error_logs = [entry for entry in log_entries if entry.get("level") == "ERROR"]
        assert len(error_logs) > 0
        
        error_log = error_logs[0]
        
        # Verify structured log format
        required_fields = ["timestamp", "level", "component", "message", "error_code"]
        for field in required_fields:
            assert field in error_log
        
        assert error_log["level"] == "ERROR"
        assert error_log["component"] == "validation"
        assert error_log["error_code"].startswith("VALIDATION_")
