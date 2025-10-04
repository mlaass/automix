"""Contract tests for mix plan JSON schema validation.

These tests validate that the renderer correctly validates mix plan JSON
according to the shared MixPlan schema from the planner module.
"""

import pytest
import json
from pathlib import Path

from automix.render import RenderEngine
from automix.render.exceptions import ValidationError


class TestMixPlanSchemaValidation:
    """Test mix plan JSON schema validation contracts."""
    
    def test_valid_mix_plan_passes_validation(self):
        """Test that a valid mix plan passes schema validation."""
        valid_mix_plan = {
            "metadata": {
                "version": "1.0",
                "total_duration": 120.0,
                "num_tracks": 2
            },
            "tracks": [
                {
                    "id": "track_001",
                    "file_path": "test_track1.wav",
                    "duration": 60.0,
                    "bpm": 128.0,
                    "key": "C"
                },
                {
                    "id": "track_002", 
                    "file_path": "test_track2.wav",
                    "duration": 60.0,
                    "bpm": 130.0,
                    "key": "G"
                }
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0},
                {"position": 1, "track_id": "track_002", "start_time": 50.0}
            ],
            "transitions": [
                {
                    "from_track": "track_001",
                    "to_track": "track_002", 
                    "type": "GRADUAL_BLEND",
                    "duration": 10.0
                }
            ]
        }
        
        engine = RenderEngine()
        # This should NOT raise an exception
        # NOTE: This test MUST FAIL initially (implementation not ready)
        result = engine.validate_mix_plan(valid_mix_plan)
        assert result is True
    
    def test_invalid_mix_plan_fails_validation(self):
        """Test that invalid mix plans fail schema validation."""
        invalid_mix_plan = {
            "metadata": {
                "version": "1.0"
                # Missing required fields: total_duration, num_tracks
            },
            "tracks": [],  # Empty tracks array
            "sequence": [],
            "transitions": []
        }
        
        engine = RenderEngine()
        # This should raise ValidationError
        with pytest.raises(ValidationError) as exc_info:
            engine.validate_mix_plan(invalid_mix_plan)
        
        assert "VALIDATION_001" in str(exc_info.value.error_code)
        assert "schema validation failed" in str(exc_info.value).lower()
    
    def test_missing_required_fields_fails(self):
        """Test that mix plans missing required fields fail validation."""
        incomplete_mix_plan = {
            "metadata": {"version": "1.0"},
            # Missing tracks, sequence, transitions
        }
        
        engine = RenderEngine()
        with pytest.raises(ValidationError):
            engine.validate_mix_plan(incomplete_mix_plan)
    
    def test_invalid_track_references_fail(self):
        """Test that invalid track references in sequence fail validation."""
        mix_plan_with_invalid_refs = {
            "metadata": {
                "version": "1.0",
                "total_duration": 60.0,
                "num_tracks": 1
            },
            "tracks": [
                {"id": "track_001", "file_path": "test.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "nonexistent_track", "start_time": 0.0}
            ],
            "transitions": []
        }
        
        engine = RenderEngine()
        with pytest.raises(ValidationError) as exc_info:
            engine.validate_mix_plan(mix_plan_with_invalid_refs)
        
        assert "track reference" in str(exc_info.value).lower()
    
    def test_invalid_transition_duration_fails(self):
        """Test that transitions longer than track duration fail validation."""
        mix_plan_with_long_transition = {
            "metadata": {
                "version": "1.0",
                "total_duration": 120.0,
                "num_tracks": 2
            },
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
                    "duration": 50.0  # Longer than track_001 duration
                }
            ]
        }
        
        engine = RenderEngine()
        with pytest.raises(ValidationError) as exc_info:
            engine.validate_mix_plan(mix_plan_with_long_transition)
        
        assert "VALIDATION_005" in str(exc_info.value.error_code)
        assert "transition duration" in str(exc_info.value).lower()
    
    def test_version_compatibility_check(self):
        """Test that version compatibility is checked."""
        future_version_mix_plan = {
            "metadata": {
                "version": "999.0",  # Future version
                "total_duration": 60.0,
                "num_tracks": 1
            },
            "tracks": [
                {"id": "track_001", "file_path": "test.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0}
            ],
            "transitions": []
        }
        
        engine = RenderEngine()
        with pytest.raises(ValidationError) as exc_info:
            engine.validate_mix_plan(future_version_mix_plan)
        
        assert "version" in str(exc_info.value).lower()
