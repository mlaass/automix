"""Sequencer orchestration class."""

import logging
from datetime import datetime

from automix.models.mixplan import Metadata, MixPlan
from automix.models.sequence import Sequence, SequenceEntry
from automix.models.track import Track
from automix.sequencing.compatibility import calculate_compatibility_matrix
from automix.sequencing.greedy import greedy_sequence
from automix.transitions.classifier import TransitionClassifier

logger = logging.getLogger(__name__)


class Sequencer:
    """Orchestrates track sequencing and mix plan generation."""

    def __init__(
        self,
        algorithm: str = "greedy",
        min_compatibility: float = 0.5,
        weights: dict[str, float] | None = None,
    ):
        """Initialize Sequencer.

        Args:
            algorithm: Sequencing algorithm to use (default: "greedy")
            min_compatibility: Minimum compatibility threshold
            weights: Optional custom compatibility weights
        """
        self.algorithm = algorithm
        self.min_compatibility = min_compatibility
        self.weights = weights

    def create_mix_plan(
        self,
        tracks: list[Track],
        start_track_id: str | None = None,
        energy_curve: str | None = None,
        target_loudness: float = -14.0,
        mix_name: str | None = None,
        artist_name: str | None = None,
    ) -> MixPlan:
        """Create a complete mix plan from analyzed tracks.

        Args:
            tracks: List of analyzed tracks
            start_track_id: Optional starting track ID
            energy_curve: Optional energy preference (build/wind_down/auto)
            target_loudness: Target loudness for normalization (LUFS)
            mix_name: Optional mix name (default: "AutoMix Session")
            artist_name: Optional artist name (default: "Unknown Artist")

        Returns:
            Complete MixPlan
        """
        if not tracks:
            raise ValueError("No tracks provided")

        logger.info(f"Creating mix plan for {len(tracks)} tracks")

        # Calculate compatibility matrix
        logger.info("Calculating compatibility matrix...")
        compat_matrix = calculate_compatibility_matrix(tracks, self.weights)

        # Generate sequence
        logger.info(f"Generating sequence using '{self.algorithm}' algorithm...")
        if self.algorithm == "greedy":
            track_ids = greedy_sequence(
                tracks,
                compat_matrix,
                self.min_compatibility,
                start_track_id,
                energy_curve,
            )
        elif self.algorithm == "2opt":
            from automix.sequencing.twoopt import twoopt_sequence
            track_ids = twoopt_sequence(
                tracks,
                compat_matrix,
                self.min_compatibility,
                start_track_id,
                energy_curve,
            )
        else:
            raise ValueError(f"Unsupported algorithm: {self.algorithm}")

        # Build track lookup
        track_map = {track.id: track for track in tracks}

        # Create sequence entries with timing
        sequence_entries = []
        transitions = []
        current_time = 0.0

        for i, track_id in enumerate(track_ids):
            track = track_map[track_id]

            # Create sequence entry
            entry = SequenceEntry(
                position=i,
                track_id=track_id,
                start_time=current_time,
                cue_in=0.0,
                cue_out=track.duration,
                target_loudness=target_loudness,
            )
            sequence_entries.append(entry)

            # Create transition to next track (if not last)
            if i < len(track_ids) - 1:
                next_track_id = track_ids[i + 1]
                next_track = track_map[next_track_id]
                compat_key = (track_id, next_track_id)
                compatibility = compat_matrix[compat_key]

                # Transition starts near end of current track
                # For now, simple overlap: transition starts 10s before track end
                transition_start = current_time + track.duration - 10.0
                transition_start = max(current_time, transition_start)

                transition = TransitionClassifier.classify_transition(
                    track_id,
                    next_track_id,
                    compatibility,
                    track.bpm,
                    transition_start,
                    from_end_segment=track.analysis.end_segment,
                    to_start_segment=next_track.analysis.start_segment,
                )
                transitions.append(transition)

                # Next track starts during transition
                current_time = transition_start + transition.duration / 2

        # Calculate total duration
        last_entry = sequence_entries[-1]
        total_duration = last_entry.start_time + (last_entry.cue_out - last_entry.cue_in)

        # Create metadata
        metadata = Metadata(
            version="1.0.0",
            created_at=datetime.now().isoformat(),
            total_duration=total_duration,
            num_tracks=len(tracks),
            name=mix_name or "AutoMix Session",
            artist=artist_name or "Unknown Artist",
            analysis_settings={
                "algorithm": self.algorithm,
                "min_compatibility": self.min_compatibility,
                "energy_curve": energy_curve or "auto",
            },
        )

        # Reorder tracks to match sequence
        ordered_tracks = [track_map[track_id] for track_id in track_ids]

        return MixPlan(
            metadata=metadata,
            tracks=ordered_tracks,
            sequence=Sequence(entries=sequence_entries),
            transitions=transitions,
        )
