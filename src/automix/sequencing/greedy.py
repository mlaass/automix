"""Greedy sequencing algorithm."""

import logging

from automix.models.track import Track
from automix.models.transition import CompatibilityScores

logger = logging.getLogger(__name__)


def greedy_sequence(
    tracks: list[Track],
    compatibility_matrix: dict[tuple[str, str], CompatibilityScores],
    min_compatibility: float = 0.5,
    start_track_id: str | None = None,
    energy_preference: str | None = None,
) -> list[str]:
    """Generate track sequence using greedy best-first algorithm.

    Args:
        tracks: List of tracks to sequence
        compatibility_matrix: Pre-calculated compatibility scores
        min_compatibility: Minimum compatibility threshold (default: 0.5)
        start_track_id: Optional starting track ID
        energy_preference: Optional energy curve: build/wind_down/auto (default: auto)

    Returns:
        List of track IDs in sequence order
    """
    if not tracks:
        return []

    if len(tracks) == 1:
        return [tracks[0].id]

    # Track ID to Track mapping
    track_map = {track.id: track for track in tracks}

    # Determine starting track
    if start_track_id:
        if start_track_id not in track_map:
            raise ValueError(f"Start track not found: {start_track_id}")
        current_id = start_track_id
    else:
        # Start with highest energy track for "auto" mode
        current_id = max(tracks, key=lambda t: t.energy).id

    logger.debug(f"Starting with track: {current_id}")

    sequence = [current_id]
    used = {current_id}

    # Build sequence greedily
    while len(sequence) < len(tracks):
        best_score = -1
        best_next_id = None

        # Find best next track
        for track in tracks:
            if track.id in used:
                continue

            key = (current_id, track.id)
            if key not in compatibility_matrix:
                continue

            score = compatibility_matrix[key].overall

            # Apply energy preference modifier
            if energy_preference == "build":
                # Prefer higher energy
                current_energy = track_map[current_id].energy
                if track.energy > current_energy:
                    score *= 1.2  # Boost score for energy increase
            elif energy_preference == "wind_down":
                # Prefer lower energy
                current_energy = track_map[current_id].energy
                if track.energy < current_energy:
                    score *= 1.2  # Boost score for energy decrease

            if score >= min_compatibility and score > best_score:
                best_score = score
                best_next_id = track.id

        # If no compatible track found, take best available
        if best_next_id is None:
            logger.warning(f"No compatible track found (threshold: {min_compatibility}), "
                          f"selecting best available")
            for track in tracks:
                if track.id in used:
                    continue

                key = (current_id, track.id)
                if key in compatibility_matrix:
                    score = compatibility_matrix[key].overall
                    if score > best_score:
                        best_score = score
                        best_next_id = track.id

        # If still no track, just take first unused
        if best_next_id is None:
            for track in tracks:
                if track.id not in used:
                    best_next_id = track.id
                    logger.warning(f"No compatible tracks, adding: {best_next_id}")
                    break

        if best_next_id is None:
            break  # Should not happen, but safety check

        logger.debug(f"Selected next track: {best_next_id} (score: {best_score:.2f})")
        sequence.append(best_next_id)
        used.add(best_next_id)
        current_id = best_next_id

    return sequence
