"""Sequence entity model."""

from dataclasses import dataclass


@dataclass
class SequenceEntry:
    """A single entry in the mix sequence.

    Attributes:
        position: Zero-based index
        track_id: Track reference
        start_time: Mix timeline position (seconds)
        cue_in: Track start point (seconds)
        cue_out: Track end point (seconds)
        target_loudness: Normalization target (LUFS)
    """

    position: int
    track_id: str
    start_time: float
    cue_in: float
    cue_out: float
    target_loudness: float

    def __post_init__(self) -> None:
        """Validate sequence entry after initialization."""
        if self.position < 0:
            raise ValueError(f"Position must be non-negative: {self.position}")

        if self.start_time < 0:
            raise ValueError(f"Start time must be non-negative: {self.start_time}")

        if self.cue_in < 0:
            raise ValueError(f"Cue in must be non-negative: {self.cue_in}")

        if self.cue_out <= self.cue_in:
            raise ValueError(f"Cue out must be greater than cue in: {self.cue_out} <= {self.cue_in}")

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "position": self.position,
            "track_id": self.track_id,
            "start_time": self.start_time,
            "cue_in": self.cue_in,
            "cue_out": self.cue_out,
            "target_loudness": self.target_loudness,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SequenceEntry":
        """Create SequenceEntry from dictionary."""
        return cls(
            position=data["position"],
            track_id=data["track_id"],
            start_time=data["start_time"],
            cue_in=data["cue_in"],
            cue_out=data["cue_out"],
            target_loudness=data["target_loudness"],
        )


@dataclass
class Sequence:
    """Ordered list of tracks with positioning and timing information.

    Attributes:
        entries: Ordered track list
    """

    entries: list[SequenceEntry]

    def __post_init__(self) -> None:
        """Validate sequence after initialization."""
        if not self.entries:
            raise ValueError("Sequence must have at least one entry")

        # Validate position values are sequential
        expected_positions = list(range(len(self.entries)))
        actual_positions = [entry.position for entry in self.entries]
        if actual_positions != expected_positions:
            raise ValueError(
                f"Position values must be sequential starting from 0: {actual_positions}"
            )

        # Validate track IDs are unique
        track_ids = [entry.track_id for entry in self.entries]
        if len(track_ids) != len(set(track_ids)):
            raise ValueError("Track IDs must be unique in sequence")

        # Validate start times are non-decreasing
        start_times = [entry.start_time for entry in self.entries]
        if start_times != sorted(start_times):
            raise ValueError("Start times must be non-decreasing")

    def to_dict(self) -> list[dict]:
        """Convert to list of dictionaries for JSON serialization."""
        return [entry.to_dict() for entry in self.entries]

    @classmethod
    def from_dict(cls, data: list[dict]) -> "Sequence":
        """Create Sequence from list of dictionaries."""
        return cls(entries=[SequenceEntry.from_dict(entry) for entry in data])
