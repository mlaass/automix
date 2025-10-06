"""2-opt optimization for track sequencing.

This algorithm improves an initial sequence by iteratively swapping edges
to minimize total transition cost (maximize total compatibility).
"""

import logging
from typing import Dict, Tuple, List

from automix.models.track import Track
from automix.models.transition import CompatibilityScores

logger = logging.getLogger(__name__)


def _calculate_total_cost(
    sequence: List[str],
    compat_matrix: Dict[Tuple[str, str], CompatibilityScores],
) -> float:
    """Calculate total transition cost for a sequence.

    Cost = sum of (1 - compatibility) for all adjacent pairs.
    Lower cost = better sequence.

    Args:
        sequence: Ordered list of track IDs
        compat_matrix: Compatibility scores between all pairs

    Returns:
        Total cost (lower is better)
    """
    total_cost = 0.0

    for i in range(len(sequence) - 1):
        from_track = sequence[i]
        to_track = sequence[i + 1]
        key = (from_track, to_track)

        if key in compat_matrix:
            compatibility = compat_matrix[key].overall
            # Cost = 1 - compatibility (so 0 = perfect, 1 = incompatible)
            cost = 1.0 - compatibility
            total_cost += cost
        else:
            # No compatibility data, assume worst case
            total_cost += 1.0

    return total_cost


def _reverse_segment(sequence: List[str], i: int, j: int) -> List[str]:
    """Reverse a segment of the sequence.

    Args:
        sequence: Original sequence
        i: Start index (inclusive)
        j: End index (inclusive)

    Returns:
        New sequence with segment [i:j+1] reversed
    """
    new_sequence = sequence.copy()
    new_sequence[i:j+1] = reversed(new_sequence[i:j+1])
    return new_sequence


def twoopt_optimize(
    initial_sequence: List[str],
    compat_matrix: Dict[Tuple[str, str], CompatibilityScores],
    max_iterations: int = 100,
) -> List[str]:
    """Optimize track sequence using 2-opt algorithm.

    Starting from an initial sequence (e.g., from greedy algorithm),
    iteratively improve by trying edge swaps.

    Args:
        initial_sequence: Initial track ordering
        compat_matrix: Compatibility scores between all track pairs
        max_iterations: Maximum number of optimization iterations

    Returns:
        Optimized track sequence
    """
    if len(initial_sequence) < 3:
        # Need at least 3 tracks for meaningful optimization
        return initial_sequence

    logger.info(f"Starting 2-opt optimization with {len(initial_sequence)} tracks")

    current_sequence = initial_sequence.copy()
    current_cost = _calculate_total_cost(current_sequence, compat_matrix)

    logger.info(f"Initial sequence cost: {current_cost:.4f}")

    improved = True
    iteration = 0

    while improved and iteration < max_iterations:
        improved = False
        iteration += 1

        # Try all possible 2-opt swaps
        for i in range(len(current_sequence) - 1):
            for j in range(i + 1, len(current_sequence)):
                # Try reversing segment [i:j+1]
                new_sequence = _reverse_segment(current_sequence, i, j)
                new_cost = _calculate_total_cost(new_sequence, compat_matrix)

                # If improvement found, keep it
                if new_cost < current_cost:
                    improvement = current_cost - new_cost
                    logger.debug(
                        f"Iteration {iteration}: Found improvement "
                        f"(reversed {i}-{j}, saved {improvement:.4f})"
                    )

                    current_sequence = new_sequence
                    current_cost = new_cost
                    improved = True
                    break  # Start over with new sequence

            if improved:
                break  # Restart outer loop

    logger.info(
        f"2-opt optimization completed after {iteration} iterations. "
        f"Final cost: {current_cost:.4f} "
        f"(improvement: {_calculate_total_cost(initial_sequence, compat_matrix) - current_cost:.4f})"
    )

    return current_sequence


def twoopt_sequence(
    tracks: List[Track],
    compat_matrix: Dict[Tuple[str, str], CompatibilityScores],
    min_compatibility: float = 0.5,
    start_track_id: str = None,
    energy_curve: str = "auto",
    max_iterations: int = 100,
) -> List[str]:
    """Generate optimized track sequence using 2-opt algorithm.

    Uses greedy algorithm as initial solution, then optimizes with 2-opt.

    Args:
        tracks: List of tracks to sequence
        compat_matrix: Compatibility matrix between all pairs
        min_compatibility: Minimum compatibility threshold (for greedy start)
        start_track_id: Optional starting track (for greedy start)
        energy_curve: Energy curve strategy (for greedy start)
        max_iterations: Maximum 2-opt iterations

    Returns:
        Ordered list of track IDs
    """
    from automix.sequencing.greedy import greedy_sequence

    logger.info("Generating initial sequence with greedy algorithm")

    # Start with greedy solution
    initial_sequence = greedy_sequence(
        tracks,
        compat_matrix,
        min_compatibility,
        start_track_id,
        energy_curve,
    )

    # Optimize with 2-opt
    optimized_sequence = twoopt_optimize(
        initial_sequence,
        compat_matrix,
        max_iterations,
    )

    return optimized_sequence
