# Tasks: AutoMix Renderer Module and CLI

**Input**: Design documents from `/specs/002-automix-renderer-module/`
**Prerequisites**: plan.md ✅, research.md ✅, data-model.md ✅, contracts/ ✅, quickstart.md ✅

## Format: `[ID] [P?] Description`
- **[P]**: Can run in parallel (different files, no dependencies)
- Include exact file paths in descriptions

## Path Conventions
- **Single project**: `src/automix/render/`, `tests/` at repository root
- Extends existing automix project structure

## Phase 3.1: Setup
- [ ] T001 Create render module structure: `src/automix/render/__init__.py`, `engine.py`, `audio.py`, `video.py`, `metadata.py`, `progress.py`
- [ ] T002 Add render dependencies to pyproject.toml: librosa, soundfile, scipy, pyloudnorm, moviepy, pydub
- [ ] T003 [P] Configure render module imports in `src/automix/render/__init__.py`
- [ ] T004 [P] Create CLI render command structure in `src/automix/cli/render.py`

## Phase 3.2: Tests First (TDD) ⚠️ MUST COMPLETE BEFORE 3.3
**CRITICAL: These tests MUST be written and MUST FAIL before ANY implementation**

### Contract Tests [P]
- [ ] T005 [P] Contract test mix plan JSON schema validation in `tests/contract/test_render_mixplan_schema.py`
- [ ] T006 [P] Contract test CLI argument parsing in `tests/contract/test_render_cli_args.py`
- [ ] T007 [P] Contract test output file formats in `tests/contract/test_render_output_formats.py`
- [ ] T008 [P] Contract test error response formats in `tests/contract/test_render_error_responses.py` - validate against error_formats.json specification

### Data Model Tests [P]
- [ ] T009 [P] RenderJob entity tests in `tests/unit/test_render_job.py`
- [ ] T010 [P] OutputConfig validation tests in `tests/unit/test_output_config.py`
- [ ] T011 [P] AudioOutputConfig tests in `tests/unit/test_audio_output_config.py`
- [ ] T012 [P] VideoOutputConfig tests in `tests/unit/test_video_output_config.py`
- [ ] T013 [P] ProgressTracker tests in `tests/unit/test_progress_tracker.py`
- [ ] T014 [P] Enumeration types tests in `tests/unit/test_render_enums.py`

### Integration Tests [P]
- [ ] T015 [P] Basic audio rendering test in `tests/integration/test_basic_audio_render.py`
- [ ] T016 [P] Video generation test in `tests/integration/test_video_generation.py`
- [ ] T017 [P] Metadata generation test in `tests/integration/test_metadata_generation.py`
- [ ] T018 [P] Error handling test in `tests/integration/test_error_handling.py`
- [ ] T019 [P] Performance validation test in `tests/integration/test_performance_validation.py`

## Phase 3.3: Core Implementation (ONLY after tests are failing)

### Data Models [P]
- [ ] T020 [P] RenderJob entity in `src/automix/models/render.py`
- [ ] T021 [P] OutputConfig classes in `src/automix/models/output.py`
- [ ] T022 [P] ProgressTracker in `src/automix/models/progress.py`
- [ ] T023 [P] Render enumerations in `src/automix/models/enums.py`

### Audio Processing (Sequential - builds on each other)
- [ ] T024 Audio loading and format conversion in `src/automix/render/audio.py` - use soundfile for high-quality I/O, pydub for format compatibility
- [ ] T025 Crossfade algorithm implementation (equal power, curves) in `src/automix/render/audio.py` - use numpy/scipy for mathematical operations
- [ ] T026 Beat alignment with sample accuracy in `src/automix/render/audio.py` - use librosa for beat tracking, numpy for sample-accurate positioning
- [ ] T027 Loudness normalization (LUFS targeting) in `src/automix/render/audio.py` - use pyloudnorm for ITU-R BS.1770-4 compliance
- [ ] T028 EQ transitions (high-pass/low-pass sweeps) in `src/automix/render/audio.py` - use scipy.signal for filter design and application
- [ ] T029 Master limiting and compression in `src/automix/render/audio.py` - use scipy for dynamics processing algorithms
- [ ] T030 Streaming chunk processing in `src/automix/render/audio.py` - use numpy arrays for efficient memory management

### Video Processing (Depends on audio completion)
- [ ] T031 Waveform visualization generation in `src/automix/render/video.py`
- [ ] T032 Spectrum visualization generation in `src/automix/render/video.py`
- [ ] T033 Background video looping and scaling in `src/automix/render/video.py`
- [ ] T034 Image sequence processing in `src/automix/render/video.py`
- [ ] T035 Video composition and synchronization in `src/automix/render/video.py`
- [ ] T036 Video quality profile implementation in `src/automix/render/video.py`

### Metadata and Progress [P]
- [ ] T037 [P] Cue sheet generation in `src/automix/render/metadata.py`
- [ ] T038 [P] Tracklist generation in `src/automix/render/metadata.py`
- [ ] T039 [P] Chapter markers in `src/automix/render/metadata.py`
- [ ] T040 [P] Timestamp file generation in `src/automix/render/metadata.py`
- [ ] T041 [P] Progress tracking and reporting in `src/automix/render/progress.py` - implement 10-second update frequency requirement

### Core Engine (Integrates all components)
- [ ] T042 Core rendering engine in `src/automix/render/engine.py`
- [ ] T043 Sequential rendering orchestration (audio first, then video) in `src/automix/render/engine.py`
- [ ] T044 Error handling and recovery in `src/automix/render/engine.py`

## Phase 3.4: CLI Integration
- [ ] T045 CLI argument parsing and validation in `src/automix/cli/render.py`
- [ ] T046 CLI progress display and logging in `src/automix/cli/render.py` - ensure progress updates every 10 seconds as per PR-004
- [ ] T047 CLI error handling and exit codes in `src/automix/cli/render.py`
- [ ] T048 CLI integration with render engine in `src/automix/cli/render.py`

## Phase 3.5: Integration & Polish
- [ ] T049 End-to-end rendering pipeline test in `tests/integration/test_full_pipeline.py`
- [ ] T050 CLI integration test in `tests/integration/test_cli_integration.py`
- [ ] T051 [P] Audio quality validation tests in `tests/unit/test_audio_quality.py`
- [ ] T052 [P] Performance benchmarking in `tests/performance/test_render_performance.py` - validate render speed >1.0x real-time for <2hr mixes, startup <30s, progress updates every 10s
- [ ] T053 [P] Memory usage validation in `tests/performance/test_memory_usage.py` - ensure 8+ hour mixes stay within memory limits, streaming chunk processing works correctly
- [ ] T054 [P] Update project README with render module in `README.md`
- [ ] T055 [P] Add render examples to documentation in `docs/render_examples.md`

## Dependencies

### Critical Path Dependencies
- **Setup** (T001-T004) → **All Tests** (T005-T019)
- **Tests** (T005-T019) → **Implementation** (T020-T048)
- **Data Models** (T020-T023) → **Audio Processing** (T024-T030)
- **Audio Processing** (T024-T030) → **Video Processing** (T031-T036)
- **Audio + Video** (T024-T036) → **Core Engine** (T042-T044)
- **Core Engine** (T042-T044) → **CLI Integration** (T045-T048)
- **All Implementation** (T020-T048) → **Integration & Polish** (T049-T055)

### Specific Dependencies
- T025 (crossfades) blocks T027 (normalization) - crossfades need to be applied before normalization
- T030 (streaming) blocks T042 (engine) - engine needs streaming capability
- T035 (video sync) blocks T043 (orchestration) - orchestration needs video synchronization
- T042 (engine) blocks T045-T048 (CLI) - CLI needs engine interface

## Parallel Execution Examples

### Phase 3.2: All Contract Tests (T005-T008)
```bash
# Launch contract tests together:
Task: "Contract test mix plan JSON schema validation in tests/contract/test_render_mixplan_schema.py"
Task: "Contract test CLI argument parsing in tests/contract/test_render_cli_args.py"
Task: "Contract test output file formats in tests/contract/test_render_output_formats.py"
Task: "Contract test error response formats in tests/contract/test_render_error_responses.py"
```

### Phase 3.2: All Data Model Tests (T009-T014)
```bash
# Launch data model tests together:
Task: "RenderJob entity tests in tests/unit/test_render_job.py"
Task: "OutputConfig validation tests in tests/unit/test_output_config.py"
Task: "AudioOutputConfig tests in tests/unit/test_audio_output_config.py"
Task: "VideoOutputConfig tests in tests/unit/test_video_output_config.py"
Task: "ProgressTracker tests in tests/unit/test_progress_tracker.py"
Task: "Enumeration types tests in tests/unit/test_render_enums.py"
```

### Phase 3.2: All Integration Tests (T015-T019)
```bash
# Launch integration tests together:
Task: "Basic audio rendering test in tests/integration/test_basic_audio_render.py"
Task: "Video generation test in tests/integration/test_video_generation.py"
Task: "Metadata generation test in tests/integration/test_metadata_generation.py"
Task: "Error handling test in tests/integration/test_error_handling.py"
Task: "Performance validation test in tests/integration/test_performance_validation.py"
```

### Phase 3.3: Data Models (T020-T023)
```bash
# Launch data model implementation together:
Task: "RenderJob entity in src/automix/models/render.py"
Task: "OutputConfig classes in src/automix/models/output.py"
Task: "ProgressTracker in src/automix/models/progress.py"
Task: "Render enumerations in src/automix/models/enums.py"
```

### Phase 3.3: Metadata and Progress (T037-T041)
```bash
# Launch metadata tasks together:
Task: "Cue sheet generation in src/automix/render/metadata.py"
Task: "Tracklist generation in src/automix/render/metadata.py"
Task: "Chapter markers in src/automix/render/metadata.py"
Task: "Timestamp file generation in src/automix/render/metadata.py"
Task: "Progress tracking and reporting in src/automix/render/progress.py"
```

## Validation Checklist
*GATE: Checked before task execution*

- [x] All contracts have corresponding tests (T005-T008)
- [x] All entities have model tasks (T020-T023)
- [x] All tests come before implementation (T005-T019 → T020-T048)
- [x] Parallel tasks truly independent (different files, no shared state)
- [x] Each task specifies exact file path
- [x] No task modifies same file as another [P] task
- [x] TDD order maintained: failing tests first, then implementation
- [x] Constitutional compliance: Library-first, CLI-first, TDD mandatory

## Notes
- **[P] tasks** = different files, no dependencies, can run in parallel
- **Sequential tasks** = same file or logical dependencies, must run in order
- **Verify tests fail** before implementing (red-green-refactor cycle)
- **Commit after each task** for clear development history
- **Audio processing is sequential** - each step builds on the previous
- **Video processing depends on audio** - needs audio data for synchronization
- **Integration tests use existing AudioTestManager** from planner module for consistency
