"""CLI integration tests.

This module tests the command-line interface integration with the rendering
engine, ensuring proper argument parsing, progress display, and error handling.
"""

import json
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import pytest
from click.testing import CliRunner

from automix.cli.render import main
from automix.models.render import RenderJob
from automix.models.output import OutputConfig
from automix.exceptions import ValidationError, AudioProcessingError


class TestCLIIntegration:
    """Test CLI integration with rendering engine."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test files."""
        temp_dir = Path(tempfile.mkdtemp())
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def sample_mix_plan_file(self, temp_dir):
        """Create a sample mix plan file for testing."""
        mix_plan = {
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
        
        mix_plan_file = temp_dir / "test_mix.json"
        with open(mix_plan_file, 'w') as f:
            json.dump(mix_plan, f)
        
        return mix_plan_file
    
    @pytest.fixture
    def mock_successful_render(self):
        """Mock a successful render result."""
        mock_result = Mock(spec=RenderJob)
        mock_result.job_id = "test-job-123"
        mock_result.status.value = "completed"
        mock_result.duration = 120.0
        mock_result.render_time = 45.0
        mock_result.output_files = [
            "/tmp/test_mix.wav",
            "/tmp/test_mix.cue",
            "/tmp/test_mix_tracklist.txt"
        ]
        return mock_result
    
    def test_basic_audio_render_command(self, sample_mix_plan_file, mock_successful_render):
        """Test basic audio rendering command."""
        runner = CliRunner()
        
        with patch('automix.render.RenderEngine.render', return_value=mock_successful_render):
            result = runner.invoke(main, [
                str(sample_mix_plan_file),
                '--audio',
                '--format', 'wav',
                '--sample-rate', '44100'
            ])
        
        assert result.exit_code == 0
        
        # Should output JSON result
        output_lines = result.output.strip().split('\n')
        json_output = output_lines[-1]  # Last line should be JSON
        
        output_data = json.loads(json_output)
        assert output_data['status'] == 'completed'
        assert output_data['job_id'] == 'test-job-123'
        assert len(output_data['output_files']) == 3
    
    def test_video_render_command(self, sample_mix_plan_file, mock_successful_render):
        """Test video rendering command."""
        runner = CliRunner()
        
        with patch('automix.render.RenderEngine.render', return_value=mock_successful_render):
            result = runner.invoke(main, [
                str(sample_mix_plan_file),
                '--video',
                '--format', 'mp4',
                '--resolution', '1280x720',
                '--fps', '30',
                '--visualization', 'waveform'
            ])
        
        assert result.exit_code == 0
        
        # Verify JSON output
        output_lines = result.output.strip().split('\n')
        json_output = output_lines[-1]
        output_data = json.loads(json_output)
        assert output_data['status'] == 'completed'
    
    def test_both_audio_video_render(self, sample_mix_plan_file, mock_successful_render):
        """Test rendering both audio and video."""
        runner = CliRunner()
        
        with patch('automix.render.RenderEngine.render', return_value=mock_successful_render):
            result = runner.invoke(main, [
                str(sample_mix_plan_file),
                '--both',
                '--sample-rate', '48000',
                '--resolution', '1920x1080',
                '--quality', 'high'
            ])
        
        assert result.exit_code == 0
        
        # Verify successful completion
        output_data = json.loads(result.output.strip().split('\n')[-1])
        assert output_data['status'] == 'completed'
    
    def test_verbose_output(self, sample_mix_plan_file, mock_successful_render):
        """Test verbose output mode."""
        runner = CliRunner()
        
        with patch('automix.render.RenderEngine.render', return_value=mock_successful_render):
            result = runner.invoke(main, [
                str(sample_mix_plan_file),
                '--audio',
                '--verbose'
            ])
        
        assert result.exit_code == 0
        
        # Verbose mode should include detailed output
        output = result.output
        assert "Mix plan loaded" in output
        assert "Starting render process" in output
        assert "Rendering completed successfully" in output
        assert "Job ID:" in output
        assert "Output files:" in output
    
    def test_quiet_output(self, sample_mix_plan_file, mock_successful_render):
        """Test quiet output mode."""
        runner = CliRunner()
        
        with patch('automix.render.RenderEngine.render', return_value=mock_successful_render):
            result = runner.invoke(main, [
                str(sample_mix_plan_file),
                '--audio',
                '--quiet'
            ])
        
        assert result.exit_code == 0
        
        # Quiet mode should only output JSON
        output_lines = result.output.strip().split('\n')
        assert len(output_lines) == 1  # Only JSON output
        
        output_data = json.loads(output_lines[0])
        assert output_data['status'] == 'completed'
    
    def test_output_directory_option(self, sample_mix_plan_file, temp_dir, mock_successful_render):
        """Test output directory option."""
        runner = CliRunner()
        
        output_dir = temp_dir / "output"
        output_dir.mkdir()
        
        with patch('automix.render.RenderEngine.render', return_value=mock_successful_render):
            result = runner.invoke(main, [
                str(sample_mix_plan_file),
                '--audio',
                '--output-dir', str(output_dir)
            ])
        
        assert result.exit_code == 0
    
    def test_custom_output_filename(self, sample_mix_plan_file, temp_dir, mock_successful_render):
        """Test custom output filename."""
        runner = CliRunner()
        
        output_file = temp_dir / "custom_mix.wav"
        
        with patch('automix.render.RenderEngine.render', return_value=mock_successful_render):
            result = runner.invoke(main, [
                str(sample_mix_plan_file),
                '--audio',
                '--output', str(output_file)
            ])
        
        assert result.exit_code == 0
    
    def test_audio_format_options(self, sample_mix_plan_file, mock_successful_render):
        """Test various audio format options."""
        runner = CliRunner()
        
        formats_to_test = ['wav', 'mp3', 'flac', 'ogg']
        
        for fmt in formats_to_test:
            with patch('automix.render.RenderEngine.render', return_value=mock_successful_render):
                result = runner.invoke(main, [
                    str(sample_mix_plan_file),
                    '--audio',
                    '--format', fmt,
                    '--sample-rate', '44100',
                    '--bit-depth', '16'
                ])
            
            assert result.exit_code == 0, f"Failed for format {fmt}"
    
    def test_video_format_options(self, sample_mix_plan_file, mock_successful_render):
        """Test various video format options."""
        runner = CliRunner()
        
        formats_to_test = ['mp4', 'avi', 'mov']
        
        for fmt in formats_to_test:
            with patch('automix.render.RenderEngine.render', return_value=mock_successful_render):
                result = runner.invoke(main, [
                    str(sample_mix_plan_file),
                    '--video',
                    '--format', fmt,
                    '--resolution', '1280x720',
                    '--fps', '30'
                ])
            
            assert result.exit_code == 0, f"Failed for format {fmt}"
    
    def test_progress_display_integration(self, sample_mix_plan_file):
        """Test progress display integration with render engine."""
        runner = CliRunner()
        
        progress_updates = []
        
        def mock_render(mix_plan, output_config):
            # Simulate progress updates
            engine = MagicMock()
            engine.progress_tracker = MagicMock()
            
            # Simulate calling the progress callback
            if hasattr(output_config, '_progress_callback'):
                callback = output_config._progress_callback
                if callback:
                    callback({
                        'current_phase': 'audio_processing',
                        'overall_progress': 0.5,
                        'elapsed_time': 30.0,
                        'current_track': 'Track One'
                    })
            
            # Return mock result
            mock_result = Mock()
            mock_result.job_id = "test-job"
            mock_result.status.value = "completed"
            mock_result.duration = 120.0
            mock_result.render_time = 45.0
            mock_result.output_files = ["/tmp/test.wav"]
            return mock_result
        
        with patch('automix.render.RenderEngine') as mock_engine_class:
            mock_engine = Mock()
            mock_engine.render = mock_render
            mock_engine_class.return_value = mock_engine
            
            result = runner.invoke(main, [
                str(sample_mix_plan_file),
                '--audio',
                '--verbose'
            ])
        
        assert result.exit_code == 0
    
    def test_validation_error_handling(self, temp_dir):
        """Test CLI handling of validation errors."""
        runner = CliRunner()
        
        # Create invalid mix plan
        invalid_mix_plan = {"version": "1.0"}  # Missing required fields
        mix_plan_file = temp_dir / "invalid_mix.json"
        with open(mix_plan_file, 'w') as f:
            json.dump(invalid_mix_plan, f)
        
        result = runner.invoke(main, [
            str(mix_plan_file),
            '--audio'
        ])
        
        assert result.exit_code == 2  # Validation error exit code
        
        # Should output error JSON
        error_data = json.loads(result.output.strip())
        assert error_data['status'] == 'failed'
        assert error_data['error_type'] == 'validation'
    
    def test_file_not_found_error(self):
        """Test CLI handling of file not found errors."""
        runner = CliRunner()
        
        result = runner.invoke(main, [
            '/nonexistent/file.json',
            '--audio'
        ])
        
        assert result.exit_code == 3  # File not found exit code
        
        # Should output error JSON
        error_data = json.loads(result.output.strip())
        assert error_data['status'] == 'failed'
        assert error_data['error_type'] == 'file_not_found'
    
    def test_processing_error_handling(self, sample_mix_plan_file):
        """Test CLI handling of processing errors."""
        runner = CliRunner()
        
        with patch('automix.render.RenderEngine.render') as mock_render:
            mock_render.side_effect = AudioProcessingError(
                "Failed to process audio",
                error_code="AUDIO_001"
            )
            
            result = runner.invoke(main, [
                str(sample_mix_plan_file),
                '--audio'
            ])
        
        assert result.exit_code == 5  # AutoMix processing error exit code
        
        # Should output error JSON
        error_data = json.loads(result.output.strip())
        assert error_data['status'] == 'failed'
        assert error_data['error_type'] == 'processing'
    
    def test_conflicting_flags_validation(self, sample_mix_plan_file):
        """Test validation of conflicting CLI flags."""
        runner = CliRunner()
        
        result = runner.invoke(main, [
            str(sample_mix_plan_file),
            '--verbose',
            '--quiet'
        ])
        
        assert result.exit_code == 2  # Validation error
        
        error_data = json.loads(result.output.strip())
        assert error_data['status'] == 'failed'
        assert 'verbose' in error_data['message'] and 'quiet' in error_data['message']
    
    def test_invalid_resolution_format(self, sample_mix_plan_file):
        """Test validation of invalid resolution format."""
        runner = CliRunner()
        
        result = runner.invoke(main, [
            str(sample_mix_plan_file),
            '--video',
            '--resolution', 'invalid_format'
        ])
        
        assert result.exit_code == 2  # Validation error
        
        error_data = json.loads(result.output.strip())
        assert error_data['status'] == 'failed'
        assert 'resolution' in error_data['message'].lower()
    
    def test_background_file_validation(self, sample_mix_plan_file):
        """Test validation of background file option."""
        runner = CliRunner()
        
        result = runner.invoke(main, [
            str(sample_mix_plan_file),
            '--video',
            '--background', '/nonexistent/background.mp4'
        ])
        
        assert result.exit_code == 3  # File not found error
        
        error_data = json.loads(result.output.strip())
        assert error_data['status'] == 'failed'
        assert error_data['error_type'] == 'file_not_found'
    
    def test_output_config_creation(self, sample_mix_plan_file, temp_dir):
        """Test that CLI creates correct output configuration."""
        runner = CliRunner()
        
        captured_config = None
        
        def capture_config(mix_plan, output_config):
            nonlocal captured_config
            captured_config = output_config
            
            # Return mock result
            mock_result = Mock()
            mock_result.job_id = "test"
            mock_result.status.value = "completed"
            mock_result.duration = 120.0
            mock_result.render_time = 45.0
            mock_result.output_files = []
            return mock_result
        
        with patch('automix.render.RenderEngine.render', side_effect=capture_config):
            result = runner.invoke(main, [
                str(sample_mix_plan_file),
                '--both',
                '--output-dir', str(temp_dir),
                '--format', 'mp4',
                '--sample-rate', '48000',
                '--bit-depth', '24',
                '--loudness', '-16.0',
                '--resolution', '1920x1080',
                '--fps', '60',
                '--quality', 'high',
                '--visualization', 'spectrum'
            ])
        
        assert result.exit_code == 0
        assert captured_config is not None
        
        # Verify audio config
        assert captured_config.audio_output is not None
        assert captured_config.audio_output.sample_rate == 48000
        assert captured_config.audio_output.bit_depth == 24
        assert captured_config.audio_output.loudness_target == -16.0
        
        # Verify video config
        assert captured_config.video_output is not None
        assert captured_config.video_output.resolution['width'] == 1920
        assert captured_config.video_output.resolution['height'] == 1080
        assert captured_config.video_output.fps == 60
        assert captured_config.video_output.quality_profile.value == 'high'
        assert captured_config.video_output.visualization_type.value == 'spectrum'
        
        # Verify metadata config
        assert captured_config.metadata_output is not None
        assert captured_config.metadata_output.generate_cuesheet == True
    
    def test_default_behavior(self, sample_mix_plan_file, mock_successful_render):
        """Test default CLI behavior when no specific options are provided."""
        runner = CliRunner()
        
        with patch('automix.render.RenderEngine.render', return_value=mock_successful_render):
            result = runner.invoke(main, [str(sample_mix_plan_file)])
        
        assert result.exit_code == 0
        
        # Default should be both audio and video
        output_data = json.loads(result.output.strip().split('\n')[-1])
        assert output_data['status'] == 'completed'
    
    def test_json_output_format(self, sample_mix_plan_file, mock_successful_render):
        """Test that JSON output format is consistent."""
        runner = CliRunner()
        
        with patch('automix.render.RenderEngine.render', return_value=mock_successful_render):
            result = runner.invoke(main, [
                str(sample_mix_plan_file),
                '--audio'
            ])
        
        assert result.exit_code == 0
        
        # Parse JSON output
        json_output = result.output.strip().split('\n')[-1]
        output_data = json.loads(json_output)
        
        # Verify required fields
        required_fields = ['status', 'job_id', 'output_files', 'duration', 'render_time']
        for field in required_fields:
            assert field in output_data
        
        assert output_data['status'] == 'completed'
        assert isinstance(output_data['output_files'], list)
        assert isinstance(output_data['duration'], (int, float))
        assert isinstance(output_data['render_time'], (int, float))
