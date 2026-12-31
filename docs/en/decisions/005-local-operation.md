# ADR 005 | Local Operation

`ARCHITECTURAL DECISION` | `ACCEPTED` | `VERSION 0.1`

## Context

The first version will be used by a single analyst in their own environment. There is no defined need for hosting, remote access, multiple accounts, or managed infrastructure.

## Decision

Run Lastro locally on Windows or Linux, using Docker Compose for the API and PostgreSQL. The interface will run locally during development and consume the REST API.

## Consequences

- No dependency on paid hosting
- Data remains in the local environment
- No authentication or user management in the first version
- External integrations will be complementary and must not prevent the use of local data
- Security and authorization for any scan remain the operator's responsibility

<sub>LASTRO | TECHNICAL DOCUMENTATION | ARCHITECTURAL DECISIONS | 0.1</sub>