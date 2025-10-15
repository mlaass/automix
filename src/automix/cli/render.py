"""AutoMix Render CLI Command

Command-line interface for rendering mix plans into audio and video files.
Provides a unified interface with flags for different output types.
"""

import sys
import json
import time
import threading
import click
from pathlib import Path
from typing import Optional, Dict, Any

from ..render import RenderEngine
from ..render.visualize import MixPlanVisualizer
from ..models.output import (
    OutputConfig, AudioOutputConfig, VideoOutputConfig,
    MetadataOutputConfig, VideoBackground
)
from ..models.enums import (
    AudioFormat, VideoFormat, VideoQualityProfile, VisualizationType,
    BackgroundType, LoopBehavior, ScalingMode, TimestampFormat
)
from ..exceptions import ValidationError, AutoMixError


@click.command()
@click.argument('mixplan_file', type=click.Path(exists=True, path_type=Path))
@click.option('--output', '-o', type=click.Path(path_type=Path),
              help='Output file path (default: derived from mix plan name)')
@click.option('--output-dir', type=click.Path(path_type=Path),
              help='Output directory (default: current directory)')
@click.option('--format', 'output_format',
              type=click.Choice(['wav', 'mp3', 'flac', 'ogg', 'mp4', 'avi', 'mov']),
              help='Output format')
@click.option('--audio', is_flag=True, help='Render audio output (default if no flags specified)')
@click.option('--video', is_flag=True, help='Render video output')
@click.option('--both', is_flag=True, help='Render both audio and video')
@click.option('--sample-rate', type=click.Choice(['22050', '44100', '48000', '88200', '96000']),
              default='44100', help='Audio sample rate')
@click.option('--bit-depth', type=click.Choice(['16', '24', '32']),
              default='16', help='Bit depth for uncompressed formats')
@click.option('--bitrate', type=click.IntRange(64, 320),
              default=320, help='Bitrate for compressed formats')
@click.option('--loudness', type=click.FloatRange(-30.0, -12.0),
              default=-14.0, help='Target loudness in LUFS')
@click.option('--no-limiter', is_flag=True, help='Disable master limiter')
@click.option('--resolution', default='1920x1080',
              help='Video resolution (WIDTHxHEIGHT)')
@click.option('--fps', type=click.Choice(['24', '25', '30', '50', '60']),
              default='30', help='Frame rate')
@click.option('--quality', type=click.Choice(['high', 'balanced', 'web']),
              default='web', help='Quality profile')
@click.option('--visualization', type=click.Choice(['waveform', 'spectrum', 'custom']),
              default='waveform', help='Visualization type')
@click.option('--background', type=click.Path(exists=True, path_type=Path),
              help='Background video file or image directory')
@click.option('--video-directory', type=click.Path(exists=True, path_type=Path),
              help='Directory with videos to randomly select from for background')
@click.option('--video-cooldown', type=int, default=3,
              help='Number of videos to wait before reusing (default: 3)')
@click.option('--visualize', is_flag=True, help='Generate SVG visualization of mix plan')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output with detailed progress')
@click.option('--quiet', '-q', is_flag=True, help='Minimal output (errors only)')
@click.option('--no-progress', is_flag=True, help='Disable progress bar, show messages only')
def main(mixplan_file: Path, output: Optional[Path], output_dir: Optional[Path],
         output_format: Optional[str], audio: bool, video: bool, both: bool,
         sample_rate: str, bit_depth: str, bitrate: int, loudness: float,
         no_limiter: bool, resolution: str, fps: str, quality: str,
         visualization: str, background: Optional[Path], video_directory: Optional[Path],
         video_cooldown: int, visualize: bool, verbose: bool, quiet: bool, no_progress: bool):
    """Render mix plans into audio and video files.

    MIXPLAN_FILE: Path to the mix plan JSON file to render
    """
    # Set up progress display
    progress_display = ProgressDisplay(verbose, quiet, no_progress)

    try:
        # T045: CLI argument parsing and validation
        _validate_cli_arguments(
            mixplan_file, output, output_dir, output_format, audio, video, both,
            sample_rate, bit_depth, bitrate, loudness, resolution, fps, quality,
            visualization, background, video_directory, video_cooldown, verbose, quiet, no_progress
        )

        # Load and validate mix plan
        mix_plan = _load_mix_plan(mixplan_file, verbose)

        # Generate SVG visualization if requested
        if visualize:
            svg_path = _generate_visualization(mixplan_file, mix_plan, output_dir, verbose)
            if not (audio or video or both):
                # If only visualization requested, exit after generating
                if not quiet:
                    click.echo(f"\n✓ Visualization saved to: {svg_path}")
                sys.exit(0)
        
        # Determine output modes
        audio, video = _determine_output_modes(audio, video, both, output_format)
        
        # Create output configuration
        output_config = _create_output_config(
            mixplan_file, mix_plan, output, output_dir, output_format, audio, video,
            sample_rate, bit_depth, bitrate, loudness, no_limiter,
            resolution, fps, quality, visualization, background, video_directory, video_cooldown
        )
        
        if verbose:
            click.echo(f"✓ Mix plan loaded: {mixplan_file}")
            click.echo(f"✓ Output directory: {output_config.output_directory}")
            click.echo(f"✓ Audio output: {'Yes' if audio else 'No'}")
            click.echo(f"✓ Video output: {'Yes' if video else 'No'}")
            click.echo("Starting render process...")
        
        # T046: CLI progress display with 10-second updates
        # Initialize render engine with progress callback
        engine = RenderEngine(progress_callback=progress_display.update_progress)
        
        # Start progress display thread
        progress_display.start()
        
        try:
            # Perform rendering
            result = engine.render(mix_plan, output_config)
            
            # Stop progress display
            progress_display.stop()
            
            # T047: Success handling
            _handle_success(result, verbose, quiet)
            
        except Exception as render_error:
            progress_display.stop()
            raise render_error
    
    except ValidationError as e:
        # T047: CLI error handling with proper exit codes
        _handle_validation_error(e, verbose)
        sys.exit(2)  # Validation error
    
    except FileNotFoundError as e:
        _handle_file_error(e, verbose)
        sys.exit(3)  # File not found
    
    except PermissionError as e:
        _handle_permission_error(e, verbose)
        sys.exit(4)  # Permission error
    
    except AutoMixError as e:
        _handle_automix_error(e, verbose)
        sys.exit(5)  # AutoMix processing error
    
    except Exception as e:
        _handle_unexpected_error(e, verbose)
        sys.exit(1)  # General error


class ProgressDisplay:
    """Handles CLI progress display with 10-second updates."""

    def __init__(self, verbose: bool, quiet: bool, no_progress: bool = False):
        self.verbose = verbose
        self.quiet = quiet
        self.no_progress = no_progress
        self.current_progress = None
        self.last_update = time.time()
        self.display_thread = None
        self.stop_display = False
        self._lock = threading.Lock()
        self._last_message_count = 0  # Track how many messages we've already shown
    
    def update_progress(self, progress_info: Dict[str, Any]) -> None:
        """Update progress information from render engine."""
        with self._lock:
            self.current_progress = progress_info
            self.last_update = time.time()

            # In no_progress mode, show all messages immediately
            if self.no_progress and not self.quiet:
                messages = progress_info.get('messages', [])
                # Since we only get last 5 messages from progress tracker,
                # we show all of them each time (they're recent)
                if messages:
                    for msg in messages:
                        if isinstance(msg, dict):
                            msg_text = msg.get('message', '')
                            msg_level = msg.get('level', 'info')
                            timestamp = msg.get('timestamp', '')

                            # Skip if we've already shown this exact message
                            msg_id = f"{timestamp}:{msg_text}"
                            if not hasattr(self, '_shown_messages'):
                                self._shown_messages = set()

                            if msg_id not in self._shown_messages:
                                self._shown_messages.add(msg_id)

                                if msg_level == 'error':
                                    click.echo(f"❌ {msg_text}")
                                elif msg_level == 'warning':
                                    click.echo(f"⚠️  {msg_text}")
                                else:
                                    click.echo(f"   {msg_text}")
    
    def start(self) -> None:
        """Start the progress display thread."""
        if not self.quiet:
            self.display_thread = threading.Thread(target=self._display_worker, daemon=True)
            self.display_thread.start()
    
    def stop(self) -> None:
        """Stop the progress display thread."""
        self.stop_display = True
        if self.display_thread and self.display_thread.is_alive():
            self.display_thread.join(timeout=1.0)
    
    def _display_worker(self) -> None:
        """Worker thread for displaying progress updates."""
        while not self.stop_display:
            time.sleep(1.0)  # Check every second
            
            with self._lock:
                if self.current_progress and (time.time() - self.last_update) < 15.0:
                    self._show_progress(self.current_progress)
    
    def _show_progress(self, progress_info: Dict[str, Any]) -> None:
        """Display current progress information."""
        if self.quiet:
            return

        # If no_progress mode, only show messages (no progress bar)
        if self.no_progress:
            messages = progress_info.get('messages', [])
            if messages:
                # Show only new messages since last display
                new_messages = messages[self._last_message_count:]
                self._last_message_count = len(messages)

                for msg in new_messages:
                    if isinstance(msg, dict):
                        msg_text = msg.get('message', '')
                        msg_level = msg.get('level', 'info')
                        if msg_level == 'error':
                            click.echo(f"❌ {msg_text}")
                        elif msg_level == 'warning':
                            click.echo(f"⚠️  {msg_text}")
                        else:
                            click.echo(f"   {msg_text}")
            return

        phase = progress_info.get('current_phase', 'unknown')
        overall = progress_info.get('overall_progress', 0.0)
        current_track = progress_info.get('current_track', '')
        elapsed = progress_info.get('elapsed_time', 0)

        # Format progress bar
        bar_length = 40
        filled_length = int(bar_length * overall)
        bar = '█' * filled_length + '░' * (bar_length - filled_length)

        # Format time
        elapsed_str = f"{int(elapsed//60):02d}:{int(elapsed%60):02d}"

        if self.verbose:
            # Verbose progress with details
            click.echo(f"\r[{bar}] {overall*100:.1f}% | {phase} | {elapsed_str} | {current_track}", nl=False)

            # Show recent messages
            messages = progress_info.get('messages', [])
            if messages:
                latest_msg = messages[-1]
                if isinstance(latest_msg, dict):
                    msg_text = latest_msg.get('message', '')
                    msg_level = latest_msg.get('level', 'info')
                    if msg_level in ['warning', 'error']:
                        click.echo(f"\n{msg_level.upper()}: {msg_text}")
        else:
            # Simple progress bar
            click.echo(f"\r[{bar}] {overall*100:.1f}%", nl=False)


def _validate_cli_arguments(mixplan_file: Path, output: Optional[Path],
                           output_dir: Optional[Path], output_format: Optional[str],
                           audio: bool, video: bool, both: bool, sample_rate: str,
                           bit_depth: str, bitrate: int, loudness: float,
                           resolution: str, fps: str, quality: str,
                           visualization: str, background: Optional[Path],
                           video_directory: Optional[Path], video_cooldown: int,
                           verbose: bool, quiet: bool, no_progress: bool) -> None:
    """Validate CLI arguments (T045)."""
    
    # Check for conflicting flags
    if verbose and quiet:
        raise ValidationError(
            "Cannot specify both --verbose and --quiet flags",
            error_code="CLI_001",
            context={"suggested_action": "Use either --verbose or --quiet, not both"}
        )

    if quiet and no_progress:
        raise ValidationError(
            "Cannot specify both --quiet and --no-progress flags",
            error_code="CLI_011",
            context={"suggested_action": "Use either --quiet or --no-progress, not both"}
        )

    if background and video_directory:
        raise ValidationError(
            "Cannot specify both --background and --video-directory flags",
            error_code="CLI_008",
            context={"suggested_action": "Use either --background or --video-directory, not both"}
        )
    
    # Validate mix plan file
    if not mixplan_file.exists():
        raise FileNotFoundError(f"Mix plan file not found: {mixplan_file}")
    
    if not mixplan_file.is_file():
        raise ValidationError(
            f"Mix plan path is not a file: {mixplan_file}",
            error_code="CLI_002",
            context={"suggested_action": "Provide a valid JSON file path"}
        )
    
    # Validate output directory if specified
    if output_dir and not output_dir.exists():
        raise FileNotFoundError(f"Output directory not found: {output_dir}")
    
    # Validate resolution format
    if not _validate_resolution_format(resolution):
        raise ValidationError(
            f"Invalid resolution format: {resolution}. Expected format: WIDTHxHEIGHT (e.g., 1920x1080)",
            error_code="CLI_003",
            context={"suggested_action": "Use format like 1920x1080, 1280x720, etc."}
        )
    
    # Validate background file if specified
    if background:
        if not background.exists():
            raise FileNotFoundError(f"Background file/directory not found: {background}")

        # Check if it's a valid background type
        if background.is_file():
            # Should be video or image file
            valid_extensions = {'.mp4', '.avi', '.mov', '.jpg', '.jpeg', '.png', '.bmp'}
            if background.suffix.lower() not in valid_extensions:
                raise ValidationError(
                    f"Unsupported background file format: {background.suffix}",
                    error_code="CLI_004",
                    context={"suggested_action": "Use supported video or image formats"}
                )
        elif not background.is_dir():
            raise ValidationError(
                f"Background path must be a file or directory: {background}",
                error_code="CLI_005",
                context={"suggested_action": "Provide a valid file or directory path"}
            )

    # Validate video directory if specified
    if video_directory:
        if not video_directory.exists():
            raise FileNotFoundError(f"Video directory not found: {video_directory}")

        if not video_directory.is_dir():
            raise ValidationError(
                f"Video directory path must be a directory: {video_directory}",
                error_code="CLI_009",
                context={"suggested_action": "Provide a valid directory path"}
            )

    # Validate video cooldown
    if video_cooldown < 0:
        raise ValidationError(
            f"Video cooldown must be non-negative, got {video_cooldown}",
            error_code="CLI_010",
            context={"suggested_action": "Use a non-negative integer for video cooldown"}
        )


def _validate_resolution_format(resolution: str) -> bool:
    """Validate resolution format (WIDTHxHEIGHT)."""
    try:
        parts = resolution.split('x')
        if len(parts) != 2:
            return False
        width, height = int(parts[0]), int(parts[1])
        return width > 0 and height > 0
    except (ValueError, IndexError):
        return False


def _load_mix_plan(mixplan_file: Path, verbose: bool) -> Dict[str, Any]:
    """Load and validate mix plan JSON."""
    try:
        with open(mixplan_file, 'r', encoding='utf-8') as f:
            mix_plan = json.load(f)
        
        # Basic validation
        required_keys = ['tracks', 'sequence', 'metadata']
        for key in required_keys:
            if key not in mix_plan:
                raise ValidationError(
                    f"Missing required key in mix plan: {key}",
                    error_code="CLI_006",
                    context={"suggested_action": f"Add '{key}' section to mix plan JSON"}
                )
        
        if verbose:
            track_count = len(mix_plan.get('tracks', []))
            duration = mix_plan.get('metadata', {}).get('total_duration', 0)
            click.echo(f"✓ Mix plan contains {track_count} tracks, duration: {duration:.1f}s")
        
        return mix_plan
        
    except json.JSONDecodeError as e:
        raise ValidationError(
            f"Invalid JSON in mix plan file: {str(e)}",
            error_code="CLI_007",
            context={"suggested_action": "Check JSON syntax and formatting"}
        )


def _determine_output_modes(audio: bool, video: bool, both: bool,
                           output_format: Optional[str]) -> tuple[bool, bool]:
    """Determine audio and video output modes."""
    # If format is specified, infer mode from format
    if output_format:
        audio_formats = {'wav', 'mp3', 'flac', 'ogg'}
        video_formats = {'mp4', 'avi', 'mov'}

        if output_format in audio_formats and not video:
            return True, False
        elif output_format in video_formats and not audio:
            return False, True

    # Default behavior: audio only if nothing specified
    if not (audio or video or both):
        audio = True  # Default to audio only

    if both:
        return True, True

    return audio, video


def _create_output_config(mixplan_file: Path, mix_plan: Dict[str, Any], output: Optional[Path],
                         output_dir: Optional[Path], output_format: Optional[str],
                         audio: bool, video: bool, sample_rate: str, bit_depth: str,
                         bitrate: int, loudness: float, no_limiter: bool,
                         resolution: str, fps: str, quality: str,
                         visualization: str, background: Optional[Path],
                         video_directory: Optional[Path], video_cooldown: int) -> OutputConfig:
    """Create output configuration from CLI arguments (T045)."""

    # Determine output directory
    if output_dir:
        output_directory = output_dir
    elif output:
        # If output ends with /, it's a directory, otherwise use parent
        if str(output).endswith('/') or output.is_dir():
            output_directory = output
        elif output.parent != Path('.'):
            output_directory = output.parent
        else:
            output_directory = Path.cwd()
    else:
        output_directory = Path.cwd()

    # Determine base filename - use mix name from metadata if available
    if output and not (str(output).endswith('/') or output.is_dir()):
        base_filename = output.stem
    else:
        # Get name from mix plan metadata, fallback to mixplan filename
        mix_name = mix_plan.get('metadata', {}).get('name')
        if mix_name and mix_name != "AutoMix Session":
            # Sanitize the name for use as a filename
            base_filename = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in mix_name)
            base_filename = base_filename.replace(' ', '_')
        else:
            base_filename = mixplan_file.stem
    
    # Create audio output config
    audio_output = None
    if audio:
        # Determine audio format
        if output_format and output_format in {'wav', 'mp3', 'flac', 'ogg'}:
            audio_format = AudioFormat(output_format.upper())
        else:
            audio_format = AudioFormat.MP3  # Default
        
        audio_output = AudioOutputConfig(
            format=audio_format,
            sample_rate=int(sample_rate),
            bit_depth=int(bit_depth),
            bitrate=bitrate,
            loudness_target=loudness,
            apply_limiter=not no_limiter,
            limiter_threshold=-1.0
        )
    
    # Create video output config
    video_output = None
    if video:
        # Parse resolution
        width, height = map(int, resolution.split('x'))
        
        # Determine video format
        if output_format and output_format in {'mp4', 'avi', 'mov'}:
            video_format = VideoFormat(output_format.upper())
        else:
            video_format = VideoFormat.MP4  # Default
        
        # Create video background if specified
        video_background = None
        if video_directory:
            # Video directory for random selection
            video_background = VideoBackground(
                type=BackgroundType.VIDEO_DIRECTORY,
                source_path=video_directory,
                loop_behavior=LoopBehavior.LOOP,  # Not used for VIDEO_DIRECTORY
                scaling=ScalingMode.FIT,
                video_cooldown=video_cooldown
            )
        elif background:
            if background.is_file():
                # Determine background type from file extension
                video_extensions = {'.mp4', '.avi', '.mov'}
                if background.suffix.lower() in video_extensions:
                    bg_type = BackgroundType.VIDEO
                else:
                    bg_type = BackgroundType.IMAGE
            else:
                # Directory = image sequence
                bg_type = BackgroundType.IMAGE_SEQUENCE

            video_background = VideoBackground(
                type=bg_type,
                source_path=background,
                loop_behavior=LoopBehavior.LOOP,
                scaling=ScalingMode.FIT
            )
        
        video_output = VideoOutputConfig(
            format=video_format,
            resolution={"width": width, "height": height},
            fps=int(fps),
            quality_profile=VideoQualityProfile(quality.upper()),
            visualization_type=VisualizationType(visualization.upper()),
            background=video_background
        )
    
    # Create metadata output config
    metadata_output = MetadataOutputConfig(
        generate_cuesheet=True,
        generate_tracklist=True,
        generate_chapters=True,
        generate_timestamps=True,
        timestamp_format=TimestampFormat.TEXT,
        include_transitions=True
    )
    
    return OutputConfig(
        output_directory=output_directory,
        base_filename=base_filename,
        audio_output=audio_output,
        video_output=video_output,
        metadata_output=metadata_output
    )


def _handle_success(result, verbose: bool, quiet: bool) -> None:
    """Handle successful rendering (T047)."""
    if not quiet:
        click.echo("\n✓ Rendering completed successfully!")
        
        if verbose:
            click.echo(f"Job ID: {result.job_id}")
            click.echo(f"Duration: {result.duration:.1f}s")
            click.echo(f"Render time: {result.render_time:.1f}s")
            click.echo("Output files:")
            for file_path in result.output_files:
                click.echo(f"  - {file_path}")
        else:
            click.echo(f"Generated {len(result.output_files)} output files")
    
    # Always output JSON for machine consumption
    output_data = {
        "status": "completed",
        "job_id": str(result.job_id),
        "output_files": result.output_files,
        "duration": result.duration,
        "render_time": result.render_time
    }
    
    if not verbose and not quiet:
        click.echo(json.dumps(output_data))


def _handle_validation_error(error: ValidationError, verbose: bool) -> None:
    """Handle validation errors (T047)."""
    if verbose:
        click.echo(f"❌ Validation Error: {error.message}", err=True)
        if hasattr(error, 'context') and error.context:
            suggested_action = error.context.get('suggested_action')
            if suggested_action:
                click.echo(f"💡 Suggestion: {suggested_action}", err=True)
    else:
        error_data = {
            "status": "failed",
            "error_type": "validation",
            "error_code": getattr(error, 'error_code', 'VALIDATION_UNKNOWN'),
            "message": str(error)
        }
        click.echo(json.dumps(error_data), err=True)


def _handle_file_error(error: FileNotFoundError, verbose: bool) -> None:
    """Handle file not found errors (T047)."""
    if verbose:
        click.echo(f"❌ File Error: {str(error)}", err=True)
        click.echo("💡 Suggestion: Check file paths and permissions", err=True)
    else:
        error_data = {
            "status": "failed",
            "error_type": "file_not_found",
            "error_code": "FILE_001",
            "message": str(error)
        }
        click.echo(json.dumps(error_data), err=True)


def _handle_permission_error(error: PermissionError, verbose: bool) -> None:
    """Handle permission errors (T047)."""
    if verbose:
        click.echo(f"❌ Permission Error: {str(error)}", err=True)
        click.echo("💡 Suggestion: Check file/directory permissions", err=True)
    else:
        error_data = {
            "status": "failed",
            "error_type": "permission",
            "error_code": "PERMISSION_001",
            "message": str(error)
        }
        click.echo(json.dumps(error_data), err=True)


def _handle_automix_error(error: AutoMixError, verbose: bool) -> None:
    """Handle AutoMix processing errors (T047)."""
    if verbose:
        click.echo(f"❌ Processing Error: {error.message}", err=True)
        if hasattr(error, 'context') and error.context:
            suggested_action = error.context.get('suggested_action')
            if suggested_action:
                click.echo(f"💡 Suggestion: {suggested_action}", err=True)
    else:
        error_data = {
            "status": "failed",
            "error_type": "processing",
            "error_code": getattr(error, 'error_code', 'PROCESSING_UNKNOWN'),
            "message": str(error)
        }
        click.echo(json.dumps(error_data), err=True)


def _handle_unexpected_error(error: Exception, verbose: bool) -> None:
    """Handle unexpected errors (T047)."""
    if verbose:
        click.echo(f"❌ Unexpected Error: {str(error)}", err=True)
        click.echo("💡 Suggestion: Please report this issue with the full error details", err=True)
        import traceback
        click.echo("Full traceback:", err=True)
        click.echo(traceback.format_exc(), err=True)
    else:
        error_data = {
            "status": "failed",
            "error_type": "unexpected",
            "error_code": "UNEXPECTED_001",
            "message": str(error)
        }
        click.echo(json.dumps(error_data), err=True)


def _generate_visualization(mixplan_file: Path, mix_plan: Dict[str, Any],
                            output_dir: Optional[Path], verbose: bool) -> Path:
    """Generate SVG visualization of mix plan.

    Args:
        mixplan_file: Path to mix plan file
        mix_plan: Mix plan data
        output_dir: Output directory (optional)
        verbose: Verbose output

    Returns:
        Path to generated SVG file
    """
    # Determine output directory and filename
    if output_dir:
        svg_dir = output_dir
    else:
        svg_dir = Path.cwd()

    svg_filename = mixplan_file.stem + '_visualization.svg'
    svg_path = svg_dir / svg_filename

    if verbose:
        click.echo(f"Generating visualization: {svg_path}")

    # Generate SVG
    visualizer = MixPlanVisualizer()
    visualizer.generate_svg(mix_plan, svg_path)

    if verbose:
        click.echo(f"✓ Visualization generated: {svg_path}")

    return svg_path


if __name__ == '__main__':
    main()
