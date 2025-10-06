"""Integration tests for metadata generation.

These tests validate the complete metadata generation pipeline including
cue sheets, tracklists, timestamps, and chapter markers.
"""

import pytest
from pathlib import Path
import tempfile

from automix.render import RenderEngine
from automix.models.output import OutputConfig, AudioOutputConfig, MetadataOutputConfig
from automix.models.enums import AudioFormat, TimestampFormat


class TestMetadataGeneration:
    """Test metadata generation integration."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Create sample mix plan with detailed track information
        self.sample_mix_plan = {
            "metadata": {
                "version": "1.0",
                "total_duration": 180.0,
                "num_tracks": 3,
                "mix_title": "Test Mix Session",
                "artist": "DJ Test",
                "date": "2025-10-04"
            },
            "tracks": [
                {
                    "id": "track_001",
                    "file_path": "artist1_song1.wav",
                    "duration": 60.0,
                    "title": "First Song",
                    "artist": "Artist One",
                    "album": "Album A",
                    "bpm": 128.0,
                    "key": "C"
                },
                {
                    "id": "track_002",
                    "file_path": "artist2_song2.wav", 
                    "duration": 60.0,
                    "title": "Second Song",
                    "artist": "Artist Two",
                    "album": "Album B",
                    "bpm": 130.0,
                    "key": "G"
                },
                {
                    "id": "track_003",
                    "file_path": "artist3_song3.wav",
                    "duration": 60.0,
                    "title": "Third Song",
                    "artist": "Artist Three",
                    "album": "Album C",
                    "bpm": 125.0,
                    "key": "Am"
                }
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0},
                {"position": 1, "track_id": "track_002", "start_time": 50.0},
                {"position": 2, "track_id": "track_003", "start_time": 100.0}
            ],
            "transitions": [
                {
                    "from_track": "track_001",
                    "to_track": "track_002",
                    "type": "GRADUAL_BLEND",
                    "duration": 10.0,
                    "start_time": 45.0
                },
                {
                    "from_track": "track_002", 
                    "to_track": "track_003",
                    "type": "QUICK_CUT",
                    "duration": 2.0,
                    "start_time": 98.0
                }
            ]
        }
    
    def test_cue_sheet_generation(self):
        """Test CUE sheet generation with proper formatting."""
        # NOTE: This test MUST FAIL initially (implementation not ready)
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            metadata_output=MetadataOutputConfig(
                generate_cuesheet=True,
                generate_tracklist=False,
                generate_chapters=False,
                generate_timestamps=False
            ),
            output_directory=self.temp_dir,
            base_filename="cue_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify CUE file was created
        cue_file = self.temp_dir / "cue_test.cue"
        assert cue_file.exists()
        
        # Verify CUE file content
        cue_content = cue_file.read_text()
        
        # Check CUE file structure
        assert 'TITLE "Test Mix Session"' in cue_content
        assert 'PERFORMER "DJ Test"' in cue_content
        assert 'FILE "cue_test.wav" WAVE' in cue_content
        
        # Check track entries
        assert 'TRACK 01 AUDIO' in cue_content
        assert 'TITLE "First Song"' in cue_content
        assert 'PERFORMER "Artist One"' in cue_content
        assert 'INDEX 01 00:00:00' in cue_content
        
        assert 'TRACK 02 AUDIO' in cue_content
        assert 'TITLE "Second Song"' in cue_content
        assert 'PERFORMER "Artist Two"' in cue_content
        
        assert 'TRACK 03 AUDIO' in cue_content
        assert 'TITLE "Third Song"' in cue_content
        assert 'PERFORMER "Artist Three"' in cue_content
    
    def test_tracklist_generation(self):
        """Test tracklist generation with track information."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.MP3,
                sample_rate=44100,
                bitrate=320
            ),
            metadata_output=MetadataOutputConfig(
                generate_cuesheet=False,
                generate_tracklist=True,
                generate_chapters=False,
                generate_timestamps=False
            ),
            output_directory=self.temp_dir,
            base_filename="tracklist_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify tracklist file was created
        tracklist_file = self.temp_dir / "tracklist_test_tracklist.txt"
        assert tracklist_file.exists()
        
        # Verify tracklist content
        tracklist_content = tracklist_file.read_text()
        
        # Check header information
        assert "Test Mix Session" in tracklist_content
        assert "DJ Test" in tracklist_content
        assert "2025-10-04" in tracklist_content
        
        # Check track listings
        assert "1. Artist One - First Song" in tracklist_content
        assert "2. Artist Two - Second Song" in tracklist_content
        assert "3. Artist Three - Third Song" in tracklist_content
        
        # Check timing information
        assert "00:00" in tracklist_content  # Start time of first track
        assert "00:50" in tracklist_content  # Start time of second track
        assert "01:40" in tracklist_content  # Start time of third track
    
    def test_timestamp_generation_text_format(self):
        """Test timestamp generation in text format."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.FLAC,
                sample_rate=44100,
                bit_depth=24
            ),
            metadata_output=MetadataOutputConfig(
                generate_cuesheet=False,
                generate_tracklist=False,
                generate_chapters=False,
                generate_timestamps=True,
                timestamp_format=TimestampFormat.TEXT,
                include_transitions=False
            ),
            output_directory=self.temp_dir,
            base_filename="timestamp_text_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify timestamp file was created
        timestamp_file = self.temp_dir / "timestamp_text_test_timestamps.txt"
        assert timestamp_file.exists()
        
        # Verify timestamp content (text format)
        timestamp_content = timestamp_file.read_text()
        
        # Check basic format (track start times and titles only by default)
        assert "00:00:00 - First Song" in timestamp_content
        assert "00:00:50 - Second Song" in timestamp_content
        assert "00:01:40 - Third Song" in timestamp_content
        
        # Should NOT include transition info (include_transitions=False)
        assert "transition" not in timestamp_content.lower()
        assert "crossfade" not in timestamp_content.lower()
    
    def test_timestamp_generation_markdown_format(self):
        """Test timestamp generation in markdown format."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            metadata_output=MetadataOutputConfig(
                generate_cuesheet=False,
                generate_tracklist=False,
                generate_chapters=False,
                generate_timestamps=True,
                timestamp_format=TimestampFormat.MARKDOWN,
                include_transitions=True
            ),
            output_directory=self.temp_dir,
            base_filename="timestamp_md_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify timestamp file was created
        timestamp_file = self.temp_dir / "timestamp_md_test_timestamps.md"
        assert timestamp_file.exists()
        
        # Verify timestamp content (markdown format)
        timestamp_content = timestamp_file.read_text()
        
        # Check markdown formatting
        assert "# Test Mix Session" in timestamp_content
        assert "## Tracklist" in timestamp_content
        
        # Check track entries with markdown formatting
        assert "### 1. First Song" in timestamp_content
        assert "**Artist:** Artist One" in timestamp_content
        assert "**Time:** 00:00:00" in timestamp_content
        
        # Should include transition info (include_transitions=True)
        assert "**Transition:**" in timestamp_content or "## Transitions" in timestamp_content
    
    def test_chapter_markers_generation(self):
        """Test chapter markers generation."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.MP3,
                sample_rate=44100,
                bitrate=256
            ),
            metadata_output=MetadataOutputConfig(
                generate_cuesheet=False,
                generate_tracklist=False,
                generate_chapters=True,
                generate_timestamps=False
            ),
            output_directory=self.temp_dir,
            base_filename="chapters_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify chapter file was created
        chapter_file = self.temp_dir / "chapters_test_chapters.txt"
        assert chapter_file.exists()
        
        # Verify chapter content
        chapter_content = chapter_file.read_text()
        
        # Check chapter format (compatible with media players)
        assert "CHAPTER01=00:00:00.000" in chapter_content
        assert "CHAPTER01NAME=First Song" in chapter_content
        
        assert "CHAPTER02=00:00:50.000" in chapter_content
        assert "CHAPTER02NAME=Second Song" in chapter_content
        
        assert "CHAPTER03=00:01:40.000" in chapter_content
        assert "CHAPTER03NAME=Third Song" in chapter_content
    
    def test_all_metadata_files_generation(self):
        """Test generation of all metadata files together."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            metadata_output=MetadataOutputConfig(
                generate_cuesheet=True,
                generate_tracklist=True,
                generate_chapters=True,
                generate_timestamps=True,
                timestamp_format=TimestampFormat.MARKDOWN,
                include_transitions=True
            ),
            output_directory=self.temp_dir,
            base_filename="all_metadata_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify all metadata files were created
        cue_file = self.temp_dir / "all_metadata_test.cue"
        tracklist_file = self.temp_dir / "all_metadata_test_tracklist.txt"
        timestamp_file = self.temp_dir / "all_metadata_test_timestamps.md"
        chapter_file = self.temp_dir / "all_metadata_test_chapters.txt"
        
        assert cue_file.exists()
        assert tracklist_file.exists()
        assert timestamp_file.exists()
        assert chapter_file.exists()
        
        # Verify all files have content
        assert cue_file.stat().st_size > 0
        assert tracklist_file.stat().st_size > 0
        assert timestamp_file.stat().st_size > 0
        assert chapter_file.stat().st_size > 0
    
    def test_metadata_with_transitions_included(self):
        """Test metadata generation with transition information included."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            metadata_output=MetadataOutputConfig(
                generate_timestamps=True,
                timestamp_format=TimestampFormat.TEXT,
                include_transitions=True
            ),
            output_directory=self.temp_dir,
            base_filename="transitions_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify timestamp file includes transition info
        timestamp_file = self.temp_dir / "transitions_test_timestamps.txt"
        timestamp_content = timestamp_file.read_text()
        
        # Should include transition details
        assert "GRADUAL_BLEND" in timestamp_content or "Gradual Blend" in timestamp_content
        assert "QUICK_CUT" in timestamp_content or "Quick Cut" in timestamp_content
        assert "10.0s" in timestamp_content or "10s" in timestamp_content  # Transition duration
    
    def test_metadata_selective_generation(self):
        """Test selective metadata generation (only some types)."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.MP3,
                sample_rate=44100,
                bitrate=320
            ),
            metadata_output=MetadataOutputConfig(
                generate_cuesheet=True,
                generate_tracklist=False,  # Disabled
                generate_chapters=True,
                generate_timestamps=False  # Disabled
            ),
            output_directory=self.temp_dir,
            base_filename="selective_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify only enabled files were created
        cue_file = self.temp_dir / "selective_test.cue"
        tracklist_file = self.temp_dir / "selective_test_tracklist.txt"
        timestamp_file = self.temp_dir / "selective_test_timestamps.txt"
        chapter_file = self.temp_dir / "selective_test_chapters.txt"
        
        assert cue_file.exists()  # Enabled
        assert not tracklist_file.exists()  # Disabled
        assert not timestamp_file.exists()  # Disabled
        assert chapter_file.exists()  # Enabled
    
    def test_metadata_with_missing_track_info(self):
        """Test metadata generation when some track info is missing."""
        # Mix plan with incomplete track information
        incomplete_mix_plan = {
            "metadata": {
                "version": "1.0",
                "total_duration": 120.0,
                "num_tracks": 2
            },
            "tracks": [
                {
                    "id": "track_001",
                    "file_path": "track1.wav",
                    "duration": 60.0,
                    "title": "Known Song",
                    "artist": "Known Artist"
                },
                {
                    "id": "track_002",
                    "file_path": "track2.wav",
                    "duration": 60.0
                    # Missing title and artist
                }
            ],
            "sequence": [
                {"position": 0, "track_id": "track_001", "start_time": 0.0},
                {"position": 1, "track_id": "track_002", "start_time": 50.0}
            ],
            "transitions": []
        }
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            metadata_output=MetadataOutputConfig(
                generate_tracklist=True,
                generate_timestamps=True
            ),
            output_directory=self.temp_dir,
            base_filename="incomplete_test"
        )
        
        engine = RenderEngine()
        result = engine.render(incomplete_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify metadata handles missing information gracefully
        tracklist_file = self.temp_dir / "incomplete_test_tracklist.txt"
        tracklist_content = tracklist_file.read_text()
        
        # Should include known information
        assert "Known Artist - Known Song" in tracklist_content
        
        # Should handle missing information appropriately
        assert "track2.wav" in tracklist_content or "Unknown" in tracklist_content
    
    def test_metadata_file_encoding(self):
        """Test that metadata files use proper text encoding."""
        # Mix plan with unicode characters
        unicode_mix_plan = {
            "metadata": {
                "version": "1.0",
                "total_duration": 60.0,
                "num_tracks": 1,
                "mix_title": "Tëst Mïx with Ünicødé",
                "artist": "DJ Tëst"
            },
            "tracks": [
                {
                    "id": "track_001",
                    "file_path": "unicode_track.wav",
                    "duration": 60.0,
                    "title": "Sông with Spëcial Chärs",
                    "artist": "Artïst Nämé"
                }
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
            metadata_output=MetadataOutputConfig(
                generate_cuesheet=True,
                generate_tracklist=True
            ),
            output_directory=self.temp_dir,
            base_filename="unicode_test"
        )
        
        engine = RenderEngine()
        result = engine.render(unicode_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify unicode characters are properly handled
        cue_file = self.temp_dir / "unicode_test.cue"
        cue_content = cue_file.read_text(encoding='utf-8')
        
        assert "Tëst Mïx with Ünicødé" in cue_content
        assert "DJ Tëst" in cue_content
        assert "Sông with Spëcial Chärs" in cue_content
        assert "Artïst Nämé" in cue_content
    
    def test_metadata_timing_accuracy(self):
        """Test that metadata timing information is accurate."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            metadata_output=MetadataOutputConfig(
                generate_cuesheet=True,
                generate_timestamps=True
            ),
            output_directory=self.temp_dir,
            base_filename="timing_test"
        )
        
        engine = RenderEngine()
        result = engine.render(self.sample_mix_plan, output_config)
        
        assert result.status == "completed"
        
        # Verify timing accuracy in CUE file
        cue_file = self.temp_dir / "timing_test.cue"
        cue_content = cue_file.read_text()
        
        # Check precise timing (CUE format: MM:SS:FF where FF is frames)
        assert "INDEX 01 00:00:00" in cue_content  # First track at 0:00
        assert "INDEX 01 00:50:00" in cue_content  # Second track at 0:50
        assert "INDEX 01 01:40:00" in cue_content  # Third track at 1:40
        
        # Verify timing accuracy in timestamp file
        timestamp_file = self.temp_dir / "timing_test_timestamps.txt"
        timestamp_content = timestamp_file.read_text()
        
        assert "00:00:00" in timestamp_content
        assert "00:00:50" in timestamp_content
        assert "00:01:40" in timestamp_content
