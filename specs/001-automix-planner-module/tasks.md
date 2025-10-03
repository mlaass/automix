# Tasks: AutoMix Planner Module & CLI

**Input**: Design documents from `/home/moritz/workspace/automix/specs/001-automix-planner-module/`
**Prerequisites**: plan.md, research.md, data-model.md, contracts/, quickstart.md

## Format: `[ID] [P?] Description`
- **[P]**: Can run in parallel (different files, no dependencies)
- Include exact file paths in descriptions

## Path Conventions
- Single Python library project
- Source: `src/automix/`
- Tests: `tests/`

---

## Phase 3.1: Setup & Dependencies

- [ ] **T001** Create missing directory structure: `src/automix/models/`, `src/automix/utils/`, `tests/contract/`, `tests/integration/`, `tests/unit/`
- [ ] **T002** Add `jsonschema` to pyproject.toml dev dependencies for schema validation
- [ ] **T003** [P] ~~Create test fixtures directory - will use provided music folder during development~~

---

## Phase 3.2: Contract Tests (TDD) ⚠️ MUST COMPLETE BEFORE 3.3
**CRITICAL: These tests MUST be written and MUST FAIL before ANY implementation**

- [ ] **T004** [P] Contract test: Validate valid mix plan against JSON schema in `tests/contract/test_mixplan_schema.py` (load schema from `specs/001-automix-planner-module/contracts/mixplan_schema.json`, assert valid plan passes)
- [ ] **T005** [P] Contract test: Reject invalid mix plans in `tests/contract/test_invalid_mixplan.py` (test missing required fields, wrong types, constraint violations)
- [ ] **T006** [P] Contract test: Validate Track entity schema in `tests/contract/test_track_schema.py` (validate track portion of mix plan)
- [ ] **T007** [P] Contract test: Validate Transition entity schema in `tests/contract/test_transition_schema.py` (validate transition parameters)

---

## Phase 3.3: Data Models (ONLY after contract tests are failing)

- [ ] **T008** [P] Implement Track model in `src/automix/models/track.py` with dataclass, validation, JSON serialization
- [ ] **T009** [P] Implement AudioAnalysis model in `src/automix/models/analysis.py` with SegmentFeatures, GlobalFeatures dataclasses
- [ ] **T010** [P] Implement Sequence model in `src/automix/models/sequence.py` with SequenceEntry dataclass, validation for ordering/timing
- [ ] **T011** [P] Implement Transition model in `src/automix/models/transition.py` with TransitionType enum, TransitionParameters dataclass
- [ ] **T012** Implement MixPlan model in `src/automix/models/mixplan.py` with schema validation method using jsonschema library

---

## Phase 3.4: Core Analysis Implementation

- [ ] **T013** [P] Implement audio feature extraction in `src/automix/analysis/features.py` (BPM detection with librosa.beat.beat_track, key detection with chroma_cqt, energy/spectral features)
- [ ] **T014** [P] Implement beat grid generation in `src/automix/analysis/beats.py` (precise beat timestamps for segments using librosa.frames_to_time)
- [ ] **T015** Implement Analyzer class in `src/automix/analysis/analyzer.py` (orchestrates features.py and beats.py, handles 30s segment slicing, returns AudioAnalysis model)

---

## Phase 3.5: Sequencing & Compatibility

- [ ] **T016** [P] Implement compatibility scoring in `src/automix/sequencing/compatibility.py` (BPM/key/energy/spectral scoring functions per research.md formulas)
- [ ] **T017** [P] Implement greedy sequencer in `src/automix/sequencing/greedy.py` (best-first algorithm, configurable starting track, respects min compatibility threshold)
- [ ] **T018** [P] Implement energy curve optimizer in `src/automix/sequencing/energy_curve.py` (build/wave/plateau/wind_down trajectory logic)
- [ ] **T019** Implement Sequencer class in `src/automix/sequencing/sequencer.py` (combines compatibility matrix generation, algorithm selection, returns Sequence model)

---

## Phase 3.6: Transition Classification

- [ ] **T020** [P] Define transition types enum in `src/automix/transitions/types.py` (GRADUAL_BLEND, BEATMATCH_MIX, ENERGY_TRANSITION, SHARP_CUT)
- [ ] **T021** Implement TransitionClassifier in `src/automix/transitions/classifier.py` (rule-based classification per research.md decision logic, generates transition parameters)

---

## Phase 3.7: Utilities

- [ ] **T022** [P] Implement file-based caching in `src/automix/utils/cache.py` (SHA-256 file hashing, ~/.automix/cache/ directory, JSON serialization, indefinite retention)
- [ ] **T023** [P] Implement logging configuration in `src/automix/utils/logging_config.py` (setup_logging function, INFO/WARNING/ERROR/DEBUG levels, --verbose flag support)
- [ ] **T024** [P] Implement schema validation in `src/automix/utils/validation.py` (validate_mixplan function using jsonschema, load schema from contracts/)

---

## Phase 3.8: CLI Implementation

- [ ] **T025** Implement main CLI in `src/automix/cli/plan.py` (argparse setup per quickstart.md, coordinate Analyzer → Sequencer → Classifier → MixPlan, write JSON to stdout/file, exit codes, stderr for errors/progress)

---

## Phase 3.9: Integration Tests

- [ ] **T026** [P] Integration test: Basic workflow (Scenario 1) in `tests/integration/test_full_workflow.py` (folder → analysis → sequence → mixplan.json, validate schema)
- [ ] **T027** [P] Integration test: Analyze-only mode (Scenario 3) in `tests/integration/test_analyze_only.py` (--analyze-only flag, verify no sequencing)
- [ ] **T028** [P] Integration test: Caching (Scenario 6) in `tests/integration/test_caching.py` (verify cache hit/miss, performance improvement)
- [ ] **T029** [P] Integration test: CLI options (Scenarios 2,4,5,7) in `tests/integration/test_cli.py` (--verbose, --start-song, --energy-curve, --min-compatibility)
- [ ] **T030** [P] Integration test: Edge cases in `tests/integration/test_edge_cases.py` (short tracks, missing BPM, incompatible tracks, corrupted files per spec.md edge cases)

---

## Phase 3.10: Unit Tests

- [ ] **T031** [P] Unit tests for feature extraction in `tests/unit/test_features.py` (test BPM detection, key detection, spectral features with synthetic audio)
- [ ] **T032** [P] Unit tests for beat grid in `tests/unit/test_beats.py` (verify beat timestamp accuracy)
- [ ] **T033** [P] Unit tests for Analyzer in `tests/unit/test_analyzer.py` (test segment slicing, error handling)
- [ ] **T034** [P] Unit tests for compatibility scoring in `tests/unit/test_compatibility.py` (verify formulas from research.md: BPM delta → score, key circle of fifths)
- [ ] **T035** [P] Unit tests for greedy sequencer in `tests/unit/test_greedy.py` (test starting track selection, best-next selection)
- [ ] **T036** [P] Unit tests for transition classifier in `tests/unit/test_classifier.py` (verify classification rules, parameter generation)
- [ ] **T037** [P] Unit tests for caching in `tests/unit/test_cache.py` (test hash generation, read/write, invalidation)
- [ ] **T038** [P] Unit tests for models in `tests/unit/test_models.py` (Track/AudioAnalysis/Sequence/Transition/MixPlan validation rules)

---

## Phase 3.11: Performance & Polish

- [ ] **T039** [P] Performance test in `tests/integration/test_performance.py` (verify <30-40s per 3min track per FR-021, 30-100 track scale per FR-022)
- [ ] **T040** Copy JSON schema to `src/automix/schemas/mixplan_schema.json` for packaging with library
- [ ] **T041** Update README.md with installation instructions, CLI examples from quickstart.md
- [ ] **T042** Add type hints check: run `uv run mypy src/automix/` and fix any type errors
- [ ] **T043** Run `uv run ruff check .` and fix linting issues
- [ ] **T044** Verify all contract tests pass (T004-T007) and validate against schema
- [ ] **T045** Run full test suite: `uv run pytest tests/ -v` and ensure 100% pass rate

---

## Dependencies

**Critical TDD Dependencies**:
- Contract Tests (T004-T007) MUST complete and FAIL before any implementation (T008+)
- Models (T008-T012) before Services (T013-T021)
- Core implementations (T013-T021) before CLI (T025)
- CLI (T025) before Integration Tests (T026-T030)

**Specific Blockers**:
- T012 (MixPlan model) blocks T025 (CLI needs to create MixPlan)
- T015 (Analyzer) blocks T025 (CLI orchestrates analysis)
- T019 (Sequencer) blocks T025 (CLI orchestrates sequencing)
- T021 (Classifier) blocks T025 (CLI orchestrates classification)
- T024 (validation util) blocks T025 (CLI validates before output)
- T025 (CLI) blocks T026-T030 (integration tests need working CLI)

**No Blockers (can run in parallel)**:
- T001-T003 (setup tasks)
- T004-T007 (contract tests - different files)
- T008-T012 (models - different files, after contract tests)
- T013-T014, T016-T018, T020, T022-T024 (core implementations - different files)
- T026-T030 (integration tests - different files, after CLI)
- T031-T038 (unit tests - different files, after implementations)
- T039, T041-T043 (polish tasks)

---

## Parallel Execution Examples

### Contract Tests (After T003)
```bash
# Run T004-T007 in parallel
pytest tests/contract/test_mixplan_schema.py &
pytest tests/contract/test_invalid_mixplan.py &
pytest tests/contract/test_track_schema.py &
pytest tests/contract/test_transition_schema.py &
wait
```

### Data Models (After contract tests fail)
```bash
# Implement T008-T011 in parallel (different files)
# T012 depends on T008-T011 being complete
```

### Core Implementations (After models)
```bash
# Analysis: T013-T014 in parallel
# Sequencing: T016-T018 in parallel
# Utilities: T022-T024 in parallel
# (T015, T019, T021 are sequential orchestrators)
```

### Integration Tests (After T025 CLI)
```bash
# Run T026-T030 in parallel
pytest tests/integration/test_full_workflow.py &
pytest tests/integration/test_analyze_only.py &
pytest tests/integration/test_caching.py &
pytest tests/integration/test_cli.py &
pytest tests/integration/test_edge_cases.py &
wait
```

### Unit Tests (After implementations)
```bash
# Run T031-T038 in parallel (all different files)
pytest tests/unit/ -v
```

---

## Notes

- **TDD Discipline**: Verify contract tests (T004-T007) FAIL before starting T008
- **Commit Strategy**: Commit after each phase completes (all tests green)
- **Test Fixtures**: T003 creates synthetic audio files (sine waves) for fast, deterministic testing
- **Schema Location**: Contract schema in `specs/` directory, production copy in `src/automix/schemas/`
- **Performance Validation**: T039 ensures FR-021 (<30-40s/track) and FR-022 (30-100 track scale)
- **Type Safety**: T042 enforces Python 3.11+ type hints throughout codebase

---

## Validation Checklist

- [x] All contract tests (T004-T007) come before implementation
- [x] All entities from data-model.md have model tasks (Track, AudioAnalysis, Sequence, Transition, MixPlan)
- [x] All quickstart scenarios have integration tests (Scenarios 1,3,6 explicit, 2,4,5,7 in T029)
- [x] Schema validation implemented (T024, used in T025, tested in T004-T007, T044)
- [x] Performance requirements tested (T039 validates FR-021, FR-022)
- [x] All parallel tasks are independent files
- [x] Dependencies explicitly documented
- [x] File paths specified for each task

**Total Tasks**: 45
**Parallel Tasks**: 31 marked [P]
**Sequential Dependencies**: 14 tasks with explicit blockers
