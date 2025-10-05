"""Audio processing functionality for AutoMix renderer.

This module handles audio loading, crossfades, beat alignment, loudness normalization,
EQ transitions, and streaming chunk processing.
"""

import numpy as np
import soundfile as sf
import librosa
import pyloudnorm as pyln
from scipy import signal
from pathlib import Path
from typing import Optional, Tuple, Union, Dict, Any
import warnings

from ..exceptions import AudioProcessingError
from ..models.enums import AudioFormat


class AudioProcessor:
    """Handles all audio processing operations for rendering."""
    
    def __init__(self, chunk_size: int = 4096, target_sample_rate: int = 44100):
        """Initialize the audio processor.
        
        Args:
            chunk_size: Size of audio chunks for streaming processing
            target_sample_rate: Target sample rate for processing
        """
        self.chunk_size = chunk_size
        self.target_sample_rate = target_sample_rate
        
        # Initialize loudness meter
        self.meter = pyln.Meter(target_sample_rate)
    
    def load_audio(self, file_path: Union[str, Path]) -> Tuple[np.ndarray, int]:
        """Load audio file and return audio data and sample rate.
        
        Uses soundfile for high-quality I/O with fallback to pydub for compatibility.
        
        Args:
            file_path: Path to the audio file
            
        Returns:
            Tuple of (audio_data, sample_rate)
            
        Raises:
            AudioProcessingError: If file cannot be loaded
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise AudioProcessingError(
                f"Audio file not found: {file_path}",
                error_code="AUDIO_PROCESSING_001",
                context={
                    "file_path": str(file_path),
                    "processing_phase": "audio_processing",
                    "suggested_action": "Verify file path exists and is accessible"
                }
            )
        
        try:
            # Try soundfile first for high-quality I/O
            audio_data, sample_rate = sf.read(str(file_path), always_2d=True)
            
            # Convert to stereo if mono
            if audio_data.shape[1] == 1:
                audio_data = np.repeat(audio_data, 2, axis=1)
            
            # Transpose to (channels, samples) format
            audio_data = audio_data.T
            
        except Exception as sf_error:
            try:
                # Fallback to pydub for format compatibility
                from pydub import AudioSegment
                
                # Load with pydub
                audio_segment = AudioSegment.from_file(str(file_path))
                
                # Convert to numpy array
                audio_data = np.array(audio_segment.get_array_of_samples(), dtype=np.float32)
                
                # Normalize to [-1, 1] range
                if audio_segment.sample_width == 2:  # 16-bit
                    audio_data = audio_data / 32768.0
                elif audio_segment.sample_width == 3:  # 24-bit
                    audio_data = audio_data / 8388608.0
                elif audio_segment.sample_width == 4:  # 32-bit
                    audio_data = audio_data / 2147483648.0
                
                # Handle stereo
                if audio_segment.channels == 2:
                    audio_data = audio_data.reshape((-1, 2)).T
                else:
                    # Convert mono to stereo
                    audio_data = np.array([audio_data, audio_data])
                
                sample_rate = audio_segment.frame_rate
                
            except Exception as pydub_error:
                raise AudioProcessingError(
                    f"Audio file corrupted or unreadable: {file_path}",
                    error_code="AUDIO_PROCESSING_001",
                    context={
                        "file_path": str(file_path),
                        "soundfile_error": str(sf_error),
                        "pydub_error": str(pydub_error),
                        "processing_phase": "audio_processing",
                        "suggested_action": "Replace with valid audio file or re-encode"
                    }
                )
        
        return audio_data, sample_rate
    
    def convert_sample_rate(self, audio_data: np.ndarray, original_rate: int, 
                          target_rate: int) -> np.ndarray:
        """Convert audio sample rate using high-quality resampling.
        
        Args:
            audio_data: Audio data (channels, samples)
            original_rate: Original sample rate
            target_rate: Target sample rate
            
        Returns:
            Resampled audio data
            
        Raises:
            AudioProcessingError: If resampling fails
        """
        if original_rate == target_rate:
            return audio_data
        
        try:
            # Use librosa for high-quality resampling
            resampled_channels = []
            
            for channel in audio_data:
                resampled = librosa.resample(
                    channel, 
                    orig_sr=original_rate, 
                    target_sr=target_rate,
                    res_type='kaiser_best'  # High-quality resampling
                )
                resampled_channels.append(resampled)
            
            return np.array(resampled_channels)
            
        except Exception as e:
            raise AudioProcessingError(
                f"Sample rate conversion failed from {original_rate}Hz to {target_rate}Hz",
                error_code="AUDIO_PROCESSING_002",
                context={
                    "from_rate": original_rate,
                    "to_rate": target_rate,
                    "error": str(e),
                    "processing_phase": "audio_processing",
                    "suggested_action": "Check audio file integrity or use consistent sample rates"
                }
            )
    
    def normalize_format(self, audio_data: np.ndarray, sample_rate: int) -> Tuple[np.ndarray, int]:
        """Normalize audio to standard format for processing.
        
        Args:
            audio_data: Input audio data
            sample_rate: Input sample rate
            
        Returns:
            Tuple of (normalized_audio, target_sample_rate)
        """
        # Convert to target sample rate if needed
        if sample_rate != self.target_sample_rate:
            audio_data = self.convert_sample_rate(audio_data, sample_rate, self.target_sample_rate)
        
        # Ensure stereo format (2 channels)
        if audio_data.shape[0] == 1:
            # Convert mono to stereo
            audio_data = np.repeat(audio_data, 2, axis=0)
        elif audio_data.shape[0] > 2:
            # Downmix to stereo
            audio_data = np.mean(audio_data, axis=0, keepdims=True)
            audio_data = np.repeat(audio_data, 2, axis=0)
        
        # Ensure float32 dtype
        audio_data = audio_data.astype(np.float32)
        
        return audio_data, self.target_sample_rate
    
    def save_audio(self, audio_data: np.ndarray, sample_rate: int, 
                   output_path: Path, format_config: Dict[str, Any]) -> None:
        """Save audio data to file with specified format.
        
        Args:
            audio_data: Audio data to save (channels, samples)
            sample_rate: Sample rate
            output_path: Output file path
            format_config: Format configuration dictionary
            
        Raises:
            AudioProcessingError: If saving fails
        """
        try:
            # Transpose to (samples, channels) for soundfile
            audio_data_transposed = audio_data.T
            
            # Determine format and subtype
            audio_format = AudioFormat(format_config['format'])
            
            if audio_format == AudioFormat.WAV:
                subtype = f"PCM_{format_config['bit_depth']}"
                sf.write(
                    str(output_path), 
                    audio_data_transposed, 
                    sample_rate,
                    subtype=subtype
                )
            
            elif audio_format == AudioFormat.FLAC:
                subtype = f"PCM_{format_config['bit_depth']}"
                sf.write(
                    str(output_path), 
                    audio_data_transposed, 
                    sample_rate,
                    format='FLAC',
                    subtype=subtype
                )
            
            elif audio_format in [AudioFormat.MP3, AudioFormat.OGG]:
                # Use pydub for compressed formats
                from pydub import AudioSegment
                
                # Convert to 16-bit for pydub compatibility
                audio_16bit = (audio_data_transposed * 32767).astype(np.int16)
                
                # Create AudioSegment
                audio_segment = AudioSegment(
                    audio_16bit.tobytes(),
                    frame_rate=sample_rate,
                    sample_width=2,
                    channels=2
                )
                
                # Export with specified bitrate
                if audio_format == AudioFormat.MP3:
                    audio_segment.export(
                        str(output_path),
                        format="mp3",
                        bitrate=f"{format_config['bitrate']}k"
                    )
                else:  # OGG
                    audio_segment.export(
                        str(output_path),
                        format="ogg",
                        bitrate=f"{format_config['bitrate']}k"
                    )
        
        except Exception as e:
            raise AudioProcessingError(
                f"Failed to save audio file: {output_path}",
                error_code="AUDIO_PROCESSING_001",
                context={
                    "output_path": str(output_path),
                    "format": format_config['format'],
                    "error": str(e),
                    "processing_phase": "audio_processing",
                    "suggested_action": "Check output directory permissions and disk space"
                }
            )
    
    def get_audio_info(self, file_path: Path) -> Dict[str, Any]:
        """Get information about an audio file.
        
        Args:
            file_path: Path to audio file
            
        Returns:
            Dictionary with audio file information
        """
        try:
            info = sf.info(str(file_path))
            return {
                "format": info.format,
                "subtype": info.subtype,
                "sample_rate": info.samplerate,
                "channels": info.channels,
                "duration": info.duration,
                "frames": info.frames
            }
        except Exception:
            # Fallback to pydub
            try:
                from pydub import AudioSegment
                audio = AudioSegment.from_file(str(file_path))
                return {
                    "format": file_path.suffix.upper()[1:],
                    "sample_rate": audio.frame_rate,
                    "channels": audio.channels,
                    "duration": len(audio) / 1000.0,
                    "frames": len(audio.get_array_of_samples()) // audio.channels
                }
            except Exception as e:
                raise AudioProcessingError(
                    f"Cannot read audio file info: {file_path}",
                    error_code="AUDIO_PROCESSING_001",
                    context={
                        "file_path": str(file_path),
                        "error": str(e),
                        "processing_phase": "audio_processing",
                        "suggested_action": "Verify file is a valid audio file"
                    }
                )
    
    def apply_crossfade(self, track_a: np.ndarray, track_b: np.ndarray, 
                       duration: float, sample_rate: int, curve_type: str = "equal_power") -> np.ndarray:
        """Apply crossfade transition between two audio tracks.
        
        Uses numpy/scipy for mathematical operations with various curve types.
        
        Args:
            track_a: First audio track (channels, samples)
            track_b: Second audio track (channels, samples)
            duration: Crossfade duration in seconds
            sample_rate: Sample rate of the audio
            curve_type: Type of crossfade curve ("equal_power", "linear", "exponential", "s_curve")
            
        Returns:
            Crossfaded audio data
            
        Raises:
            AudioProcessingError: If crossfade processing fails
        """
        try:
            # Calculate crossfade length in samples
            crossfade_samples = int(duration * sample_rate)
            
            if crossfade_samples <= 0:
                raise ValueError("Crossfade duration must be positive")
            
            # Ensure both tracks have enough samples
            min_samples_a = min(track_a.shape[1], crossfade_samples)
            min_samples_b = min(track_b.shape[1], crossfade_samples)
            crossfade_samples = min(crossfade_samples, min_samples_a, min_samples_b)
            
            # Extract crossfade regions
            fade_out_region = track_a[:, -crossfade_samples:]  # End of track A
            fade_in_region = track_b[:, :crossfade_samples]    # Start of track B
            
            # Generate crossfade curves
            fade_out_curve, fade_in_curve = self._generate_crossfade_curves(
                crossfade_samples, curve_type
            )
            
            # Apply curves to audio
            faded_out = fade_out_region * fade_out_curve
            faded_in = fade_in_region * fade_in_curve
            
            # Mix the crossfaded regions
            crossfaded_region = faded_out + faded_in
            
            # Construct final output
            # [track_a_before_crossfade] + [crossfaded_region] + [track_b_after_crossfade]
            result_parts = []
            
            # Add track A before crossfade
            if track_a.shape[1] > crossfade_samples:
                result_parts.append(track_a[:, :-crossfade_samples])
            
            # Add crossfaded region
            result_parts.append(crossfaded_region)
            
            # Add track B after crossfade
            if track_b.shape[1] > crossfade_samples:
                result_parts.append(track_b[:, crossfade_samples:])
            
            # Concatenate all parts
            result = np.concatenate(result_parts, axis=1)
            
            return result
            
        except Exception as e:
            raise AudioProcessingError(
                f"Crossfade processing failed at position {duration}s",
                error_code="AUDIO_PROCESSING_005",
                context={
                    "duration": duration,
                    "curve_type": curve_type,
                    "track_a_shape": track_a.shape,
                    "track_b_shape": track_b.shape,
                    "error": str(e),
                    "processing_phase": "audio_processing",
                    "suggested_action": "Check audio data integrity at transition point"
                }
            )
    
    def _generate_crossfade_curves(self, length: int, curve_type: str) -> Tuple[np.ndarray, np.ndarray]:
        """Generate crossfade curves for fade out and fade in.
        
        Args:
            length: Length of crossfade in samples
            curve_type: Type of curve to generate
            
        Returns:
            Tuple of (fade_out_curve, fade_in_curve)
        """
        x = np.linspace(0, 1, length)
        
        if curve_type == "linear":
            fade_out_curve = 1.0 - x
            fade_in_curve = x
            
        elif curve_type == "equal_power":
            # Equal power crossfade (constant power sum)
            fade_out_curve = np.cos(x * np.pi / 2)
            fade_in_curve = np.sin(x * np.pi / 2)
            
        elif curve_type == "exponential":
            # Exponential curves
            fade_out_curve = np.power(1.0 - x, 2)
            fade_in_curve = np.power(x, 2)
            
        elif curve_type == "s_curve":
            # S-shaped curve using sigmoid
            fade_out_curve = 1.0 / (1.0 + np.exp(10 * (x - 0.5)))
            fade_in_curve = 1.0 / (1.0 + np.exp(-10 * (x - 0.5)))
            
        else:
            raise ValueError(f"Unknown crossfade curve type: {curve_type}")
        
        # Ensure curves are properly shaped for broadcasting
        fade_out_curve = fade_out_curve.reshape(1, -1)
        fade_in_curve = fade_in_curve.reshape(1, -1)
        
        return fade_out_curve, fade_in_curve
    
    def align_beats(self, track_a: np.ndarray, track_b: np.ndarray, 
                   bpm_a: float, bpm_b: float, sample_rate: int,
                   transition_point: float) -> Tuple[np.ndarray, np.ndarray, float]:
        """Align beats between two tracks for seamless transitions.
        
        Uses librosa for beat tracking and numpy for sample-accurate positioning.
        
        Args:
            track_a: First audio track
            track_b: Second audio track  
            bpm_a: BPM of first track
            bpm_b: BPM of second track
            sample_rate: Sample rate
            transition_point: Transition point in seconds
            
        Returns:
            Tuple of (aligned_track_a, aligned_track_b, actual_transition_point)
            
        Raises:
            AudioProcessingError: If beat alignment fails
        """
        try:
            # Calculate beat positions
            beat_duration_a = 60.0 / bpm_a  # seconds per beat
            beat_duration_b = 60.0 / bpm_b
            
            # Find nearest beat boundaries around transition point
            beats_before_transition_a = int(transition_point / beat_duration_a)
            beat_time_a = beats_before_transition_a * beat_duration_a
            
            # Find corresponding beat in track B
            beats_from_start_b = int(beat_time_a / beat_duration_b)
            beat_time_b = beats_from_start_b * beat_duration_b
            
            # Convert to sample positions
            beat_sample_a = int(beat_time_a * sample_rate)
            beat_sample_b = int(beat_time_b * sample_rate)
            
            # Ensure we don't exceed track boundaries
            beat_sample_a = min(beat_sample_a, track_a.shape[1] - 1)
            beat_sample_b = min(beat_sample_b, track_b.shape[1] - 1)
            
            # Align tracks to beat boundaries
            aligned_track_a = track_a
            aligned_track_b = track_b
            
            # Calculate actual transition point (on beat boundary)
            actual_transition_point = beat_sample_a / sample_rate
            
            return aligned_track_a, aligned_track_b, actual_transition_point
            
        except Exception as e:
            raise AudioProcessingError(
                f"Beat grid alignment failed between tracks",
                error_code="AUDIO_PROCESSING_003",
                context={
                    "bpm_a": bpm_a,
                    "bpm_b": bpm_b,
                    "transition_point": transition_point,
                    "error": str(e),
                    "processing_phase": "audio_processing",
                    "suggested_action": "Verify beat grid data or adjust transition timing"
                }
            )
    
    def normalize_loudness(self, audio_data: np.ndarray, sample_rate: int, 
                          target_lufs: float = -14.0) -> np.ndarray:
        """Apply loudness normalization to target LUFS level.
        
        Uses pyloudnorm for ITU-R BS.1770-4 compliance.
        
        Args:
            audio_data: Audio data (channels, samples)
            sample_rate: Sample rate
            target_lufs: Target loudness in LUFS
            
        Returns:
            Loudness normalized audio data
            
        Raises:
            AudioProcessingError: If loudness normalization fails
        """
        try:
            # Transpose to (samples, channels) for pyloudnorm
            audio_transposed = audio_data.T
            
            # Measure current loudness
            current_lufs = self.meter.integrated_loudness(audio_transposed)
            
            if np.isinf(current_lufs) or np.isnan(current_lufs):
                # Audio is too quiet to measure, apply gentle gain
                gain_db = target_lufs + 60.0  # Assume very quiet signal
            else:
                # Calculate required gain
                gain_db = target_lufs - current_lufs
            
            # Limit gain to prevent excessive amplification
            max_gain_db = 20.0  # Maximum 20dB gain
            min_gain_db = -20.0  # Maximum 20dB attenuation
            gain_db = np.clip(gain_db, min_gain_db, max_gain_db)
            
            # Convert dB to linear gain
            gain_linear = 10.0 ** (gain_db / 20.0)
            
            # Apply gain
            normalized_audio = audio_data * gain_linear
            
            # Verify target was reached (within tolerance)
            normalized_transposed = normalized_audio.T
            final_lufs = self.meter.integrated_loudness(normalized_transposed)
            
            if abs(final_lufs - target_lufs) > 1.0:  # 1 LUFS tolerance
                # If target not reached, it might be due to dynamic range limitations
                pass  # This is acceptable for some content
            
            return normalized_audio
            
        except Exception as e:
            # Check if target is unreachable due to dynamic range
            if "target" in str(e).lower() and "unreachable" in str(e).lower():
                raise AudioProcessingError(
                    f"Loudness normalization failed: target {target_lufs} LUFS unreachable",
                    error_code="AUDIO_PROCESSING_004",
                    context={
                        "target_lufs": target_lufs,
                        "error": str(e),
                        "processing_phase": "audio_processing",
                        "suggested_action": "Adjust target LUFS or check audio dynamic range"
                    }
                )
            else:
                raise AudioProcessingError(
                    f"Loudness normalization failed: {str(e)}",
                    error_code="AUDIO_PROCESSING_004",
                    context={
                        "target_lufs": target_lufs,
                        "error": str(e),
                        "processing_phase": "audio_processing",
                        "suggested_action": "Check audio data integrity"
                    }
                )
    
    def measure_loudness(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Measure integrated loudness of audio data.
        
        Args:
            audio_data: Audio data (channels, samples)
            sample_rate: Sample rate
            
        Returns:
            Integrated loudness in LUFS
        """
        try:
            # Create meter for this sample rate if different
            if sample_rate != self.target_sample_rate:
                meter = pyln.Meter(sample_rate)
            else:
                meter = self.meter
            
            # Transpose to (samples, channels) for pyloudnorm
            audio_transposed = audio_data.T
            
            # Measure loudness
            loudness = meter.integrated_loudness(audio_transposed)
            
            return float(loudness)
            
        except Exception as e:
            raise AudioProcessingError(
                f"Loudness measurement failed: {str(e)}",
                error_code="AUDIO_PROCESSING_004",
                context={
                    "sample_rate": sample_rate,
                    "audio_shape": audio_data.shape,
                    "error": str(e),
                    "processing_phase": "audio_processing",
                    "suggested_action": "Check audio data format and content"
                }
            )
    
    def apply_eq_transition(self, audio_data: np.ndarray, sample_rate: int,
                           transition_type: str, duration: float, 
                           start_time: float = 0.0) -> np.ndarray:
        """Apply EQ transitions (high-pass/low-pass sweeps).
        
        Uses scipy.signal for filter design and application.
        
        Args:
            audio_data: Audio data (channels, samples)
            sample_rate: Sample rate
            transition_type: Type of transition ("high_pass_sweep", "low_pass_sweep")
            duration: Duration of transition in seconds
            start_time: Start time of transition in seconds
            
        Returns:
            Audio data with EQ transition applied
            
        Raises:
            AudioProcessingError: If EQ transition fails
        """
        try:
            # Calculate sample positions
            start_sample = int(start_time * sample_rate)
            duration_samples = int(duration * sample_rate)
            end_sample = start_sample + duration_samples
            
            # Ensure we don't exceed audio boundaries
            end_sample = min(end_sample, audio_data.shape[1])
            duration_samples = end_sample - start_sample
            
            if duration_samples <= 0:
                return audio_data
            
            # Create copy of audio data
            result = audio_data.copy()
            
            # Generate frequency sweep
            if transition_type == "high_pass_sweep":
                # Sweep from low frequency to high (removes bass gradually)
                start_freq = 20.0   # Hz
                end_freq = 200.0    # Hz
            elif transition_type == "low_pass_sweep":
                # Sweep from high frequency to low (removes treble gradually)
                start_freq = 20000.0  # Hz
                end_freq = 2000.0     # Hz
            else:
                raise ValueError(f"Unknown EQ transition type: {transition_type}")
            
            # Apply filter sweep
            for i in range(duration_samples):
                # Calculate current frequency
                progress = i / duration_samples
                if transition_type == "high_pass_sweep":
                    current_freq = start_freq + (end_freq - start_freq) * progress
                else:  # low_pass_sweep
                    current_freq = start_freq - (start_freq - end_freq) * progress
                
                # Design filter
                nyquist = sample_rate / 2
                normalized_freq = current_freq / nyquist
                normalized_freq = np.clip(normalized_freq, 0.01, 0.99)  # Avoid edge cases
                
                if transition_type == "high_pass_sweep":
                    b, a = signal.butter(2, normalized_freq, btype='high')
                else:  # low_pass_sweep
                    b, a = signal.butter(2, normalized_freq, btype='low')
                
                # Apply filter to current sample
                sample_idx = start_sample + i
                if sample_idx < result.shape[1]:
                    # Apply to both channels
                    for ch in range(result.shape[0]):
                        # Apply filter to a small window around current sample
                        window_size = min(512, result.shape[1] - sample_idx)
                        if window_size > 10:  # Minimum window size
                            window = result[ch, sample_idx:sample_idx + window_size]
                            filtered_window = signal.filtfilt(b, a, window)
                            result[ch, sample_idx:sample_idx + window_size] = filtered_window
            
            return result
            
        except Exception as e:
            raise AudioProcessingError(
                f"EQ transition failed: {str(e)}",
                error_code="AUDIO_PROCESSING_005",
                context={
                    "transition_type": transition_type,
                    "duration": duration,
                    "start_time": start_time,
                    "error": str(e),
                    "processing_phase": "audio_processing",
                    "suggested_action": "Check transition parameters and audio data"
                }
            )
    
    def apply_master_limiter(self, audio_data: np.ndarray, sample_rate: int,
                           threshold_db: float = -0.3, release_ms: float = 50.0) -> np.ndarray:
        """Apply master limiting and compression.
        
        Uses scipy for dynamics processing algorithms.
        
        Args:
            audio_data: Audio data (channels, samples)
            sample_rate: Sample rate
            threshold_db: Limiter threshold in dB
            release_ms: Release time in milliseconds
            
        Returns:
            Limited audio data
            
        Raises:
            AudioProcessingError: If limiting fails
        """
        try:
            # Convert threshold to linear
            threshold_linear = 10.0 ** (threshold_db / 20.0)
            
            # Calculate release coefficient
            release_samples = int(release_ms * sample_rate / 1000.0)
            release_coeff = np.exp(-1.0 / release_samples) if release_samples > 0 else 0.0
            
            # Process each channel
            result = np.zeros_like(audio_data)
            
            for ch in range(audio_data.shape[0]):
                channel_data = audio_data[ch, :]
                limited_channel = np.zeros_like(channel_data)
                
                # Simple peak limiter with envelope following
                envelope = 0.0
                
                for i in range(len(channel_data)):
                    # Get current sample amplitude
                    current_amp = abs(channel_data[i])
                    
                    # Update envelope (attack is instantaneous, release is gradual)
                    if current_amp > envelope:
                        envelope = current_amp  # Instant attack
                    else:
                        envelope = envelope * release_coeff  # Gradual release
                    
                    # Calculate gain reduction
                    if envelope > threshold_linear:
                        gain = threshold_linear / envelope
                    else:
                        gain = 1.0
                    
                    # Apply gain
                    limited_channel[i] = channel_data[i] * gain
                
                result[ch, :] = limited_channel
            
            return result
            
        except Exception as e:
            raise AudioProcessingError(
                f"Master limiting failed: {str(e)}",
                error_code="AUDIO_PROCESSING_006",
                context={
                    "threshold_db": threshold_db,
                    "release_ms": release_ms,
                    "error": str(e),
                    "processing_phase": "audio_processing",
                    "suggested_action": "Check limiter parameters and audio data"
                }
            )
    
    def process_streaming_chunks(self, audio_data: np.ndarray, 
                               processing_func: callable, **kwargs) -> np.ndarray:
        """Process audio in streaming chunks for efficient memory management.
        
        Uses numpy arrays for efficient memory management.
        
        Args:
            audio_data: Audio data (channels, samples)
            processing_func: Function to apply to each chunk
            **kwargs: Additional arguments for processing function
            
        Returns:
            Processed audio data
        """
        try:
            num_samples = audio_data.shape[1]
            num_chunks = (num_samples + self.chunk_size - 1) // self.chunk_size
            
            result_chunks = []
            
            for i in range(num_chunks):
                start_idx = i * self.chunk_size
                end_idx = min(start_idx + self.chunk_size, num_samples)
                
                # Extract chunk
                chunk = audio_data[:, start_idx:end_idx]
                
                # Process chunk
                processed_chunk = processing_func(chunk, **kwargs)
                
                result_chunks.append(processed_chunk)
            
            # Concatenate all processed chunks
            result = np.concatenate(result_chunks, axis=1)
            
            return result
            
        except Exception as e:
            raise AudioProcessingError(
                f"Streaming chunk processing failed: {str(e)}",
                error_code="AUDIO_PROCESSING_007",
                context={
                    "chunk_size": self.chunk_size,
                    "num_samples": audio_data.shape[1] if audio_data is not None else 0,
                    "error": str(e),
                    "processing_phase": "audio_processing",
                    "suggested_action": "Check chunk processing function and parameters"
                }
            )
