"""Integration tests for performance validation.

These tests validate that the renderer meets performance requirements
including render speed, startup time, memory usage, and progress updates.
"""

import pytest
from pathlib import Path
import tempfile
import time
import threading
from unittest.mock import Mock

from automix.render import RenderEngine
from automix.models.output import OutputConfig, AudioOutputConfig, VideoOutputConfig
from automix.models.enums import AudioFormat, VideoFormat, VideoQualityProfile


class TestPerformanceValidation:
    """Test performance validation requirements."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Create test mix plans of different lengths
        self.short_mix_plan = self._create_mix_plan(duration=60.0, num_tracks=2)
        self.medium_mix_plan = self._create_mix_plan(duration=120.0, num_tracks=4)
        self.long_mix_plan = self._create_mix_plan(duration=7200.0, num_tracks=20)  # 2 hours
    
    def _create_mix_plan(self, duration: float, num_tracks: int) -> dict:
        """Create a mix plan with specified duration and track count."""
        track_duration = duration / num_tracks
        
        tracks = []
        sequence = []
        transitions = []
        
        for i in range(num_tracks):
            track_id = f"track_{i+1:03d}"
            tracks.append({
                "id": track_id,
                "file_path": f"test_track_{i+1}.wav",
                "duration": track_duration,
                "bpm": 128.0 + (i * 2),
                "key": "C"
            })
            
            start_time = i * (track_duration * 0.9)  # 10% overlap
            sequence.append({
                "position": i,
                "track_id": track_id,
                "start_time": start_time
            })
            
            # Add transition between consecutive tracks
            if i > 0:
                transitions.append({
                    "from_track": f"track_{i:03d}",
                    "to_track": track_id,
                    "type": "GRADUAL_BLEND",
                    "duration": track_duration * 0.1
                })
        
        return {
            "metadata": {
                "version": "1.0",
                "total_duration": duration,
                "num_tracks": num_tracks
            },
            "tracks": tracks,
            "sequence": sequence,
            "transitions": transitions
        }
    
    def test_startup_time_requirement(self):
        """Test that renderer startup time is under 30 seconds."""
        # NOTE: This test MUST FAIL initially (implementation not ready)
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="startup_test"
        )
        
        # Measure startup time (engine initialization + first render call)
        start_time = time.time()
        
        engine = RenderEngine()
        
        # Start render process (this includes validation and setup)
        try:
            result = engine.render(self.short_mix_plan, output_config)
        except Exception:
            # Even if render fails, startup should be fast
            pass
        
        startup_time = time.time() - start_time
        
        # Startup time requirement: < 30 seconds
        assert startup_time < 30.0, f"Startup time {startup_time:.2f}s exceeds 30s requirement"
    
    def test_render_speed_faster_than_realtime_short_mix(self):
        """Test that short mixes render faster than real-time."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            output_directory=self.temp_dir,
            base_filename="speed_short_test"
        )
        
        start_time = time.time()
        
        engine = RenderEngine()
        result = engine.render(self.short_mix_plan, output_config)
        
        render_time = time.time() - start_time
        mix_duration = self.short_mix_plan["metadata"]["total_duration"]
        
        assert result.status == "completed"
        
        # Performance requirement: faster than real-time
        performance_ratio = mix_duration / render_time
        assert performance_ratio > 1.0, f"Render speed {performance_ratio:.2f}x is not faster than real-time"
        
        # For short mixes, should be significantly faster
        assert performance_ratio > 2.0, f"Short mix should render at least 2x real-time, got {performance_ratio:.2f}x"
    
    def test_render_speed_faster_than_realtime_medium_mix(self):
        """Test that medium-length mixes render faster than real-time."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.MP3,
                sample_rate=44100,
                bitrate=320
            ),
            output_directory=self.temp_dir,
            base_filename="speed_medium_test"
        )
        
        start_time = time.time()
        
        engine = RenderEngine()
        result = engine.render(self.medium_mix_plan, output_config)
        
        render_time = time.time() - start_time
        mix_duration = self.medium_mix_plan["metadata"]["total_duration"]
        
        assert result.status == "completed"
        
        # Performance requirement: faster than real-time for <2hr mixes
        performance_ratio = mix_duration / render_time
        assert performance_ratio > 1.0, f"Medium mix render speed {performance_ratio:.2f}x is not faster than real-time"
    
    def test_progress_update_frequency_requirement(self):
        """Test that progress updates occur at least every 10 seconds."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="progress_freq_test"
        )
        
        # Track progress update timing
        progress_timestamps = []
        
        def progress_callback(progress_info):
            progress_timestamps.append(time.time())
        
        engine = RenderEngine()
        result = engine.render(self.medium_mix_plan, output_config, 
                             progress_callback=progress_callback)
        
        assert result.status == "completed"
        assert len(progress_timestamps) > 0
        
        # Check intervals between progress updates
        if len(progress_timestamps) > 1:
            intervals = []
            for i in range(1, len(progress_timestamps)):
                interval = progress_timestamps[i] - progress_timestamps[i-1]
                intervals.append(interval)
            
            # No interval should exceed 10 seconds
            max_interval = max(intervals)
            assert max_interval <= 10.0, f"Progress update interval {max_interval:.2f}s exceeds 10s requirement"
    
    def test_memory_usage_streaming_processing(self):
        """Test that memory usage remains reasonable with streaming processing."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            output_directory=self.temp_dir,
            base_filename="memory_test"
        )
        
        # Monitor memory usage during rendering
        memory_samples = []
        
        def memory_monitor():
            import psutil
            process = psutil.Process()
            while True:
                try:
                    memory_mb = process.memory_info().rss / 1024 / 1024
                    memory_samples.append(memory_mb)
                    time.sleep(1.0)
                except:
                    break
        
        # Start memory monitoring
        monitor_thread = threading.Thread(target=memory_monitor, daemon=True)
        monitor_thread.start()
        
        engine = RenderEngine()
        result = engine.render(self.long_mix_plan, output_config)
        
        assert result.status == "completed"
        
        if memory_samples:
            max_memory_mb = max(memory_samples)
            
            # Memory usage should be reasonable (implementation-dependent threshold)
            # For 2-hour mix, should not exceed 2GB
            assert max_memory_mb < 2048, f"Memory usage {max_memory_mb:.1f}MB exceeds 2GB limit"
    
    def test_concurrent_render_performance(self):
        """Test performance with multiple concurrent render jobs."""
        output_configs = []
        for i in range(3):
            config = OutputConfig(
                audio_output=AudioOutputConfig(format=AudioFormat.WAV),
                output_directory=self.temp_dir,
                base_filename=f"concurrent_test_{i}"
            )
            output_configs.append(config)
        
        # Run concurrent renders
        start_time = time.time()
        
        def render_worker(config, results, index):
            try:
                engine = RenderEngine()
                result = engine.render(self.short_mix_plan, config)
                results[index] = result
            except Exception as e:
                results[index] = e
        
        results = [None] * 3
        threads = []
        
        for i, config in enumerate(output_configs):
            thread = threading.Thread(target=render_worker, args=(config, results, i))
            threads.append(thread)
            thread.start()
        
        # Wait for all renders to complete
        for thread in threads:
            thread.join()
        
        total_time = time.time() - start_time
        
        # Verify all renders completed successfully
        for i, result in enumerate(results):
            assert not isinstance(result, Exception), f"Render {i} failed: {result}"
            assert result.status == "completed"
        
        # Concurrent renders should not take much longer than sequential
        # (allowing for some overhead)
        mix_duration = self.short_mix_plan["metadata"]["total_duration"]
        expected_max_time = mix_duration * 2  # Allow 2x real-time for concurrent
        
        assert total_time < expected_max_time, f"Concurrent renders took {total_time:.2f}s, expected < {expected_max_time:.2f}s"
    
    def test_video_rendering_performance(self):
        """Test video rendering performance requirements."""
        output_config = OutputConfig(
            video_output=VideoOutputConfig(
                format=VideoFormat.MP4,
                resolution={"width": 1920, "height": 1080},
                fps=30,
                quality_profile=VideoQualityProfile.WEB
            ),
            output_directory=self.temp_dir,
            base_filename="video_perf_test"
        )
        
        start_time = time.time()
        
        engine = RenderEngine()
        result = engine.render(self.short_mix_plan, output_config)
        
        render_time = time.time() - start_time
        mix_duration = self.short_mix_plan["metadata"]["total_duration"]
        
        assert result.status == "completed"
        
        # Video rendering should still be reasonably fast
        # (may be slower than audio-only but should complete in reasonable time)
        performance_ratio = mix_duration / render_time
        
        # For web quality, should still be faster than real-time
        assert performance_ratio > 0.5, f"Video render speed {performance_ratio:.2f}x is too slow"
    
    def test_large_file_handling_performance(self):
        """Test performance with large audio files."""
        # Create mix plan with large file references
        large_mix_plan = {
            "metadata": {"version": "1.0", "total_duration": 3600.0, "num_tracks": 1},
            "tracks": [
                {
                    "id": "large_track",
                    "file_path": "large_file.wav",  # 1-hour file
                    "duration": 3600.0,
                    "bpm": 128.0
                }
            ],
            "sequence": [
                {"position": 0, "track_id": "large_track", "start_time": 0.0}
            ],
            "transitions": []
        }
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16
            ),
            output_directory=self.temp_dir,
            base_filename="large_file_test"
        )
        
        start_time = time.time()
        
        engine = RenderEngine()
        
        try:
            result = engine.render(large_mix_plan, output_config)
            render_time = time.time() - start_time
            
            # Should handle large files without excessive memory usage
            # Performance may be slower but should complete
            assert result.status == "completed"
            
        except Exception as e:
            # If file doesn't exist, that's expected in test environment
            # But the error should occur quickly (not after long processing)
            error_time = time.time() - start_time
            assert error_time < 10.0, f"Error detection took too long: {error_time:.2f}s"
    
    def test_format_conversion_performance(self):
        """Test performance of different format conversions."""
        formats_to_test = [
            (AudioFormat.WAV, 16),
            (AudioFormat.MP3, 320),
            (AudioFormat.FLAC, 24),
            (AudioFormat.OGG, 256)
        ]
        
        performance_results = {}
        
        for audio_format, quality in formats_to_test:
            if audio_format in [AudioFormat.WAV, AudioFormat.FLAC]:
                config = AudioOutputConfig(
                    format=audio_format,
                    sample_rate=44100,
                    bit_depth=quality
                )
            else:
                config = AudioOutputConfig(
                    format=audio_format,
                    sample_rate=44100,
                    bitrate=quality
                )
            
            output_config = OutputConfig(
                audio_output=config,
                output_directory=self.temp_dir,
                base_filename=f"format_{audio_format.value}_test"
            )
            
            start_time = time.time()
            
            engine = RenderEngine()
            result = engine.render(self.short_mix_plan, output_config)
            
            render_time = time.time() - start_time
            performance_results[audio_format] = render_time
            
            assert result.status == "completed"
        
        # All formats should render in reasonable time
        for audio_format, render_time in performance_results.items():
            mix_duration = self.short_mix_plan["metadata"]["total_duration"]
            performance_ratio = mix_duration / render_time
            
            assert performance_ratio > 0.5, f"Format {audio_format.value} too slow: {performance_ratio:.2f}x"
    
    def test_transition_processing_performance(self):
        """Test performance impact of complex transitions."""
        # Create mix with many transitions
        complex_mix_plan = self._create_mix_plan(duration=300.0, num_tracks=10)
        
        # Add more complex transitions
        complex_transitions = []
        for i in range(len(complex_mix_plan["transitions"])):
            transition = complex_mix_plan["transitions"][i].copy()
            transition["type"] = "GRADUAL_BLEND"
            transition["duration"] = 15.0  # Longer transitions
            complex_transitions.append(transition)
        
        complex_mix_plan["transitions"] = complex_transitions
        
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="complex_transitions_test"
        )
        
        start_time = time.time()
        
        engine = RenderEngine()
        result = engine.render(complex_mix_plan, output_config)
        
        render_time = time.time() - start_time
        mix_duration = complex_mix_plan["metadata"]["total_duration"]
        
        assert result.status == "completed"
        
        # Complex transitions should not severely impact performance
        performance_ratio = mix_duration / render_time
        assert performance_ratio > 0.8, f"Complex transitions too slow: {performance_ratio:.2f}x"
    
    def test_progress_reporting_overhead(self):
        """Test that progress reporting doesn't significantly impact performance."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="progress_overhead_test"
        )
        
        # Render without progress callback
        start_time = time.time()
        engine1 = RenderEngine()
        result1 = engine1.render(self.medium_mix_plan, output_config)
        time_without_progress = time.time() - start_time
        
        # Render with frequent progress callback
        progress_calls = []
        
        def frequent_callback(progress_info):
            progress_calls.append(progress_info)
            # Simulate some processing in callback
            time.sleep(0.001)
        
        output_config.base_filename = "progress_overhead_test_2"
        
        start_time = time.time()
        engine2 = RenderEngine()
        result2 = engine2.render(self.medium_mix_plan, output_config, 
                                progress_callback=frequent_callback)
        time_with_progress = time.time() - start_time
        
        assert result1.status == "completed"
        assert result2.status == "completed"
        assert len(progress_calls) > 0
        
        # Progress reporting overhead should be minimal
        overhead_ratio = time_with_progress / time_without_progress
        assert overhead_ratio < 1.2, f"Progress reporting overhead too high: {overhead_ratio:.2f}x"
    
    def test_cleanup_performance(self):
        """Test that cleanup operations don't significantly delay completion."""
        output_config = OutputConfig(
            audio_output=AudioOutputConfig(format=AudioFormat.WAV),
            output_directory=self.temp_dir,
            base_filename="cleanup_perf_test"
        )
        
        # Measure total time including cleanup
        start_time = time.time()
        
        engine = RenderEngine()
        result = engine.render(self.short_mix_plan, output_config)
        
        # Force cleanup operations
        engine.cleanup()
        
        total_time = time.time() - start_time
        
        assert result.status == "completed"
        
        # Cleanup should not add significant time
        mix_duration = self.short_mix_plan["metadata"]["total_duration"]
        performance_ratio = mix_duration / total_time
        
        # Should still be faster than real-time even with cleanup
        assert performance_ratio > 1.0, f"Cleanup impacted performance too much: {performance_ratio:.2f}x"
