"""End-to-end rendering pipeline integration tests.

This module tests the complete rendering pipeline from mix plan input
to final output files, ensuring all components work together correctly.
"""

import json
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch
import pytest
import numpy as np

from automix.render import RenderEngine
from automix.models.output import (
    OutputConfig, AudioOutputConfig, VideoOutputConfig, MetadataOutputConfig
)
from automix.models.enums import (
    AudioFormat, VideoFormat, VideoQualityProfile, VisualizationType,
    TimestampFormat
)
from automix.exceptions import ValidationError, AudioProcessingError


class TestFullRenderingPipeline:
    """Test complete end-to-end rendering pipeline."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test outputs."""
        temp_dir = Path(tempfile.mkdtemp())
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def sample_mix_plan(self):
        """Create a sample mix plan for testing."""
        return {
            "version": "1.0",
            "metadata": {
                "title": "Test Mix",
                "artist": "Test Artist",
                "total_duration": 120.0,
                "created_at": "2024-01-01T00:00:00Z"
            },
            "tracks": [
                {
                    "id": "track1",
                    "title": "Track One",
                    "artist": "Artist One",
                    "file_path": "/path/to/track1.wav",
                    "duration": 60.0,
                    "bpm": 128.0
                },
                {
                    "id": "track2", 
                    "title": "Track Two",
                    "artist": "Artist Two",
                    "file_path": "/path/to/track2.wav",
                    "duration": 60.0,
                    "bpm": 130.0
                }
            ],
            "sequence": [
                {
                    "track_id": "track1",
                    "start_time": 0.0,
                    "position": 1
                },
                {
                    "track_id": "track2",
                    "start_time": 50.0,
                    "position": 2
                }
            ],
            "transitions": [
                {
                    "from_track": "track1",
                    "to_track": "track2",
                    "type": "crossfade",
                    "duration": 10.0,
                    "curve": "equal_power"
                }
            ]
        }
    
    @pytest.fixture
    def audio_only_config(self, temp_dir):
        """Create audio-only output configuration."""
        return OutputConfig(
            output_directory=temp_dir,
            base_filename="test_mix",
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16,
                loudness_target=-14.0
            ),
            video_output=None,
            metadata_output=MetadataOutputConfig(
                generate_cuesheet=True,
                generate_tracklist=True,
                generate_timestamps=True,
                timestamp_format=TimestampFormat.TEXT
            )
        )
    
    @pytest.fixture
    def full_output_config(self, temp_dir):
        """Create full audio+video output configuration."""
        return OutputConfig(
            output_directory=temp_dir,
            base_filename="test_mix",
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16,
                loudness_target=-14.0
            ),
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1280, "height": 720},
                fps=30,
                quality_profile=VideoQualityProfile.WEB,
                visualization_type=VisualizationType.WAVEFORM
            ),
            metadata_output=MetadataOutputConfig(
                generate_cuesheet=True,
                generate_tracklist=True,
                generate_chapters=True,
                generate_timestamps=True,
                timestamp_format=TimestampFormat.TEXT
            )
        )
    
    @pytest.fixture
    def mock_audio_data(self):
        """Create mock audio data for testing."""
        # Generate 2 minutes of stereo audio at 44.1kHz
        duration = 120.0
        sample_rate = 44100
        samples = int(duration * sample_rate)
        
        # Generate simple sine wave test audio
        t = np.linspace(0, duration, samples)
        left_channel = 0.5 * np.sin(2 * np.pi * 440 * t)  # 440 Hz sine wave
        right_channel = 0.5 * np.sin(2 * np.pi * 880 * t)  # 880 Hz sine wave
        
        return np.array([left_channel, right_channel], dtype=np.float32)
    
    def test_audio_only_pipeline(self, sample_mix_plan, audio_only_config, mock_audio_data):
        """Test complete audio-only rendering pipeline."""
        progress_updates = []
        
        def progress_callback(progress_info):
            progress_updates.append(progress_info)
        
        with patch('automix.render.audio.AudioProcessor.load_audio') as mock_load, \
             patch('automix.render.audio.AudioProcessor.save_audio') as mock_save, \
             patch('automix.render.audio.AudioProcessor.normalize_format') as mock_normalize:
            
            # Mock audio loading
            mock_load.return_value = (mock_audio_data, 44100)
            mock_normalize.return_value = (mock_audio_data, 44100)
            
            # Initialize engine with progress callback
            engine = RenderEngine(progress_callback=progress_callback)
            
            # Perform rendering
            result = engine.render(sample_mix_plan, audio_only_config)
            
            # Verify result
            assert result.status.value == "completed"
            assert result.duration == 120.0
            assert len(result.output_files) >= 4  # Audio + 3 metadata files
            
            # Verify progress updates were received
            assert len(progress_updates) > 0
            final_progress = progress_updates[-1]
            assert final_progress['overall_progress'] == 1.0
            
            # Verify audio processing was called
            assert mock_load.call_count == 2  # Two tracks
            mock_save.assert_called_once()
            
            # Verify output files exist in result
            audio_files = [f for f in result.output_files if f.endswith('.wav')]
            metadata_files = [f for f in result.output_files if f.endswith(('.cue', '.txt', '.md'))]
            
            assert len(audio_files) == 1
            assert len(metadata_files) >= 3
    
    def test_full_pipeline_with_video(self, sample_mix_plan, full_output_config, mock_audio_data):
        """Test complete audio+video rendering pipeline."""
        progress_updates = []
        
        def progress_callback(progress_info):
            progress_updates.append(progress_info)
        
        with patch('automix.render.audio.AudioProcessor.load_audio') as mock_load_audio, \
             patch('automix.render.audio.AudioProcessor.save_audio') as mock_save_audio, \
             patch('automix.render.audio.AudioProcessor.normalize_format') as mock_normalize, \
             patch('automix.render.video.VideoProcessor.generate_waveform_visualization') as mock_viz, \
             patch('cv2.VideoWriter') as mock_video_writer:
            
            # Mock audio processing
            mock_load_audio.return_value = (mock_audio_data, 44100)
            mock_normalize.return_value = (mock_audio_data, 44100)
            
            # Mock video processing
            mock_frames = [np.zeros((720, 1280, 3), dtype=np.uint8) for _ in range(10)]
            mock_viz.return_value = mock_frames
            
            # Mock video writer
            mock_writer_instance = Mock()
            mock_video_writer.return_value = mock_writer_instance
            
            # Initialize engine
            engine = RenderEngine(progress_callback=progress_callback)
            
            # Perform rendering
            result = engine.render(sample_mix_plan, full_output_config)
            
            # Verify result
            assert result.status.value == "completed"
            assert result.duration == 120.0
            assert len(result.output_files) >= 6  # Audio + Video + 4 metadata files
            
            # Verify all phases were executed
            phases_seen = set()
            for update in progress_updates:
                phases_seen.add(update.get('current_phase'))
            
            expected_phases = {'validation', 'audio_processing', 'video_processing', 'metadata_generation'}
            assert expected_phases.issubset(phases_seen)
            
            # Verify video processing was called
            mock_viz.assert_called_once()
            mock_video_writer.assert_called_once()
            mock_writer_instance.write.assert_called()
            mock_writer_instance.release.assert_called_once()
    
    def test_pipeline_with_validation_error(self, audio_only_config):
        """Test pipeline handles validation errors correctly."""
        invalid_mix_plan = {
            "version": "1.0",
            # Missing required fields
        }
        
        engine = RenderEngine()
        
        with pytest.raises(ValidationError) as exc_info:
            engine.render(invalid_mix_plan, audio_only_config)
        
        assert "validation" in str(exc_info.value).lower()
    
    def test_pipeline_with_audio_processing_error(self, sample_mix_plan, audio_only_config):
        """Test pipeline handles audio processing errors correctly."""
        with patch('automix.render.audio.AudioProcessor.load_audio') as mock_load:
            # Mock audio loading failure
            mock_load.side_effect = Exception("Failed to load audio file")
            
            engine = RenderEngine()
            
            with pytest.raises(AudioProcessingError) as exc_info:
                engine.render(sample_mix_plan, audio_only_config)
            
            assert "audio processing" in str(exc_info.value).lower()
    
    def test_progress_tracking_compliance(self, sample_mix_plan, audio_only_config, mock_audio_data):
        """Test that progress updates meet 10-second frequency requirement."""
        progress_updates = []
        update_times = []
        
        def progress_callback(progress_info):
            import time
            progress_updates.append(progress_info)
            update_times.append(time.time())
        
        with patch('automix.render.audio.AudioProcessor.load_audio') as mock_load, \
             patch('automix.render.audio.AudioProcessor.save_audio'), \
             patch('automix.render.audio.AudioProcessor.normalize_format') as mock_normalize, \
             patch('time.sleep') as mock_sleep:  # Speed up the test
            
            mock_load.return_value = (mock_audio_data, 44100)
            mock_normalize.return_value = (mock_audio_data, 44100)
            
            engine = RenderEngine(progress_callback=progress_callback)
            result = engine.render(sample_mix_plan, audio_only_config)
            
            # Verify progress tracking was active
            assert len(progress_updates) > 0
            
            # Verify progress tracker meets frequency requirement
            assert hasattr(engine.progress_tracker, 'get_update_interval')
            assert engine.progress_tracker.get_update_interval() <= 10.0
            assert engine.progress_tracker.is_update_frequency_compliant()
    
    def test_output_file_generation(self, sample_mix_plan, full_output_config, mock_audio_data, temp_dir):
        """Test that all expected output files are generated."""
        with patch('automix.render.audio.AudioProcessor.load_audio') as mock_load, \
             patch('automix.render.audio.AudioProcessor.save_audio') as mock_save_audio, \
             patch('automix.render.audio.AudioProcessor.normalize_format') as mock_normalize, \
             patch('automix.render.video.VideoProcessor.generate_waveform_visualization') as mock_viz, \
             patch('cv2.VideoWriter') as mock_video_writer:
            
            # Setup mocks
            mock_load.return_value = (mock_audio_data, 44100)
            mock_normalize.return_value = (mock_audio_data, 44100)
            mock_viz.return_value = [np.zeros((720, 1280, 3), dtype=np.uint8) for _ in range(10)]
            
            mock_writer_instance = Mock()
            mock_video_writer.return_value = mock_writer_instance
            
            # Render
            engine = RenderEngine()
            result = engine.render(sample_mix_plan, full_output_config)
            
            # Verify output files
            expected_extensions = {'.wav', '.mp4', '.cue', '.txt'}  # Audio, video, cue, tracklist/timestamps
            actual_extensions = set()
            
            for file_path in result.output_files:
                path = Path(file_path)
                actual_extensions.add(path.suffix)
            
            # Should have at least audio, video, and some metadata files
            assert '.wav' in actual_extensions or '.mp3' in actual_extensions
            assert '.mp4' in actual_extensions or '.avi' in actual_extensions
            assert '.cue' in actual_extensions or '.txt' in actual_extensions
    
    def test_sequential_processing_order(self, sample_mix_plan, full_output_config, mock_audio_data):
        """Test that processing follows correct sequential order: audio -> video -> metadata."""
        processing_order = []
        
        def track_audio_processing(*args, **kwargs):
            processing_order.append('audio')
            return mock_audio_data, 44100
        
        def track_video_processing(*args, **kwargs):
            processing_order.append('video')
            return [np.zeros((720, 1280, 3), dtype=np.uint8) for _ in range(10)]
        
        def track_metadata_generation(*args, **kwargs):
            processing_order.append('metadata')
        
        with patch('automix.render.audio.AudioProcessor.load_audio', side_effect=track_audio_processing), \
             patch('automix.render.audio.AudioProcessor.save_audio'), \
             patch('automix.render.audio.AudioProcessor.normalize_format') as mock_normalize, \
             patch('automix.render.video.VideoProcessor.generate_waveform_visualization', side_effect=track_video_processing), \
             patch('automix.render.metadata.MetadataGenerator.generate_cue_sheet', side_effect=track_metadata_generation), \
             patch('cv2.VideoWriter') as mock_video_writer:
            
            mock_normalize.return_value = (mock_audio_data, 44100)
            mock_writer_instance = Mock()
            mock_video_writer.return_value = mock_writer_instance
            
            engine = RenderEngine()
            result = engine.render(sample_mix_plan, full_output_config)
            
            # Verify sequential processing order
            assert 'audio' in processing_order
            assert 'video' in processing_order
            assert 'metadata' in processing_order
            
            # Audio should come before video
            audio_index = processing_order.index('audio')
            video_index = processing_order.index('video')
            metadata_index = processing_order.index('metadata')
            
            assert audio_index < video_index
            assert video_index < metadata_index
    
    def test_memory_cleanup(self, sample_mix_plan, audio_only_config, mock_audio_data):
        """Test that resources are properly cleaned up after rendering."""
        with patch('automix.render.audio.AudioProcessor.load_audio') as mock_load, \
             patch('automix.render.audio.AudioProcessor.save_audio'), \
             patch('automix.render.audio.AudioProcessor.normalize_format') as mock_normalize:
            
            mock_load.return_value = (mock_audio_data, 44100)
            mock_normalize.return_value = (mock_audio_data, 44100)
            
            engine = RenderEngine()
            result = engine.render(sample_mix_plan, audio_only_config)
            
            # Verify progress tracker was cleaned up
            assert engine.progress_tracker._stop_updates == True
            
            # Verify result is complete
            assert result.status.value == "completed"
