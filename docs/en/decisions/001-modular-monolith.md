# ADR 001 | Modular Monolith

`ARCHITECTURAL DECISION` | `ACCEPTED` | `VERSION 0.1`

## Context

Lastro will run locally and will have a single user in its first version. Its domain contains distinct modules, but there is currently no need to distribute processing across independent services.

## Decision

Adopt a modular monolith with a FastAPI API. The modules will share the same process and persistence layer while maintaining explicit responsibilities and internal integration points.

## Consequences

- Lower execution and maintenance complexity
- Local transactions for operations involving multiple entities
- Simpler deployment and debugging
- Need to preserve module boundaries to avoid circular dependencies
- Extracting independent services is not part of the initial design

Modularity will be applied to the code, not to the infrastructure.

<sub>LASTRO | TECHNICAL DOCUMENTATION | ARCHITECTURAL DECISIONS | 0.1</sub>