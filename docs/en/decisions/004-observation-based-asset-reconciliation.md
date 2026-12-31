# ADR 004 | Observation-Based Asset Reconciliation

`ARCHITECTURAL DECISION` | `ACCEPTED` | `VERSION 0.3`

## Context

Different sources may describe the same device using divergent attributes. Identifying an asset solely by IP address or hostname may merge distinct devices or separate observations of the same device.

It is also necessary to distinguish an automated matching assessment from a decision confirmed by an analyst, while preserving the history of associations.

## Decision

Treat each incoming record as an independent observation. Evaluate matches using multiple attributes and separate automated classification from human decision-making.

The automated assessment will be recorded separately from the analyst's decision. Its expected classifications are confirmed, probable, and conflicting matches. Each assessment must preserve the analyzed observation, candidate asset, and specific candidate observation used in the comparison.

The analyst's decision may remain pending, be confirmed, or be rejected. An observation may remain without a confirmed association.

The search for candidate observations must consider only associations confirmed through human decisions that are still active. Previous automated assessments will not be used as evidence for new searches.

Superseded decisions must remain in the history without continuing to be considered active associations.

## Consequences

- IP address and hostname alone do not determine identity
- Original and normalized values will be preserved
- Automated assessments and human decisions will have separate records
- Corrected decisions will retain their history
- An observation cannot have more than one active confirmed association
- Automated assessments will not be treated as facts or human decisions
- Matching criteria must be validated using representative data
- Observation comparison and automated assessment generation are integrated into CSV import for valid observations that meet the matching criteria

<sub>LASTRO | TECHNICAL DOCUMENTATION | ARCHITECTURAL DECISIONS | 0.3</sub>