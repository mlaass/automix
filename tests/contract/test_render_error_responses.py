"""Contract tests for error response formats.

These tests validate that the renderer produces standardized error responses
according to the error_formats.json specification.
"""

import pytest
import json
from pathlib import Path
from datetime import datetime

from automix.render import RenderEngine
from automix.render.exceptions import (
    ValidationError, AudioProcessingError, VideoProcessingError,
    MetadataError, SystemError
)
from automix.models.output import OutputConfig, AudioOutputConfig


class TestErrorResponseFormats:
    """Test error response format contracts."""
    
    def setup_method(self):
        """Set up test fixtures."""
        # Load error format specification
        contracts_dir = Path(__file__).parent.parent.parent / "specs" / "002-automix-renderer-module" / "contracts"
        error_formats_file = contracts_dir / "error_formats.json"
        
        with open(error_formats_file, 'r') as f:
            self.error_spec = json.load(f)
    
    def test_validation_error_format(self):
        """Test that ValidationError follows standardized format."""
        engine = RenderEngine()
        
        # Invalid mix plan should raise ValidationError
        invalid_mix_plan = {"invalid": "data"}
        
        with pytest.raises(ValidationError) as exc_info:
            engine.validate_mix_plan(invalid_mix_plan)
        
        error = exc_info.value
        
        # Verify error has required fields
        assert hasattr(error, 'error_code')
        assert hasattr(error, 'message')
        assert hasattr(error, 'context')
        
        # Verify error code format
        assert error.error_code.startswith("VALIDATION_")
        assert error.error_code[-3:].isdigit()  # Ends with 3 digits
        
        # Verify error code exists in specification
        validation_codes = self.error_spec["errorCodes"]["validation"]
        assert error.error_code in validation_codes
        
        # Verify message is descriptive
        assert len(error.message) >= 10
        assert len(error.message) <= 500
    
    def test_audio_processing_error_format(self):
        """Test that AudioProcessingError follows standardized format."""
        # This will fail initially since implementation is not ready
        engine = RenderEngine()
        
        # Create scenario that should trigger audio processing error
        mix_plan = {
            "metadata": {"version": "1.0", "total_duration": 60.0, "num_tracks": 1},
            "tracks": [
                {"id": "track_001", "file_path": "nonexistent.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0}
            ],
            "transitions": []
        }
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format="wav"),
            output_directory=Path("/tmp"),
            base_filename="test"
        )
        
        with pytest.raises(AudioProcessingError) as exc_info:
            engine.render(mix_plan, output_config)
        
        error = exc_info.value
        
        # Verify error format
        assert error.error_code.startswith("AUDIO_PROCESSING_")
        assert error.error_code[-3:].isdigit()
        
        # Verify error code exists in specification
        audio_codes = self.error_spec["errorCodes"]["audio_processing"]
        assert error.error_code in audio_codes
        
        # Verify context contains relevant information
        assert "file_path" in error.context or "track_id" in error.context
    
    def test_video_processing_error_format(self):
        """Test that VideoProcessingError follows standardized format."""
        engine = RenderEngine()
        
        # Create scenario that should trigger video processing error
        from automix.models.output import VideoOutputConfig
        
        mix_plan = {
            "metadata": {"version": "1.0", "total_duration": 60.0, "num_tracks": 1},
            "tracks": [
                {"id": "track_001", "file_path": "test.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0}
            ],
            "transitions": []
        }
        
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format="mp4",
                resolution={"width": 1921, "height": 1081}  # Odd dimensions (invalid)
            ),
            output_directory=Path("/tmp"),
            base_filename="test"
        )
        
        with pytest.raises(VideoProcessingError) as exc_info:
            engine.render(mix_plan, output_config)
        
        error = exc_info.value
        
        # Verify error format
        assert error.error_code.startswith("VIDEO_PROCESSING_")
        
        # Verify error code exists in specification
        video_codes = self.error_spec["errorCodes"]["video_processing"]
        assert error.error_code in video_codes
    
    def test_system_error_format(self):
        """Test that SystemError follows standardized format."""
        engine = RenderEngine()
        
        # Create scenario that should trigger system error (insufficient disk space)
        mix_plan = {
            "metadata": {"version": "1.0", "total_duration": 60.0, "num_tracks": 1},
            "tracks": [
                {"id": "track_001", "file_path": "test.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0}
            ],
            "transitions": []
        }
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format="wav"),
            output_directory=Path("/nonexistent/readonly/directory"),
            base_filename="test"
        )
        
        with pytest.raises(SystemError) as exc_info:
            engine.render(mix_plan, output_config)
        
        error = exc_info.value
        
        # Verify error format
        assert error.error_code.startswith("SYSTEM_")
        
        # Verify error code exists in specification
        system_codes = self.error_spec["errorCodes"]["system"]
        assert error.error_code in system_codes
    
    def test_error_context_structure(self):
        """Test that error context follows expected structure."""
        engine = RenderEngine()
        
        invalid_mix_plan = {
            "metadata": {"version": "1.0"},
            "tracks": [
                {"id": "track_001", "file_path": "missing.wav"}
            ]
        }
        
        with pytest.raises(ValidationError) as exc_info:
            engine.validate_mix_plan(invalid_mix_plan)
        
        error = exc_info.value
        
        # Verify context structure
        assert isinstance(error.context, dict)
        
        # Context should contain relevant debugging information
        expected_fields = ["processing_phase", "suggested_action"]
        for field in expected_fields:
            if field in error.context:
                assert isinstance(error.context[field], str)
                assert len(error.context[field]) > 0
    
    def test_error_message_templates(self):
        """Test that error messages follow template patterns."""
        # Load message templates from specification
        templates = self.error_spec["messageTemplates"]
        
        engine = RenderEngine()
        
        # Test validation error message format
        with pytest.raises(ValidationError) as exc_info:
            engine.validate_mix_plan({"invalid": "data"})
        
        error = exc_info.value
        
        # Message should contain key elements
        message_lower = error.message.lower()
        assert any(keyword in message_lower for keyword in ["validation", "failed", "invalid"])
    
    def test_cli_exit_codes_match_specification(self):
        """Test that CLI exit codes match the specification."""
        from automix.cli.render import main
        from click.testing import CliRunner
        
        runner = CliRunner()
        
        # Test missing argument (should be exit code 2)
        result = runner.invoke(main, [])
        assert result.exit_code == 2
        
        # Test nonexistent file (should be exit code 2) 
        result = runner.invoke(main, ["nonexistent.json"])
        assert result.exit_code == 2
        
        # Verify exit codes match specification
        cli_codes = self.error_spec["cliExitCodes"]
        
        # Exit code 2 should be "Input file not found or unreadable"
        assert "2" in cli_codes
        assert "file not found" in cli_codes["2"].lower()
    
    def test_structured_logging_format(self):
        """Test that structured logging follows specification format."""
        engine = RenderEngine()
        
        # This test will verify that when errors occur, they're logged in structured format
        # The actual logging implementation will be tested during implementation
        
        # For now, verify that the error objects contain the required fields
        # for structured logging
        
        with pytest.raises(ValidationError) as exc_info:
            engine.validate_mix_plan({"invalid": "data"})
        
        error = exc_info.value
        
        # Verify error can be serialized to structured log format
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "level": "ERROR",
            "component": "validation",
            "message": error.message,
            "error_code": error.error_code,
            "context": error.context
        }
        
        # Should be JSON serializable
        json_str = json.dumps(log_entry)
        parsed = json.loads(json_str)
        
        # Verify required fields are present
        required_fields = ["timestamp", "level", "component", "message", "error_code"]
        for field in required_fields:
            assert field in parsed
            assert parsed[field] is not None
    
    def test_error_severity_levels(self):
        """Test that errors have appropriate severity levels."""
        # Different error types should have different severity levels
        
        # ValidationError should be critical (blocks processing)
        with pytest.raises(ValidationError) as exc_info:
            engine = RenderEngine()
            engine.validate_mix_plan({"invalid": "data"})
        
        # The error specification should define severity for each error code
        error_code = exc_info.value.error_code
        validation_spec = self.error_spec["errorCodes"]["validation"][error_code]
        
        assert "severity" in validation_spec
        assert validation_spec["severity"] in ["critical", "error", "warning", "info"]
    
    def test_suggested_actions_provided(self):
        """Test that errors include helpful suggested actions."""
        engine = RenderEngine()
        
        with pytest.raises(ValidationError) as exc_info:
            engine.validate_mix_plan({"invalid": "data"})
        
        error = exc_info.value
        
        # Error should have suggested action in context or specification
        has_suggestion = (
            "suggested_action" in error.context or
            "suggested_action" in self.error_spec["errorCodes"]["validation"][error.error_code]
        )
        
        assert has_suggestion
