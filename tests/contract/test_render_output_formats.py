"""Contract tests for output file format validation.

These tests validate that the renderer produces output files in the correct
formats with proper metadata and quality settings.
"""

import pytest
from pathlib import Path
import tempfile
import json

from automix.render import RenderEngine
from automix.models.output import OutputConfig, AudioOutputConfig, VideoOutputConfig
from automix.models.enums import AudioFormat, VideoFormat, VideoQualityProfile


class TestOutputFileFormats:
    """Test output file format contracts."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Sample mix plan for testing
        self.mix_plan = {
            "metadata": {"version": "1.0", "total_duration": 60.0, "num_tracks": 1},
            "tracks": [
                {"id": "track_001", "file_path": "test.wav", "duration": 60.0}
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0}
            ],
            "transitions": []
        }
    
    def test_wav_audio_output_format(self):
        """Test that WAV audio output format is correctly generated."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        engine = RenderEngine()
        
        # This should produce a WAV file
        # NOTE: This test MUST FAIL initially (implementation not ready)
        result = engine.render(self.mix_plan, output_config)
        
        # Verify WAV file was created
        wav_file = self.temp_dir / "test_output.wav"
        assert wav_file.exists()
        
        # Verify file has correct format properties
        audio_info = engine.get_audio_info(wav_file)
        assert audio_info.format == "WAV"
        assert audio_info.sample_rate == 44100
        assert audio_info.bit_depth == 16
    
    def test_mp3_audio_output_format(self):
        """Test that MP3 audio output format is correctly generated."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.MP3,
                sample_rate=44100,
                bitrate=320
            ),
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        engine = RenderEngine()
        result = engine.render(self.mix_plan, output_config)
        
        # Verify MP3 file was created
        mp3_file = self.temp_dir / "test_output.mp3"
        assert mp3_file.exists()
        
        # Verify file has correct format properties
        audio_info = engine.get_audio_info(mp3_file)
        assert audio_info.format == "MP3"
        assert audio_info.bitrate == 320
    
    def test_flac_audio_output_format(self):
        """Test that FLAC audio output format is correctly generated."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.FLAC,
                sample_rate=96000,
                bit_depth=24
            ),
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        engine = RenderEngine()
        result = engine.render(self.mix_plan, output_config)
        
        # Verify FLAC file was created
        flac_file = self.temp_dir / "test_output.flac"
        assert flac_file.exists()
        
        # Verify file has correct format properties
        audio_info = engine.get_audio_info(flac_file)
        assert audio_info.format == "FLAC"
        assert audio_info.sample_rate == 96000
        assert audio_info.bit_depth == 24
    
    def test_ogg_audio_output_format(self):
        """Test that OGG audio output format is correctly generated."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.OGG,
                sample_rate=48000,
                bitrate=256
            ),
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        engine = RenderEngine()
        result = engine.render(self.mix_plan, output_config)
        
        # Verify OGG file was created
        ogg_file = self.temp_dir / "test_output.ogg"
        assert ogg_file.exists()
        
        # Verify file has correct format properties
        audio_info = engine.get_audio_info(ogg_file)
        assert audio_info.format == "OGG"
        assert audio_info.bitrate == 256
    
    def test_mp4_video_output_format(self):
        """Test that MP4 video output format is correctly generated."""
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},
                fps=30,
                quality_profile=VideoQualityProfile.BALANCED
            ),
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        engine = RenderEngine()
        result = engine.render(self.mix_plan, output_config)
        
        # Verify MP4 file was created
        mp4_file = self.temp_dir / "test_output.mp4"
        assert mp4_file.exists()
        
        # Verify file has correct format properties
        video_info = engine.get_video_info(mp4_file)
        assert video_info.format == "MP4"
        assert video_info.width == 1920
        assert video_info.height == 1080
        assert video_info.fps == 30
    
    def test_avi_video_output_format(self):
        """Test that AVI video output format is correctly generated."""
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.AVI,
                resolution={"width": 1280, "height": 720},
                fps=25
            ),
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        engine = RenderEngine()
        result = engine.render(self.mix_plan, output_config)
        
        # Verify AVI file was created
        avi_file = self.temp_dir / "test_output.avi"
        assert avi_file.exists()
        
        # Verify file has correct format properties
        video_info = engine.get_video_info(avi_file)
        assert video_info.format == "AVI"
        assert video_info.width == 1280
        assert video_info.height == 720
    
    def test_mov_video_output_format(self):
        """Test that MOV video output format is correctly generated."""
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MOV,
                resolution={"width": 3840, "height": 2160},
                fps=60
            ),
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        engine = RenderEngine()
        result = engine.render(self.mix_plan, output_config)
        
        # Verify MOV file was created
        mov_file = self.temp_dir / "test_output.mov"
        assert mov_file.exists()
        
        # Verify file has correct format properties
        video_info = engine.get_video_info(mov_file)
        assert video_info.format == "MOV"
        assert video_info.width == 3840
        assert video_info.height == 2160
    
    def test_both_audio_and_video_output(self):
        """Test that both audio and video files are generated when requested."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},
                fps=30
            ),
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        engine = RenderEngine()
        result = engine.render(self.mix_plan, output_config)
        
        # Verify both files were created
        wav_file = self.temp_dir / "test_output.wav"
        mp4_file = self.temp_dir / "test_output.mp4"
        
        assert wav_file.exists()
        assert mp4_file.exists()
        
        # Verify both files have matching duration
        audio_info = engine.get_audio_info(wav_file)
        video_info = engine.get_video_info(mp4_file)
        
        assert abs(audio_info.duration - video_info.duration) < 0.1  # Within 100ms
    
    def test_metadata_files_generated(self):
        """Test that metadata files are generated by default."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        engine = RenderEngine()
        result = engine.render(self.mix_plan, output_config)
        
        # Verify metadata files were created
        cue_file = self.temp_dir / "test_output.cue"
        tracklist_file = self.temp_dir / "test_output_tracklist.txt"
        timestamp_file = self.temp_dir / "test_output_timestamps.txt"
        
        assert cue_file.exists()
        assert tracklist_file.exists() 
        assert timestamp_file.exists()
        
        # Verify CUE file has correct format
        cue_content = cue_file.read_text()
        assert "FILE" in cue_content
        assert "TRACK" in cue_content
        assert "INDEX" in cue_content
    
    def test_quality_profile_affects_file_size(self):
        """Test that different quality profiles produce different file sizes."""
        base_config = {
            "video_output": VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},
                fps=30
            ),
            "output_directory": self.temp_dir,
        }
        
        engine = RenderEngine()
        file_sizes = {}
        
        # Test different quality profiles
        for profile in [VideoQualityProfile.WEB, VideoQualityProfile.BALANCED, VideoQualityProfile.HIGH]:
            config = OutputConfig(
                **base_config,
                video_output=VideoOutputConfig(
                    **base_config["video_output"].__dict__,
                    quality_profile=profile
                ),
                base_filename=f"test_output_{profile.value}"
            )
            
            result = engine.render(self.mix_plan, config)
            
            output_file = self.temp_dir / f"test_output_{profile.value}.mp4"
            assert output_file.exists()
            
            file_sizes[profile] = output_file.stat().st_size
        
        # Verify file size ordering: web < balanced < high
        assert file_sizes[VideoQualityProfile.WEB] < file_sizes[VideoQualityProfile.BALANCED]
        assert file_sizes[VideoQualityProfile.BALANCED] < file_sizes[VideoQualityProfile.HIGH]
    
    def test_loudness_normalization_applied(self):
        """Test that loudness normalization is correctly applied."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16,
                loudness_target=-16.0
            ),
            output_directory=self.temp_dir,
            base_filename="test_output"
        )
        
        engine = RenderEngine()
        result = engine.render(self.mix_plan, output_config)
        
        # Verify output file meets loudness target
        wav_file = self.temp_dir / "test_output.wav"
        assert wav_file.exists()
        
        # Measure actual loudness
        audio_info = engine.get_audio_info(wav_file)
        measured_lufs = engine.measure_loudness(wav_file)
        
        # Should be within ±0.5 LUFS of target
        assert abs(measured_lufs - (-16.0)) < 0.5
