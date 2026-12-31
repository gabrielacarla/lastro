# ADR 002 | PostgreSQL as the Primary Persistence Layer

`ARCHITECTURAL DECISION` | `ACCEPTED` | `VERSION 0.1`

## Context

Lastro needs to relate observations, assets, decisions, occurrences, investigations, vulnerabilities, and evidence. It must also preserve original data from different sources and enforce specific integrity constraints.

## Decision

Use PostgreSQL as the primary database, SQLAlchemy as the ORM, and Alembic for migrations. Original data from imported records may be stored in JSONB, with separate normalized fields for comparison.

## Consequences

- Relational relationships and constraints to protect historical records
- Transaction support for decisions that change associations
- JSONB to preserve variable source structures
- Need to test PostgreSQL-specific features against PostgreSQL itself
- No additional database will be introduced in the first version

<sub>LASTRO | TECHNICAL DOCUMENTATION | ARCHITECTURAL DECISIONS | 0.1</sub>