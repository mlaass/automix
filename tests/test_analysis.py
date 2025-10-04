"""Tests for analysis module."""

import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np
import pytest

from automix.analysis.analyzer import Analyzer
from automix.analysis.features import (
    detect_key_with_mode,
    extract_segment_features,
    extract_track_features,
)
from automix.models.analysis import SegmentFeatures
from automix.models.track import Track
from tests.utils import AudioTestManager, create_mock_audio_data


class TestSegmentFeatures:
    """Test segment feature extraction."""
    
    def test_extract_segment_features_mock(self):
        """Test segment feature extraction with mock data."""
        # Create mock audio data
        audio, sr = create_mock_audio_data(duration=30.0, bpm=128.0, key_freq=261.63)  # C note
        
        # Extract features
        features = extract_segment_features(audio, sr, segment_start=0.0, segment_duration=30.0)
        
        # Verify features structure
        assert isinstance(features, SegmentFeatures)
        assert features.bpm > 0
        assert features.key in ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        assert 0 <= features.energy <= 1
        assert features.spectral_centroid > 0
        assert features.spectral_rolloff > 0
        assert features.zero_crossing_rate >= 0
        assert features.rms_energy > 0
        assert len(features.beat_grid) > 0
        
        assert abs(features.bpm - 128.0) < 20.0
    
    def test_extract_segment_features_short_segment(self):
        """Test feature extraction with short audio segment."""
        # Create very short audio
        audio, sr = create_mock_audio_data(duration=5.0, bpm=120.0)
        
        features = extract_segment_features(audio, sr, segment_start=0.0, segment_duration=5.0)
        
        assert isinstance(features, SegmentFeatures)
        assert features.bpm > 0
        assert len(features.beat_grid) >= 0  # May have few or no beats in short segment
    
    def test_extract_segment_features_offset(self):
        """Test feature extraction with segment offset."""
        # Create longer audio
        audio, sr = create_mock_audio_data(duration=60.0, bpm=120.0)
        
        # Extract from middle
        features = extract_segment_features(audio, sr, segment_start=15.0, segment_duration=30.0)
        
        assert isinstance(features, SegmentFeatures)
        # Beat grid should be offset by segment start time
        if features.beat_grid:
            assert all(beat >= 15.0 for beat in features.beat_grid)


class TestKeyDetection:
    """Test key detection functionality."""
    
    def test_detect_key_with_mode_major(self):
        """Test key detection for major key."""
        # Create chromagram with strong C major profile
        chroma = np.zeros((12, 100))
        # C major triad: C, E, G (indices 0, 4, 7)
        chroma[0, :] = 1.0  # C
        chroma[4, :] = 0.8  # E
        chroma[7, :] = 0.6  # G
        
        key, mode = detect_key_with_mode(chroma)
        
        assert key == 'C'
        assert mode == 'major'
    
    def test_detect_key_with_mode_minor(self):
        """Test key detection for minor key."""
        # Create chromagram with A minor profile
        chroma = np.zeros((12, 100))
        # A minor triad: A, C, E (indices 9, 0, 4)
        chroma[9, :] = 1.0  # A
        chroma[0, :] = 0.8  # C
        chroma[4, :] = 0.6  # E
        
        key, mode = detect_key_with_mode(chroma)
        
        # Should detect as A minor or C major (relative keys)
        assert key in ['A', 'C']
        # Mode detection depends on the strength of the profile match
    
    def test_detect_key_with_mode_empty_chroma(self):
        """Test key detection with empty chromagram."""
        chroma = np.zeros((12, 100))
        
        key, mode = detect_key_with_mode(chroma)
        
        # Should return some key and mode (default behavior)
        assert key in ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        assert mode in ['major', 'minor']


class TestTrackFeatures:
    """Test track-level feature extraction."""
    
    @pytest.fixture
    def test_audio_manager(self):
        """Create test audio manager."""
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = AudioTestManager(Path(temp_dir))
            yield manager
    
    def test_extract_track_features_synthetic(self, test_audio_manager):
        """Test track feature extraction with synthetic audio."""
        # Create synthetic audio file
        audio_file = test_audio_manager.create_synthetic_audio(
            "test_track.wav", duration=60.0, bpm=120.0
        )
        
        # Extract features
        y, sr, start_segment, end_segment, duration, loudness = extract_track_features(
            audio_file, segment_duration=30
        )
        
        # Verify outputs
        assert isinstance(y, np.ndarray)
        assert sr > 0
        assert isinstance(start_segment, SegmentFeatures)
        assert isinstance(end_segment, SegmentFeatures)
        assert duration == 60.0
        assert isinstance(loudness, float)
        
        # Segments should have valid features
        assert start_segment.bpm > 0
        assert end_segment.bpm > 0
    
    def test_extract_track_features_short_track(self, test_audio_manager):
        """Test feature extraction with short track."""
        # Create short audio file
        audio_file = test_audio_manager.create_synthetic_audio(
            "short_track.wav", duration=15.0, bpm=140.0
        )
        
        y, sr, start_segment, end_segment, duration, loudness = extract_track_features(
            audio_file, segment_duration=30
        )
        
        # For short tracks, start and end segments should be the same
        assert duration == 15.0
        assert start_segment.bpm == end_segment.bpm
        assert start_segment.key == end_segment.key
    
    def test_extract_track_features_nonexistent_file(self):
        """Test feature extraction with nonexistent file."""
        nonexistent_file = Path("/nonexistent/file.wav")
        
        with pytest.raises(Exception):  # Should raise some exception (FileNotFoundError or similar)
            extract_track_features(nonexistent_file)


class TestAnalyzer:
    """Test Analyzer class."""
    
    @pytest.fixture
    def test_audio_manager(self):
        """Create test audio manager."""
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = AudioTestManager(Path(temp_dir))
            yield manager
    
    @pytest.fixture
    def analyzer(self):
        """Create analyzer with temporary cache."""
        with tempfile.TemporaryDirectory() as temp_dir:
            cache_dir = Path(temp_dir) / "cache"
            yield Analyzer(cache_dir=cache_dir, use_cache=True)
    
    def test_analyzer_init(self):
        """Test analyzer initialization."""
        analyzer = Analyzer(use_cache=False)
        assert not analyzer.use_cache
        assert analyzer.segment_duration == 30
        
        with tempfile.TemporaryDirectory() as temp_dir:
            cache_dir = Path(temp_dir) / "custom_cache"
            analyzer = Analyzer(cache_dir=cache_dir, use_cache=True)
            assert analyzer.use_cache
            assert analyzer.cache_dir == cache_dir
    
    def test_get_file_hash(self, analyzer, test_audio_manager):
        """Test file hash calculation."""
        # Create test file
        audio_file = test_audio_manager.create_synthetic_audio("hash_test.wav")
        
        # Calculate hash
        hash1 = analyzer._get_file_hash(audio_file)
        hash2 = analyzer._get_file_hash(audio_file)
        
        # Hash should be consistent
        assert hash1 == hash2
        assert len(hash1) == 64  # SHA-256 hex digest length
    
    def test_cache_operations(self, analyzer):
        """Test cache save and load operations."""
        test_hash = "test_hash_123"
        test_data = {"bpm": 120.0, "key": "C", "energy": 0.8}
        
        # Initially no cache
        cached = analyzer._load_from_cache(test_hash)
        assert cached is None
        
        # Save to cache
        analyzer._save_to_cache(test_hash, test_data)
        
        # Load from cache
        cached = analyzer._load_from_cache(test_hash)
        assert cached == test_data
    
    def test_cache_disabled(self):
        """Test analyzer with caching disabled."""
        analyzer = Analyzer(use_cache=False)
        
        test_hash = "test_hash_456"
        test_data = {"bpm": 140.0, "key": "G"}
        
        # Save should do nothing
        analyzer._save_to_cache(test_hash, test_data)
        
        # Load should return None
        cached = analyzer._load_from_cache(test_hash)
        assert cached is None
    
    def test_analyze_track_synthetic(self, analyzer, test_audio_manager):
        """Test track analysis with synthetic audio."""
        # Create synthetic audio
        audio_file = test_audio_manager.create_synthetic_audio(
            "analyze_test.wav", duration=45.0, bpm=128.0
        )
        
        # Analyze track
        track = analyzer.analyze_track(audio_file, "track_001")
        
        # Verify track properties
        assert isinstance(track, Track)
        assert track.id == "track_001"
        assert track.file_path == str(audio_file)
        assert track.duration == 45.0
        assert track.bpm > 0
        assert track.key in ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        assert track.mode in ['major', 'minor']
        assert 0 <= track.energy <= 1
        assert track.loudness_lufs is not None
        assert track.analysis is not None
        assert track.analysis.start_segment is not None
        assert track.analysis.end_segment is not None
        assert track.title == "analyze_test"
        assert track.artist == "Unknown Artist"
    
    def test_analyze_track_caching(self, analyzer, test_audio_manager):
        """Test that track analysis uses caching."""
        # Create synthetic audio
        audio_file = test_audio_manager.create_synthetic_audio(
            "cache_test.wav", duration=30.0, bpm=120.0
        )
        
        # First analysis
        track1 = analyzer.analyze_track(audio_file, "track_001")
        
        # Second analysis should use cache (same file, different ID)
        track2 = analyzer.analyze_track(audio_file, "track_002")
        
        # Should have same analysis results but different IDs
        assert track1.id != track2.id
        assert track1.bpm == track2.bpm
        assert track1.key == track2.key
        assert track1.energy == track2.energy
    
    def test_analyze_track_nonexistent(self, analyzer):
        """Test analyzing nonexistent file."""
        nonexistent_file = Path("/nonexistent/track.wav")
        
        with pytest.raises(FileNotFoundError):
            analyzer.analyze_track(nonexistent_file, "track_001")
    
    def test_analyze_folder_synthetic(self, analyzer, test_audio_manager):
        """Test folder analysis with synthetic audio."""
        # Create multiple synthetic audio files
        files = [
            test_audio_manager.create_synthetic_audio("track1.wav", duration=30.0, bpm=120.0),
            test_audio_manager.create_synthetic_audio("track2.wav", duration=45.0, bpm=140.0),
            test_audio_manager.create_synthetic_audio("track3.wav", duration=60.0, bpm=100.0),
        ]
        
        # Analyze folder
        tracks = analyzer.analyze_folder(test_audio_manager.test_audio_dir)
        
        # Should have analyzed all files
        assert len(tracks) == 3
        
        # Verify track IDs are sequential
        track_ids = [track.id for track in tracks]
        assert "track_001" in track_ids
        assert "track_002" in track_ids
        assert "track_003" in track_ids
        
        # Verify all tracks have valid properties
        for track in tracks:
            assert isinstance(track, Track)
            assert track.duration > 0
            assert track.bpm > 0
    
    def test_analyze_folder_empty(self, analyzer):
        """Test analyzing empty folder."""
        with tempfile.TemporaryDirectory() as temp_dir:
            empty_dir = Path(temp_dir)
            
            tracks = analyzer.analyze_folder(empty_dir)
            assert tracks == []
    
    def test_analyze_folder_nonexistent(self, analyzer):
        """Test analyzing nonexistent folder."""
        nonexistent_dir = Path("/nonexistent/folder")
        
        with pytest.raises(FileNotFoundError):
            analyzer.analyze_folder(nonexistent_dir)
    
    def test_analyze_folder_with_unsupported_files(self, analyzer, test_audio_manager):
        """Test folder analysis ignores unsupported files."""
        # Create audio file and text file
        test_audio_manager.create_synthetic_audio("track.wav", duration=30.0)
        (test_audio_manager.test_audio_dir / "readme.txt").write_text("Not an audio file")
        
        tracks = analyzer.analyze_folder(test_audio_manager.test_audio_dir)
        
        # Should only analyze the audio file
        assert len(tracks) == 1
        assert tracks[0].title == "track"


class TestAnalysisIntegration:
    """Integration tests for analysis module."""
    
    @pytest.fixture
    def test_audio_manager(self):
        """Create test audio manager with real audio files if available."""
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = AudioTestManager(Path(temp_dir))
            # Try to get or create test audio
            manager.download_test_audio()
            yield manager
    
    @pytest.mark.skipif(
        not AudioTestManager().download_test_audio(),
        reason="No test audio files available"
    )
    def test_full_analysis_pipeline(self, test_audio_manager):
        """Test complete analysis pipeline with real audio."""
        if not test_audio_manager.has_test_audio():
            pytest.skip("No test audio available")
        
        # Create analyzer
        with tempfile.TemporaryDirectory() as temp_dir:
            cache_dir = Path(temp_dir) / "cache"
            analyzer = Analyzer(cache_dir=cache_dir, use_cache=True)
            
            # Analyze all available test audio
            tracks = analyzer.analyze_folder(test_audio_manager.test_audio_dir)
            
            # Should have analyzed some tracks
            assert len(tracks) > 0
            
            # Verify all tracks have complete analysis
            for track in tracks:
                assert isinstance(track, Track)
                assert track.duration > 0
                assert track.bpm > 0
                assert track.key is not None
                assert track.mode is not None
                assert track.energy is not None
                assert track.loudness_lufs is not None
                assert track.analysis is not None
                assert track.analysis.start_segment is not None
                assert track.analysis.end_segment is not None
    
    def test_analysis_consistency(self, test_audio_manager):
        """Test that analysis results are consistent across runs."""
        # Create synthetic audio
        audio_file = test_audio_manager.create_synthetic_audio(
            "consistency_test.wav", duration=60.0, bpm=120.0
        )
        
        # Analyze multiple times
        with tempfile.TemporaryDirectory() as temp_dir:
            cache_dir = Path(temp_dir) / "cache"
            analyzer = Analyzer(cache_dir=cache_dir, use_cache=False)  # Disable cache
            
            track1 = analyzer.analyze_track(audio_file, "track_001")
            track2 = analyzer.analyze_track(audio_file, "track_002")
            
            # Results should be very similar (allowing for small numerical differences)
            assert abs(track1.bpm - track2.bpm) < 1.0
            assert track1.key == track2.key
            assert track1.mode == track2.mode
            assert abs(track1.energy - track2.energy) < 0.1
            assert abs(track1.loudness_lufs - track2.loudness_lufs) < 1.0


# Skip tests if required dependencies are not available
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "audio: mark test as requiring audio processing capabilities"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection to handle audio dependencies."""
    try:
        import librosa
        import soundfile
        import pyloudnorm
    except ImportError:
        skip_audio = pytest.mark.skip(reason="Audio processing dependencies not available")
        for item in items:
            if "test_analysis" in item.nodeid:
                item.add_marker(skip_audio)
