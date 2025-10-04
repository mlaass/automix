"""Transition entity model."""

from dataclasses import dataclass
from enum import Enum


class TransitionType(str, Enum):
    """Types of transitions between tracks."""

    GRADUAL_BLEND = "GRADUAL_BLEND"
    BEATMATCH_MIX = "BEATMATCH_MIX"
    ENERGY_TRANSITION = "ENERGY_TRANSITION"
    SHARP_CUT = "SHARP_CUT"


@dataclass
class VolumePoint:
    """Volume automation point.

    Attributes:
        time: Time offset within transition (seconds)
        from_level: Source track volume (0.0-1.0)
        to_level: Destination track volume (0.0-1.0)
    """

    time: float
    from_level: float
    to_level: float

    def __post_init__(self) -> None:
        """Validate volume point after initialization."""
        if self.time < 0:
            raise ValueError(f"Time must be non-negative: {self.time}")

        if not (0 <= self.from_level <= 1):
            raise ValueError(f"from_level must be in range 0-1: {self.from_level}")

        if not (0 <= self.to_level <= 1):
            raise ValueError(f"to_level must be in range 0-1: {self.to_level}")

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "time": self.time,
            "from_level": self.from_level,
            "to_level": self.to_level,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "VolumePoint":
        """Create VolumePoint from dictionary."""
        return cls(
            time=data["time"],
            from_level=data["from_level"],
            to_level=data["to_level"],
        )


@dataclass
class FilterSweep:
    """EQ filter sweep parameters.

    Attributes:
        start: Start frequency in Hz
        end: End frequency in Hz
        curve: Sweep curve type
    """

    start: float
    end: float
    curve: str

    def __post_init__(self) -> None:
        """Validate filter sweep after initialization."""
        if not (20 <= self.start <= 20000):
            raise ValueError(f"Start frequency must be in range 20-20000: {self.start}")

        if not (20 <= self.end <= 20000):
            raise ValueError(f"End frequency must be in range 20-20000: {self.end}")

        if self.curve not in ("linear", "exponential"):
            raise ValueError(f"Curve must be 'linear' or 'exponential': {self.curve}")

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "start": self.start,
            "end": self.end,
            "curve": self.curve,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "FilterSweep":
        """Create FilterSweep from dictionary."""
        return cls(
            start=data["start"],
            end=data["end"],
            curve=data["curve"],
        )


@dataclass
class EQTransition:
    """EQ sweep parameters for transition.

    Attributes:
        from_highpass: High-pass filter sweep on source track (optional)
        to_lowpass: Low-pass filter sweep on destination track (optional)
    """

    from_highpass: FilterSweep | None = None
    to_lowpass: FilterSweep | None = None

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        result = {}
        if self.from_highpass:
            result["from_highpass"] = self.from_highpass.to_dict()
        if self.to_lowpass:
            result["to_lowpass"] = self.to_lowpass.to_dict()
        return result

    @classmethod
    def from_dict(cls, data: dict) -> "EQTransition":
        """Create EQTransition from dictionary."""
        return cls(
            from_highpass=FilterSweep.from_dict(data["from_highpass"]) if "from_highpass" in data else None,
            to_lowpass=FilterSweep.from_dict(data["to_lowpass"]) if "to_lowpass" in data else None,
        )


@dataclass
class TransitionParameters:
    """Transition-specific parameters.

    Attributes:
        crossfade_curve: Fade curve type
        beat_align: Use beat grid alignment
        volume_automation: Volume curve points
        from_beat_offset: Offset in beats for source track (optional)
        to_beat_offset: Offset in beats for destination track (optional)
        eq_transition: EQ sweep parameters (optional)
    """

    crossfade_curve: str
    beat_align: bool
    volume_automation: list[VolumePoint]
    from_beat_offset: float | None = None
    to_beat_offset: float | None = None
    eq_transition: EQTransition | None = None

    def __post_init__(self) -> None:
        """Validate transition parameters after initialization."""
        if self.crossfade_curve not in ("equal_power", "linear", "exponential"):
            raise ValueError(
                f"Crossfade curve must be 'equal_power', 'linear', or 'exponential': {self.crossfade_curve}"
            )

        if len(self.volume_automation) < 2:
            raise ValueError("Volume automation must have at least 2 points")

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        result = {
            "crossfade_curve": self.crossfade_curve,
            "beat_align": self.beat_align,
            "volume_automation": [point.to_dict() for point in self.volume_automation],
        }
        if self.from_beat_offset is not None:
            result["from_beat_offset"] = self.from_beat_offset
        if self.to_beat_offset is not None:
            result["to_beat_offset"] = self.to_beat_offset
        if self.eq_transition:
            result["eq_transition"] = self.eq_transition.to_dict()
        return result

    @classmethod
    def from_dict(cls, data: dict) -> "TransitionParameters":
        """Create TransitionParameters from dictionary."""
        return cls(
            crossfade_curve=data["crossfade_curve"],
            beat_align=data["beat_align"],
            volume_automation=[VolumePoint.from_dict(vp) for vp in data["volume_automation"]],
            from_beat_offset=data.get("from_beat_offset"),
            to_beat_offset=data.get("to_beat_offset"),
            eq_transition=EQTransition.from_dict(data["eq_transition"]) if "eq_transition" in data else None,
        )


@dataclass
class CompatibilityScores:
    """Compatibility scores between two tracks.

    Attributes:
        bpm: BPM compatibility (0-1)
        key: Key compatibility (0-1)
        energy: Energy compatibility (0-1)
        spectral: Spectral compatibility (0-1)
        overall: Weighted average (0-1)
    """

    bpm: float
    key: float
    energy: float
    spectral: float
    overall: float

    def __post_init__(self) -> None:
        """Validate compatibility scores after initialization."""
        for name, value in [
            ("bpm", self.bpm),
            ("key", self.key),
            ("energy", self.energy),
            ("spectral", self.spectral),
            ("overall", self.overall),
        ]:
            if not (0 <= value <= 1):
                raise ValueError(f"{name} score must be in range 0-1: {value}")

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "bpm": self.bpm,
            "key": self.key,
            "energy": self.energy,
            "spectral": self.spectral,
            "overall": self.overall,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CompatibilityScores":
        """Create CompatibilityScores from dictionary."""
        return cls(
            bpm=data["bpm"],
            key=data["key"],
            energy=data["energy"],
            spectral=data["spectral"],
            overall=data["overall"],
        )


@dataclass
class Transition:
    """Specification of how two adjacent tracks blend together.

    Attributes:
        from_track: Source track ID
        to_track: Destination track ID
        type: Transition classification
        compatibility_scores: Scores used for classification
        start_time: Transition start on mix timeline (seconds)
        duration: Transition length (seconds)
        parameters: Transition-specific parameters
    """

    from_track: str
    to_track: str
    type: TransitionType
    compatibility_scores: CompatibilityScores
    start_time: float
    duration: float
    parameters: TransitionParameters

    def __post_init__(self) -> None:
        """Validate transition after initialization."""
        if self.from_track == self.to_track:
            raise ValueError("from_track and to_track must be different")

        if self.start_time < 0:
            raise ValueError(f"Start time must be non-negative: {self.start_time}")

        if self.duration < 0:
            raise ValueError(f"Duration must be non-negative: {self.duration}")

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "from_track": self.from_track,
            "to_track": self.to_track,
            "type": self.type.value,
            "compatibility_scores": self.compatibility_scores.to_dict(),
            "start_time": self.start_time,
            "duration": self.duration,
            "parameters": self.parameters.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Transition":
        """Create Transition from dictionary."""
        return cls(
            from_track=data["from_track"],
            to_track=data["to_track"],
            type=TransitionType(data["type"]),
            compatibility_scores=CompatibilityScores.from_dict(data["compatibility_scores"]),
            start_time=data["start_time"],
            duration=data["duration"],
            parameters=TransitionParameters.from_dict(data["parameters"]),
        )
