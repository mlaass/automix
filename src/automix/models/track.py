"""Track entity model."""

from dataclasses import dataclass

from automix.models.analysis import AudioAnalysis


@dataclass
class Track:
    """Represents a single audio file with metadata and analyzed musical features.

    Attributes:
        id: Unique identifier (e.g., "track_001")
        file_path: Absolute path to audio file
        duration: Track duration in seconds
        bpm: Detected tempo (beats per minute)
        key: Musical key (e.g., "Am", "C#", "Gmaj")
        mode: Major or minor
        energy: Overall energy level (0.0-1.0)
        loudness_lufs: Integrated loudness in LUFS
        title: Song title (optional, from metadata or filename)
        artist: Artist name (optional, from metadata)
        analysis: Detailed audio analysis results
    """

    id: str
    file_path: str
    duration: float
    bpm: float
    key: str
    mode: str
    energy: float
    loudness_lufs: float
    analysis: AudioAnalysis
    title: str | None = None
    artist: str | None = None

    def __post_init__(self) -> None:
        """Validate track data after initialization."""
        # Validate ID pattern
        if not self.id.startswith("track_"):
            raise ValueError(f"Track ID must start with 'track_': {self.id}")

        # Validate duration
        if self.duration <= 0:
            raise ValueError(f"Duration must be positive: {self.duration}")

        # Validate BPM (allow any positive value)
        if self.bpm <= 0:
            raise ValueError(f"BPM must be positive: {self.bpm}")

        # Validate energy range
        if not (0 <= self.energy <= 1):
            raise ValueError(f"Energy must be in range 0-1: {self.energy}")

        # Validate mode
        if self.mode not in ("major", "minor"):
            raise ValueError(f"Mode must be 'major' or 'minor': {self.mode}")

    def to_dict(self) -> dict:
        """Convert track to dictionary for JSON serialization."""
        result = {
            "id": self.id,
            "file_path": self.file_path,
            "duration": self.duration,
            "bpm": self.bpm,
            "key": self.key,
            "mode": self.mode,
            "energy": self.energy,
            "loudness_lufs": self.loudness_lufs,
            "analysis": self.analysis.to_dict(),
        }
        # Only include title/artist if not None
        if self.title is not None:
            result["title"] = self.title
        if self.artist is not None:
            result["artist"] = self.artist
        return result

    @classmethod
    def from_dict(cls, data: dict) -> "Track":
        """Create Track from dictionary."""
        return cls(
            id=data["id"],
            file_path=data["file_path"],
            duration=data["duration"],
            bpm=data["bpm"],
            key=data["key"],
            mode=data["mode"],
            energy=data["energy"],
            loudness_lufs=data["loudness_lufs"],
            analysis=AudioAnalysis.from_dict(data["analysis"]),
            title=data.get("title"),
            artist=data.get("artist"),
        )
