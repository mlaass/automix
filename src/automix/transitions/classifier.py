"""Transition classification based on compatibility scores."""

import logging

from automix.models.transition import (
    CompatibilityScores,
    Transition,
    TransitionParameters,
    TransitionType,
    VolumePoint,
)

logger = logging.getLogger(__name__)


class TransitionClassifier:
    """Classifies transition types based on compatibility scores."""

    @staticmethod
    def classify_transition(
        from_track_id: str,
        to_track_id: str,
        compatibility: CompatibilityScores,
        from_track_bpm: float,
        transition_start_time: float,
    ) -> Transition:
        """Classify transition type and generate parameters.

        Based on research.md classification rules:
        - GRADUAL_BLEND: bpm > 0.7, key > 0.7, energy_delta < 0.15
        - BEATMATCH_MIX: bpm > 0.7, energy_delta < 0.3
        - SHARP_CUT: energy_delta > 0.5 OR (bpm < 0.5 AND key < 0.5)
        - ENERGY_TRANSITION: everything else

        Args:
            from_track_id: Source track ID
            to_track_id: Destination track ID
            compatibility: Compatibility scores
            from_track_bpm: Source track BPM (for duration calculation)
            transition_start_time: When transition starts on mix timeline

        Returns:
            Transition with classified type and parameters
        """
        bpm_compat = compatibility.bpm
        key_compat = compatibility.key
        energy_delta = abs(1.0 - compatibility.energy)  # Convert to delta

        # Classify transition type
        if bpm_compat > 0.7 and key_compat > 0.7 and energy_delta < 0.15:
            transition_type = TransitionType.GRADUAL_BLEND
            duration_beats = 12  # 8-16 beats, use middle
        elif bpm_compat > 0.7 and energy_delta < 0.3:
            transition_type = TransitionType.BEATMATCH_MIX
            duration_beats = 6  # 4-8 beats, use middle
        elif energy_delta > 0.5 or (bpm_compat < 0.5 and key_compat < 0.5):
            transition_type = TransitionType.SHARP_CUT
            duration_beats = 0.5  # 0-1 beat
        else:
            transition_type = TransitionType.ENERGY_TRANSITION
            duration_beats = 3  # 2-4 beats, use middle

        # Calculate duration in seconds
        beats_per_second = from_track_bpm / 60.0
        duration = duration_beats / beats_per_second

        # Generate transition parameters
        parameters = TransitionClassifier._generate_parameters(
            transition_type,
            duration,
            duration_beats,
            bpm_compat > 0.7,
        )

        return Transition(
            from_track=from_track_id,
            to_track=to_track_id,
            type=transition_type,
            compatibility_scores=compatibility,
            start_time=transition_start_time,
            duration=duration,
            parameters=parameters,
        )

    @staticmethod
    def _generate_parameters(
        transition_type: TransitionType,
        duration: float,
        duration_beats: float,
        beat_align: bool,
    ) -> TransitionParameters:
        """Generate transition parameters based on type.

        Args:
            transition_type: Type of transition
            duration: Duration in seconds
            duration_beats: Duration in beats
            beat_align: Whether BPMs are compatible for beat alignment

        Returns:
            TransitionParameters
        """
        # Default parameters
        if transition_type == TransitionType.GRADUAL_BLEND:
            crossfade_curve = "equal_power"
        elif transition_type == TransitionType.SHARP_CUT:
            crossfade_curve = "linear"
        else:
            crossfade_curve = "equal_power"

        # Volume automation (simple linear fade)
        volume_automation = [
            VolumePoint(time=0.0, from_level=1.0, to_level=0.0),
            VolumePoint(time=duration, from_level=0.0, to_level=1.0),
        ]

        # Beat offsets for beat-aligned transitions
        from_beat_offset = None
        to_beat_offset = None
        if beat_align and transition_type in (TransitionType.BEATMATCH_MIX, TransitionType.GRADUAL_BLEND):
            from_beat_offset = duration_beats
            to_beat_offset = 0.0

        return TransitionParameters(
            crossfade_curve=crossfade_curve,
            beat_align=beat_align,
            volume_automation=volume_automation,
            from_beat_offset=from_beat_offset,
            to_beat_offset=to_beat_offset,
        )
