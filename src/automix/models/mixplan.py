"""MixPlan entity model with schema validation."""

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from jsonschema import validate

from automix.models.sequence import Sequence
from automix.models.track import Track
from automix.models.transition import Transition


@dataclass
class Metadata:
    """Mix plan metadata.

    Attributes:
        version: Schema version (semver)
        created_at: Creation timestamp (ISO 8601)
        total_duration: Mix duration (seconds)
        num_tracks: Track count
        name: Mix name (optional, defaults to "AutoMix Session")
        artist: Mix artist (optional, defaults to "Unknown Artist")
        analysis_settings: Analysis parameters (optional)
    """

    version: str
    created_at: str
    total_duration: float
    num_tracks: int
    name: str = "AutoMix Session"
    artist: str = "Unknown Artist"
    analysis_settings: dict | None = None

    def __post_init__(self) -> None:
        """Validate metadata."""
        if self.total_duration < 0:
            raise ValueError(f"total_duration must be non-negative: {self.total_duration}")

        if self.num_tracks < 1:
            raise ValueError(f"num_tracks must be at least 1: {self.num_tracks}")

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        result = {
            "version": self.version,
            "created_at": self.created_at,
            "total_duration": self.total_duration,
            "num_tracks": self.num_tracks,
            "name": self.name,
            "artist": self.artist,
        }
        if self.analysis_settings:
            result["analysis_settings"] = self.analysis_settings
        return result

    @classmethod
    def from_dict(cls, data: dict) -> "Metadata":
        """Create Metadata from dictionary."""
        return cls(
            version=data["version"],
            created_at=data["created_at"],
            total_duration=data["total_duration"],
            num_tracks=data["num_tracks"],
            name=data.get("name", "AutoMix Session"),
            artist=data.get("artist", "Unknown Artist"),
            analysis_settings=data.get("analysis_settings"),
        )


@dataclass
class MixPlan:
    """Complete specification document for rendering a DJ mix.

    Attributes:
        metadata: Plan metadata
        tracks: All tracks in mix
        sequence: Track ordering
        transitions: Transition specs
    """

    metadata: Metadata
    tracks: list[Track]
    sequence: Sequence
    transitions: list[Transition]

    def __post_init__(self) -> None:
        """Validate mix plan after initialization."""
        # Validate track count matches metadata
        if len(self.tracks) != self.metadata.num_tracks:
            raise ValueError(
                f"Track count mismatch: metadata says {self.metadata.num_tracks}, "
                f"but got {len(self.tracks)}"
            )

        # Validate transition count
        expected_transitions = max(0, self.metadata.num_tracks - 1)
        if len(self.transitions) != expected_transitions:
            raise ValueError(
                f"Transition count should be {expected_transitions}, "
                f"but got {len(self.transitions)}"
            )

        # Validate track IDs are unique
        track_ids = [track.id for track in self.tracks]
        if len(track_ids) != len(set(track_ids)):
            raise ValueError("Track IDs must be unique")

        # Validate sequence references existing tracks
        sequence_track_ids = [entry.track_id for entry in self.sequence.entries]
        for track_id in sequence_track_ids:
            if track_id not in track_ids:
                raise ValueError(f"Sequence references non-existent track: {track_id}")

        # Validate transition references existing tracks
        for transition in self.transitions:
            if transition.from_track not in track_ids:
                raise ValueError(f"Transition references non-existent track: {transition.from_track}")
            if transition.to_track not in track_ids:
                raise ValueError(f"Transition references non-existent track: {transition.to_track}")

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "metadata": self.metadata.to_dict(),
            "tracks": [track.to_dict() for track in self.tracks],
            "sequence": self.sequence.to_dict(),
            "transitions": [transition.to_dict() for transition in self.transitions],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MixPlan":
        """Create MixPlan from dictionary."""
        return cls(
            metadata=Metadata.from_dict(data["metadata"]),
            tracks=[Track.from_dict(track) for track in data["tracks"]],
            sequence=Sequence.from_dict(data["sequence"]),
            transitions=[Transition.from_dict(transition) for transition in data["transitions"]],
        )

    def validate_schema(self, schema_path: Path | None = None) -> None:
        """Validate mix plan against JSON schema.

        Args:
            schema_path: Path to schema file (defaults to bundled schema)

        Raises:
            ValidationError: If validation fails
        """
        if schema_path is None:
            # Use bundled schema
            schema_path = Path(__file__).parents[1] / "schemas" / "mixplan_schema.json"

        with open(schema_path) as f:
            schema = json.load(f)

        validate(instance=self.to_dict(), schema=schema)

    def to_json(self, output_path: Path, validate_output: bool = True) -> None:
        """Write mix plan to JSON file.

        Args:
            output_path: Output file path
            validate_output: Whether to validate before writing (default: True)

        Raises:
            ValidationError: If validation fails and validate_output is True
        """
        if validate_output:
            self.validate_schema()

        with open(output_path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def from_json(cls, input_path: Path) -> "MixPlan":
        """Load mix plan from JSON file.

        Args:
            input_path: Input file path

        Returns:
            MixPlan instance
        """
        with open(input_path) as f:
            data = json.load(f)

        return cls.from_dict(data)

    @classmethod
    def create_empty(
        cls,
        version: str = "1.0.0",
        analysis_settings: dict | None = None,
    ) -> "MixPlan":
        """Create an empty mix plan with just metadata.

        This is useful for building a mix plan incrementally.

        Args:
            version: Schema version
            analysis_settings: Optional analysis settings

        Returns:
            Empty MixPlan
        """
        metadata = Metadata(
            version=version,
            created_at=datetime.now().isoformat(),
            total_duration=0.0,
            num_tracks=0,
            analysis_settings=analysis_settings,
        )

        # Create minimal valid structure
        return cls(
            metadata=metadata,
            tracks=[],
            sequence=Sequence(entries=[]),
            transitions=[],
        )
