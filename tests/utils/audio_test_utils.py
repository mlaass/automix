"""Utilities for audio testing."""

import logging
import urllib.request
from pathlib import Path
from typing import Optional

import numpy as np
import soundfile as sf

logger = logging.getLogger(__name__)


class AudioTestManager:
    """Manages test audio files for testing."""
    
    def __init__(self, test_audio_dir: Optional[Path] = None):
        """Initialize test audio manager.
        
        Args:
            test_audio_dir: Directory for test audio files (default: tests/test_audio)
        """
        if test_audio_dir is None:
            test_audio_dir = Path(__file__).parent.parent / "test_audio"
        
        self.test_audio_dir = test_audio_dir
        self.test_audio_dir.mkdir(exist_ok=True)
    
    def get_test_audio_files(self) -> list[Path]:
        """Get list of available test audio files.
        
        Returns:
            List of paths to test audio files
        """
        audio_extensions = [".wav", ".mp3", ".flac", ".ogg"]
        audio_files = []
        
        for ext in audio_extensions:
            audio_files.extend(self.test_audio_dir.glob(f"*{ext}"))
        
        return sorted(audio_files)
    
    def has_test_audio(self) -> bool:
        """Check if test audio files are available.
        
        Returns:
            True if test audio files exist
        """
        return len(self.get_test_audio_files()) > 0
    
    def create_synthetic_audio(
        self,
        filename: str,
        duration: float = 60.0,
        sample_rate: int = 44100,
        frequency: float = 440.0,
        bpm: float = 120.0,
    ) -> Path:
        """Create synthetic audio file for testing.
        
        Args:
            filename: Name of the audio file to create
            duration: Duration in seconds
            sample_rate: Sample rate in Hz
            frequency: Base frequency in Hz
            bpm: Beats per minute for rhythm generation
            
        Returns:
            Path to created audio file
        """
        file_path = self.test_audio_dir / filename
        
        if file_path.exists():
            logger.debug(f"Synthetic audio already exists: {file_path}")
            return file_path
        
        # Generate time array
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        
        # Generate base tone
        audio = np.sin(2 * np.pi * frequency * t)
        
        # Add some harmonic content
        audio += 0.3 * np.sin(2 * np.pi * frequency * 2 * t)
        audio += 0.1 * np.sin(2 * np.pi * frequency * 3 * t)
        
        # Add rhythmic elements (kick drum simulation)
        beat_interval = 60.0 / bpm  # seconds per beat
        for beat_time in np.arange(0, duration, beat_interval):
            beat_start = int(beat_time * sample_rate)
            beat_end = min(beat_start + int(0.1 * sample_rate), len(audio))
            
            # Add kick drum (low frequency burst)
            kick_t = np.linspace(0, 0.1, beat_end - beat_start)
            kick = 0.5 * np.sin(2 * np.pi * 60 * kick_t) * np.exp(-kick_t * 20)
            audio[beat_start:beat_end] += kick
        
        # Add some noise for realism
        noise = 0.02 * np.random.normal(0, 1, len(audio))
        audio += noise
        
        # Normalize
        audio = audio / np.max(np.abs(audio)) * 0.8
        
        # Save as WAV file
        sf.write(file_path, audio, sample_rate)
        logger.info(f"Created synthetic audio: {file_path}")
        
        return file_path
    
    def download_test_audio(self) -> bool:
        """Download free test audio files if none exist.
        
        Returns:
            True if audio files are available after download attempt
        """
        if self.has_test_audio():
            return True
        
        logger.info("No test audio files found, creating synthetic audio...")
        
        # Create a few synthetic test files with different characteristics
        test_files = [
            ("test_120bpm_c_major.wav", 60.0, 44100, 261.63, 120.0),  # C major, 120 BPM
            ("test_140bpm_g_major.wav", 45.0, 44100, 392.00, 140.0),  # G major, 140 BPM
            ("test_100bpm_a_minor.wav", 90.0, 44100, 220.00, 100.0),  # A minor, 100 BPM
        ]
        
        for filename, duration, sr, freq, bpm in test_files:
            try:
                self.create_synthetic_audio(filename, duration, sr, freq, bpm)
            except Exception as e:
                logger.error(f"Failed to create {filename}: {e}")
        
        return self.has_test_audio()
    
    def cleanup_test_audio(self) -> None:
        """Remove all test audio files."""
        for audio_file in self.get_test_audio_files():
            try:
                audio_file.unlink()
                logger.debug(f"Removed test audio: {audio_file}")
            except Exception as e:
                logger.error(f"Failed to remove {audio_file}: {e}")


def create_mock_audio_data(
    duration: float = 30.0,
    sample_rate: int = 22050,
    bpm: float = 120.0,
    key_freq: float = 440.0,
) -> tuple[np.ndarray, int]:
    """Create mock audio data for testing.
    
    Args:
        duration: Duration in seconds
        sample_rate: Sample rate in Hz
        bpm: Beats per minute
        key_freq: Fundamental frequency for key detection
        
    Returns:
        Tuple of (audio_array, sample_rate)
    """
    # Generate time array
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    
    # Generate base audio with clear pitch for key detection
    audio = 0.3 * np.sin(2 * np.pi * key_freq * t)
    
    # Add rhythmic content for BPM detection - make it very pronounced
    beat_interval = 60.0 / bpm
    beat_times = np.arange(0, duration, beat_interval)
    
    for beat_time in beat_times:
        beat_start = int(beat_time * sample_rate)
        # Make kick drum longer and more prominent
        kick_duration = min(0.15, beat_interval * 0.3)  # Up to 30% of beat interval
        beat_end = min(beat_start + int(kick_duration * sample_rate), len(audio))
        
        if beat_end > beat_start:
            # Create very strong kick drum
            beat_t = np.linspace(0, kick_duration, beat_end - beat_start)
            # Multiple frequency components for kick
            kick = (1.2 * np.sin(2 * np.pi * 50 * beat_t) * np.exp(-beat_t * 8) +  # Low freq
                   0.8 * np.sin(2 * np.pi * 80 * beat_t) * np.exp(-beat_t * 12) +  # Mid freq
                   0.4 * np.sin(2 * np.pi * 120 * beat_t) * np.exp(-beat_t * 20))  # Higher freq
            
            audio[beat_start:beat_end] += kick
    
    # Add hi-hat pattern (every half beat)
    hihat_interval = beat_interval / 2
    for hihat_time in np.arange(0, duration, hihat_interval):
        hihat_start = int(hihat_time * sample_rate)
        hihat_end = min(hihat_start + int(0.05 * sample_rate), len(audio))
        
        if hihat_end > hihat_start:
            # High frequency noise burst for hi-hat
            hihat_t = np.linspace(0, 0.05, hihat_end - hihat_start)
            hihat = 0.2 * np.random.normal(0, 1, len(hihat_t)) * np.exp(-hihat_t * 40)
            # Filter to high frequencies
            hihat = hihat * np.sin(2 * np.pi * 8000 * hihat_t)
            audio[hihat_start:hihat_end] += hihat
    
    # Add bass line that follows the rhythm
    bass_freq = key_freq / 4  # Two octaves down
    audio += 0.4 * np.sin(2 * np.pi * bass_freq * t)
    
    # Add some musical variation
    audio += 0.2 * np.sin(2 * np.pi * key_freq * 1.5 * t)  # Perfect fifth
    audio += 0.1 * np.sin(2 * np.pi * key_freq * 2 * t)    # Octave
    
    # Add controlled noise for realism
    audio += 0.03 * np.random.normal(0, 1, len(audio))
    
    # Normalize to prevent clipping
    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = audio / max_val * 0.8
    
    return audio, sample_rate
