"""Core rendering engine for AutoMix.

This module orchestrates the complete rendering process from mix plan to output files.
"""

import numpy as np
from typing import Optional, Dict, Any, List, Callable
from pathlib import Path

from ..models.render import RenderJob
from ..models.output import OutputConfig
from ..models.enums import RenderPhase
from ..exceptions import ValidationError, AudioProcessingError, VideoProcessingError, SystemError
from .audio import AudioProcessor
from .video import VideoProcessor
from .metadata import MetadataGenerator
from .progress import ProgressTracker


class RenderEngine:
    """Core rendering engine that orchestrates audio and video processing."""
    
    def __init__(self, progress_callback: Optional[Callable] = None):
        """Initialize the render engine.
        
        Args:
            progress_callback: Optional callback for progress updates
        """
        self.progress_callback = progress_callback
        self.audio_processor = None
        self.video_processor = None
        self.metadata_generator = None
        self.progress_tracker = None
        
    def render(self, mix_plan: Dict[str, Any], output_config: OutputConfig) -> RenderJob:
        """Render a mix plan to audio/video files.
        
        Sequential rendering: audio first, then video, then metadata.
        
        Args:
            mix_plan: The mix plan JSON data
            output_config: Output configuration settings
            
        Returns:
            RenderJob: The completed render job
            
        Raises:
            ValidationError: If input validation fails
            AudioProcessingError: If audio processing fails
            VideoProcessingError: If video processing fails
            SystemError: If system-level errors occur
        """
        # Create render job
        render_job = RenderJob(mix_plan, output_config)
        
        # Initialize progress tracker
        self.progress_tracker = ProgressTracker(callback=self.progress_callback)
        
        try:
            # Phase 1: Validation
            self._validate_inputs(render_job)
            
            # Phase 2: Audio Processing (Sequential)
            # Render audio if either audio output OR video output is requested
            # (video needs audio for muxing, but we don't always save a separate audio file)
            audio_data = None
            if output_config.audio_output or output_config.video_output:
                save_separate_audio = output_config.audio_output is not None
                audio_data = self._process_audio(render_job, save_separate_audio=save_separate_audio)
            
            # Phase 3: Video Processing (Depends on audio completion)
            if output_config.video_output:
                self._process_video(render_job, audio_data)
            
            # Phase 4: Metadata Generation
            self._generate_metadata(render_job)
            
            # Complete successfully
            render_job.complete_successfully()
            self.progress_tracker.update_progress(RenderPhase.COMPLETED, 1.0)
            
            return render_job
            
        except Exception as e:
            # Handle errors and mark job as failed
            error_message = str(e)
            render_job.fail_with_error(error_message)
            self.progress_tracker.add_message(f"Render failed: {error_message}", "error")
            raise
            
        finally:
            # Cleanup
            if self.progress_tracker:
                self.progress_tracker._stop_update_thread()
    
    def _validate_inputs(self, render_job: RenderJob) -> None:
        """Validate inputs and setup for rendering.
        
        Args:
            render_job: The render job to validate
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            self.progress_tracker.update_progress(RenderPhase.VALIDATION, 0.0)
            self.progress_tracker.add_message("Starting input validation", "info")
            
            # Start processing
            render_job.start_processing()
            
            # Validate mix plan structure
            render_job.validate_mix_plan()
            self.progress_tracker.update_progress(RenderPhase.VALIDATION, 0.3)
            
            # Validate output configuration
            render_job.output_config.validate()
            self.progress_tracker.update_progress(RenderPhase.VALIDATION, 0.6)
            
            # Validate output paths are writable
            render_job.validate_output_paths()
            self.progress_tracker.update_progress(RenderPhase.VALIDATION, 0.8)
            
            # Validate disk space
            mix_duration = render_job.duration
            render_job.output_config.validate_disk_space(mix_duration)
            self.progress_tracker.update_progress(RenderPhase.VALIDATION, 1.0)
            
            self.progress_tracker.add_message("Input validation completed successfully", "info")
            
        except Exception as e:
            raise ValidationError(
                f"Input validation failed: {str(e)}",
                error_code="VALIDATION_001",
                context={
                    "job_id": render_job.job_id,
                    "error": str(e),
                    "processing_phase": "validation",
                    "suggested_action": "Check mix plan format and output configuration"
                }
            )
    
    def _process_audio(self, render_job: RenderJob, save_separate_audio: bool = True) -> np.ndarray:
        """Process audio according to mix plan.

        Args:
            render_job: The render job
            save_separate_audio: Whether to save a separate audio file (False for --video only mode)

        Returns:
            Final mixed audio data

        Raises:
            AudioProcessingError: If audio processing fails
        """
        try:
            self.progress_tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 0.0)
            self.progress_tracker.add_message("Starting audio processing", "info")

            # Initialize audio processor with config from audio_output or use defaults for video-only
            audio_config = render_job.output_config.audio_output
            if audio_config:
                sample_rate = audio_config.sample_rate
            else:
                # Use default settings for video-only rendering
                sample_rate = 44100

            self.audio_processor = AudioProcessor(target_sample_rate=sample_rate)

            # Load and process tracks
            tracks_data = self._load_audio_tracks(render_job)
            self.progress_tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 0.3)

            # Apply mix sequence and transitions
            mixed_audio = self._apply_mix_sequence(render_job, tracks_data)
            self.progress_tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 0.7)

            # Apply master processing
            final_audio = self._apply_master_processing(render_job, mixed_audio)
            self.progress_tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 0.9)

            # Save audio output (only if separate audio file is requested)
            if save_separate_audio:
                self._save_audio_output(render_job, final_audio)
            else:
                # For video-only mode, save temporary audio file for ffmpeg muxing
                self._save_temporary_audio(render_job, final_audio)

            self.progress_tracker.update_progress(RenderPhase.AUDIO_PROCESSING, 1.0)

            self.progress_tracker.add_message("Audio processing completed successfully", "info")
            return final_audio
            
        except Exception as e:
            raise AudioProcessingError(
                f"Audio processing failed: {str(e)}",
                error_code="AUDIO_PROCESSING_001",
                context={
                    "job_id": render_job.job_id,
                    "error": str(e),
                    "processing_phase": "audio_processing",
                    "suggested_action": "Check audio files and processing parameters"
                }
            )
    
    def _load_audio_tracks(self, render_job: RenderJob) -> Dict[str, np.ndarray]:
        """Load all audio tracks from the mix plan.
        
        Args:
            render_job: The render job
            
        Returns:
            Dictionary mapping track IDs to audio data
        """
        tracks_data = {}
        tracks = render_job.mix_plan["tracks"]
        
        for i, track in enumerate(tracks):
            track_id = track["id"]
            file_path = Path(track["file_path"])
            
            self.progress_tracker.set_current_track(f"{track.get('title', track_id)}")
            self.progress_tracker.add_message(f"Loading track: {file_path.name}", "info")
            
            # Load audio
            audio_data, sample_rate = self.audio_processor.load_audio(file_path)
            
            # Normalize format
            audio_data, _ = self.audio_processor.normalize_format(audio_data, sample_rate)
            
            tracks_data[track_id] = audio_data
            
            # Update progress
            progress = 0.1 + (0.2 * (i + 1) / len(tracks))  # 10-30% of audio processing
            self.progress_tracker.update_progress(RenderPhase.AUDIO_PROCESSING, progress)
        
        return tracks_data
    
    def _apply_mix_sequence(self, render_job: RenderJob, tracks_data: Dict[str, np.ndarray]) -> np.ndarray:
        """Apply mix sequence with transitions.

        Each track is placed once at its start_time with proper cue points.
        Overlapping regions use crossfade curves for smooth transitions.

        Args:
            render_job: The render job
            tracks_data: Loaded track audio data

        Returns:
            Mixed audio data
        """
        sequence = render_job.mix_plan["sequence"]
        transitions = {(t["from_track"], t["to_track"]): t
                      for t in render_job.mix_plan.get("transitions", [])}

        # Sort sequence by position
        sorted_sequence = sorted(sequence, key=lambda x: x.get("position", 0))

        # Calculate total duration and create output buffer
        total_duration = render_job.mix_plan["metadata"]["total_duration"]
        sample_rate = self.audio_processor.target_sample_rate
        total_samples = int(total_duration * sample_rate)
        mixed_audio = np.zeros((2, total_samples), dtype=np.float32)

        # Process each track in sequence
        for i, seq_item in enumerate(sorted_sequence):
            track_id = seq_item["track_id"]
            start_time = seq_item.get("start_time", 0.0)
            cue_in = seq_item.get("cue_in", 0.0)
            cue_out = seq_item.get("cue_out", None)

            self.progress_tracker.set_current_track(f"Mixing track {i+1}/{len(sorted_sequence)}")

            # Get full track audio
            full_track_audio = tracks_data[track_id]

            # Extract cued region (cue_in to cue_out)
            cue_in_sample = int(cue_in * sample_rate)
            if cue_out is not None:
                cue_out_sample = int(cue_out * sample_rate)
            else:
                cue_out_sample = full_track_audio.shape[1]

            # Ensure cue points are within track bounds
            cue_in_sample = max(0, min(cue_in_sample, full_track_audio.shape[1]))
            cue_out_sample = max(cue_in_sample, min(cue_out_sample, full_track_audio.shape[1]))

            # Extract the cued portion
            track_audio = full_track_audio[:, cue_in_sample:cue_out_sample].copy()

            # Check if there's a transition FROM the previous track TO this track
            prev_transition = None
            if i > 0:
                prev_track_id = sorted_sequence[i - 1]["track_id"]
                prev_transition = transitions.get((prev_track_id, track_id))

            # Apply fade-in if there's an incoming transition
            if prev_transition:
                crossfade_duration = prev_transition.get("duration", 2.0)
                crossfade_samples = int(crossfade_duration * sample_rate)
                curve_type = prev_transition.get("parameters", {}).get("crossfade_curve", "equal_power")

                # Apply fade-in curve to the start of current track
                if crossfade_samples > 0 and crossfade_samples <= track_audio.shape[1]:
                    _, fade_in_curve = self.audio_processor._generate_crossfade_curves(
                        crossfade_samples, curve_type
                    )
                    # Apply fade-in to the first crossfade_samples
                    track_audio[:, :crossfade_samples] *= fade_in_curve

            # Check if there's a transition FROM this track TO the next track
            next_transition = None
            if i < len(sorted_sequence) - 1:
                next_track_id = sorted_sequence[i + 1]["track_id"]
                next_transition = transitions.get((track_id, next_track_id))

            # Apply fade-out if there's an outgoing transition
            if next_transition:
                crossfade_duration = next_transition.get("duration", 2.0)
                crossfade_samples = int(crossfade_duration * sample_rate)
                curve_type = next_transition.get("parameters", {}).get("crossfade_curve", "equal_power")

                # Apply fade-out curve to the end of current track
                if crossfade_samples > 0 and crossfade_samples <= track_audio.shape[1]:
                    fade_out_curve, _ = self.audio_processor._generate_crossfade_curves(
                        crossfade_samples, curve_type
                    )
                    # Apply fade-out to the last crossfade_samples
                    track_audio[:, -crossfade_samples:] *= fade_out_curve

            # Calculate output position in mix timeline
            start_sample = int(start_time * sample_rate)
            end_sample = min(start_sample + track_audio.shape[1], total_samples)
            track_samples = end_sample - start_sample

            # Place track audio in output buffer (additive mixing for overlaps)
            if track_samples > 0:
                mixed_audio[:, start_sample:end_sample] += track_audio[:, :track_samples]

            # Update progress
            progress = 0.3 + (0.4 * (i + 1) / len(sorted_sequence))  # 30-70% of audio processing
            self.progress_tracker.update_progress(RenderPhase.AUDIO_PROCESSING, progress)

        return mixed_audio
    
    def _apply_master_processing(self, render_job: RenderJob, audio_data: np.ndarray) -> np.ndarray:
        """Apply master processing (loudness normalization, limiting).

        Args:
            render_job: The render job
            audio_data: Mixed audio data

        Returns:
            Master processed audio data
        """
        audio_config = render_job.output_config.audio_output
        sample_rate = self.audio_processor.target_sample_rate

        # Use defaults if no audio config (video-only mode)
        if audio_config:
            loudness_target = audio_config.loudness_target
            apply_limiter = audio_config.apply_limiter
            limiter_threshold = audio_config.limiter_threshold
        else:
            # Default values for video-only rendering
            loudness_target = -14.0
            apply_limiter = True
            limiter_threshold = -1.0

        self.progress_tracker.add_message("Applying loudness normalization", "info")

        # Apply loudness normalization
        normalized_audio = self.audio_processor.normalize_loudness(
            audio_data, sample_rate, loudness_target
        )

        # Apply limiter if enabled
        if apply_limiter:
            self.progress_tracker.add_message("Applying master limiter", "info")
            final_audio = self.audio_processor.apply_master_limiter(
                normalized_audio, sample_rate, limiter_threshold
            )
        else:
            final_audio = normalized_audio

        return final_audio
    
    def _save_audio_output(self, render_job: RenderJob, audio_data: np.ndarray) -> None:
        """Save audio output to file.
        
        Args:
            render_job: The render job
            audio_data: Final audio data to save
        """
        audio_config = render_job.output_config.audio_output
        output_path = render_job.output_config.get_audio_output_path()
        
        self.progress_tracker.add_message(f"Saving audio to: {output_path.name}", "info")
        
        # Prepare format configuration
        format_config = audio_config.to_dict()
        
        # Save audio
        self.audio_processor.save_audio(
            audio_data, audio_config.sample_rate, output_path, format_config
        )
        
        # Add to render job output files
        render_job.add_output_file(str(output_path))

    def _save_temporary_audio(self, render_job: RenderJob, audio_data: np.ndarray) -> None:
        """Save temporary audio file for video muxing (video-only mode).

        Args:
            render_job: The render job
            audio_data: Final audio data to save
        """
        import tempfile

        sample_rate = self.audio_processor.target_sample_rate

        # Create temporary audio file in the output directory
        video_output_path = render_job.output_config.get_video_output_path()
        temp_audio_path = video_output_path.parent / f"{video_output_path.stem}_temp_audio.mp3"

        self.progress_tracker.add_message(f"Saving temporary audio for muxing: {temp_audio_path.name}", "info")

        # Save as MP3 with default settings for video muxing
        format_config = {
            'format': 'mp3',
            'bitrate': 320,
            'sample_rate': sample_rate,
            'bit_depth': 16
        }

        # Save audio
        self.audio_processor.save_audio(
            audio_data, sample_rate, temp_audio_path, format_config
        )

        # Store the temporary audio path on the output_config for later access
        # We'll use this in the video processing
        render_job.output_config._temp_audio_path = temp_audio_path

    def _process_video(self, render_job: RenderJob, audio_data: Optional[np.ndarray]) -> None:
        """Process video output.

        Args:
            render_job: The render job
            audio_data: Audio data for visualization (optional)

        Raises:
            VideoProcessingError: If video processing fails
        """
        try:
            self.progress_tracker.update_progress(RenderPhase.VIDEO_PROCESSING, 0.0)
            self.progress_tracker.add_message("Starting video processing", "info")

            video_config = render_job.output_config.video_output
            audio_config = render_job.output_config.audio_output

            # Initialize video processor
            self.video_processor = VideoProcessor(
                fps=video_config.fps,
                resolution=(video_config.resolution["width"], video_config.resolution["height"])
            )

            # Fast path: Use ffmpeg for VIDEO_DIRECTORY
            if (video_config.background and
                video_config.background.type.value == "video_directory"):

                self.progress_tracker.add_message("Using ffmpeg fast path for video directory", "info")

                # Get paths - use temporary audio if video-only mode, otherwise use permanent audio
                if audio_config:
                    audio_path = render_job.output_config.get_audio_output_path()
                elif hasattr(render_job.output_config, '_temp_audio_path'):
                    audio_path = render_job.output_config._temp_audio_path
                else:
                    audio_path = None
                video_output_path = render_job.output_config.get_video_output_path()

                # Use ffmpeg to concatenate videos and optionally mux with audio
                self.video_processor.concat_videos_from_directory_ffmpeg(
                    video_dir=video_config.background.source_path,
                    duration=render_job.duration,
                    output_path=video_output_path,
                    video_cooldown=video_config.background.video_cooldown,
                    audio_path=audio_path,
                    log_callback=self.progress_tracker.add_message
                )

                # Add to render job output files
                render_job.add_output_file(str(video_output_path))

                # Clean up temporary audio file if it was created (video-only mode)
                if hasattr(render_job.output_config, '_temp_audio_path'):
                    temp_audio_path = render_job.output_config._temp_audio_path
                    if temp_audio_path.exists():
                        self.progress_tracker.add_message(f"Cleaning up temporary audio file: {temp_audio_path.name}", "info")
                        temp_audio_path.unlink()

                self.progress_tracker.update_progress(RenderPhase.VIDEO_PROCESSING, 1.0)
                self.progress_tracker.add_message("Video processing completed successfully (ffmpeg)", "info")
                return

            # Standard path: Frame-by-frame processing
            # Generate visualization frames
            visualization_frames = self._generate_visualization(render_job, audio_data)
            self.progress_tracker.update_progress(RenderPhase.VIDEO_PROCESSING, 0.5)

            # Process background if specified
            background_frames = None
            if video_config.background:
                background_frames = self._process_video_background(render_job)

            self.progress_tracker.update_progress(RenderPhase.VIDEO_PROCESSING, 0.8)

            # Compose final video
            final_frames = self._compose_video(render_job, visualization_frames, background_frames)

            # Save video output
            self._save_video_output(render_job, final_frames)
            self.progress_tracker.update_progress(RenderPhase.VIDEO_PROCESSING, 1.0)

            self.progress_tracker.add_message("Video processing completed successfully", "info")

        except Exception as e:
            raise VideoProcessingError(
                f"Video processing failed: {str(e)}",
                error_code="VIDEO_PROCESSING_001",
                context={
                    "job_id": render_job.job_id,
                    "error": str(e),
                    "processing_phase": "video_processing",
                    "suggested_action": "Check video configuration and background files"
                }
            )
    
    def _generate_visualization(self, render_job: RenderJob, audio_data: Optional[np.ndarray]) -> List[np.ndarray]:
        """Generate visualization frames.

        Args:
            render_job: The render job
            audio_data: Audio data for visualization (None if video-only render)

        Returns:
            List of visualization frames
        """
        video_config = render_job.output_config.video_output
        duration = render_job.duration

        # If no audio data, create silent audio for visualization
        if audio_data is None:
            sample_rate = 44100  # Default sample rate
            total_samples = int(duration * sample_rate)
            audio_data = np.zeros((2, total_samples), dtype=np.float32)
        else:
            sample_rate = self.audio_processor.target_sample_rate

        self.progress_tracker.add_message("Generating visualization frames", "info")

        if video_config.visualization_type.value == "waveform":
            return self.video_processor.generate_waveform_visualization(
                audio_data, sample_rate, duration
            )
        elif video_config.visualization_type.value == "spectrum":
            return self.video_processor.generate_spectrum_visualization(
                audio_data, sample_rate, duration
            )
        else:
            # Default to waveform
            return self.video_processor.generate_waveform_visualization(
                audio_data, sample_rate, duration
            )
    
    def _process_video_background(self, render_job: RenderJob) -> List[np.ndarray]:
        """Process video background.

        Args:
            render_job: The render job

        Returns:
            List of background frames
        """
        video_config = render_job.output_config.video_output
        background = video_config.background
        duration = render_job.duration

        self.progress_tracker.add_message("Processing video background", "info")

        if background.type.value == "video":
            return self.video_processor.process_background_video(
                background.source_path, duration, background.loop_behavior, background.scaling
            )
        elif background.type.value == "image":
            return self.video_processor.process_background_image(
                background.source_path, duration, background.scaling
            )
        elif background.type.value == "image_sequence":
            return self.video_processor.process_image_sequence(
                background.source_path, duration, background.loop_behavior, background.scaling
            )
        elif background.type.value == "video_directory":
            # Pass logger callback for verbose output
            return self.video_processor.process_video_directory(
                background.source_path, duration, background.video_cooldown, background.scaling,
                log_callback=self.progress_tracker.add_message
            )
        else:
            return None
    
    def _compose_video(self, render_job: RenderJob, visualization_frames: List[np.ndarray],
                      background_frames: Optional[List[np.ndarray]]) -> List[np.ndarray]:
        """Compose final video frames.
        
        Args:
            render_job: The render job
            visualization_frames: Visualization frames
            background_frames: Background frames (optional)
            
        Returns:
            List of composed frames
        """
        self.progress_tracker.add_message("Composing video frames", "info")
        
        return self.video_processor.compose_video_frames(
            visualization_frames, background_frames, alpha=0.8
        )
    
    def _save_video_output(self, render_job: RenderJob, frames: List[np.ndarray]) -> None:
        """Save video output to file.

        Args:
            render_job: The render job
            frames: Video frames to save
        """
        import cv2
        import subprocess

        video_config = render_job.output_config.video_output
        audio_config = render_job.output_config.audio_output
        output_path = render_job.output_config.get_video_output_path()

        # Log video encoding settings
        self.progress_tracker.add_message("=" * 60, "info")
        self.progress_tracker.add_message("VIDEO ENCODING SETTINGS", "info")
        self.progress_tracker.add_message(f"Resolution: {video_config.resolution['width']}x{video_config.resolution['height']}", "info")
        self.progress_tracker.add_message(f"Frame rate: {video_config.fps} fps", "info")
        self.progress_tracker.add_message(f"Total frames: {len(frames)}", "info")
        self.progress_tracker.add_message(f"Duration: {len(frames) / video_config.fps:.1f}s", "info")
        self.progress_tracker.add_message(f"Codec: mp4v (MPEG-4)", "info")
        self.progress_tracker.add_message(f"Quality: {video_config.quality_profile.value}", "info")
        self.progress_tracker.add_message(f"Output: {output_path}", "info")
        self.progress_tracker.add_message("=" * 60, "info")

        # Create temporary video file (without audio)
        temp_video_path = output_path.parent / f"{output_path.stem}_temp{output_path.suffix}"

        self.progress_tracker.add_message(f"Writing {len(frames)} video frames...", "info")

        # Create video writer
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        writer = cv2.VideoWriter(
            str(temp_video_path),
            fourcc,
            video_config.fps,
            (video_config.resolution["width"], video_config.resolution["height"])
        )

        try:
            # Write frames with progress updates
            for i, frame in enumerate(frames):
                writer.write(frame)
                if i % 100 == 0:  # Log every 100 frames
                    progress = (i / len(frames)) * 100
                    self.progress_tracker.add_message(f"Writing frames: {progress:.1f}% ({i}/{len(frames)})", "info")
        finally:
            writer.release()

        self.progress_tracker.add_message("Video frames written successfully", "info")

        # Mux audio if available (either from audio_config or temporary file)
        audio_path = None
        if audio_config:
            audio_path = render_job.output_config.get_audio_output_path()
        elif hasattr(render_job.output_config, '_temp_audio_path'):
            audio_path = render_job.output_config._temp_audio_path

        if audio_path and audio_path.exists():
            self.progress_tracker.add_message("Muxing audio and video with ffmpeg...", "info")

            try:
                # Use ffmpeg to mux audio and video
                cmd = [
                    'ffmpeg', '-y',
                    '-i', str(temp_video_path),
                    '-i', str(audio_path),
                    '-c:v', 'copy',
                    '-c:a', 'aac',
                    '-strict', 'experimental',
                    '-shortest',
                    str(output_path)
                ]

                result = subprocess.run(cmd, capture_output=True, text=True)

                if result.returncode == 0:
                    self.progress_tracker.add_message("✓ Audio muxed successfully", "info")
                    # Remove temporary video file
                    temp_video_path.unlink()

                    # Clean up temporary audio file if it was created (video-only mode)
                    if hasattr(render_job.output_config, '_temp_audio_path'):
                        temp_audio_path = render_job.output_config._temp_audio_path
                        if temp_audio_path.exists():
                            self.progress_tracker.add_message(f"Cleaning up temporary audio file: {temp_audio_path.name}", "info")
                            temp_audio_path.unlink()
                else:
                    self.progress_tracker.add_message(f"⚠ ffmpeg muxing failed: {result.stderr[:200]}", "warning")
                    self.progress_tracker.add_message(f"  Video saved without audio as: {temp_video_path}", "warning")
                    # Rename temp file to final output
                    temp_video_path.rename(output_path)

            except FileNotFoundError:
                self.progress_tracker.add_message("⚠ ffmpeg not found - video saved without audio", "warning")
                # Rename temp file to final output
                temp_video_path.rename(output_path)
        else:
            # No audio file found, just rename temp to final
            temp_video_path.rename(output_path)

        # Add to render job output files
        render_job.add_output_file(str(output_path))
    
    def _generate_metadata(self, render_job: RenderJob) -> None:
        """Generate metadata files.
        
        Args:
            render_job: The render job
        """
        try:
            self.progress_tracker.update_progress(RenderPhase.METADATA_GENERATION, 0.0)
            self.progress_tracker.add_message("Starting metadata generation", "info")
            
            # Initialize metadata generator
            self.metadata_generator = MetadataGenerator()
            
            metadata_config = render_job.output_config.metadata_output
            mix_plan = render_job.mix_plan
            
            # Generate CUE sheet (only if audio was rendered)
            if metadata_config.generate_cuesheet and render_job.output_config.audio_output:
                audio_path = render_job.output_config.get_audio_output_path()
                if audio_path:
                    audio_filename = audio_path.name
                    cue_path = render_job.output_config.get_cuesheet_path()
                    self.metadata_generator.generate_cue_sheet(mix_plan, cue_path, audio_filename)
                    render_job.add_output_file(str(cue_path))
            
            self.progress_tracker.update_progress(RenderPhase.METADATA_GENERATION, 0.25)
            
            # Generate tracklist
            if metadata_config.generate_tracklist:
                tracklist_path = render_job.output_config.get_tracklist_path()
                self.metadata_generator.generate_tracklist(mix_plan, tracklist_path)
                render_job.add_output_file(str(tracklist_path))
            
            self.progress_tracker.update_progress(RenderPhase.METADATA_GENERATION, 0.5)
            
            # Generate chapter markers
            if metadata_config.generate_chapters:
                chapter_path = render_job.output_config.output_directory / f"{render_job.output_config.base_filename}_chapters.txt"
                self.metadata_generator.generate_chapter_markers(mix_plan, chapter_path)
                render_job.add_output_file(str(chapter_path))
            
            self.progress_tracker.update_progress(RenderPhase.METADATA_GENERATION, 0.75)
            
            # Generate timestamps
            if metadata_config.generate_timestamps:
                timestamp_path = render_job.output_config.get_timestamp_path()
                self.metadata_generator.generate_timestamps(
                    mix_plan, timestamp_path, 
                    metadata_config.timestamp_format,
                    metadata_config.include_transitions
                )
                render_job.add_output_file(str(timestamp_path))
            
            self.progress_tracker.update_progress(RenderPhase.METADATA_GENERATION, 1.0)
            self.progress_tracker.add_message("Metadata generation completed successfully", "info")
            
        except Exception as e:
            raise SystemError(
                f"Metadata generation failed: {str(e)}",
                error_code="SYSTEM_001",
                context={
                    "job_id": render_job.job_id,
                    "error": str(e),
                    "processing_phase": "metadata_generation",
                    "suggested_action": "Check metadata configuration and output permissions"
                }
            )
