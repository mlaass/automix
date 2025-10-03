
# Implementation Plan: AutoMix Planner Module & CLI

**Branch**: `001-automix-planner-module` | **Date**: 2025-10-03 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/home/moritz/workspace/automix/specs/001-automix-planner-module/spec.md`

## Execution Flow (/plan command scope)
```
1. Load feature spec from Input path
   → If not found: ERROR "No feature spec at {path}"
2. Fill Technical Context (scan for NEEDS CLARIFICATION)
   → Detect Project Type from file system structure or context (web=frontend+backend, mobile=app+api)
   → Set Structure Decision based on project type
3. Fill the Constitution Check section based on the content of the constitution document.
4. Evaluate Constitution Check section below
   → If violations exist: Document in Complexity Tracking
   → If no justification possible: ERROR "Simplify approach first"
   → Update Progress Tracking: Initial Constitution Check
5. Execute Phase 0 → research.md
   → If NEEDS CLARIFICATION remain: ERROR "Resolve unknowns"
6. Execute Phase 1 → contracts, data-model.md, quickstart.md, agent-specific template file (e.g., `CLAUDE.md` for Claude Code, `.github/copilot-instructions.md` for GitHub Copilot, `GEMINI.md` for Gemini CLI, `QWEN.md` for Qwen Code, or `AGENTS.md` for all other agents).
7. Re-evaluate Constitution Check section
   → If new violations: Refactor design, return to Phase 1
   → Update Progress Tracking: Post-Design Constitution Check
8. Plan Phase 2 → Describe task generation approach (DO NOT create tasks.md)
9. STOP - Ready for /tasks command
```

**IMPORTANT**: The /plan command STOPS at step 7. Phases 2-4 are executed by other commands:
- Phase 2: /tasks command creates tasks.md
- Phase 3-4: Implementation execution (manual or via tools)

## Summary

The AutoMix Planner is a Python library and CLI tool that analyzes audio files to extract musical characteristics (BPM, key, energy, spectral features), calculates compatibility between song pairs, determines optimal sequencing using configurable algorithms (greedy/graph/energy-based), classifies transition types (GRADUAL_BLEND, BEATMATCH_MIX, ENERGY_TRANSITION, SHARP_CUT), and generates a detailed JSON mix plan with timing parameters and transition specifications. The CLI follows text I/O protocols, supports caching for performance, and provides verbose logging for observability.

## Clarifications Applied

The following clarifications from `/clarify` session (2025-10-03) have been incorporated:

1. **Performance Targets**: Analysis must complete in <30-40s per 3-minute track
2. **Scalability**: System handles 30-100 tracks optimally; no hard limit but no performance guarantees beyond 100
3. **Cache Retention**: Cached analysis retained indefinitely until manually cleared by user
4. **Sequence Quality**: "Optimal" defined as best-effort/subjective quality (algorithm-dependent)
5. **Security**: No file path restrictions; system trusts user-provided paths

These clarifications are reflected in the Technical Context, Functional Requirements (spec.md FR-021, FR-022), and design decisions throughout this plan.

## Technical Context
**Language/Version**: Python 3.11+
**Primary Dependencies**: librosa (audio analysis), soundfile (I/O), numpy/scipy (numerical), pyloudnorm (loudness normalization)
**Storage**: File-based (JSON mix plans, indefinite cache retention for analysis results)
**Testing**: pytest (unit/integration/contract tests), pytest-cov (coverage)
**Target Platform**: Cross-platform (Linux, macOS, Windows) - headless CLI environment
**Project Type**: Single library project with CLI interface
**Performance Goals**: <30-40s analysis per 3-minute track (clarified), best-effort sequencing performance
**Constraints**: Must work offline, no GUI dependencies, streaming audio processing to handle large files, no file path validation
**Scale/Scope**: Typical 30-100 tracks per mix (performance guaranteed), no hard limit but no guarantees beyond 100 tracks

## Constitution Check
*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**✅ I. Library-First Architecture**
- Planner is a standalone library (`automix` package)
- Self-contained with clear API boundaries
- Independently testable without renderer module
- Single responsibility: audio analysis → mix plan generation

**✅ II. CLI-First Interface**
- `automix-plan` CLI exposes all library functionality
- Text I/O: arguments/stdin → stdout (JSON), errors → stderr
- Output mix plan JSON can pipe to future `automix-render`
- Zero GUI dependencies, works in headless environments

**✅ III. Test-Driven Development (NON-NEGOTIABLE)**
- TDD mandatory: tests written first, approved, fail, then implement
- Contract tests for JSON schema validation
- Integration tests for full workflow scenarios
- Red-Green-Refactor cycle enforced

**✅ IV. Integration & Contract Testing**
- Contract tests for mix plan JSON schema (ensure renderer compatibility)
- Integration tests for analysis → sequencing → plan generation
- Schema validation for all data structures (Track, Transition, MixPlan)
- Error handling for file I/O, format detection, analysis failures

**✅ V. Observability Through Text**
- Structured logging (INFO/WARNING/ERROR/DEBUG)
- CLI verbose mode for detailed analysis values
- Decision traceability: compatibility scores, transition classification rationale
- Progress updates during analysis and sequencing

**✅ VI. Semantic Versioning & Breaking Changes**
- Mix plan JSON includes version field
- MAJOR bump for schema changes that break renderer compatibility
- MINOR bump for new optional features
- Version detection in contract tests

**✅ VII. Simplicity & YAGNI**
- Phase 1 MVP: Implement greedy sequencing only (defer graph optimization)
- No premature optimization (measure first)
- Simple transition classifier using rules (defer ML-based improvements)
- File-based caching before considering database complexity

**Gate Status**: ✅ PASS - No constitutional violations

## Project Structure

### Documentation (this feature)
```
specs/[###-feature]/
├── plan.md              # This file (/plan command output)
├── research.md          # Phase 0 output (/plan command)
├── data-model.md        # Phase 1 output (/plan command)
├── quickstart.md        # Phase 1 output (/plan command)
├── contracts/           # Phase 1 output (/plan command)
└── tasks.md             # Phase 2 output (/tasks command - NOT created by /plan)
```

### Source Code (repository root)
```
src/automix/
├── __init__.py              # Package exports
├── py.typed                 # Type hints marker
├── analysis/                # Audio Analysis Engine (FR-001, FR-002)
│   ├── __init__.py
│   ├── analyzer.py          # Main Analyzer class
│   ├── features.py          # Feature extraction (BPM, key, energy, spectral)
│   └── beats.py             # Beat grid generation
├── sequencing/              # Sequencing Engine (FR-004)
│   ├── __init__.py
│   ├── sequencer.py         # Main Sequencer class
│   ├── greedy.py            # Greedy algorithm (MVP)
│   ├── compatibility.py     # Compatibility scoring (FR-003)
│   └── energy_curve.py      # Energy trajectory optimization
├── transitions/             # Transition Classifier (FR-005)
│   ├── __init__.py
│   ├── classifier.py        # TransitionClassifier
│   └── types.py             # Transition type enums/dataclasses
├── models/                  # Data Models (Key Entities from spec)
│   ├── __init__.py
│   ├── track.py             # Track entity
│   ├── analysis.py          # AudioAnalysis entity
│   ├── sequence.py          # Sequence entity
│   ├── transition.py        # Transition entity
│   └── mixplan.py           # MixPlan entity + JSON schema
├── cli/                     # CLI Interface (FR-008)
│   ├── __init__.py
│   └── plan.py              # automix-plan entry point
└── utils/                   # Utilities
    ├── __init__.py
    ├── cache.py             # Analysis caching (FR-011)
    ├── logging_config.py    # Logging setup (FR-012, FR-020)
    └── validation.py        # Schema validation (FR-017)

tests/
├── __init__.py
├── contract/                # Contract tests (mix plan schema)
│   ├── test_mixplan_schema.py
│   ├── test_track_schema.py
│   └── test_transition_schema.py
├── integration/             # End-to-end workflow tests
│   ├── test_full_workflow.py
│   ├── test_analyze_only.py
│   ├── test_caching.py
│   └── test_cli.py
└── unit/                    # Unit tests for each module
    ├── test_analyzer.py
    ├── test_features.py
    ├── test_compatibility.py
    ├── test_sequencer.py
    └── test_classifier.py
```

**Structure Decision**: Single library project structure. This is a standalone Python package with clear module separation by responsibility: analysis (audio processing), sequencing (ordering algorithms), transitions (classification logic), models (data structures), cli (user interface), and utils (cross-cutting concerns). Test organization mirrors constitutional testing hierarchy: contract → integration → unit.

## Phase 0: Outline & Research
1. **Extract unknowns from Technical Context** above:
   - For each NEEDS CLARIFICATION → research task
   - For each dependency → best practices task
   - For each integration → patterns task

2. **Generate and dispatch research agents**:
   ```
   For each unknown in Technical Context:
     Task: "Research {unknown} for {feature context}"
   For each technology choice:
     Task: "Find best practices for {tech} in {domain}"
   ```

3. **Consolidate findings** in `research.md` using format:
   - Decision: [what was chosen]
   - Rationale: [why chosen]
   - Alternatives considered: [what else evaluated]

**Output**: research.md with all NEEDS CLARIFICATION resolved

## Phase 1: Design & Contracts
*Prerequisites: research.md complete*

1. **Extract entities from feature spec** → `data-model.md`:
   - Entity name, fields, relationships
   - Validation rules from requirements
   - State transitions if applicable

2. **Generate API contracts** from functional requirements:
   - For each user action → endpoint
   - Use standard REST/GraphQL patterns
   - Output OpenAPI/GraphQL schema to `/contracts/`

3. **Generate contract tests** from contracts:
   - One test file per endpoint
   - Assert request/response schemas
   - Tests must fail (no implementation yet)

4. **Extract test scenarios** from user stories:
   - Each story → integration test scenario
   - Quickstart test = story validation steps

5. **Update agent file incrementally** (O(1) operation):
   - Run `.specify/scripts/bash/update-agent-context.sh windsurf`
     **IMPORTANT**: Execute it exactly as specified above. Do not add or remove any arguments.
   - If exists: Add only NEW tech from current plan
   - Preserve manual additions between markers
   - Update recent changes (keep last 3)
   - Keep under 150 lines for token efficiency
   - Output to repository root

**Output**: data-model.md, /contracts/*, failing tests, quickstart.md, agent-specific file

## Phase 2: Task Planning Approach
*This section describes what the /tasks command will do - DO NOT execute during /plan*

**Task Generation Strategy**:

1. **From Contracts** (`contracts/mixplan_schema.json`):
   - Contract test: Validate valid mix plan → `tests/contract/test_mixplan_schema.py` [P]
   - Contract test: Reject invalid mix plans → `tests/contract/test_invalid_mixplan.py` [P]
   - Contract test: Track entity schema → `tests/contract/test_track_schema.py` [P]
   - Contract test: Transition entity schema → `tests/contract/test_transition_schema.py` [P]

2. **From Data Model** (`data-model.md`):
   - Model: Track entity → `src/automix/models/track.py` [P]
   - Model: AudioAnalysis entity → `src/automix/models/analysis.py` [P]
   - Model: Sequence entity → `src/automix/models/sequence.py` [P]
   - Model: Transition entity → `src/automix/models/transition.py` [P]
   - Model: MixPlan entity + validation → `src/automix/models/mixplan.py` [P]

3. **From Quickstart Scenarios** (`quickstart.md`):
   - Integration test: Scenario 1 (basic workflow) → `tests/integration/test_full_workflow.py`
   - Integration test: Scenario 3 (analyze-only) → `tests/integration/test_analyze_only.py`
   - Integration test: Scenario 6 (caching) → `tests/integration/test_caching.py`
   - Integration test: Scenario 2, 7, 8, 9 (CLI) → `tests/integration/test_cli.py`
   - Integration test: Edge cases → `tests/integration/test_edge_cases.py`

4. **From Functional Requirements** (FR-001 through FR-020):
   - Core analysis: Audio analyzer → `src/automix/analysis/analyzer.py`
   - Core analysis: Feature extraction → `src/automix/analysis/features.py`
   - Core analysis: Beat grid generation → `src/automix/analysis/beats.py`
   - Compatibility scoring → `src/automix/sequencing/compatibility.py`
   - Greedy sequencer → `src/automix/sequencing/greedy.py`
   - Transition classifier → `src/automix/transitions/classifier.py`
   - CLI implementation → `src/automix/cli/plan.py`
   - Utilities: Caching → `src/automix/utils/cache.py`
   - Utilities: Logging → `src/automix/utils/logging_config.py`
   - Utilities: Validation → `src/automix/utils/validation.py`

5. **Unit Tests** (one per implementation module):
   - ~10 unit test files covering analysis, sequencing, transitions, models

**Ordering Strategy**:
- **Phase 3.1**: Setup (project structure, dependencies) - 2-3 tasks
- **Phase 3.2**: Contract Tests (must fail initially) - 4 tasks [P]
- **Phase 3.3**: Data Models (entities, JSON serialization) - 5 tasks [P]
- **Phase 3.4**: Core Implementation:
  - Analysis engine (3 files) [P]
  - Sequencing (2 files) [P]
  - Transitions (2 files) [P]
  - Utilities (3 files) [P]
- **Phase 3.5**: CLI Implementation (1 file)
- **Phase 3.6**: Integration Tests (5 files) [P]
- **Phase 3.7**: Unit Tests (10 files) [P]
- **Phase 3.8**: Polish (documentation, refactoring)

**Dependencies**:
- Contract tests before models (TDD)
- Models before services (dependency)
- Services before CLI (dependency)
- CLI before integration tests (needs working CLI)
- All implementation before unit tests

**Estimated Output**: ~45-50 numbered, ordered tasks in tasks.md

**IMPORTANT**: This phase is executed by the /tasks command, NOT by /plan

## Phase 3+: Future Implementation
*These phases are beyond the scope of the /plan command*

**Phase 3**: Task execution (/tasks command creates tasks.md)  
**Phase 4**: Implementation (execute tasks.md following constitutional principles)  
**Phase 5**: Validation (run tests, execute quickstart.md, performance validation)

## Complexity Tracking
*Fill ONLY if Constitution Check has violations that must be justified*

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |


## Progress Tracking
*This checklist is updated during execution flow*

**Phase Status**:
- [x] Phase 0: Research complete (/plan command)
- [x] Phase 1: Design complete (/plan command)
- [x] Phase 2: Task planning complete (/plan command - describe approach only)
- [ ] Phase 3: Tasks generated (/tasks command)
- [ ] Phase 4: Implementation complete
- [ ] Phase 5: Validation passed

**Gate Status**:
- [x] Initial Constitution Check: PASS
- [x] Post-Design Constitution Check: PASS
- [x] All NEEDS CLARIFICATION resolved
- [x] Complexity deviations documented (N/A - no violations)

**Artifacts Generated**:
- [x] plan.md (this file)
- [x] research.md
- [x] data-model.md
- [x] contracts/mixplan_schema.json
- [x] contracts/README.md
- [x] quickstart.md

---
*Based on Constitution v1.0.0 - See `/memory/constitution.md`*
