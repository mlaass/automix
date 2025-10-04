"""AudioAnalysis entity model."""

from dataclasses import dataclass


@dataclass
class SegmentFeatures:
    """Features extracted from a segment of audio (start or end).

    Attributes:
        bpm: Segment-specific tempo
        key: Segment-specific key
        energy: Segment energy (0.0-1.0)
        spectral_centroid: Brightness in Hz
        spectral_rolloff: Spectral rolloff in Hz
        zero_crossing_rate: Zero crossing rate (0.0-1.0)
        rms_energy: RMS amplitude
        beat_grid: Beat positions in seconds
    """

    bpm: float
    key: str
    energy: float
    spectral_centroid: float
    spectral_rolloff: float
    zero_crossing_rate: float
    rms_energy: float
    beat_grid: list[float]

    def __post_init__(self) -> None:
        """Validate segment features after initialization."""
        if self.bpm <= 0:
            raise ValueError(f"BPM must be positive: {self.bpm}")

        if not (0 <= self.energy <= 1):
            raise ValueError(f"Energy must be in range 0-1: {self.energy}")

        if self.spectral_centroid < 0:
            raise ValueError(f"Spectral centroid must be positive: {self.spectral_centroid}")

        if self.spectral_rolloff < 0:
            raise ValueError(f"Spectral rolloff must be positive: {self.spectral_rolloff}")

        if not (0 <= self.zero_crossing_rate <= 1):
            raise ValueError(f"ZCR must be in range 0-1: {self.zero_crossing_rate}")

        if self.rms_energy < 0:
            raise ValueError(f"RMS energy must be positive: {self.rms_energy}")

        if not all(t >= 0 for t in self.beat_grid):
            raise ValueError("Beat grid timestamps must be non-negative")

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "bpm": self.bpm,
            "key": self.key,
            "energy": self.energy,
            "spectral_centroid": self.spectral_centroid,
            "spectral_rolloff": self.spectral_rolloff,
            "zero_crossing_rate": self.zero_crossing_rate,
            "rms_energy": self.rms_energy,
            "beat_grid": self.beat_grid,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SegmentFeatures":
        """Create SegmentFeatures from dictionary."""
        return cls(
            bpm=data["bpm"],
            key=data["key"],
            energy=data["energy"],
            spectral_centroid=data["spectral_centroid"],
            spectral_rolloff=data["spectral_rolloff"],
            zero_crossing_rate=data["zero_crossing_rate"],
            rms_energy=data["rms_energy"],
            beat_grid=data["beat_grid"],
        )


@dataclass
class GlobalFeatures:
    """Whole-track analysis features.

    Attributes:
        bpm: Median BPM across track
        key: Dominant key
        mode: Major/minor
        energy: Mean energy (0-1)
        loudness_lufs: Integrated loudness
        spectral_centroid_mean: Mean brightness
    """

    bpm: float
    key: str
    mode: str
    energy: float
    loudness_lufs: float
    spectral_centroid_mean: float

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "bpm": self.bpm,
            "key": self.key,
            "mode": self.mode,
            "energy": self.energy,
            "loudness_lufs": self.loudness_lufs,
            "spectral_centroid_mean": self.spectral_centroid_mean,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "GlobalFeatures":
        """Create GlobalFeatures from dictionary."""
        return cls(
            bpm=data["bpm"],
            key=data["key"],
            mode=data["mode"],
            energy=data["energy"],
            loudness_lufs=data["loudness_lufs"],
            spectral_centroid_mean=data["spectral_centroid_mean"],
        )


@dataclass
class AudioAnalysis:
    """Detailed analysis results for a track.

    Contains both global and segment-specific features.

    Attributes:
        start_segment: First 30s analysis
        end_segment: Last 30s analysis
    """

    start_segment: SegmentFeatures
    end_segment: SegmentFeatures

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "start_segment": self.start_segment.to_dict(),
            "end_segment": self.end_segment.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AudioAnalysis":
        """Create AudioAnalysis from dictionary."""
        return cls(
            start_segment=SegmentFeatures.from_dict(data["start_segment"]),
            end_segment=SegmentFeatures.from_dict(data["end_segment"]),
        )
