"""Compatibility scoring between tracks."""

import logging

from automix.models.track import Track
from automix.models.transition import CompatibilityScores

logger = logging.getLogger(__name__)

# Circle of fifths for key compatibility
CIRCLE_OF_FIFTHS = ['C', 'G', 'D', 'A', 'E', 'B', 'F#', 'C#', 'G#', 'D#', 'A#', 'F']


def _bpm_compatibility(bpm1: float, bpm2: float) -> float:
    """Calculate BPM compatibility score.

    Args:
        bpm1: First track BPM
        bpm2: Second track BPM

    Returns:
        Compatibility score (0-1)
    """
    delta = abs(bpm1 - bpm2)

    # Perfect match
    if delta == 0:
        return 1.0

    # Within 3 BPM
    if delta <= 3:
        return 0.9

    # Within 5 BPM
    if delta <= 5:
        return 0.7

    # Check for integer multiples (2x, 3x, 4x, 1/2, 1/3, 1/4, etc.)
    ratio = max(bpm1, bpm2) / min(bpm1, bpm2)

    # Check if ratio is close to an integer (within 5% tolerance)
    for multiplier in [2, 3, 4]:
        if abs(ratio - multiplier) <= multiplier * 0.05:
            return 0.85  # High compatibility for integer multiples

    # Also check fractional relationships (e.g., 3/2 = 1.5)
    if abs(ratio - 1.5) <= 0.075:  # 3:2 ratio
        return 0.8

    # Beyond 10 BPM
    return max(0.3, 1.0 - delta / 20)


def _key_compatibility(key1: str, key2: str) -> float:
    """Calculate key compatibility score using circle of fifths.

    Args:
        key1: First track key
        key2: Second track key

    Returns:
        Compatibility score (0-1)
    """
    # Same key
    if key1 == key2:
        return 1.0

    # Normalize keys to base notes (remove # and b)
    def normalize_key(key: str) -> str:
        # Simple normalization - just take first chars
        return key.replace('maj', '').replace('min', '').replace('m', '').strip()

    norm_key1 = normalize_key(key1)
    norm_key2 = normalize_key(key2)

    if norm_key1 == norm_key2:
        return 1.0

    # Find positions in circle of fifths
    try:
        pos1 = CIRCLE_OF_FIFTHS.index(norm_key1[0])
        pos2 = CIRCLE_OF_FIFTHS.index(norm_key2[0])
    except ValueError:
        # Key not in circle, use lower compatibility
        return 0.5

    # Distance on circle
    distance = min(abs(pos1 - pos2), 12 - abs(pos1 - pos2))

    if distance == 1:  # Adjacent keys (perfect fifth)
        return 0.9
    elif distance == 2:
        return 0.7
    elif distance <= 3:
        return 0.6
    else:
        return 0.4


def _energy_compatibility(energy1: float, energy2: float) -> float:
    """Calculate energy compatibility score.

    Args:
        energy1: First track energy (0-1)
        energy2: Second track energy (0-1)

    Returns:
        Compatibility score (0-1)
    """
    delta = abs(energy1 - energy2)

    if delta < 0.1:
        return 0.9  # Very similar energy
    elif delta < 0.2:
        return 0.8  # Similar energy
    elif delta < 0.3:
        return 0.7  # Smooth transition
    elif delta < 0.5:
        return 0.5  # Energy shift
    else:
        return 0.3  # Sharp cut


def _spectral_compatibility(
    spectral_centroid1: float,
    spectral_centroid2: float,
) -> float:
    """Calculate spectral compatibility using cosine similarity.

    Args:
        spectral_centroid1: First track spectral centroid
        spectral_centroid2: Second track spectral centroid

    Returns:
        Compatibility score (0-1)
    """
    # Simple version using centroid difference
    # Full version would use cosine similarity of full spectral vectors
    max_centroid = max(spectral_centroid1, spectral_centroid2)
    min_centroid = min(spectral_centroid1, spectral_centroid2)

    if max_centroid == 0:
        return 0.5

    ratio = min_centroid / max_centroid
    return ratio  # Already in 0-1 range


def calculate_compatibility_score(
    from_track: Track,
    to_track: Track,
    weights: dict[str, float] = None,
) -> CompatibilityScores:
    """Calculate compatibility scores between two tracks.

    Args:
        from_track: Source track (use end_segment features)
        to_track: Destination track (use start_segment features)
        weights: Optional custom weights (default: bpm=0.4, key=0.3, energy=0.2, spectral=0.1)

    Returns:
        CompatibilityScores with individual and overall scores
    """
    if weights is None:
        weights = {
            "bpm": 0.4,
            "key": 0.3,
            "energy": 0.2,
            "spectral": 0.1,
        }

    # Use end segment of from_track and start segment of to_track
    from_segment = from_track.analysis.end_segment
    to_segment = to_track.analysis.start_segment

    # Calculate individual scores
    bpm_score = _bpm_compatibility(from_segment.bpm, to_segment.bpm)
    key_score = _key_compatibility(from_segment.key, to_segment.key)
    energy_score = _energy_compatibility(from_segment.energy, to_segment.energy)
    spectral_score = _spectral_compatibility(
        from_segment.spectral_centroid,
        to_segment.spectral_centroid,
    )

    # Calculate weighted overall score
    overall_score = (
        weights["bpm"] * bpm_score
        + weights["key"] * key_score
        + weights["energy"] * energy_score
        + weights["spectral"] * spectral_score
    )

    return CompatibilityScores(
        bpm=bpm_score,
        key=key_score,
        energy=energy_score,
        spectral=spectral_score,
        overall=overall_score,
    )


def calculate_compatibility_matrix(
    tracks: list[Track],
    weights: dict[str, float] = None,
) -> dict[tuple[str, str], CompatibilityScores]:
    """Calculate compatibility matrix for all track pairs.

    Args:
        tracks: List of tracks
        weights: Optional custom weights

    Returns:
        Dictionary mapping (from_id, to_id) to CompatibilityScores
    """
    matrix = {}

    for i, from_track in enumerate(tracks):
        for j, to_track in enumerate(tracks):
            if i == j:
                continue  # Skip same track

            key = (from_track.id, to_track.id)
            matrix[key] = calculate_compatibility_score(from_track, to_track, weights)

    logger.debug(f"Calculated compatibility matrix for {len(tracks)} tracks")
    return matrix
