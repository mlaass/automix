"""Integration tests for video generation.

These tests validate the complete video rendering pipeline including
waveform/spectrum visualizations and background processing.
"""

import pytest
from pathlib import Path
import tempfile

from automix.render import RenderEngine
from automix.models.output import OutputConfig, VideoOutputConfig, VideoBackground
from automix.models.enums import (
    VideoFormat, VideoQualityProfile, VisualizationType,
    BackgroundType, LoopBehavior, ScalingMode, VideoCodec
)


class TestVideoGeneration:
    """Test video generation integration."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Create sample mix plan
        self.sample_mix_plan = {
            "metadata": {
                "version": "1.0",
                "total_duration": 60.0,
                "num_tracks": 2
            },
            "tracks": [
                {
                    "id": "track_001",
                    "file_path": "test_track1.wav",
                    "duration": 30.0,
                    "bpm": 128.0
                },
                {
                    "id": "track_002", 
                    "file_path": "test_track2.wav",
                    "duration": 30.0,
                    "bpm": 132.0
                }
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0},
                {"position": 1, "track_id": "track_002", "start_time": 25.0}
            ],
            "transitions": [
                {
                    "from_track": "track_001",
                    "to_track": "track_002",
                    "type": "GRADUAL_BLEND",
                    "duration": 5.0
                }
            ]
        }
    
    def test_basic_mp4_video_generation(self):
        """Test basic MP4 video generation with waveform visualization."""
        # NOTE: This test MUST FAIL initially (implementation not ready)
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},
                fps=30,
                visualization_type=VisualizationType.WAVEFORM
            ),
            output_directory=self.temp_dir,
            base_filename="test_video"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        # Verify render job completed successfully
        assert result.status == "completed"
        assert result.error_message is None
        
        # Verify output file was created
        output_file = self.temp_dir / "test_video.mp4"
        assert output_file.exists()
        assert output_file.stat().st_size > 0
        
        # Verify video file properties
        video_info = engine.get_video_info(output_file)
        assert video_info.format == "MP4"
        assert video_info.width == 1920
        assert video_info.height == 1080
        assert video_info.fps == 30
        assert abs(video_info.duration - 60.0) < 1.0  # Within 1 second
    
    def test_waveform_visualization_generation(self):
        """Test waveform visualization generation."""
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1280, "height": 720},
                fps=25,
                visualization_type=VisualizationType.WAVEFORM,
                quality_profile=VideoQualityProfile.BALANCED
            ),
            output_directory=self.temp_dir,
            base_filename="waveform_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Analyze video content for waveform presence
        output_file = self.temp_dir / "waveform_test.mp4"
        video_analysis = engine.analyze_video_content(output_file)
        
        # Verify waveform visualization is present
        assert video_analysis.has_waveform is True
        assert video_analysis.waveform_channels == 2  # Stereo
        assert video_analysis.waveform_color_scheme is not None
    
    def test_spectrum_visualization_generation(self):
        """Test spectrum visualization generation."""
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},
                fps=30,
                visualization_type=VisualizationType.SPECTRUM
            ),
            output_directory=self.temp_dir,
            base_filename="spectrum_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Analyze video content for spectrum presence
        output_file = self.temp_dir / "spectrum_test.mp4"
        video_analysis = engine.analyze_video_content(output_file)
        
        # Verify spectrum visualization is present
        assert video_analysis.has_spectrum is True
        assert video_analysis.spectrum_frequency_range is not None
        assert video_analysis.spectrum_bars > 0
    
    def test_video_background_processing(self):
        """Test video background processing with looping."""
        # Create mock background video file
        background_path = self.temp_dir / "background.mp4"
        self._create_mock_video_file(background_path, duration=30.0)  # Shorter than mix
        
        background = VideoBackground(
            type=BackgroundType.VIDEO,
            source_path=background_path,
            loop_behavior=LoopBehavior.SEAMLESS,
            scaling=ScalingMode.FIT
        )
        
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},
                fps=30,
                visualization_type=VisualizationType.WAVEFORM,
                background=background
            ),
            output_directory=self.temp_dir,
            base_filename="background_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify background was processed correctly
        output_file = self.temp_dir / "background_test.mp4"
        video_analysis = engine.analyze_video_content(output_file)
        
        # Background should loop seamlessly
        assert video_analysis.has_background is True
        assert video_analysis.background_loops >= 2  # Should loop at least twice
    
    def test_image_background_processing(self):
        """Test static image background processing."""
        # Create mock background image
        background_path = self.temp_dir / "background.jpg"
        self._create_mock_image_file(background_path)
        
        background = VideoBackground(
            type=BackgroundType.IMAGE,
            source_path=background_path,
            scaling=ScalingMode.FILL
        )
        
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1280, "height": 720},
                fps=30,
                visualization_type=VisualizationType.SPECTRUM,
                background=background
            ),
            output_directory=self.temp_dir,
            base_filename="image_bg_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify image background was applied
        output_file = self.temp_dir / "image_bg_test.mp4"
        video_analysis = engine.analyze_video_content(output_file)
        
        assert video_analysis.has_background is True
        assert video_analysis.background_type == "image"
    
    def test_image_sequence_background_processing(self):
        """Test image sequence background processing."""
        # Create mock image sequence directory
        sequence_dir = self.temp_dir / "sequence"
        sequence_dir.mkdir()
        
        # Create numbered image files
        for i in range(10):
            image_path = sequence_dir / f"frame_{i:03d}.jpg"
            self._create_mock_image_file(image_path)
        
        background = VideoBackground(
            type=BackgroundType.IMAGE_SEQUENCE,
            source_path=sequence_dir,
            loop_behavior=LoopBehavior.FADE,
            scaling=ScalingMode.STRETCH
        )
        
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.AVI,
                resolution={"width": 1920, "height": 1080},
                fps=25,
                background=background
            ),
            output_directory=self.temp_dir,
            base_filename="sequence_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify image sequence was processed
        output_file = self.temp_dir / "sequence_test.avi"
        video_analysis = engine.analyze_video_content(output_file)
        
        assert video_analysis.has_background is True
        assert video_analysis.background_type == "image_sequence"
        assert video_analysis.sequence_frame_count == 10
    
    def test_video_quality_profiles(self):
        """Test different video quality profiles produce different file sizes."""
        base_config = {
            "format": VideoFormat.MP4,
            "resolution": {"width": 1920, "height": 1080},
            "fps": 30,
            "visualization_type": VisualizationType.WAVEFORM
        }
        
        file_sizes = {}
        
        # Test each quality profile
        for profile in [VideoQualityProfile.WEB, VideoQualityProfile.BALANCED, VideoQualityProfile.HIGH]:
            output_config = OutputConfig(
                video_output=VideoOutputConfig(
                    **base_config,
                    quality_profile=profile
                ),
                output_directory=self.temp_dir,
                base_filename=f"quality_{profile.value}"
            )
            
            engine = RenderEngine()
            result = engine.render(self.sample_mix_plan, output_config)
            
            assert result.status == "completed"
            
            output_file = self.temp_dir / f"quality_{profile.value}.mp4"
            file_sizes[profile] = output_file.stat().st_size
        
        # Verify file size ordering: web < balanced < high
        assert file_sizes[VideoQualityProfile.WEB] < file_sizes[VideoQualityProfile.BALANCED]
        assert file_sizes[VideoQualityProfile.BALANCED] < file_sizes[VideoQualityProfile.HIGH]
    
    def test_video_codec_compatibility(self):
        """Test different video codec compatibility."""
        codecs_to_test = [VideoCodec.H264, VideoCodec.H265]
        
        for codec in codecs_to_test:
            output_config = OutputConfig(
                video_output=VideoOutputConfig(
                    format=VideoFormat.MP4,
                    resolution={"width": 1280, "height": 720},
                    fps=30,
                    codec=codec
                ),
                output_directory=self.temp_dir,
                base_filename=f"codec_{codec.value}"
            )
            
            engine = RenderEngine()
            result = engine.render(self.sample_mix_plan, output_config)
            
            assert result.status == "completed"
            
            # Verify codec was used
            output_file = self.temp_dir / f"codec_{codec.value}.mp4"
            video_info = engine.get_video_info(output_file)
            assert video_info.codec.lower() == codec.value.lower()
    
    def test_audio_video_synchronization(self):
        """Test that audio and video are properly synchronized."""
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},
                fps=30,
                visualization_type=VisualizationType.WAVEFORM
            ),
            output_directory=self.temp_dir,
            base_filename="sync_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Analyze audio-video synchronization
        output_file = self.temp_dir / "sync_test.mp4"
        sync_analysis = engine.analyze_av_sync(output_file)
        
        # Audio and video should be synchronized within acceptable tolerance
        assert abs(sync_analysis.audio_duration - sync_analysis.video_duration) < 0.1
        assert sync_analysis.sync_offset < 0.04  # Within 1 frame at 30fps
    
    def test_video_resolution_validation(self):
        """Test that video resolution requirements are enforced."""
        # Test even dimension requirement
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},  # Even dimensions
                fps=30
            ),
            output_directory=self.temp_dir,
            base_filename="resolution_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify output resolution matches request
        output_file = self.temp_dir / "resolution_test.mp4"
        video_info = engine.get_video_info(output_file)
        assert video_info.width == 1920
        assert video_info.height == 1080
    
    def test_video_progress_reporting(self):
        """Test that video rendering progress is reported correctly."""
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1280, "height": 720},
                fps=30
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
        
        # Verify video processing phase was reported
        video_phases = [update for update in progress_updates 
                       if update.current_phase == "video_processing"]
        assert len(video_phases) > 0
        
        # Verify progress within video phase
        video_progress_values = [update.phase_progress for update in video_phases]
        assert min(video_progress_values) >= 0.0
        assert max(video_progress_values) >= 0.9
    
    def test_video_error_handling(self):
        """Test video rendering error handling."""
        # Invalid resolution (odd dimensions)
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1921, "height": 1081},  # Odd dimensions
                fps=30
            ),
            output_directory=self.temp_dir,
            base_filename="error_test"
        )
        
        engine = RenderEngine()
        
        # Should handle error gracefully
        with pytest.raises(Exception) as exc_info:
            engine.render(self.sample_mix_plan, output_config)
        
        # Verify error message is helpful
        error_message = str(exc_info.value)
        assert "dimension" in error_message.lower() or "resolution" in error_message.lower()
    
    def _create_mock_video_file(self, path: Path, duration: float = 30.0):
        """Create a mock video file for testing."""
        # This would create a simple test video file
        # Implementation would use moviepy or similar to create actual video
        path.write_bytes(b"MOCK_VIDEO_DATA")  # Placeholder
    
    def _create_mock_image_file(self, path: Path):
        """Create a mock image file for testing."""
        # This would create a simple test image file
        # Implementation would use PIL or similar to create actual image
        path.write_bytes(b"MOCK_IMAGE_DATA")  # Placeholder
