"""Unit tests for RenderJob entity.

These tests validate the RenderJob data model, state transitions,
and validation rules.
"""

import pytest
from datetime import datetime
from pathlib import Path

from automix.models.render import RenderJob, RenderStatus
from automix.models.output import OutputConfig, AudioOutputConfig
from automix.models.progress import ProgressTracker


class TestRenderJob:
    """Test RenderJob entity behavior."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.sample_mix_plan = {
            "metadata": {"version": "1.0", "total_duration": 120.0, "num_tracks": 2},
            "tracks": [
                {"id": "track_001", "file_path": "test1.wav", "duration": 60.0},
                {"id": "track_002", "file_path": "test2.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0},
                {"position": 1, "track_id": "track_002", "start_time": 50.0}
            ],
            "transitions": []
        }
        
        self.sample_output_config = OutputConfig(
            audio_output=AudioOutputConfig(format="wav"),
            output_directory=Path("/tmp"),
            base_filename="test_output"
        )
    
    def test_render_job_creation(self):
        """Test that RenderJob can be created with valid parameters."""
        # NOTE: This test MUST FAIL initially (models not implemented)
        job = RenderJob(
            mix_plan=self.sample_mix_plan,
            output_config=self.sample_output_config
        )
        
        assert job.mix_plan == self.sample_mix_plan
        assert job.output_config == self.sample_output_config
        assert job.status == RenderStatus.PENDING
        assert job.created_at is not None
        assert job.completed_at is None
        assert isinstance(job.progress, ProgressTracker)
    
    def test_render_job_validation_rules(self):
        """Test that RenderJob validates input parameters."""
        # Invalid mix plan should raise validation error
        with pytest.raises(ValueError) as exc_info:
            RenderJob(
                mix_plan=None,  # Invalid
                output_config=self.sample_output_config
            )
        
        assert "mix_plan" in str(exc_info.value)
        
        # Invalid output config should raise validation error
        with pytest.raises(ValueError) as exc_info:
            RenderJob(
                mix_plan=self.sample_mix_plan,
                output_config=None  # Invalid
            )
        
        assert "output_config" in str(exc_info.value)
    
    def test_render_status_transitions(self):
        """Test that render status transitions follow valid state machine."""
        job = RenderJob(
            mix_plan=self.sample_mix_plan,
            output_config=self.sample_output_config
        )
        
        # Initial state should be PENDING
        assert job.status == RenderStatus.PENDING
        
        # Valid transition: PENDING -> PROCESSING
        job.start_processing()
        assert job.status == RenderStatus.PROCESSING
        
        # Valid transition: PROCESSING -> COMPLETED
        job.complete_successfully()
        assert job.status == RenderStatus.COMPLETED
        assert job.completed_at is not None
        
        # Invalid transition: COMPLETED -> PROCESSING (should raise error)
        with pytest.raises(ValueError) as exc_info:
            job.start_processing()
        
        assert "invalid state transition" in str(exc_info.value).lower()
    
    def test_render_status_failure_transition(self):
        """Test that render job can transition to failed state."""
        job = RenderJob(
            mix_plan=self.sample_mix_plan,
            output_config=self.sample_output_config
        )
        
        # Start processing
        job.start_processing()
        assert job.status == RenderStatus.PROCESSING
        
        # Fail with error
        error_message = "Audio file not found"
        job.fail_with_error(error_message)
        
        assert job.status == RenderStatus.FAILED
        assert job.completed_at is not None
        assert job.error_message == error_message
    
    def test_output_config_path_validation(self):
        """Test that output config paths are validated."""
        # Output directory must be writable
        readonly_config = OutputConfig(
            audio_output=AudioOutputConfig(format="wav"),
            output_directory=Path("/nonexistent/readonly"),
            base_filename="test"
        )
        
        with pytest.raises(ValueError) as exc_info:
            job = RenderJob(
                mix_plan=self.sample_mix_plan,
                output_config=readonly_config
            )
            job.validate_output_paths()
        
        assert "not writable" in str(exc_info.value).lower()
    
    def test_mix_plan_schema_validation(self):
        """Test that mix plan is validated against schema."""
        # Missing required fields
        invalid_mix_plan = {
            "metadata": {"version": "1.0"}
            # Missing tracks, sequence, transitions
        }
        
        with pytest.raises(ValueError) as exc_info:
            job = RenderJob(
                mix_plan=invalid_mix_plan,
                output_config=self.sample_output_config
            )
            job.validate_mix_plan()
        
        assert "required field" in str(exc_info.value).lower()
    
    def test_render_job_progress_tracking(self):
        """Test that render job tracks progress correctly."""
        job = RenderJob(
            mix_plan=self.sample_mix_plan,
            output_config=self.sample_output_config
        )
        
        # Initial progress should be 0
        assert job.progress.overall_progress == 0.0
        
        # Update progress
        job.update_progress(0.5, "Processing audio")
        
        assert job.progress.overall_progress == 0.5
        assert "Processing audio" in job.progress.messages[-1]
    
    def test_render_job_output_files_tracking(self):
        """Test that render job tracks generated output files."""
        job = RenderJob(
            mix_plan=self.sample_mix_plan,
            output_config=self.sample_output_config
        )
        
        # Initially no output files
        assert len(job.output_files) == 0
        
        # Add output files
        job.add_output_file("/tmp/test_output.wav")
        job.add_output_file("/tmp/test_output.cue")
        
        assert len(job.output_files) == 2
        assert "/tmp/test_output.wav" in job.output_files
        assert "/tmp/test_output.cue" in job.output_files
    
    def test_render_job_duration_calculation(self):
        """Test that render job calculates processing duration."""
        job = RenderJob(
            mix_plan=self.sample_mix_plan,
            output_config=self.sample_output_config
        )
        
        # Start processing
        start_time = datetime.now()
        job.start_processing()
        
        # Simulate some processing time
        import time
        time.sleep(0.1)
        
        # Complete processing
        job.complete_successfully()
        
        # Duration should be calculated
        assert job.render_duration > 0.0
        assert job.render_duration < 1.0  # Should be less than 1 second
    
    def test_render_job_serialization(self):
        """Test that render job can be serialized to/from JSON."""
        job = RenderJob(
            mix_plan=self.sample_mix_plan,
            output_config=self.sample_output_config
        )
        
        # Serialize to dict
        job_dict = job.to_dict()
        
        # Verify required fields are present
        required_fields = ["job_id", "status", "created_at", "mix_plan", "output_config"]
        for field in required_fields:
            assert field in job_dict
        
        # Deserialize from dict
        restored_job = RenderJob.from_dict(job_dict)
        
        assert restored_job.job_id == job.job_id
        assert restored_job.status == job.status
        assert restored_job.mix_plan == job.mix_plan
    
    def test_render_job_unique_ids(self):
        """Test that each render job gets a unique ID."""
        job1 = RenderJob(
            mix_plan=self.sample_mix_plan,
            output_config=self.sample_output_config
        )
        
        job2 = RenderJob(
            mix_plan=self.sample_mix_plan,
            output_config=self.sample_output_config
        )
        
        assert job1.job_id != job2.job_id
        assert isinstance(job1.job_id, str)
        assert len(job1.job_id) > 0
