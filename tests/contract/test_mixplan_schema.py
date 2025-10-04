"""Contract test for valid mix plan schema validation.

This test MUST fail initially (TDD red phase) since MixPlan model is not yet implemented.
"""

import json
from pathlib import Path

import pytest
from jsonschema import validate
from jsonschema.exceptions import ValidationError


@pytest.fixture
def schema():
    """Load the mix plan JSON schema."""
    schema_path = Path(__file__).parents[2] / "src" / "automix" / "schemas" / "mixplan_schema.json"
    with open(schema_path) as f:
        return json.load(f)


@pytest.fixture
def valid_mixplan():
    """Minimal valid mix plan for testing."""
    return {
        "metadata": {
            "version": "1.0.0",
            "created_at": "2025-10-03T12:00:00Z",
            "total_duration": 180.0,
            "num_tracks": 1,
        },
        "tracks": [
            {
                "id": "track_001",
                "file_path": "/path/to/song.mp3",
                "title": "Test Song",
                "artist": "Test Artist",
                "duration": 180.0,
                "bpm": 128.0,
                "key": "Am",
                "mode": "minor",
                "energy": 0.75,
                "loudness_lufs": -14.0,
                "analysis": {
                    "start_segment": {
                        "bpm": 128.0,
                        "key": "Am",
                        "energy": 0.75,
                        "spectral_centroid": 2000.0,
                        "spectral_rolloff": 5000.0,
                        "zero_crossing_rate": 0.15,
                        "rms_energy": 0.1,
                        "beat_grid": [0.0, 0.469, 0.938],
                    },
                    "end_segment": {
                        "bpm": 128.0,
                        "key": "Am",
                        "energy": 0.70,
                        "spectral_centroid": 2000.0,
                        "spectral_rolloff": 5000.0,
                        "zero_crossing_rate": 0.15,
                        "rms_energy": 0.1,
                        "beat_grid": [150.0, 150.469, 150.938],
                    },
                },
            }
        ],
        "sequence": [
            {
                "position": 0,
                "track_id": "track_001",
                "start_time": 0.0,
                "cue_in": 0.0,
                "cue_out": 180.0,
                "target_loudness": -14.0,
            }
        ],
        "transitions": [],
    }


def test_valid_mixplan_passes_schema_validation(schema, valid_mixplan):
    """Test that a valid mix plan passes schema validation."""
    # This should not raise any exceptions
    validate(instance=valid_mixplan, schema=schema)


def test_mixplan_with_multiple_tracks_validates(schema):
    """Test mix plan with multiple tracks and transitions."""
    mixplan = {
        "metadata": {
            "version": "1.0.0",
            "created_at": "2025-10-03T12:00:00Z",
            "total_duration": 360.0,
            "num_tracks": 2,
            "analysis_settings": {
                "segment_duration": 30,
                "min_compatibility": 0.5,
                "algorithm": "greedy",
                "energy_curve": "auto",
            },
        },
        "tracks": [
            {
                "id": "track_001",
                "file_path": "/path/to/song1.mp3",
                "duration": 180.0,
                "bpm": 128.0,
                "key": "Am",
                "mode": "minor",
                "energy": 0.75,
                "loudness_lufs": -14.0,
                "analysis": {
                    "start_segment": {
                        "bpm": 128.0,
                        "key": "Am",
                        "energy": 0.75,
                        "spectral_centroid": 2000.0,
                        "spectral_rolloff": 5000.0,
                        "zero_crossing_rate": 0.15,
                        "rms_energy": 0.1,
                        "beat_grid": [0.0, 0.469],
                    },
                    "end_segment": {
                        "bpm": 128.0,
                        "key": "Am",
                        "energy": 0.70,
                        "spectral_centroid": 2000.0,
                        "spectral_rolloff": 5000.0,
                        "zero_crossing_rate": 0.15,
                        "rms_energy": 0.1,
                        "beat_grid": [150.0, 150.469],
                    },
                },
            },
            {
                "id": "track_002",
                "file_path": "/path/to/song2.mp3",
                "duration": 200.0,
                "bpm": 130.0,
                "key": "C",
                "mode": "major",
                "energy": 0.80,
                "loudness_lufs": -12.0,
                "analysis": {
                    "start_segment": {
                        "bpm": 130.0,
                        "key": "C",
                        "energy": 0.80,
                        "spectral_centroid": 2100.0,
                        "spectral_rolloff": 5200.0,
                        "zero_crossing_rate": 0.16,
                        "rms_energy": 0.12,
                        "beat_grid": [0.0, 0.462],
                    },
                    "end_segment": {
                        "bpm": 130.0,
                        "key": "C",
                        "energy": 0.75,
                        "spectral_centroid": 2100.0,
                        "spectral_rolloff": 5200.0,
                        "zero_crossing_rate": 0.16,
                        "rms_energy": 0.12,
                        "beat_grid": [170.0, 170.462],
                    },
                },
            },
        ],
        "sequence": [
            {
                "position": 0,
                "track_id": "track_001",
                "start_time": 0.0,
                "cue_in": 0.0,
                "cue_out": 180.0,
                "target_loudness": -14.0,
            },
            {
                "position": 1,
                "track_id": "track_002",
                "start_time": 170.0,
                "cue_in": 0.0,
                "cue_out": 200.0,
                "target_loudness": -14.0,
            },
        ],
        "transitions": [
            {
                "from_track": "track_001",
                "to_track": "track_002",
                "type": "BEATMATCH_MIX",
                "compatibility_scores": {
                    "bpm": 0.85,
                    "key": 0.70,
                    "energy": 0.90,
                    "spectral": 0.80,
                    "overall": 0.81,
                },
                "start_time": 170.0,
                "duration": 10.0,
                "parameters": {
                    "crossfade_curve": "equal_power",
                    "beat_align": True,
                    "from_beat_offset": 8.0,
                    "to_beat_offset": 0.0,
                    "volume_automation": [
                        {"time": 0.0, "from_level": 1.0, "to_level": 0.0},
                        {"time": 10.0, "from_level": 0.0, "to_level": 1.0},
                    ],
                },
            }
        ],
    }

    validate(instance=mixplan, schema=schema)


def test_schema_version_format(schema, valid_mixplan):
    """Test that schema version must be in semver format."""
    valid_mixplan["metadata"]["version"] = "invalid"
    with pytest.raises(ValidationError, match="pattern"):
        validate(instance=valid_mixplan, schema=schema)


def test_track_id_pattern(schema, valid_mixplan):
    """Test that track IDs must match the pattern track_NNN."""
    valid_mixplan["tracks"][0]["id"] = "invalid_id"
    valid_mixplan["sequence"][0]["track_id"] = "invalid_id"
    with pytest.raises(ValidationError, match="pattern"):
        validate(instance=valid_mixplan, schema=schema)


def test_energy_range_validation(schema, valid_mixplan):
    """Test that energy values must be in 0-1 range."""
    valid_mixplan["tracks"][0]["energy"] = 1.5
    with pytest.raises(ValidationError, match="maximum"):
        validate(instance=valid_mixplan, schema=schema)


def test_key_pattern_validation(schema, valid_mixplan):
    """Test that key must match valid notation."""
    valid_mixplan["tracks"][0]["key"] = "InvalidKey"
    with pytest.raises(ValidationError, match="pattern"):
        validate(instance=valid_mixplan, schema=schema)


def test_mode_enum_validation(schema, valid_mixplan):
    """Test that mode must be major or minor."""
    valid_mixplan["tracks"][0]["mode"] = "invalid"
    with pytest.raises(ValidationError, match="enum"):
        validate(instance=valid_mixplan, schema=schema)
