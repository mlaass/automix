"""Video processing functionality for AutoMix renderer.

This module handles video generation, waveform/spectrum visualizations,
background processing, and video composition.
"""

import numpy as np
import cv2
import librosa
from scipy import signal
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any
import glob
import os

from ..exceptions import VideoProcessingError
from ..models.enums import VisualizationType, BackgroundType, ScalingMode, LoopBehavior


class VideoProcessor:
    """Handles all video processing operations for rendering."""
    
    def __init__(self, fps: int = 30, resolution: Tuple[int, int] = (1920, 1080)):
        """Initialize the video processor.
        
        Args:
            fps: Target frame rate for video output
            resolution: Video resolution (width, height)
        """
        self.fps = fps
        self.width, self.height = resolution
        
        # Color schemes for visualizations
        self.waveform_colors = {
            'background': (0, 0, 0),      # Black
            'waveform_l': (0, 255, 128),  # Green
            'waveform_r': (255, 128, 0),  # Orange
            'center_line': (64, 64, 64),  # Dark gray
            'grid': (32, 32, 32)          # Very dark gray
        }
        
        self.spectrum_colors = {
            'background': (0, 0, 0),      # Black
            'low_freq': (0, 0, 255),      # Blue
            'mid_freq': (0, 255, 0),      # Green
            'high_freq': (255, 0, 0),     # Red
            'peak': (255, 255, 255)       # White
        }
    
    def generate_waveform_visualization(self, audio_data: np.ndarray, 
                                      sample_rate: int, duration: float) -> List[np.ndarray]:
        """Generate waveform visualization frames.
        
        Args:
            audio_data: Audio data to visualize (channels, samples)
            sample_rate: Sample rate of the audio
            duration: Duration in seconds
            
        Returns:
            List of video frames as numpy arrays (BGR format)
            
        Raises:
            VideoProcessingError: If waveform generation fails
        """
        try:
            # Calculate frame parameters
            total_frames = int(duration * self.fps)
            samples_per_frame = len(audio_data[0]) / total_frames
            
            frames = []
            
            for frame_idx in range(total_frames):
                # Calculate audio window for this frame
                start_sample = int(frame_idx * samples_per_frame)
                end_sample = int((frame_idx + 1) * samples_per_frame)
                end_sample = min(end_sample, len(audio_data[0]))
                
                # Extract audio window
                if end_sample > start_sample:
                    window_l = audio_data[0, start_sample:end_sample]
                    window_r = audio_data[1, start_sample:end_sample] if audio_data.shape[0] > 1 else window_l
                else:
                    window_l = np.zeros(1024)
                    window_r = np.zeros(1024)
                
                # Generate frame
                frame = self._create_waveform_frame(window_l, window_r, frame_idx, total_frames)
                frames.append(frame)
            
            return frames
            
        except Exception as e:
            raise VideoProcessingError(
                f"Waveform visualization generation failed: {str(e)}",
                error_code="VIDEO_PROCESSING_001",
                context={
                    "audio_shape": audio_data.shape,
                    "sample_rate": sample_rate,
                    "duration": duration,
                    "error": str(e),
                    "processing_phase": "video_processing",
                    "suggested_action": "Check audio data format and video parameters"
                }
            )
    
    def _create_waveform_frame(self, audio_l: np.ndarray, audio_r: np.ndarray, 
                              frame_idx: int, total_frames: int) -> np.ndarray:
        """Create a single waveform visualization frame.
        
        Args:
            audio_l: Left channel audio data
            audio_r: Right channel audio data
            frame_idx: Current frame index
            total_frames: Total number of frames
            
        Returns:
            Video frame as numpy array (BGR format)
        """
        # Create blank frame
        frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        frame[:] = self.waveform_colors['background']
        
        # Draw center lines
        center_y = self.height // 2
        quarter_y = self.height // 4
        three_quarter_y = 3 * self.height // 4
        
        # Center line
        cv2.line(frame, (0, center_y), (self.width, center_y), 
                self.waveform_colors['center_line'], 1)
        
        # Channel separator lines
        cv2.line(frame, (0, quarter_y), (self.width, quarter_y), 
                self.waveform_colors['grid'], 1)
        cv2.line(frame, (0, three_quarter_y), (self.width, three_quarter_y), 
                self.waveform_colors['grid'], 1)
        
        # Draw waveforms
        if len(audio_l) > 0:
            # Downsample audio to fit width
            if len(audio_l) > self.width:
                # Downsample by taking RMS of chunks
                chunk_size = len(audio_l) // self.width
                waveform_l = []
                waveform_r = []
                
                for i in range(self.width):
                    start = i * chunk_size
                    end = min(start + chunk_size, len(audio_l))
                    if end > start:
                        rms_l = np.sqrt(np.mean(audio_l[start:end] ** 2))
                        rms_r = np.sqrt(np.mean(audio_r[start:end] ** 2))
                        waveform_l.append(rms_l)
                        waveform_r.append(rms_r)
                    else:
                        waveform_l.append(0.0)
                        waveform_r.append(0.0)
                
                waveform_l = np.array(waveform_l)
                waveform_r = np.array(waveform_r)
            else:
                # Interpolate to fit width
                x_old = np.linspace(0, 1, len(audio_l))
                x_new = np.linspace(0, 1, self.width)
                waveform_l = np.interp(x_new, x_old, audio_l)
                waveform_r = np.interp(x_new, x_old, audio_r)
            
            # Scale waveforms to fit height
            scale_factor = (quarter_y - 20) / (np.max([np.max(np.abs(waveform_l)), 
                                                      np.max(np.abs(waveform_r)), 0.001]))
            
            # Draw left channel (top half)
            for x in range(len(waveform_l) - 1):
                y1 = int(quarter_y - waveform_l[x] * scale_factor)
                y2 = int(quarter_y - waveform_l[x + 1] * scale_factor)
                cv2.line(frame, (x, y1), (x + 1, y2), self.waveform_colors['waveform_l'], 2)
            
            # Draw right channel (bottom half)
            for x in range(len(waveform_r) - 1):
                y1 = int(three_quarter_y - waveform_r[x] * scale_factor)
                y2 = int(three_quarter_y - waveform_r[x + 1] * scale_factor)
                cv2.line(frame, (x, y1), (x + 1, y2), self.waveform_colors['waveform_r'], 2)
        
        # Add progress indicator
        progress = frame_idx / max(total_frames - 1, 1)
        progress_x = int(progress * self.width)
        cv2.line(frame, (progress_x, 0), (progress_x, self.height), 
                (255, 255, 255), 3)
        
        return frame
    
    def generate_spectrum_visualization(self, audio_data: np.ndarray, 
                                      sample_rate: int, duration: float) -> List[np.ndarray]:
        """Generate spectrum visualization frames.
        
        Args:
            audio_data: Audio data to visualize (channels, samples)
            sample_rate: Sample rate of the audio
            duration: Duration in seconds
            
        Returns:
            List of video frames as numpy arrays (BGR format)
            
        Raises:
            VideoProcessingError: If spectrum generation fails
        """
        try:
            # Calculate frame parameters
            total_frames = int(duration * self.fps)
            samples_per_frame = len(audio_data[0]) / total_frames
            
            # FFT parameters
            fft_size = 2048
            
            frames = []
            
            for frame_idx in range(total_frames):
                # Calculate audio window for this frame
                start_sample = int(frame_idx * samples_per_frame)
                end_sample = int((frame_idx + 1) * samples_per_frame)
                end_sample = min(end_sample, len(audio_data[0]))
                
                # Extract audio window (mix to mono for spectrum)
                if end_sample > start_sample:
                    window = np.mean(audio_data[:, start_sample:end_sample], axis=0)
                else:
                    window = np.zeros(fft_size)
                
                # Pad or truncate to FFT size
                if len(window) < fft_size:
                    window = np.pad(window, (0, fft_size - len(window)))
                else:
                    window = window[:fft_size]
                
                # Generate frame
                frame = self._create_spectrum_frame(window, sample_rate, frame_idx, total_frames)
                frames.append(frame)
            
            return frames
            
        except Exception as e:
            raise VideoProcessingError(
                f"Spectrum visualization generation failed: {str(e)}",
                error_code="VIDEO_PROCESSING_002",
                context={
                    "audio_shape": audio_data.shape,
                    "sample_rate": sample_rate,
                    "duration": duration,
                    "error": str(e),
                    "processing_phase": "video_processing",
                    "suggested_action": "Check audio data format and FFT parameters"
                }
            )
    
    def _create_spectrum_frame(self, audio_window: np.ndarray, sample_rate: int,
                              frame_idx: int, total_frames: int) -> np.ndarray:
        """Create a single spectrum visualization frame.
        
        Args:
            audio_window: Audio data window
            sample_rate: Sample rate
            frame_idx: Current frame index
            total_frames: Total number of frames
            
        Returns:
            Video frame as numpy array (BGR format)
        """
        # Create blank frame
        frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        frame[:] = self.spectrum_colors['background']
        
        # Compute FFT
        fft = np.fft.rfft(audio_window * np.hanning(len(audio_window)))
        magnitude = np.abs(fft)
        
        # Convert to dB
        magnitude_db = 20 * np.log10(magnitude + 1e-10)
        
        # Frequency bins
        freqs = np.fft.rfftfreq(len(audio_window), 1/sample_rate)
        
        # Limit to audible range (20Hz - 20kHz)
        audible_mask = (freqs >= 20) & (freqs <= 20000)
        freqs = freqs[audible_mask]
        magnitude_db = magnitude_db[audible_mask]
        
        if len(magnitude_db) > 0:
            # Logarithmic frequency mapping
            log_freqs = np.logspace(np.log10(20), np.log10(20000), self.width)
            
            # Interpolate magnitude to log frequency scale
            spectrum = np.interp(log_freqs, freqs, magnitude_db)
            
            # Normalize to frame height
            min_db = -80
            max_db = 0
            spectrum_normalized = (spectrum - min_db) / (max_db - min_db)
            spectrum_normalized = np.clip(spectrum_normalized, 0, 1)
            
            # Draw spectrum bars
            bar_width = max(1, self.width // len(spectrum))
            
            for i, magnitude in enumerate(spectrum_normalized):
                x = i * bar_width
                bar_height = int(magnitude * (self.height - 40))
                
                if bar_height > 0:
                    # Color based on frequency range
                    freq = log_freqs[i]
                    if freq < 250:  # Bass
                        color = self.spectrum_colors['low_freq']
                    elif freq < 4000:  # Mids
                        color = self.spectrum_colors['mid_freq']
                    else:  # Highs
                        color = self.spectrum_colors['high_freq']
                    
                    # Draw bar from bottom
                    y_start = self.height - 20
                    y_end = y_start - bar_height
                    
                    cv2.rectangle(frame, 
                                (x, y_end), 
                                (x + bar_width - 1, y_start), 
                                color, -1)
        
        # Add frequency labels
        label_freqs = [100, 1000, 10000]
        for freq in label_freqs:
            if freq <= 20000:
                x_pos = int(np.interp(np.log10(freq), 
                                    [np.log10(20), np.log10(20000)], 
                                    [0, self.width - 1]))
                cv2.putText(frame, f"{freq}Hz", (x_pos - 20, self.height - 5),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.4, (128, 128, 128), 1)
        
        # Add progress indicator
        progress = frame_idx / max(total_frames - 1, 1)
        progress_x = int(progress * self.width)
        cv2.line(frame, (progress_x, 0), (progress_x, self.height), 
                (255, 255, 255), 3)
        
        return frame
    
    def process_background_video(self, video_path: Path, duration: float,
                               loop_behavior: LoopBehavior = LoopBehavior.SEAMLESS,
                               scaling: ScalingMode = ScalingMode.FIT) -> List[np.ndarray]:
        """Process background video with looping and scaling.
        
        Args:
            video_path: Path to background video file
            duration: Target duration in seconds
            loop_behavior: How to handle looping
            scaling: How to scale video to fit resolution
            
        Returns:
            List of background frames
            
        Raises:
            VideoProcessingError: If video processing fails
        """
        try:
            if not video_path.exists():
                raise FileNotFoundError(f"Background video not found: {video_path}")
            
            # Open video
            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                raise ValueError(f"Cannot open video file: {video_path}")
            
            # Get video properties
            bg_fps = cap.get(cv2.CAP_PROP_FPS)
            bg_frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            bg_duration = bg_frame_count / bg_fps if bg_fps > 0 else 0
            
            target_frames = int(duration * self.fps)
            frames = []
            
            # Calculate how many times we need to loop
            loops_needed = np.ceil(duration / bg_duration) if bg_duration > 0 else 1
            
            current_loop = 0
            frame_idx = 0
            
            while len(frames) < target_frames and current_loop < loops_needed:
                ret, bg_frame = cap.read()
                
                if not ret:
                    # End of video, handle looping
                    if loop_behavior == LoopBehavior.SEAMLESS:
                        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)  # Restart from beginning
                        current_loop += 1
                        continue
                    elif loop_behavior == LoopBehavior.FREEZE:
                        # Repeat last frame
                        if len(frames) > 0:
                            bg_frame = frames[-1].copy()
                        else:
                            break
                    else:  # FADE
                        # Implement fade transition (simplified)
                        if len(frames) > 0:
                            bg_frame = frames[-1].copy()
                        else:
                            break
                
                # Scale frame to target resolution
                scaled_frame = self._scale_frame(bg_frame, scaling)
                frames.append(scaled_frame)
                
                frame_idx += 1
            
            cap.release()
            
            # Pad with last frame if needed
            while len(frames) < target_frames:
                if len(frames) > 0:
                    frames.append(frames[-1].copy())
                else:
                    # Create black frame
                    black_frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
                    frames.append(black_frame)
            
            return frames[:target_frames]
            
        except Exception as e:
            raise VideoProcessingError(
                f"Background video processing failed: {str(e)}",
                error_code="VIDEO_PROCESSING_003",
                context={
                    "video_path": str(video_path),
                    "duration": duration,
                    "loop_behavior": loop_behavior.value,
                    "scaling": scaling.value,
                    "error": str(e),
                    "processing_phase": "video_processing",
                    "suggested_action": "Check video file format and accessibility"
                }
            )
    
    def process_background_image(self, image_path: Path, duration: float,
                               scaling: ScalingMode = ScalingMode.FIT) -> List[np.ndarray]:
        """Process static background image.
        
        Args:
            image_path: Path to background image
            duration: Target duration in seconds
            scaling: How to scale image to fit resolution
            
        Returns:
            List of identical background frames
        """
        try:
            if not image_path.exists():
                raise FileNotFoundError(f"Background image not found: {image_path}")
            
            # Load image
            bg_image = cv2.imread(str(image_path))
            if bg_image is None:
                raise ValueError(f"Cannot load image: {image_path}")
            
            # Scale image
            scaled_image = self._scale_frame(bg_image, scaling)
            
            # Create frames (all identical)
            target_frames = int(duration * self.fps)
            frames = [scaled_image.copy() for _ in range(target_frames)]
            
            return frames
            
        except Exception as e:
            raise VideoProcessingError(
                f"Background image processing failed: {str(e)}",
                error_code="VIDEO_PROCESSING_004",
                context={
                    "image_path": str(image_path),
                    "duration": duration,
                    "scaling": scaling.value,
                    "error": str(e),
                    "processing_phase": "video_processing",
                    "suggested_action": "Check image file format and accessibility"
                }
            )
    
    def process_image_sequence(self, sequence_dir: Path, duration: float,
                             loop_behavior: LoopBehavior = LoopBehavior.SEAMLESS,
                             scaling: ScalingMode = ScalingMode.FIT) -> List[np.ndarray]:
        """Process image sequence background.
        
        Args:
            sequence_dir: Directory containing image sequence
            duration: Target duration in seconds
            loop_behavior: How to handle looping
            scaling: How to scale images to fit resolution
            
        Returns:
            List of background frames from image sequence
        """
        try:
            if not sequence_dir.exists() or not sequence_dir.is_dir():
                raise FileNotFoundError(f"Image sequence directory not found: {sequence_dir}")
            
            # Find image files
            image_extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.tiff']
            image_files = []
            
            for ext in image_extensions:
                image_files.extend(glob.glob(str(sequence_dir / ext)))
                image_files.extend(glob.glob(str(sequence_dir / ext.upper())))
            
            if not image_files:
                raise ValueError(f"No image files found in: {sequence_dir}")
            
            # Sort files naturally
            image_files.sort()
            
            target_frames = int(duration * self.fps)
            frames = []
            
            # Calculate frames per image
            frames_per_image = max(1, len(image_files) // target_frames) if len(image_files) > target_frames else target_frames // len(image_files)
            
            image_idx = 0
            frame_count = 0
            
            while len(frames) < target_frames:
                # Load current image
                current_image_path = image_files[image_idx % len(image_files)]
                image = cv2.imread(current_image_path)
                
                if image is None:
                    # Skip invalid image
                    image_idx += 1
                    continue
                
                # Scale image
                scaled_image = self._scale_frame(image, scaling)
                
                # Add frames for this image
                for _ in range(frames_per_image):
                    if len(frames) < target_frames:
                        frames.append(scaled_image.copy())
                    else:
                        break
                
                image_idx += 1
                
                # Handle looping
                if image_idx >= len(image_files):
                    if loop_behavior == LoopBehavior.SEAMLESS:
                        image_idx = 0  # Restart sequence
                    elif loop_behavior == LoopBehavior.FREEZE:
                        # Keep repeating last image
                        image_idx = len(image_files) - 1
                    else:  # FADE
                        # Implement fade (simplified)
                        image_idx = 0
            
            return frames[:target_frames]
            
        except Exception as e:
            raise VideoProcessingError(
                f"Image sequence processing failed: {str(e)}",
                error_code="VIDEO_PROCESSING_005",
                context={
                    "sequence_dir": str(sequence_dir),
                    "duration": duration,
                    "loop_behavior": loop_behavior.value,
                    "scaling": scaling.value,
                    "error": str(e),
                    "processing_phase": "video_processing",
                    "suggested_action": "Check image files in directory"
                }
            )
    
    def _scale_frame(self, frame: np.ndarray, scaling: ScalingMode) -> np.ndarray:
        """Scale frame to target resolution using specified scaling mode.
        
        Args:
            frame: Input frame
            scaling: Scaling mode
            
        Returns:
            Scaled frame
        """
        if scaling == ScalingMode.STRETCH:
            # Stretch to exact dimensions (may distort aspect ratio)
            return cv2.resize(frame, (self.width, self.height))
        
        elif scaling == ScalingMode.FIT:
            # Fit within dimensions (maintain aspect ratio, may have black bars)
            h, w = frame.shape[:2]
            aspect_ratio = w / h
            target_aspect = self.width / self.height
            
            if aspect_ratio > target_aspect:
                # Frame is wider, fit to width
                new_width = self.width
                new_height = int(self.width / aspect_ratio)
            else:
                # Frame is taller, fit to height
                new_height = self.height
                new_width = int(self.height * aspect_ratio)
            
            # Resize frame
            resized = cv2.resize(frame, (new_width, new_height))
            
            # Create output frame with black background
            output = np.zeros((self.height, self.width, 3), dtype=np.uint8)
            
            # Center the resized frame
            y_offset = (self.height - new_height) // 2
            x_offset = (self.width - new_width) // 2
            output[y_offset:y_offset + new_height, x_offset:x_offset + new_width] = resized
            
            return output
        
        else:  # FILL
            # Fill dimensions (maintain aspect ratio, may crop)
            h, w = frame.shape[:2]
            aspect_ratio = w / h
            target_aspect = self.width / self.height
            
            if aspect_ratio > target_aspect:
                # Frame is wider, fit to height and crop width
                new_height = self.height
                new_width = int(self.height * aspect_ratio)
            else:
                # Frame is taller, fit to width and crop height
                new_width = self.width
                new_height = int(self.width / aspect_ratio)
            
            # Resize frame
            resized = cv2.resize(frame, (new_width, new_height))
            
            # Crop to target dimensions
            y_offset = (new_height - self.height) // 2
            x_offset = (new_width - self.width) // 2
            
            cropped = resized[y_offset:y_offset + self.height, 
                            x_offset:x_offset + self.width]
            
            return cropped
    
    def compose_video_frames(self, visualization_frames: List[np.ndarray],
                           background_frames: Optional[List[np.ndarray]] = None,
                           alpha: float = 0.8) -> List[np.ndarray]:
        """Compose visualization and background frames.
        
        Args:
            visualization_frames: Visualization frames (waveform/spectrum)
            background_frames: Optional background frames
            alpha: Alpha blending factor for visualization
            
        Returns:
            List of composed video frames
        """
        try:
            if background_frames is None:
                return visualization_frames
            
            # Ensure same number of frames
            min_frames = min(len(visualization_frames), len(background_frames))
            composed_frames = []
            
            for i in range(min_frames):
                vis_frame = visualization_frames[i].astype(np.float32)
                bg_frame = background_frames[i].astype(np.float32)
                
                # Alpha blend: result = alpha * vis + (1 - alpha) * bg
                composed = (alpha * vis_frame + (1 - alpha) * bg_frame).astype(np.uint8)
                composed_frames.append(composed)
            
            return composed_frames
            
        except Exception as e:
            raise VideoProcessingError(
                f"Video composition failed: {str(e)}",
                error_code="VIDEO_PROCESSING_006",
                context={
                    "vis_frames": len(visualization_frames),
                    "bg_frames": len(background_frames) if background_frames else 0,
                    "alpha": alpha,
                    "error": str(e),
                    "processing_phase": "video_processing",
                    "suggested_action": "Check frame dimensions and formats"
                }
            )
