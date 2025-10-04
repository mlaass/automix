"""Analyzer orchestration class."""

import hashlib
import json
import logging
from pathlib import Path

from automix.analysis.features import detect_key_with_mode, extract_track_features
from automix.models.analysis import AudioAnalysis
from automix.models.track import Track

logger = logging.getLogger(__name__)


class Analyzer:
    """Orchestrates audio analysis for tracks.

    Handles caching, file validation, and feature extraction.
    """

    def __init__(
        self,
        cache_dir: Path | None = None,
        use_cache: bool = True,
        segment_duration: int = 30,
    ):
        """Initialize Analyzer.

        Args:
            cache_dir: Directory for cache files (default: ~/.automix/cache)
            use_cache: Whether to use caching (default: True)
            segment_duration: Duration of start/end segments in seconds (default: 30)
        """
        self.use_cache = use_cache
        self.segment_duration = segment_duration

        if cache_dir is None:
            cache_dir = Path.home() / ".automix" / "cache"

        self.cache_dir = cache_dir
        if self.use_cache:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Cache directory: {self.cache_dir}")

    def _get_file_hash(self, file_path: Path) -> str:
        """Calculate SHA-256 hash of file contents.

        Args:
            file_path: Path to file

        Returns:
            Hex digest of file hash
        """
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            # Read in chunks to handle large files
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    def _get_cache_path(self, file_hash: str) -> Path:
        """Get cache file path for a given file hash.

        Args:
            file_hash: SHA-256 hash of audio file

        Returns:
            Path to cache file
        """
        return self.cache_dir / f"{file_hash}.json"

    def _load_from_cache(self, file_hash: str) -> dict | None:
        """Load analysis results from cache.

        Args:
            file_hash: SHA-256 hash of audio file

        Returns:
            Cached analysis dict or None if not found
        """
        if not self.use_cache:
            return None

        cache_path = self._get_cache_path(file_hash)
        if cache_path.exists():
            logger.debug(f"Cache hit: {cache_path}")
            with open(cache_path) as f:
                return json.load(f)

        logger.debug(f"Cache miss: {file_hash}")
        return None

    def _save_to_cache(self, file_hash: str, analysis_data: dict) -> None:
        """Save analysis results to cache.

        Args:
            file_hash: SHA-256 hash of audio file
            analysis_data: Analysis results to cache
        """
        if not self.use_cache:
            return

        cache_path = self._get_cache_path(file_hash)
        with open(cache_path, "w") as f:
            json.dump(analysis_data, f, indent=2)

        logger.debug(f"Cached analysis: {cache_path}")

    def analyze_track(self, file_path: Path, track_id: str) -> Track:
        """Analyze an audio track and create Track model.

        Args:
            file_path: Path to audio file
            track_id: Unique track identifier

        Returns:
            Track with analysis results

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file format is unsupported
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Audio file not found: {file_path}")

        # Check cache
        file_hash = self._get_file_hash(file_path)
        cached_data = self._load_from_cache(file_hash)

        if cached_data:
            logger.info(f"Using cached analysis for {file_path.name}")
            # Add file_path and id (not cached)
            cached_data["file_path"] = str(file_path)
            cached_data["id"] = track_id
            return Track.from_dict(cached_data)

        # Perform analysis
        logger.info(f"Analyzing {file_path.name}...")

        try:
            y, sr, start_segment, end_segment, duration, loudness = extract_track_features(
                file_path, self.segment_duration
            )
        except Exception as e:
            raise ValueError(f"Failed to analyze {file_path}: {e}") from e

        # Use start segment for global BPM/key/energy
        # Could be improved with whole-track analysis
        bpm = start_segment.bpm
        key = start_segment.key
        energy = start_segment.energy

        # Detect mode using chromagram
        import librosa
        chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
        _, mode = detect_key_with_mode(chroma)

        # Extract title and artist from filename (metadata extraction could be added)
        title = file_path.stem
        artist = "Unknown Artist"

        # Create Track
        track = Track(
            id=track_id,
            file_path=str(file_path),
            duration=duration,
            bpm=bpm,
            key=key,
            mode=mode,
            energy=energy,
            loudness_lufs=loudness,
            analysis=AudioAnalysis(
                start_segment=start_segment,
                end_segment=end_segment,
            ),
            title=title,
            artist=artist,
        )

        # Cache results (without id and file_path to make cache reusable)
        cache_data = track.to_dict()
        del cache_data["id"]
        del cache_data["file_path"]
        self._save_to_cache(file_hash, cache_data)

        return track

    def analyze_folder(
        self,
        folder_path: Path,
        supported_formats: tuple[str, ...] = (".mp3", ".wav", ".flac", ".ogg"),
    ) -> list[Track]:
        """Analyze all audio files in a folder.

        Args:
            folder_path: Path to folder containing audio files
            supported_formats: Tuple of supported file extensions

        Returns:
            List of analyzed tracks

        Raises:
            FileNotFoundError: If folder doesn't exist
        """
        if not folder_path.exists() or not folder_path.is_dir():
            raise FileNotFoundError(f"Folder not found: {folder_path}")

        # Find all audio files
        audio_files = []
        for ext in supported_formats:
            audio_files.extend(folder_path.glob(f"*{ext}"))

        if not audio_files:
            logger.warning(f"No audio files found in {folder_path}")
            return []

        logger.info(f"Found {len(audio_files)} audio files")

        # Analyze each track
        tracks = []
        for idx, file_path in enumerate(sorted(audio_files), start=1):
            track_id = f"track_{idx:03d}"
            try:
                track = self.analyze_track(file_path, track_id)
                tracks.append(track)
            except Exception as e:
                logger.error(f"Failed to analyze {file_path.name}: {e}")
                continue

        return tracks
