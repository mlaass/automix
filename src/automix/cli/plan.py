"""Main CLI for automix-plan command."""

import argparse
import logging
import sys
from pathlib import Path

from automix.analysis.analyzer import Analyzer
from automix.sequencing.sequencer import Sequencer


def setup_logging(verbose: bool = False) -> None:
    """Configure logging.

    Args:
        verbose: Enable verbose (DEBUG) logging
    """
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(levelname)s: %(message)s",
        stream=sys.stderr,
    )


def main() -> None:
    """Main entry point for automix-plan CLI."""
    parser = argparse.ArgumentParser(
        description="AutoMix Planner - Analyze audio files and generate DJ mix plans",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "input_path",
        type=Path,
        help="Path to folder containing audio files",
    )

    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("mixplan.json"),
        help="Output file path (default: mixplan.json)",
    )

    parser.add_argument(
        "--start-song",
        type=str,
        help="Starting track filename",
    )

    parser.add_argument(
        "--energy-curve",
        type=str,
        choices=["build", "wind_down", "auto"],
        default="auto",
        help="Energy trajectory preference (default: auto)",
    )

    parser.add_argument(
        "--min-compatibility",
        type=float,
        default=0.5,
        help="Minimum compatibility threshold 0-1 (default: 0.5)",
    )

    parser.add_argument(
        "--algorithm",
        type=str,
        choices=["greedy", "2opt"],
        default="greedy",
        help="Sequencing algorithm: 'greedy' for fast local optimization, "
             "'2opt' for slower but globally optimized sequences (default: greedy)",
    )

    parser.add_argument(
        "--analyze-only",
        action="store_true",
        help="Only analyze, don't sequence",
    )

    parser.add_argument(
        "--cache",
        action="store_true",
        default=True,
        help="Enable analysis caching (default: True)",
    )

    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Disable cache (force re-analysis)",
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Detailed logging output",
    )

    parser.add_argument(
        "--version",
        action="version",
        version="automix-plan 0.1.0",
    )

    args = parser.parse_args()

    # Setup logging
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    try:
        # Validate input path
        if not args.input_path.exists():
            logger.error(f"Directory not found: {args.input_path}")
            sys.exit(1)

        # Determine cache setting
        use_cache = args.cache and not args.no_cache

        # Analyze tracks
        logger.info("Starting analysis...")
        analyzer = Analyzer(use_cache=use_cache)
        tracks = analyzer.analyze_folder(args.input_path)

        if not tracks:
            logger.error("No tracks to process")
            sys.exit(1)

        logger.info(f"Successfully analyzed {len(tracks)} tracks")

        # Analyze-only mode
        if args.analyze_only:
            import json

            analysis_data = {
                "tracks": [track.to_dict() for track in tracks],
            }
            with open(args.output, "w") as f:
                json.dump(analysis_data, f, indent=2)
            logger.info(f"Analysis saved to {args.output}")
            return

        # Find start track ID if specified
        start_track_id = None
        if args.start_song:
            for track in tracks:
                if Path(track.file_path).name == args.start_song:
                    start_track_id = track.id
                    break
            if start_track_id is None:
                logger.error(f"Start song not found: {args.start_song}")
                sys.exit(1)

        # Extract mix name from folder name
        mix_name = args.input_path.name if args.input_path.name else "AutoMix Session"
        logger.info(f"Mix name: {mix_name}")

        # Create sequencer and generate mix plan
        logger.info("Sequencing tracks...")
        sequencer = Sequencer(
            algorithm=args.algorithm,
            min_compatibility=args.min_compatibility,
        )

        mix_plan = sequencer.create_mix_plan(
            tracks,
            start_track_id=start_track_id,
            energy_curve=args.energy_curve,
            mix_name=mix_name,
        )

        # Validate and save
        logger.info("Validating mix plan...")
        mix_plan.validate_schema()

        logger.info(f"Writing mix plan to {args.output}")
        mix_plan.to_json(args.output, validate_output=False)

        logger.info(f"Success! Mix plan saved to {args.output}")
        logger.info(f"Total duration: {mix_plan.metadata.total_duration / 60:.1f} minutes")
        logger.info(f"Tracks: {mix_plan.metadata.num_tracks}")
        logger.info(f"Transitions: {len(mix_plan.transitions)}")

    except KeyboardInterrupt:
        logger.error("Interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=args.verbose)
        sys.exit(1)


if __name__ == "__main__":
    main()
