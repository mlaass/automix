"""Unit tests for ProgressTracker functionality.

These tests validate the ProgressTracker data model and real-time
progress reporting with 10-second update requirements.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock
import time

from automix.models.progress import ProgressTracker, ProgressMessage
from automix.render.progress import RenderPhase


class TestProgressTracker:
    """Test ProgressTracker behavior."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.callback_mock = Mock()
        self.tracker = ProgressTracker(callback=self.callback_mock)
    
    def test_progress_tracker_initialization(self):
        """Test that ProgressTracker initializes correctly."""
        # NOTE: This test MUST FAIL initially (models not implemented)
        tracker = ProgressTracker()
        
        assert tracker.current_phase == RenderPhase.VALIDATION
        assert tracker.phase_progress == 0.0
        assert tracker.overall_progress == 0.0
        assert len(tracker.messages) == 0
        assert tracker.start_time is not None
        assert isinstance(tracker.start_time, datetime)
    
    def test_progress_tracker_with_callback(self):
        """Test that ProgressTracker works with callback function."""
        callback_mock = Mock()
        tracker = ProgressTracker(callback=callback_mock)
        
        assert tracker.callback == callback_mock
        
        # Update progress should trigger callback
        tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 0.5)
        
        # Verify callback was called
        callback_mock.assert_called_once()
    
    def test_phase_progress_updates(self):
        """Test that phase progress updates work correctly."""
        tracker = ProgressTracker()
        
        # Update to audio processing phase
        tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 0.3)
        
        assert tracker.current_phase == RenderPhase.AUDIO_PROCESSING
        assert tracker.phase_progress == 0.3
        assert tracker.overall_progress > 0.0  # Should calculate overall progress
    
    def test_overall_progress_calculation(self):
        """Test that overall progress is calculated correctly across phases."""
        tracker = ProgressTracker()
        
        # Define phase weights (implementation detail)
        # Validation: 10%, Audio: 50%, Video: 30%, Metadata: 10%
        
        # Complete validation phase
        tracker.update_progress(RenderPhase.VALIDATION, 1.0)
        validation_progress = tracker.overall_progress
        assert 0.08 <= validation_progress <= 0.12  # Around 10%
        
        # Move to audio processing
        tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 0.5)
        audio_progress = tracker.overall_progress
        assert 0.30 <= audio_progress <= 0.40  # Around 35% (10% + 25%)
        
        # Complete audio processing
        tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 1.0)
        audio_complete_progress = tracker.overall_progress
        assert 0.55 <= audio_complete_progress <= 0.65  # Around 60%
    
    def test_progress_message_handling(self):
        """Test that progress messages are handled correctly."""
        tracker = ProgressTracker()
        
        # Add info message
        tracker.add_message("Starting audio processing", "info")
        
        assert len(tracker.messages) == 1
        message = tracker.messages[0]
        assert isinstance(message, ProgressMessage)
        assert message.message == "Starting audio processing"
        assert message.level == "info"
        assert message.timestamp is not None
    
    def test_progress_message_levels(self):
        """Test that different message levels are handled correctly."""
        tracker = ProgressTracker()
        
        # Add messages of different levels
        tracker.add_message("Info message", "info")
        tracker.add_message("Warning message", "warning")
        tracker.add_message("Error message", "error")
        tracker.add_message("Debug message", "debug")
        
        assert len(tracker.messages) == 4
        
        # Verify message levels
        levels = [msg.level for msg in tracker.messages]
        assert "info" in levels
        assert "warning" in levels
        assert "error" in levels
        assert "debug" in levels
    
    def test_estimated_completion_time(self):
        """Test that estimated completion time is calculated."""
        tracker = ProgressTracker()
        
        # Simulate some progress
        time.sleep(0.1)  # Small delay
        tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 0.25)
        
        estimated_completion = tracker.get_estimated_completion()
        
        if estimated_completion:  # May be None if insufficient data
            assert isinstance(estimated_completion, datetime)
            assert estimated_completion > datetime.now()
    
    def test_current_track_tracking(self):
        """Test that current track information is tracked."""
        tracker = ProgressTracker()
        
        # Set current track
        tracker.set_current_track("Track 1: Artist - Song Title")
        
        assert tracker.current_track == "Track 1: Artist - Song Title"
        
        # Update to different track
        tracker.set_current_track("Track 2: Another Artist - Another Song")
        
        assert tracker.current_track == "Track 2: Another Artist - Another Song"
    
    def test_ten_second_update_frequency_requirement(self):
        """Test that progress updates meet 10-second frequency requirement."""
        tracker = ProgressTracker()
        
        # Track last update time
        last_update = tracker.last_update_time
        
        # Simulate progress update
        tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 0.1)
        current_update = tracker.last_update_time
        
        # Time should have been updated
        assert current_update > last_update
        
        # Check that tracker enforces 10-second updates
        # (Implementation should automatically emit updates every 10 seconds)
        update_interval = tracker.get_update_interval()
        assert update_interval <= 10.0  # Must be 10 seconds or less
    
    def test_progress_callback_frequency(self):
        """Test that progress callbacks are called at appropriate frequency."""
        callback_mock = Mock()
        tracker = ProgressTracker(callback=callback_mock)
        
        # Multiple rapid updates
        for i in range(5):
            tracker.update_progress(RenderPhase.AUDIO_PROCESSING, i * 0.1)
        
        # Callback should have been called for each update
        assert callback_mock.call_count == 5
    
    def test_progress_context_information(self):
        """Test that progress updates include context information."""
        tracker = ProgressTracker()
        
        # Update with context
        context = {
            "current_file": "track1.wav",
            "files_processed": 1,
            "total_files": 5,
            "processing_step": "crossfade_analysis"
        }
        
        tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 0.2, context=context)
        
        # Context should be stored in latest message or tracker state
        assert tracker.current_context == context or tracker.messages[-1].context == context
    
    def test_progress_reset_functionality(self):
        """Test that progress can be reset for new jobs."""
        tracker = ProgressTracker()
        
        # Make some progress
        tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 0.5)
        tracker.add_message("Processing audio", "info")
        
        # Reset progress
        tracker.reset()
        
        assert tracker.current_phase == RenderPhase.VALIDATION
        assert tracker.phase_progress == 0.0
        assert tracker.overall_progress == 0.0
        assert len(tracker.messages) == 0
        assert tracker.current_track is None
    
    def test_progress_serialization(self):
        """Test that progress state can be serialized to/from dict."""
        tracker = ProgressTracker()
        
        # Make some progress
        tracker.update_progress(RenderPhase.VIDEO_PROCESSING, 0.7)
        tracker.add_message("Generating waveform", "info")
        tracker.set_current_track("Track 3: Test Song")
        
        # Serialize to dict
        progress_dict = tracker.to_dict()
        
        # Verify structure
        expected_fields = ["current_phase", "phase_progress", "overall_progress", 
                          "messages", "current_track", "start_time"]
        for field in expected_fields:
            assert field in progress_dict
        
        # Deserialize from dict
        restored_tracker = ProgressTracker.from_dict(progress_dict)
        
        assert restored_tracker.current_phase == tracker.current_phase
        assert restored_tracker.phase_progress == tracker.phase_progress
        assert restored_tracker.overall_progress == tracker.overall_progress
        assert restored_tracker.current_track == tracker.current_track
    
    def test_progress_performance_metrics(self):
        """Test that progress tracker calculates performance metrics."""
        tracker = ProgressTracker()
        
        # Simulate processing time
        time.sleep(0.1)
        tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 0.5)
        
        # Get performance metrics
        metrics = tracker.get_performance_metrics()
        
        assert "elapsed_time" in metrics
        assert "processing_speed" in metrics
        assert metrics["elapsed_time"] > 0.0
        
        if metrics["processing_speed"]:  # May be None if insufficient data
            assert metrics["processing_speed"] > 0.0
    
    def test_progress_error_handling(self):
        """Test that progress tracker handles errors gracefully."""
        tracker = ProgressTracker()
        
        # Invalid phase progress (outside 0.0-1.0 range)
        with pytest.raises(ValueError):
            tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 1.5)  # > 1.0
        
        with pytest.raises(ValueError):
            tracker.update_progress(RenderPhase.AUDIO_PROCESSING, -0.1)  # < 0.0
        
        # Invalid message level
        with pytest.raises(ValueError):
            tracker.add_message("Test message", "invalid_level")
    
    def test_progress_thread_safety(self):
        """Test that progress tracker is thread-safe for concurrent updates."""
        import threading
        
        tracker = ProgressTracker()
        errors = []
        
        def update_progress_worker(worker_id):
            try:
                for i in range(10):
                    progress = (worker_id * 10 + i) / 100.0
                    if progress <= 1.0:
                        tracker.update_progress(RenderPhase.AUDIO_PROCESSING, progress)
                        tracker.add_message(f"Worker {worker_id} update {i}", "info")
            except Exception as e:
                errors.append(e)
        
        # Start multiple threads
        threads = []
        for worker_id in range(3):
            thread = threading.Thread(target=update_progress_worker, args=(worker_id,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Should not have any errors
        assert len(errors) == 0
        
        # Should have messages from all workers
        assert len(tracker.messages) > 0
