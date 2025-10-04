"""Contract test to reject invalid mix plans.

This test ensures the schema properly validates and rejects malformed data.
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
def base_mixplan():
    """Minimal valid mix plan for modification."""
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


def test_missing_metadata_rejected(schema, base_mixplan):
    """Test that mix plan without metadata is rejected."""
    del base_mixplan["metadata"]
    with pytest.raises(ValidationError, match="required"):
        validate(instance=base_mixplan, schema=schema)


def test_missing_tracks_rejected(schema, base_mixplan):
    """Test that mix plan without tracks is rejected."""
    del base_mixplan["tracks"]
    with pytest.raises(ValidationError, match="required"):
        validate(instance=base_mixplan, schema=schema)


def test_missing_sequence_rejected(schema, base_mixplan):
    """Test that mix plan without sequence is rejected."""
    del base_mixplan["sequence"]
    with pytest.raises(ValidationError, match="required"):
        validate(instance=base_mixplan, schema=schema)


def test_missing_transitions_rejected(schema, base_mixplan):
    """Test that mix plan without transitions is rejected."""
    del base_mixplan["transitions"]
    with pytest.raises(ValidationError, match="required"):
        validate(instance=base_mixplan, schema=schema)


def test_empty_tracks_array_rejected(schema, base_mixplan):
    """Test that mix plan with no tracks is rejected."""
    base_mixplan["tracks"] = []
    with pytest.raises(ValidationError, match="minItems"):
        validate(instance=base_mixplan, schema=schema)


def test_empty_sequence_array_rejected(schema, base_mixplan):
    """Test that mix plan with no sequence entries is rejected."""
    base_mixplan["sequence"] = []
    with pytest.raises(ValidationError, match="minItems"):
        validate(instance=base_mixplan, schema=schema)


def test_missing_required_track_field_rejected(schema, base_mixplan):
    """Test that track without required fields is rejected."""
    del base_mixplan["tracks"][0]["bpm"]
    with pytest.raises(ValidationError, match="required"):
        validate(instance=base_mixplan, schema=schema)


def test_missing_required_sequence_field_rejected(schema, base_mixplan):
    """Test that sequence entry without required fields is rejected."""
    del base_mixplan["sequence"][0]["position"]
    with pytest.raises(ValidationError, match="required"):
        validate(instance=base_mixplan, schema=schema)


def test_wrong_type_for_duration_rejected(schema, base_mixplan):
    """Test that non-numeric duration is rejected."""
    base_mixplan["tracks"][0]["duration"] = "not a number"
    with pytest.raises(ValidationError, match="type"):
        validate(instance=base_mixplan, schema=schema)


def test_negative_duration_rejected(schema, base_mixplan):
    """Test that negative duration is rejected."""
    base_mixplan["tracks"][0]["duration"] = -10.0
    with pytest.raises(ValidationError, match="minimum"):
        validate(instance=base_mixplan, schema=schema)


def test_negative_num_tracks_rejected(schema, base_mixplan):
    """Test that negative num_tracks is rejected."""
    base_mixplan["metadata"]["num_tracks"] = -1
    with pytest.raises(ValidationError, match="minimum"):
        validate(instance=base_mixplan, schema=schema)


def test_zero_num_tracks_rejected(schema, base_mixplan):
    """Test that zero num_tracks is rejected."""
    base_mixplan["metadata"]["num_tracks"] = 0
    with pytest.raises(ValidationError, match="minimum"):
        validate(instance=base_mixplan, schema=schema)


def test_invalid_transition_type_rejected(schema, base_mixplan):
    """Test that invalid transition type is rejected."""
    base_mixplan["transitions"] = [
        {
            "from_track": "track_001",
            "to_track": "track_002",
            "type": "INVALID_TYPE",
            "compatibility_scores": {
                "bpm": 0.8,
                "key": 0.7,
                "energy": 0.9,
                "spectral": 0.8,
                "overall": 0.8,
            },
            "start_time": 0.0,
            "duration": 10.0,
            "parameters": {
                "crossfade_curve": "equal_power",
                "beat_align": False,
                "volume_automation": [
                    {"time": 0.0, "from_level": 1.0, "to_level": 0.0},
                    {"time": 10.0, "from_level": 0.0, "to_level": 1.0},
                ],
            },
        }
    ]
    with pytest.raises(ValidationError, match="enum"):
        validate(instance=base_mixplan, schema=schema)


def test_invalid_crossfade_curve_rejected(schema, base_mixplan):
    """Test that invalid crossfade curve is rejected."""
    base_mixplan["transitions"] = [
        {
            "from_track": "track_001",
            "to_track": "track_002",
            "type": "BEATMATCH_MIX",
            "compatibility_scores": {
                "bpm": 0.8,
                "key": 0.7,
                "energy": 0.9,
                "spectral": 0.8,
                "overall": 0.8,
            },
            "start_time": 0.0,
            "duration": 10.0,
            "parameters": {
                "crossfade_curve": "invalid_curve",
                "beat_align": False,
                "volume_automation": [
                    {"time": 0.0, "from_level": 1.0, "to_level": 0.0},
                    {"time": 10.0, "from_level": 0.0, "to_level": 1.0},
                ],
            },
        }
    ]
    with pytest.raises(ValidationError, match="enum"):
        validate(instance=base_mixplan, schema=schema)


def test_compatibility_score_above_1_rejected(schema, base_mixplan):
    """Test that compatibility scores > 1.0 are rejected."""
    base_mixplan["transitions"] = [
        {
            "from_track": "track_001",
            "to_track": "track_002",
            "type": "BEATMATCH_MIX",
            "compatibility_scores": {
                "bpm": 1.5,
                "key": 0.7,
                "energy": 0.9,
                "spectral": 0.8,
                "overall": 0.8,
            },
            "start_time": 0.0,
            "duration": 10.0,
            "parameters": {
                "crossfade_curve": "equal_power",
                "beat_align": False,
                "volume_automation": [
                    {"time": 0.0, "from_level": 1.0, "to_level": 0.0},
                    {"time": 10.0, "from_level": 0.0, "to_level": 1.0},
                ],
            },
        }
    ]
    with pytest.raises(ValidationError, match="maximum"):
        validate(instance=base_mixplan, schema=schema)


def test_compatibility_score_below_0_rejected(schema, base_mixplan):
    """Test that compatibility scores < 0.0 are rejected."""
    base_mixplan["transitions"] = [
        {
            "from_track": "track_001",
            "to_track": "track_002",
            "type": "BEATMATCH_MIX",
            "compatibility_scores": {
                "bpm": -0.5,
                "key": 0.7,
                "energy": 0.9,
                "spectral": 0.8,
                "overall": 0.8,
            },
            "start_time": 0.0,
            "duration": 10.0,
            "parameters": {
                "crossfade_curve": "equal_power",
                "beat_align": False,
                "volume_automation": [
                    {"time": 0.0, "from_level": 1.0, "to_level": 0.0},
                    {"time": 10.0, "from_level": 0.0, "to_level": 1.0},
                ],
            },
        }
    ]
    with pytest.raises(ValidationError, match="minimum"):
        validate(instance=base_mixplan, schema=schema)


def test_volume_automation_less_than_2_points_rejected(schema, base_mixplan):
    """Test that volume automation with < 2 points is rejected."""
    base_mixplan["transitions"] = [
        {
            "from_track": "track_001",
            "to_track": "track_002",
            "type": "BEATMATCH_MIX",
            "compatibility_scores": {
                "bpm": 0.8,
                "key": 0.7,
                "energy": 0.9,
                "spectral": 0.8,
                "overall": 0.8,
            },
            "start_time": 0.0,
            "duration": 10.0,
            "parameters": {
                "crossfade_curve": "equal_power",
                "beat_align": False,
                "volume_automation": [
                    {"time": 0.0, "from_level": 1.0, "to_level": 0.0},
                ],
            },
        }
    ]
    with pytest.raises(ValidationError, match="minItems"):
        validate(instance=base_mixplan, schema=schema)
