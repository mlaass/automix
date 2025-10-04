# AutoMix Tests

This directory contains comprehensive tests for the AutoMix project.

## Test Structure

- `test_coverage.py` - Main coverage tests for all modules
- `test_analysis.py` - Comprehensive tests for the analysis module
- `utils/` - Test utilities and helpers
- `contract/` - Contract tests
- `integration/` - Integration tests
- `unit/` - Unit tests

## Audio Testing

The analysis module tests use both synthetic and real audio files:

### Synthetic Audio
- Generated programmatically using `AudioTestManager`
- Creates realistic audio with proper BPM, key, and rhythmic patterns
- No external dependencies or downloads required
- Consistent and reproducible test results

### Test Audio Files
- Audio files are automatically ignored by git (see `.gitignore`)
- Tests will create synthetic audio if no real audio files are available
- For testing with real audio, place MP3/WAV/FLAC files in `tests/test_audio/`

### Usage

```python
from tests.utils import AudioTestManager, create_mock_audio_data

# Create test audio manager
manager = AudioTestManager()

# Create synthetic audio file
audio_file = manager.create_synthetic_audio(
    "test_track.wav", 
    duration=60.0, 
    bpm=120.0
)

# Create mock audio data for direct testing
audio_data, sample_rate = create_mock_audio_data(
    duration=30.0,
    bpm=128.0,
    key_freq=440.0  # A4
)
```

## Coverage Goals

The test suite aims for high coverage across all modules:
- **Analysis module**: 95%+ (audio processing)
- **Models**: 85%+ (data validation)
- **Sequencing**: 80%+ (algorithmic logic)
- **Transitions**: 100% (classification logic)

## Running Tests

```bash
# Run all tests with coverage
uv run pytest --cov=src/automix --cov-report=term-missing

# Run specific test modules
uv run pytest tests/test_analysis.py -v
uv run pytest tests/test_coverage.py -v

# Run with audio file creation
uv run pytest tests/test_analysis.py::TestAnalysisIntegration -v
```
