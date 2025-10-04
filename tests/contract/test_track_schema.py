"""Contract test for Track entity schema validation.

Validates the track portion of the mix plan against the JSON schema.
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
def valid_track():
    """Valid track entity for testing."""
    return {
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


def test_valid_track_passes_validation(schema, valid_track):
    """Test that a valid track entity passes validation."""
    # Validate against the track definition in schema with full schema context for $ref resolution
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    validate(instance=valid_track, schema=track_schema)


def test_track_without_id_rejected(schema, valid_track):
    """Test that track without ID is rejected."""
    del valid_track["id"]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_track, schema=track_schema)


def test_track_without_file_path_rejected(schema, valid_track):
    """Test that track without file_path is rejected."""
    del valid_track["file_path"]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_track, schema=track_schema)


def test_track_without_duration_rejected(schema, valid_track):
    """Test that track without duration is rejected."""
    del valid_track["duration"]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_track, schema=track_schema)


def test_track_without_bpm_rejected(schema, valid_track):
    """Test that track without BPM is rejected."""
    del valid_track["bpm"]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_track, schema=track_schema)


def test_track_without_key_rejected(schema, valid_track):
    """Test that track without key is rejected."""
    del valid_track["key"]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_track, schema=track_schema)


def test_track_without_mode_rejected(schema, valid_track):
    """Test that track without mode is rejected."""
    del valid_track["mode"]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_track, schema=track_schema)


def test_track_without_energy_rejected(schema, valid_track):
    """Test that track without energy is rejected."""
    del valid_track["energy"]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_track, schema=track_schema)


def test_track_without_analysis_rejected(schema, valid_track):
    """Test that track without analysis is rejected."""
    del valid_track["analysis"]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_track, schema=track_schema)


def test_track_id_pattern_validation(schema, valid_track):
    """Test that track ID must match pattern track_NNN."""
    valid_track["id"] = "invalid_format"
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="pattern"):
        validate(instance=valid_track, schema=track_schema)


def test_track_energy_range_validation(schema, valid_track):
    """Test that energy must be in 0-1 range."""
    valid_track["energy"] = 1.5
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="maximum"):
        validate(instance=valid_track, schema=track_schema)

    valid_track["energy"] = -0.1
    with pytest.raises(ValidationError, match="minimum"):
        validate(instance=valid_track, schema=track_schema)


def test_track_key_pattern_validation(schema, valid_track):
    """Test that key must match valid notation."""
    invalid_keys = ["InvalidKey", "H", "Am#", "Zmin"]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}

    for invalid_key in invalid_keys:
        valid_track["key"] = invalid_key
        with pytest.raises(ValidationError, match="pattern"):
            validate(instance=valid_track, schema=track_schema)


def test_valid_key_patterns(schema, valid_track):
    """Test various valid key notations."""
    valid_keys = ["A", "Am", "C#", "Db", "Gmaj", "Ebmin", "F#m"]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}

    for key in valid_keys:
        valid_track["key"] = key
        validate(instance=valid_track, schema=track_schema)


def test_track_mode_enum_validation(schema, valid_track):
    """Test that mode must be major or minor."""
    valid_track["mode"] = "invalid_mode"
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="enum"):
        validate(instance=valid_track, schema=track_schema)


def test_segment_features_validation(schema, valid_track):
    """Test that segment features must have all required fields."""
    del valid_track["analysis"]["start_segment"]["beat_grid"]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_track, schema=track_schema)


def test_beat_grid_must_be_array(schema, valid_track):
    """Test that beat_grid must be an array."""
    valid_track["analysis"]["start_segment"]["beat_grid"] = "not_an_array"
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="type"):
        validate(instance=valid_track, schema=track_schema)


def test_beat_grid_values_must_be_positive(schema, valid_track):
    """Test that beat_grid values must be non-negative."""
    valid_track["analysis"]["start_segment"]["beat_grid"] = [0.0, -1.0, 2.0]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="minimum"):
        validate(instance=valid_track, schema=track_schema)


def test_title_and_artist_are_optional(schema, valid_track):
    """Test that title and artist fields are optional."""
    del valid_track["title"]
    del valid_track["artist"]
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    validate(instance=valid_track, schema=track_schema)


def test_title_max_length_validation(schema, valid_track):
    """Test that title has maximum length of 200 chars."""
    valid_track["title"] = "x" * 201
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="maxLength"):
        validate(instance=valid_track, schema=track_schema)


def test_artist_max_length_validation(schema, valid_track):
    """Test that artist has maximum length of 200 chars."""
    valid_track["artist"] = "x" * 201
    track_schema = {**schema["definitions"]["track"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="maxLength"):
        validate(instance=valid_track, schema=track_schema)
