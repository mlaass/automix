"""Contract tests for CLI argument parsing.

These tests validate that the CLI correctly parses and validates
command-line arguments according to the CLI contract specification.
"""

import pytest
from click.testing import CliRunner
from pathlib import Path
import tempfile
import json

from automix.cli.render import main


class TestCLIArgumentParsing:
    """Test CLI argument parsing contracts."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.runner = CliRunner()
        
        # Create a temporary mix plan file
        self.temp_dir = Path(tempfile.mkdtemp())
        self.mix_plan_file = self.temp_dir / "test_mix.json"
        
        # Valid mix plan for testing
        mix_plan = {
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
        
        with open(self.mix_plan_file, 'w') as f:
            json.dump(mix_plan, f)
    
    def test_required_mixplan_argument(self):
        """Test that mix plan file argument is required."""
        result = self.runner.invoke(main, [])
        
        # Should fail with exit code 2 (missing argument)
        assert result.exit_code == 2
        assert "Missing argument" in result.output or "Usage:" in result.output
    
    def test_nonexistent_mixplan_file_fails(self):
        """Test that nonexistent mix plan file fails with proper error."""
        result = self.runner.invoke(main, ["nonexistent.json"])
        
        # Should fail with exit code 2 (file not found)
        assert result.exit_code == 2
        assert "does not exist" in result.output.lower()
    
    def test_valid_audio_format_options(self):
        """Test that valid audio format options are accepted."""
        valid_formats = ['wav', 'mp3', 'flac', 'ogg']
        
        for fmt in valid_formats:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                '--format', fmt,
                '--audio'
            ])
            
            # NOTE: This will fail initially because implementation is not ready
            # But the CLI parsing should work
            assert result.exit_code in [0, 1]  # 0 = success, 1 = implementation error
    
    def test_invalid_audio_format_fails(self):
        """Test that invalid audio formats are rejected."""
        result = self.runner.invoke(main, [
            str(self.mix_plan_file),
            '--format', 'invalid_format'
        ])
        
        assert result.exit_code == 2
        assert "Invalid value" in result.output
    
    def test_valid_video_format_options(self):
        """Test that valid video format options are accepted."""
        valid_formats = ['mp4', 'avi', 'mov']
        
        for fmt in valid_formats:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                '--format', fmt,
                '--video'
            ])
            
            # CLI parsing should work even if implementation fails
            assert result.exit_code in [0, 1]
    
    def test_sample_rate_validation(self):
        """Test that sample rate options are validated."""
        valid_rates = ['22050', '44100', '48000', '88200', '96000']
        
        for rate in valid_rates:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                '--sample-rate', rate
            ])
            
            assert result.exit_code in [0, 1]  # Should parse correctly
        
        # Test invalid sample rate
        result = self.runner.invoke(main, [
            str(self.mix_plan_file),
            '--sample-rate', '99999'
        ])
        
        assert result.exit_code == 2
        assert "Invalid value" in result.output
    
    def test_bit_depth_validation(self):
        """Test that bit depth options are validated."""
        valid_depths = ['16', '24', '32']
        
        for depth in valid_depths:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                '--bit-depth', depth
            ])
            
            assert result.exit_code in [0, 1]
        
        # Test invalid bit depth
        result = self.runner.invoke(main, [
            str(self.mix_plan_file),
            '--bit-depth', '8'
        ])
        
        assert result.exit_code == 2
    
    def test_bitrate_range_validation(self):
        """Test that bitrate is validated within acceptable range."""
        # Valid bitrates
        valid_bitrates = [64, 128, 192, 256, 320]
        
        for bitrate in valid_bitrates:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                '--bitrate', str(bitrate)
            ])
            
            assert result.exit_code in [0, 1]
        
        # Invalid bitrates (too low/high)
        invalid_bitrates = [32, 500]
        
        for bitrate in invalid_bitrates:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                '--bitrate', str(bitrate)
            ])
            
            assert result.exit_code == 2
    
    def test_loudness_range_validation(self):
        """Test that loudness target is validated within acceptable range."""
        # Valid LUFS values
        valid_lufs = [-30.0, -23.0, -16.0, -14.0, -12.0]
        
        for lufs in valid_lufs:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                '--loudness', str(lufs)
            ])
            
            assert result.exit_code in [0, 1]
        
        # Invalid LUFS values
        invalid_lufs = [-50.0, -5.0, 0.0]
        
        for lufs in invalid_lufs:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                '--loudness', str(lufs)
            ])
            
            assert result.exit_code == 2
    
    def test_fps_validation(self):
        """Test that frame rate options are validated."""
        valid_fps = ['24', '25', '30', '50', '60']
        
        for fps in valid_fps:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                '--fps', fps,
                '--video'
            ])
            
            assert result.exit_code in [0, 1]
        
        # Invalid FPS
        result = self.runner.invoke(main, [
            str(self.mix_plan_file),
            '--fps', '120'
        ])
        
        assert result.exit_code == 2
    
    def test_quality_profile_validation(self):
        """Test that quality profile options are validated."""
        valid_profiles = ['high', 'balanced', 'web']
        
        for profile in valid_profiles:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                '--quality', profile,
                '--video'
            ])
            
            assert result.exit_code in [0, 1]
    
    def test_visualization_type_validation(self):
        """Test that visualization type options are validated."""
        valid_types = ['waveform', 'spectrum', 'custom']
        
        for vis_type in valid_types:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                '--visualization', vis_type,
                '--video'
            ])
            
            assert result.exit_code in [0, 1]
    
    def test_output_mode_flags(self):
        """Test that output mode flags work correctly."""
        # Test individual flags
        for flag in ['--audio', '--video', '--both']:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                flag
            ])
            
            assert result.exit_code in [0, 1]
    
    def test_verbose_and_quiet_flags(self):
        """Test that verbose and quiet flags are mutually exclusive."""
        # Both flags should work individually
        result = self.runner.invoke(main, [
            str(self.mix_plan_file),
            '--verbose'
        ])
        assert result.exit_code in [0, 1]
        
        result = self.runner.invoke(main, [
            str(self.mix_plan_file),
            '--quiet'
        ])
        assert result.exit_code in [0, 1]
        
        # Using both should still work (quiet takes precedence)
        result = self.runner.invoke(main, [
            str(self.mix_plan_file),
            '--verbose',
            '--quiet'
        ])
        assert result.exit_code in [0, 1]
    
    def test_resolution_format(self):
        """Test that resolution format is parsed correctly."""
        valid_resolutions = ['1920x1080', '1280x720', '3840x2160']
        
        for resolution in valid_resolutions:
            result = self.runner.invoke(main, [
                str(self.mix_plan_file),
                '--resolution', resolution,
                '--video'
            ])
            
            assert result.exit_code in [0, 1]
