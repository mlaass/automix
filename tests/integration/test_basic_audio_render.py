"""Integration tests for basic audio rendering.

These tests validate the complete audio rendering pipeline from
mix plan input to audio file output.
"""

import pytest
from pathlib import Path
import tempfile
import json

from automix.render import RenderEngine
from automix.models.output import OutputConfig, AudioOutputConfig
from automix.models.enums import AudioFormat


class TestBasicAudioRender:
    """Test basic audio rendering integration."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Create sample mix plan
        self.sample_mix_plan = {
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
    
    def test_basic_wav_audio_rendering(self):
        """Test basic WAV audio rendering end-to-end."""
        # NOTE: This test MUST FAIL initially (implementation not ready)
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            output_directory=self.temp_dir,
            base_filename="test_render"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        # Verify render job completed successfully
        assert result.status == "completed"
        assert result.error_message is None
        
        # Verify output file was created
        output_file = self.temp_dir / "test_render.wav"
        assert output_file.exists()
        assert output_file.stat().st_size > 0
        
        # Verify audio file properties
        audio_info = engine.get_audio_info(output_file)
        assert audio_info.format == "WAV"
        assert audio_info.sample_rate == 44100
        assert audio_info.channels == 2  # Stereo
        assert abs(audio_info.duration - 120.0) < 1.0  # Within 1 second
    
    def test_basic_mp3_audio_rendering(self):
        """Test basic MP3 audio rendering end-to-end."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.MP3,
                sample_rate=44100,
                bitrate=320
            ),
            output_directory=self.temp_dir,
            base_filename="test_render"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        # Verify render job completed successfully
        assert result.status == "completed"
        
        # Verify output file was created
        output_file = self.temp_dir / "test_render.mp3"
        assert output_file.exists()
        
        # Verify audio file properties
        audio_info = engine.get_audio_info(output_file)
        assert audio_info.format == "MP3"
        assert audio_info.bitrate >= 300  # Close to 320 kbps
    
    def test_crossfade_transition_applied(self):
        """Test that crossfade transitions are properly applied."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            output_directory=self.temp_dir,
            base_filename="crossfade_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Analyze the rendered audio for crossfade
        output_file = self.temp_dir / "crossfade_test.wav"
        crossfade_analysis = engine.analyze_crossfade(output_file, 50.0, 10.0)
        
        # Verify crossfade was applied correctly
        assert crossfade_analysis.crossfade_detected is True
        assert abs(crossfade_analysis.crossfade_start - 45.0) < 1.0  # Around 45s
        assert abs(crossfade_analysis.crossfade_duration - 10.0) < 1.0  # 10s duration
    
    def test_loudness_normalization_applied(self):
        """Test that loudness normalization is properly applied."""
        target_lufs = -16.0
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16,
                loudness_target=target_lufs
            ),
            output_directory=self.temp_dir,
            base_filename="normalized_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Measure actual loudness
        output_file = self.temp_dir / "normalized_test.wav"
        measured_lufs = engine.measure_loudness(output_file)
        
        # Should be within ±0.5 LUFS of target
        assert abs(measured_lufs - target_lufs) < 0.5
    
    def test_master_limiter_applied(self):
        """Test that master limiter is properly applied."""
        limiter_threshold = -1.0
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16,
                apply_limiter=True,
                limiter_threshold=limiter_threshold
            ),
            output_directory=self.temp_dir,
            base_filename="limited_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Analyze peak levels
        output_file = self.temp_dir / "limited_test.wav"
        peak_analysis = engine.analyze_peaks(output_file)
        
        # Peak should not exceed limiter threshold
        assert peak_analysis.max_peak_db <= limiter_threshold + 0.1  # Small tolerance
    
    def test_sample_rate_conversion(self):
        """Test that sample rate conversion works correctly."""
        # Render at different sample rate than source
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=48000,  # Different from typical 44100
                bit_depth=24
            ),
            output_directory=self.temp_dir,
            base_filename="resampled_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify output sample rate
        output_file = self.temp_dir / "resampled_test.wav"
        audio_info = engine.get_audio_info(output_file)
        assert audio_info.sample_rate == 48000
        assert audio_info.bit_depth == 24
    
    def test_progress_reporting_during_render(self):
        """Test that progress is reported during rendering."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            output_directory=self.temp_dir,
            base_filename="progress_test"
        )
        
        # Capture progress updates
        progress_updates = []
        
        def progress_callback(progress_info):
            progress_updates.append(progress_info)
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config, 
                             progress_callback=progress_callback)
        
        assert result.status == "completed"
        
        # Verify progress updates were received
        assert len(progress_updates) > 0
        
        # Verify progress sequence
        overall_progress_values = [update.overall_progress for update in progress_updates]
        assert overall_progress_values[0] >= 0.0
        assert overall_progress_values[-1] >= 0.9  # Should reach near 100%
        
        # Progress should be monotonically increasing
        for i in range(1, len(overall_progress_values)):
            assert overall_progress_values[i] >= overall_progress_values[i-1]
    
    def test_metadata_files_generated(self):
        """Test that metadata files are generated alongside audio."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            output_directory=self.temp_dir,
            base_filename="metadata_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify metadata files were created
        cue_file = self.temp_dir / "metadata_test.cue"
        tracklist_file = self.temp_dir / "metadata_test_tracklist.txt"
        timestamp_file = self.temp_dir / "metadata_test_timestamps.txt"
        
        assert cue_file.exists()
        assert tracklist_file.exists()
        assert timestamp_file.exists()
        
        # Verify CUE file content
        cue_content = cue_file.read_text()
        assert "FILE" in cue_content
        assert "TRACK 01" in cue_content
        assert "TRACK 02" in cue_content
        assert "INDEX 01" in cue_content
    
    def test_render_performance_requirements(self):
        """Test that rendering meets performance requirements."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            output_directory=self.temp_dir,
            base_filename="performance_test"
        )
        
        import time
        start_time = time.time()
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        end_time = time.time()
        render_time = end_time - start_time
        
        assert result.status == "completed"
        
        # For 2-minute mix, should render faster than real-time
        mix_duration = 120.0  # seconds
        performance_ratio = mix_duration / render_time
        
        assert performance_ratio > 1.0  # Faster than real-time
        assert render_time < 30.0  # Startup time requirement
    
    def test_error_handling_missing_audio_file(self):
        """Test error handling when audio files are missing."""
        # Mix plan with non-existent audio file
        invalid_mix_plan = {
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
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            output_directory=self.temp_dir,
            base_filename="error_test"
        )
        
        engine = RenderEngine()
        
        # Should handle error gracefully
        with pytest.raises(Exception) as exc_info:
            engine.render(invalid_mix_plan, output_config)
        
        # Verify error contains helpful information
        error_message = str(exc_info.value)
        assert "nonexistent.wav" in error_message.lower()
        assert "not found" in error_message.lower()
    
    def test_render_job_state_tracking(self):
        """Test that render job state is properly tracked."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            output_directory=self.temp_dir,
            base_filename="state_test"
        )
        
        engine = RenderEngine()
        
        # Start render and track state changes
        job = engine.create_render_job(self.sample_mix_plan, output_config)
        
        # Initial state should be pending
        assert job.status == "pending"
        assert job.created_at is not None
        assert job.completed_at is None
        
        # Execute render
        result = engine.execute_render_job(job)
        
        # Final state should be completed
        assert result.status == "completed"
        assert result.completed_at is not None
        assert result.render_duration > 0.0
        assert len(result.output_files) > 0
