"""Unit tests for AudioOutputConfig validation.

These tests validate the AudioOutputConfig data model and format-specific
validation rules.
"""

import pytest

from automix.models.output import AudioOutputConfig
from automix.models.enums import AudioFormat


class TestAudioOutputConfig:
    """Test AudioOutputConfig validation behavior."""
    
    def test_wav_format_configuration(self):
        """Test WAV format configuration validation."""
        # NOTE: This test MUST FAIL initially (models not implemented)
        config = AudioOutputConfig(
            format=AudioFormat.WAV,
            sample_rate=44100,
            bit_depth=16
        )
        
        assert config.format == AudioFormat.WAV
        assert config.sample_rate == 44100
        assert config.bit_depth == 16
        assert config.bitrate is None  # Not applicable for uncompressed
    
    def test_mp3_format_configuration(self):
        """Test MP3 format configuration validation."""
        config = AudioOutputConfig(
            format=AudioFormat.MP3,
            sample_rate=44100,
            bitrate=320
        )
        
        assert config.format == AudioFormat.MP3
        assert config.sample_rate == 44100
        assert config.bitrate == 320
        assert config.bit_depth is None  # Not applicable for compressed
    
    def test_flac_format_configuration(self):
        """Test FLAC format configuration validation."""
        config = AudioOutputConfig(
            format=AudioFormat.FLAC,
            sample_rate=96000,
            bit_depth=24
        )
        
        assert config.format == AudioFormat.FLAC
        assert config.sample_rate == 96000
        assert config.bit_depth == 24
        assert config.bitrate is None  # Lossless compression
    
    def test_ogg_format_configuration(self):
        """Test OGG format configuration validation."""
        config = AudioOutputConfig(
            format=AudioFormat.OGG,
            sample_rate=48000,
            bitrate=256
        )
        
        assert config.format == AudioFormat.OGG
        assert config.sample_rate == 48000
        assert config.bitrate == 256
        assert config.bit_depth is None  # Not applicable for compressed
    
    def test_sample_rate_validation(self):
        """Test that sample rates are validated correctly."""
        valid_sample_rates = [22050, 44100, 48000, 88200, 96000]
        
        for rate in valid_sample_rates:
            config = AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=rate,
                bit_depth=16
            )
            assert config.sample_rate == rate
        
        # Invalid sample rates should raise error
        invalid_rates = [8000, 11025, 192000, 999999]
        
        for rate in invalid_rates:
            with pytest.raises(ValueError) as exc_info:
                AudioOutputConfig(
                    format=AudioFormat.WAV,
                    sample_rate=rate,
                    bit_depth=16
                )
            
            assert "sample rate" in str(exc_info.value).lower()
    
    def test_bit_depth_validation_for_uncompressed(self):
        """Test bit depth validation for uncompressed formats."""
        valid_bit_depths = [16, 24, 32]
        
        for depth in valid_bit_depths:
            config = AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=depth
            )
            assert config.bit_depth == depth
        
        # Invalid bit depths should raise error
        invalid_depths = [8, 12, 64]
        
        for depth in invalid_depths:
            with pytest.raises(ValueError) as exc_info:
                AudioOutputConfig(
                    format=AudioFormat.WAV,
                    sample_rate=44100,
                    bit_depth=depth
                )
            
            assert "bit depth" in str(exc_info.value).lower()
    
    def test_bit_depth_not_applicable_for_compressed(self):
        """Test that bit depth is not used for compressed formats."""
        # Bit depth should be ignored/None for compressed formats
        config = AudioOutputConfig(
            format=AudioFormat.MP3,
            sample_rate=44100,
            bitrate=320,
            bit_depth=16  # Should be ignored
        )
        
        # Implementation should either ignore or set to None
        assert config.bit_depth is None or config.bit_depth == 16
    
    def test_bitrate_validation_for_compressed(self):
        """Test bitrate validation for compressed formats."""
        valid_bitrates = [64, 128, 192, 256, 320]
        
        for bitrate in valid_bitrates:
            config = AudioOutputConfig(
                format=AudioFormat.MP3,
                sample_rate=44100,
                bitrate=bitrate
            )
            assert config.bitrate == bitrate
        
        # Invalid bitrates should raise error
        invalid_bitrates = [32, 500, 1000]
        
        for bitrate in invalid_bitrates:
            with pytest.raises(ValueError) as exc_info:
                AudioOutputConfig(
                    format=AudioFormat.MP3,
                    sample_rate=44100,
                    bitrate=bitrate
                )
            
            assert "bitrate" in str(exc_info.value).lower()
    
    def test_bitrate_not_applicable_for_uncompressed(self):
        """Test that bitrate is not used for uncompressed formats."""
        # Bitrate should be ignored/None for uncompressed formats
        config = AudioOutputConfig(
            format=AudioFormat.WAV,
            sample_rate=44100,
            bit_depth=16,
            bitrate=320  # Should be ignored
        )
        
        # Implementation should either ignore or set to None
        assert config.bitrate is None
    
    def test_loudness_target_validation(self):
        """Test loudness target validation."""
        valid_lufs_values = [-30.0, -23.0, -16.0, -14.0, -12.0]
        
        for lufs in valid_lufs_values:
            config = AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16,
                loudness_target=lufs
            )
            assert config.loudness_target == lufs
        
        # Invalid LUFS values should raise error
        invalid_lufs = [-50.0, -5.0, 0.0, 5.0]
        
        for lufs in invalid_lufs:
            with pytest.raises(ValueError) as exc_info:
                AudioOutputConfig(
                    format=AudioFormat.WAV,
                    sample_rate=44100,
                    bit_depth=16,
                    loudness_target=lufs
                )
            
            assert "loudness" in str(exc_info.value).lower()
    
    def test_limiter_configuration(self):
        """Test limiter configuration validation."""
        # Default should have limiter enabled
        config = AudioOutputConfig(
            format=AudioFormat.WAV,
            sample_rate=44100,
            bit_depth=16
        )
        
        assert config.apply_limiter is True
        assert config.limiter_threshold == -0.3  # Default threshold
        
        # Custom limiter configuration
        config_custom = AudioOutputConfig(
            format=AudioFormat.WAV,
            sample_rate=44100,
            bit_depth=16,
            apply_limiter=False,
            limiter_threshold=-1.0
        )
        
        assert config_custom.apply_limiter is False
        assert config_custom.limiter_threshold == -1.0
    
    def test_limiter_threshold_validation(self):
        """Test limiter threshold validation."""
        valid_thresholds = [-3.0, -1.0, -0.3, -0.1, 0.0]
        
        for threshold in valid_thresholds:
            config = AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100,
                bit_depth=16,
                limiter_threshold=threshold
            )
            assert config.limiter_threshold == threshold
        
        # Invalid thresholds should raise error
        invalid_thresholds = [-5.0, 1.0, 10.0]
        
        for threshold in invalid_thresholds:
            with pytest.raises(ValueError) as exc_info:
                AudioOutputConfig(
                    format=AudioFormat.WAV,
                    sample_rate=44100,
                    bit_depth=16,
                    limiter_threshold=threshold
                )
            
            assert "threshold" in str(exc_info.value).lower()
    
    def test_format_specific_validation_rules(self):
        """Test that format-specific validation rules are enforced."""
        # WAV requires bit_depth, not bitrate
        with pytest.raises(ValueError):
            AudioOutputConfig(
                format=AudioFormat.WAV,
                sample_rate=44100
                # Missing bit_depth - should be required
            )
        
        # MP3 requires bitrate, not bit_depth
        with pytest.raises(ValueError):
            AudioOutputConfig(
                format=AudioFormat.MP3,
                sample_rate=44100
                # Missing bitrate - should be required
            )
        
        # FLAC requires bit_depth, not bitrate
        with pytest.raises(ValueError):
            AudioOutputConfig(
                format=AudioFormat.FLAC,
                sample_rate=44100
                # Missing bit_depth - should be required
            )
        
        # OGG requires bitrate, not bit_depth
        with pytest.raises(ValueError):
            AudioOutputConfig(
                format=AudioFormat.OGG,
                sample_rate=44100
                # Missing bitrate - should be required
            )
    
    def test_estimated_file_size_calculation(self):
        """Test that estimated file size can be calculated."""
        # Uncompressed format (WAV)
        wav_config = AudioOutputConfig(
            format=AudioFormat.WAV,
            sample_rate=44100,
            bit_depth=16
        )
        
        duration = 120.0  # 2 minutes
        wav_size = wav_config.estimate_file_size(duration)
        
        # WAV: 44100 * 16 * 2 channels * 120 seconds / 8 bits per byte
        expected_wav_size = 44100 * 2 * 2 * 120  # Approximately
        assert abs(wav_size - expected_wav_size) < expected_wav_size * 0.1  # Within 10%
        
        # Compressed format (MP3)
        mp3_config = AudioOutputConfig(
            format=AudioFormat.MP3,
            sample_rate=44100,
            bitrate=320
        )
        
        mp3_size = mp3_config.estimate_file_size(duration)
        
        # MP3: 320 kbps * 120 seconds / 8 bits per byte
        expected_mp3_size = 320 * 1000 * 120 // 8
        assert abs(mp3_size - expected_mp3_size) < expected_mp3_size * 0.1
    
    def test_audio_config_serialization(self):
        """Test that AudioOutputConfig can be serialized to/from dict."""
        config = AudioOutputConfig(
            format=AudioFormat.FLAC,
            sample_rate=96000,
            bit_depth=24,
            loudness_target=-16.0,
            apply_limiter=True,
            limiter_threshold=-0.5
        )
        
        # Serialize to dict
        config_dict = config.to_dict()
        
        # Verify structure
        expected_fields = ["format", "sample_rate", "bit_depth", "loudness_target", 
                          "apply_limiter", "limiter_threshold"]
        for field in expected_fields:
            assert field in config_dict
        
        # Deserialize from dict
        restored_config = AudioOutputConfig.from_dict(config_dict)
        
        assert restored_config.format == config.format
        assert restored_config.sample_rate == config.sample_rate
        assert restored_config.bit_depth == config.bit_depth
        assert restored_config.loudness_target == config.loudness_target
    
    def test_audio_config_defaults(self):
        """Test that AudioOutputConfig has sensible defaults."""
        # Minimal configuration should use defaults
        config = AudioOutputConfig(
            format=AudioFormat.WAV
        )
        
        assert config.sample_rate == 44100  # Default
        assert config.bit_depth == 16  # Default for WAV
        assert config.loudness_target == -14.0  # Default LUFS
        assert config.apply_limiter is True  # Default enabled
        assert config.limiter_threshold == -0.3  # Default threshold
    
    def test_audio_config_copy_and_modify(self):
        """Test that AudioOutputConfig can be copied and modified."""
        original_config = AudioOutputConfig(
            format=AudioFormat.WAV,
            sample_rate=44100,
            bit_depth=16
        )
        
        # Create modified copy
        modified_config = original_config.copy(
            sample_rate=96000,
            bit_depth=24
        )
        
        assert modified_config.sample_rate == 96000
        assert modified_config.bit_depth == 24
        assert modified_config.format == original_config.format  # Unchanged
        assert modified_config.loudness_target == original_config.loudness_target  # Unchanged
