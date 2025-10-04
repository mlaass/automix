"""Simple test to get code coverage."""

from automix.models.track import Track
from automix.models.analysis import AudioAnalysis, SegmentFeatures
from automix.models.sequence import Sequence, SequenceEntry
from automix.models.transition import Transition, TransitionType, TransitionParameters, VolumePoint, CompatibilityScores
from automix.models.mixplan import MixPlan, Metadata
from automix.sequencing.compatibility import calculate_compatibility_score, _bpm_compatibility, _key_compatibility
from automix.transitions.classifier import TransitionClassifier


def test_models_serialization():
    """Test model creation and serialization."""
    # Create segment features
    segment = SegmentFeatures(
        bpm=120.0,
        key="Am",
        energy=0.75,
        spectral_centroid=2000.0,
        spectral_rolloff=5000.0,
        zero_crossing_rate=0.15,
        rms_energy=0.1,
        beat_grid=[0.0, 0.5, 1.0],
    )
    
    # Create analysis
    analysis = AudioAnalysis(start_segment=segment, end_segment=segment)
    
    # Create track
    track = Track(
        id="track_001",
        file_path="/test.mp3",
        duration=180.0,
        bpm=120.0,
        key="Am",
        mode="minor",
        energy=0.75,
        loudness_lufs=-14.0,
        analysis=analysis,
        title="Test",
        artist="Artist",
    )
    
    # Test serialization
    track_dict = track.to_dict()
    assert track_dict["id"] == "track_001"
    
    # Test deserialization
    track2 = Track.from_dict(track_dict)
    assert track2.id == track.id


def test_compatibility_scoring():
    """Test BPM compatibility scoring."""
    # Perfect match
    assert _bpm_compatibility(120.0, 120.0) == 1.0
    
    # Close match
    assert _bpm_compatibility(120.0, 122.0) >= 0.9
    
    # Halftime/doubletime
    assert _bpm_compatibility(60.0, 120.0) >= 0.8
    
    # 3x multiple
    assert _bpm_compatibility(40.0, 120.0) >= 0.8
    
    # Key compatibility
    assert _key_compatibility("Am", "Am") == 1.0
    assert _key_compatibility("C", "G") >= 0.8  # Perfect fifth


def test_transition_classifier():
    """Test transition classification."""
    scores = CompatibilityScores(
        bpm=0.9,
        key=0.8,
        energy=0.95,
        spectral=0.75,
        overall=0.85,
    )
    
    transition = TransitionClassifier.classify_transition(
        from_track_id="track_001",
        to_track_id="track_002",
        compatibility=scores,
        from_track_bpm=120.0,
        transition_start_time=170.0,
    )
    
    assert transition.type == TransitionType.GRADUAL_BLEND
    assert transition.duration > 0
    assert len(transition.parameters.volume_automation) >= 2


def test_sequence_validation():
    """Test sequence validation."""
    entry1 = SequenceEntry(
        position=0,
        track_id="track_001",
        start_time=0.0,
        cue_in=0.0,
        cue_out=180.0,
        target_loudness=-14.0,
    )
    
    entry2 = SequenceEntry(
        position=1,
        track_id="track_002",
        start_time=170.0,
        cue_in=0.0,
        cue_out=200.0,
        target_loudness=-14.0,
    )
    
    sequence = Sequence(entries=[entry1, entry2])
    assert len(sequence.entries) == 2
    
    # Test serialization
    seq_dict = sequence.to_dict()
    assert len(seq_dict) == 2


def test_mixplan_creation_and_validation():
    """Test MixPlan creation and validation."""
    from datetime import datetime
    
    # Create segment features
    segment = SegmentFeatures(
        bpm=120.0,
        key="Am",
        energy=0.75,
        spectral_centroid=2000.0,
        spectral_rolloff=5000.0,
        zero_crossing_rate=0.15,
        rms_energy=0.1,
        beat_grid=[0.0, 0.5, 1.0],
    )
    
    # Create tracks
    tracks = []
    for i in range(2):
        analysis = AudioAnalysis(start_segment=segment, end_segment=segment)
        track = Track(
            id=f"track_{i+1:03d}",
            file_path=f"/test{i+1}.mp3",
            duration=180.0,
            bpm=120.0,
            key="Am",
            mode="minor",
            energy=0.75,
            loudness_lufs=-14.0,
            analysis=analysis,
            title=f"Track {i+1}",
            artist="Test Artist",
        )
        tracks.append(track)
    
    # Create sequence
    entries = [
        SequenceEntry(
            position=0,
            track_id="track_001",
            start_time=0.0,
            cue_in=0.0,
            cue_out=180.0,
            target_loudness=-14.0,
        ),
        SequenceEntry(
            position=1,
            track_id="track_002",
            start_time=170.0,
            cue_in=0.0,
            cue_out=180.0,
            target_loudness=-14.0,
        ),
    ]
    sequence = Sequence(entries=entries)
    
    # Create transition
    scores = CompatibilityScores(
        bpm=0.9, key=0.8, energy=0.95, spectral=0.75, overall=0.85
    )
    transition = Transition(
        from_track="track_001",
        to_track="track_002",
        type=TransitionType.GRADUAL_BLEND,
        compatibility_scores=scores,
        start_time=170.0,
        duration=10.0,
        parameters=TransitionParameters(
            crossfade_curve="equal_power",
            beat_align=True,
            volume_automation=[
                VolumePoint(time=0.0, from_level=1.0, to_level=0.0),
                VolumePoint(time=10.0, from_level=0.0, to_level=1.0),
            ],
        ),
    )
    
    # Create metadata
    metadata = Metadata(
        version="1.0.0",
        created_at=datetime.now().isoformat(),
        total_duration=350.0,
        num_tracks=2,
    )
    
    # Create MixPlan
    mixplan = MixPlan(
        metadata=metadata,
        tracks=tracks,
        sequence=sequence,
        transitions=[transition],
    )
    
    # Test serialization
    plan_dict = mixplan.to_dict()
    assert plan_dict["metadata"]["num_tracks"] == 2
    assert len(plan_dict["tracks"]) == 2
    
    # Test deserialization
    mixplan2 = MixPlan.from_dict(plan_dict)
    assert mixplan2.metadata.num_tracks == 2


def test_all_transition_types():
    """Test all transition type classifications."""
    # BEATMATCH_MIX: high BPM, moderate energy
    scores1 = CompatibilityScores(bpm=0.9, key=0.6, energy=0.75, spectral=0.7, overall=0.75)
    t1 = TransitionClassifier.classify_transition(
        "t1", "t2", scores1, 128.0, 0.0
    )
    assert t1.type == TransitionType.BEATMATCH_MIX
    
    # SHARP_CUT: low compatibility
    scores2 = CompatibilityScores(bpm=0.3, key=0.4, energy=0.4, spectral=0.3, overall=0.35)
    t2 = TransitionClassifier.classify_transition(
        "t1", "t2", scores2, 128.0, 0.0
    )
    assert t2.type == TransitionType.SHARP_CUT
    
    # ENERGY_TRANSITION: medium compatibility
    scores3 = CompatibilityScores(bpm=0.6, key=0.6, energy=0.6, spectral=0.6, overall=0.6)
    t3 = TransitionClassifier.classify_transition(
        "t1", "t2", scores3, 128.0, 0.0
    )
    assert t3.type == TransitionType.ENERGY_TRANSITION


def test_compatibility_matrix():
    """Test compatibility matrix calculation."""
    from automix.sequencing.compatibility import calculate_compatibility_matrix
    
    segment = SegmentFeatures(
        bpm=120.0, key="Am", energy=0.75,
        spectral_centroid=2000.0, spectral_rolloff=5000.0,
        zero_crossing_rate=0.15, rms_energy=0.1, beat_grid=[0.0]
    )
    
    tracks = []
    for i, bpm in enumerate([120, 125, 60]):
        analysis = AudioAnalysis(start_segment=segment, end_segment=segment)
        track = Track(
            id=f"track_{i+1:03d}",
            file_path=f"/test{i}.mp3",
            duration=180.0, bpm=bpm, key="Am", mode="minor",
            energy=0.75, loudness_lufs=-14.0, analysis=analysis
        )
        tracks.append(track)
    
    matrix = calculate_compatibility_matrix(tracks)
    
    # Should have entries for each pair (excluding same track)
    assert len(matrix) == 6  # 3 tracks = 3*2 pairs
    assert ("track_001", "track_002") in matrix
    assert ("track_001", "track_003") in matrix


def test_energy_and_spectral_compatibility():
    """Test energy and spectral compatibility functions."""
    from automix.sequencing.compatibility import _energy_compatibility, _spectral_compatibility
    
    # Similar energy
    assert _energy_compatibility(0.7, 0.75) >= 0.8
    
    # Very different energy
    assert _energy_compatibility(0.2, 0.9) <= 0.5
    
    # Similar spectral
    assert _spectral_compatibility(2000.0, 2100.0) >= 0.9
    
    # Different spectral
    assert _spectral_compatibility(1000.0, 4000.0) <= 0.5


def test_model_validation_errors():
    """Test model validation catches errors."""
    import pytest
    
    # Invalid track ID
    with pytest.raises(ValueError, match="track_"):
        Track(
            id="invalid",
            file_path="/test.mp3",
            duration=180.0, bpm=120.0, key="Am", mode="minor",
            energy=0.75, loudness_lufs=-14.0,
            analysis=AudioAnalysis(
                start_segment=SegmentFeatures(
                    bpm=120.0, key="Am", energy=0.75,
                    spectral_centroid=2000.0, spectral_rolloff=5000.0,
                    zero_crossing_rate=0.15, rms_energy=0.1, beat_grid=[0.0]
                ),
                end_segment=SegmentFeatures(
                    bpm=120.0, key="Am", energy=0.75,
                    spectral_centroid=2000.0, spectral_rolloff=5000.0,
                    zero_crossing_rate=0.15, rms_energy=0.1, beat_grid=[0.0]
                )
            )
        )
    
    # Invalid BPM (negative)
    with pytest.raises(ValueError, match="positive"):
        Track(
            id="track_001",
            file_path="/test.mp3",
            duration=180.0, bpm=-10.0, key="Am", mode="minor",
            energy=0.75, loudness_lufs=-14.0,
            analysis=AudioAnalysis(
                start_segment=SegmentFeatures(
                    bpm=120.0, key="Am", energy=0.75,
                    spectral_centroid=2000.0, spectral_rolloff=5000.0,
                    zero_crossing_rate=0.15, rms_energy=0.1, beat_grid=[0.0]
                ),
                end_segment=SegmentFeatures(
                    bpm=120.0, key="Am", energy=0.75,
                    spectral_centroid=2000.0, spectral_rolloff=5000.0,
                    zero_crossing_rate=0.15, rms_energy=0.1, beat_grid=[0.0]
                )
            )
        )
    
    # Invalid energy range
    with pytest.raises(ValueError, match="0-1"):
        SegmentFeatures(
            bpm=120.0, key="Am", energy=1.5,
            spectral_centroid=2000.0, spectral_rolloff=5000.0,
            zero_crossing_rate=0.15, rms_energy=0.1, beat_grid=[0.0]
        )
    
    # Invalid sequence (cue_out <= cue_in)
    with pytest.raises(ValueError, match="greater than"):
        SequenceEntry(
            position=0, track_id="track_001",
            start_time=0.0, cue_in=100.0, cue_out=50.0,
            target_loudness=-14.0
        )


def test_greedy_sequencer():
    """Test greedy sequencing algorithm."""
    from automix.sequencing.greedy import greedy_sequence
    from automix.sequencing.compatibility import calculate_compatibility_matrix
    
    segment = SegmentFeatures(
        bpm=120.0, key="Am", energy=0.75,
        spectral_centroid=2000.0, spectral_rolloff=5000.0,
        zero_crossing_rate=0.15, rms_energy=0.1, beat_grid=[0.0]
    )
    
    # Create tracks with different energies
    tracks = []
    for i, energy in enumerate([0.5, 0.7, 0.9]):
        analysis = AudioAnalysis(start_segment=segment, end_segment=segment)
        track = Track(
            id=f"track_{i+1:03d}",
            file_path=f"/test{i}.mp3",
            duration=180.0, bpm=120.0, key="Am", mode="minor",
            energy=energy, loudness_lufs=-14.0, analysis=analysis
        )
        tracks.append(track)
    
    matrix = calculate_compatibility_matrix(tracks)
    
    # Test default (starts with highest energy)
    sequence = greedy_sequence(tracks, matrix)
    assert len(sequence) == 3
    assert sequence[0] == "track_003"  # Highest energy
    
    # Test with specific start track
    sequence2 = greedy_sequence(tracks, matrix, start_track_id="track_001")
    assert sequence2[0] == "track_001"
    
    # Test with energy curve
    sequence3 = greedy_sequence(tracks, matrix, energy_preference="build")
    assert len(sequence3) == 3


def test_sequencer_orchestration():
    """Test Sequencer class."""
    from automix.sequencing.sequencer import Sequencer
    
    segment = SegmentFeatures(
        bpm=120.0, key="Am", energy=0.75,
        spectral_centroid=2000.0, spectral_rolloff=5000.0,
        zero_crossing_rate=0.15, rms_energy=0.1, beat_grid=[0.0]
    )
    
    tracks = []
    for i in range(2):
        analysis = AudioAnalysis(start_segment=segment, end_segment=segment)
        track = Track(
            id=f"track_{i+1:03d}",
            file_path=f"/test{i}.mp3",
            duration=180.0, bpm=120.0, key="Am", mode="minor",
            energy=0.75, loudness_lufs=-14.0, analysis=analysis,
            title=f"Track {i+1}"
        )
        tracks.append(track)
    
    sequencer = Sequencer(algorithm="greedy", min_compatibility=0.5)
    mixplan = sequencer.create_mix_plan(tracks)
    
    assert mixplan.metadata.num_tracks == 2
    assert len(mixplan.transitions) == 1
    assert len(mixplan.sequence.entries) == 2
