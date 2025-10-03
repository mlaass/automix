# Mix Plan JSON Schema Contract

This directory contains the JSON Schema specification for the AutoMix Mix Plan format.

## Schema File

**`mixplan_schema.json`** - JSON Schema v7 specification

- Version: 1.0.0
- Validates complete mix plan structure
- Ensures renderer compatibility (FR-017)

## Contract Testing

Contract tests (located in `tests/contract/`) will:

1. **Validate valid mix plans**: Ensure well-formed mix plans pass validation
2. **Reject invalid mix plans**: Ensure malformed data fails validation
3. **Test schema coverage**: Every required field, type constraint, and validation rule
4. **Version compatibility**: Test that version field is checked

## Schema Updates

Per constitutional Semantic Versioning principle (VI):

- **MAJOR** bump: Breaking schema changes (removed fields, incompatible type changes)
- **MINOR** bump: New optional fields
- **PATCH** bump: Documentation, clarifications

All schema changes must:
- Update version field in schema
- Update contract tests
- Document migration path in CHANGELOG
