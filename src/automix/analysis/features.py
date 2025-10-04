"""Audio feature extraction using librosa."""

import logging
from pathlib import Path

import librosa
import numpy as np
import pyloudnorm as pyln

from automix.models.analysis import SegmentFeatures

logger = logging.getLogger(__name__)


def extract_segment_features(
    y: np.ndarray,
    sr: int,
    segment_start: float = 0.0,
    segment_duration: float = 30.0,
) -> SegmentFeatures:
    """Extract features from a segment of audio.

    Args:
        y: Audio time series
        sr: Sample rate
        segment_start: Segment start time in seconds
        segment_duration: Segment duration in seconds (default 30s)

    Returns:
        SegmentFeatures with extracted features
    """
    # Extract segment
    start_sample = int(segment_start * sr)
    end_sample = int((segment_start + segment_duration) * sr)
    segment = y[start_sample:end_sample]

    # Normalize audio
    segment = librosa.util.normalize(segment)

    # BPM and beat tracking
    tempo, beats = librosa.beat.beat_track(y=segment, sr=sr)
    beat_times = librosa.frames_to_time(beats, sr=sr)
    beat_grid = [segment_start + t for t in beat_times.tolist()]

    # Key detection using chromagram
    chroma = librosa.feature.chroma_cqt(y=segment, sr=sr)
    chroma_mean = np.mean(chroma, axis=1)
    key_index = np.argmax(chroma_mean)
    keys = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    key = keys[key_index]

    # Energy (RMS)
    rms = librosa.feature.rms(y=segment)[0]
    energy = float(np.mean(rms))

    # Spectral features
    spectral_centroid = librosa.feature.spectral_centroid(y=segment, sr=sr)[0]
    spectral_rolloff = librosa.feature.spectral_rolloff(y=segment, sr=sr)[0]
    zcr = librosa.feature.zero_crossing_rate(segment)[0]

    return SegmentFeatures(
        bpm=float(tempo),
        key=key,
        energy=min(1.0, energy * 2.0),  # Normalize to 0-1 range
        spectral_centroid=float(np.mean(spectral_centroid)),
        spectral_rolloff=float(np.mean(spectral_rolloff)),
        zero_crossing_rate=float(np.mean(zcr)),
        rms_energy=float(np.mean(rms)),
        beat_grid=beat_grid,
    )


def extract_track_features(
    file_path: Path,
    segment_duration: int = 30,
) -> tuple[np.ndarray, int, SegmentFeatures, SegmentFeatures, float, float]:
    """Extract features from an audio track.

    Args:
        file_path: Path to audio file
        segment_duration: Duration of start/end segments in seconds

    Returns:
        Tuple of (audio, sample_rate, start_segment, end_segment, duration, loudness_lufs)
    """
    logger.debug(f"Loading audio file: {file_path}")

    # Load audio
    y, sr = librosa.load(file_path, sr=None, mono=True)
    duration = float(len(y) / sr)

    logger.debug(f"Audio loaded: {duration:.2f}s, {sr} Hz")

    # Handle short tracks (< 30s)
    if duration < segment_duration:
        logger.warning(f"Track is shorter than {segment_duration}s, analyzing entire track")
        start_segment = extract_segment_features(y, sr, 0.0, duration)
        end_segment = start_segment
    else:
        # Extract start segment (first 30s)
        start_segment = extract_segment_features(y, sr, 0.0, segment_duration)

        # Extract end segment (last 30s)
        end_start_time = duration - segment_duration
        end_segment = extract_segment_features(y, sr, end_start_time, segment_duration)

    # Loudness analysis
    meter = pyln.Meter(sr)
    loudness_lufs = float(meter.integrated_loudness(y))

    return y, sr, start_segment, end_segment, duration, loudness_lufs


def detect_key_with_mode(chroma: np.ndarray) -> tuple[str, str]:
    """Detect musical key and mode from chromagram.

    Uses Krumhansl-Schmuckler key profiles for template matching.

    Args:
        chroma: Chromagram feature matrix

    Returns:
        Tuple of (key, mode) where mode is "major" or "minor"
    """
    # Krumhansl-Schmuckler key profiles
    major_profile = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    minor_profile = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])

    # Normalize profiles
    major_profile = major_profile / np.sum(major_profile)
    minor_profile = minor_profile / np.sum(minor_profile)

    # Average chroma across time
    chroma_mean = np.mean(chroma, axis=1)
    chroma_mean = chroma_mean / np.sum(chroma_mean)

    keys = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

    max_corr = -1
    best_key = 'C'
    best_mode = 'major'

    # Test all keys in major and minor
    for i in range(12):
        # Rotate profile to match key
        major_rotated = np.roll(major_profile, i)
        minor_rotated = np.roll(minor_profile, i)

        # Correlation
        major_corr = np.corrcoef(chroma_mean, major_rotated)[0, 1]
        minor_corr = np.corrcoef(chroma_mean, minor_rotated)[0, 1]

        if major_corr > max_corr:
            max_corr = major_corr
            best_key = keys[i]
            best_mode = 'major'

        if minor_corr > max_corr:
            max_corr = minor_corr
            best_key = keys[i]
            best_mode = 'minor'

    return best_key, best_mode
