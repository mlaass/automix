"""Contract test for Transition entity schema validation.

Validates transition parameters against the JSON schema.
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
def valid_transition():
    """Valid transition entity for testing."""
    return {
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


def test_valid_transition_passes_validation(schema, valid_transition):
    """Test that a valid transition entity passes validation."""
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    validate(instance=valid_transition, schema=transition_schema)


def test_all_transition_types_are_valid(schema):
    """Test that all defined transition types validate."""
    transition_types = ["GRADUAL_BLEND", "BEATMATCH_MIX", "ENERGY_TRANSITION", "SHARP_CUT"]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}

    for trans_type in transition_types:
        transition = {
            "from_track": "track_001",
            "to_track": "track_002",
            "type": trans_type,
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
        validate(instance=transition, schema=transition_schema)


def test_transition_without_from_track_rejected(schema, valid_transition):
    """Test that transition without from_track is rejected."""
    del valid_transition["from_track"]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_transition, schema=transition_schema)


def test_transition_without_to_track_rejected(schema, valid_transition):
    """Test that transition without to_track is rejected."""
    del valid_transition["to_track"]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_transition, schema=transition_schema)


def test_transition_without_type_rejected(schema, valid_transition):
    """Test that transition without type is rejected."""
    del valid_transition["type"]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_transition, schema=transition_schema)


def test_transition_without_compatibility_scores_rejected(schema, valid_transition):
    """Test that transition without compatibility_scores is rejected."""
    del valid_transition["compatibility_scores"]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_transition, schema=transition_schema)


def test_transition_without_parameters_rejected(schema, valid_transition):
    """Test that transition without parameters is rejected."""
    del valid_transition["parameters"]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_transition, schema=transition_schema)


def test_invalid_transition_type_rejected(schema, valid_transition):
    """Test that invalid transition type is rejected."""
    valid_transition["type"] = "INVALID_TYPE"
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="enum"):
        validate(instance=valid_transition, schema=transition_schema)


def test_compatibility_scores_must_have_all_fields(schema, valid_transition):
    """Test that compatibility_scores must have all required fields."""
    del valid_transition["compatibility_scores"]["bpm"]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_transition, schema=transition_schema)


def test_compatibility_scores_must_be_in_range(schema, valid_transition):
    """Test that compatibility scores must be 0-1."""
    valid_transition["compatibility_scores"]["bpm"] = 1.5
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="maximum"):
        validate(instance=valid_transition, schema=transition_schema)

    valid_transition["compatibility_scores"]["bpm"] = -0.1
    with pytest.raises(ValidationError, match="minimum"):
        validate(instance=valid_transition, schema=transition_schema)


def test_parameters_must_have_crossfade_curve(schema, valid_transition):
    """Test that parameters must include crossfade_curve."""
    del valid_transition["parameters"]["crossfade_curve"]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_transition, schema=transition_schema)


def test_parameters_must_have_beat_align(schema, valid_transition):
    """Test that parameters must include beat_align."""
    del valid_transition["parameters"]["beat_align"]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_transition, schema=transition_schema)


def test_parameters_must_have_volume_automation(schema, valid_transition):
    """Test that parameters must include volume_automation."""
    del valid_transition["parameters"]["volume_automation"]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_transition, schema=transition_schema)


def test_all_crossfade_curves_are_valid(schema, valid_transition):
    """Test that all defined crossfade curves validate."""
    curves = ["equal_power", "linear", "exponential"]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}

    for curve in curves:
        valid_transition["parameters"]["crossfade_curve"] = curve
        validate(instance=valid_transition, schema=transition_schema)


def test_invalid_crossfade_curve_rejected(schema, valid_transition):
    """Test that invalid crossfade curve is rejected."""
    valid_transition["parameters"]["crossfade_curve"] = "invalid_curve"
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="enum"):
        validate(instance=valid_transition, schema=transition_schema)


def test_beat_align_must_be_boolean(schema, valid_transition):
    """Test that beat_align must be boolean."""
    valid_transition["parameters"]["beat_align"] = "not_a_boolean"
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="type"):
        validate(instance=valid_transition, schema=transition_schema)


def test_volume_automation_must_have_at_least_2_points(schema, valid_transition):
    """Test that volume_automation requires at least 2 points."""
    valid_transition["parameters"]["volume_automation"] = [
        {"time": 0.0, "from_level": 1.0, "to_level": 0.0},
    ]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="minItems"):
        validate(instance=valid_transition, schema=transition_schema)


def test_volume_point_must_have_all_fields(schema, valid_transition):
    """Test that volume points must have time, from_level, to_level."""
    valid_transition["parameters"]["volume_automation"] = [
        {"time": 0.0, "from_level": 1.0},  # Missing to_level
        {"time": 10.0, "from_level": 0.0, "to_level": 1.0},
    ]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="required"):
        validate(instance=valid_transition, schema=transition_schema)


def test_volume_levels_must_be_in_range(schema, valid_transition):
    """Test that volume levels must be 0-1."""
    valid_transition["parameters"]["volume_automation"] = [
        {"time": 0.0, "from_level": 1.5, "to_level": 0.0},
        {"time": 10.0, "from_level": 0.0, "to_level": 1.0},
    ]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="maximum"):
        validate(instance=valid_transition, schema=transition_schema)


def test_transition_with_eq_sweep_validates(schema, valid_transition):
    """Test that transitions with EQ sweep parameters validate."""
    valid_transition["parameters"]["eq_transition"] = {
        "from_highpass": {"start": 20, "end": 500, "curve": "linear"},
        "to_lowpass": {"start": 20000, "end": 500, "curve": "exponential"},
    }
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    validate(instance=valid_transition, schema=transition_schema)


def test_beat_offsets_are_optional(schema, valid_transition):
    """Test that beat offsets are optional fields."""
    del valid_transition["parameters"]["from_beat_offset"]
    del valid_transition["parameters"]["to_beat_offset"]
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    validate(instance=valid_transition, schema=transition_schema)


def test_negative_start_time_rejected(schema, valid_transition):
    """Test that negative start_time is rejected."""
    valid_transition["start_time"] = -1.0
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="minimum"):
        validate(instance=valid_transition, schema=transition_schema)


def test_negative_duration_rejected(schema, valid_transition):
    """Test that negative duration is rejected."""
    valid_transition["duration"] = -1.0
    transition_schema = {**schema["definitions"]["transition"], "definitions": schema["definitions"]}
    with pytest.raises(ValidationError, match="minimum"):
        validate(instance=valid_transition, schema=transition_schema)
