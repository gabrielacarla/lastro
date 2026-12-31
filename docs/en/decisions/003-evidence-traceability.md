# ADR 003 | Evidence Traceability

`ARCHITECTURAL DECISION` | `ACCEPTED` | `VERSION 0.1`

## Context

An occurrence or decision is only useful when the analyst can trace it back to the records that support it. Copying values into descriptions without preserving their origin creates disconnected evidence and makes it difficult to reconstruct the history.

## Decision

Keep immutable observations as source records and link them to occurrences, decisions, and remediations through explicit references. State changes and corrected decisions will generate their own historical records.

## Consequences

- The origin of evidence remains accessible for consultation
- New collections do not overwrite previous observations
- The model will include association and history tables
- Deletions must respect historical relationships
- Descriptions and notes complement, but do not replace, source references

<sub>LASTRO | TECHNICAL DOCUMENTATION | ARCHITECTURAL DECISIONS | 0.1</sub>