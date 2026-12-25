# LASTRO
### Implementation Plan

`DOCUMENTATION` | `IMPLEMENTATION PLAN` | `VERSION 0.4`

---

## 01 | Development order

Development will follow the dependencies between domain areas. The first release does not need to support every format or integration, but it must correctly preserve data provenance and historical relationships from the beginning.

The checkboxes indicate the current implementation status in the back-end. A stage will only be considered complete when all its planned items are implemented and tested.

## 02 | Stages

### Stage 1 | Environment and structure

- [x] Docker Compose configuration
- [x] Local PostgreSQL
- [x] FastAPI application
- [ ] React, TypeScript, and Vite interface
- [x] Back-end test configuration
- [x] Environment variables and configuration examples
- [x] API and database health checks

**Expected outcome:** a reproducible local environment and an executable minimum structure.

**Status:** partial. The back-end and database can run locally. The interface has not yet been started.

### Stage 2 | Persistence and data sources

- [x] SQLAlchemy and Alembic
- [x] Data source models
- [x] Import and scan execution entities
- [x] Initial integrity constraints
- [x] Tests for implemented models and migrations

**Expected outcome:** a persistent foundation ready to receive data with provenance.

**Status:** initial structure complete. The models and migrations support data source registration, imports, and scan executions.

### Stage 3 | Import

- [x] CSV reading for the initial inventory format
- [x] Structure and field validation
- [x] SHA-256 calculation during import
- [x] Preservation of original content during processing
- [x] Normalization of known fields
- [x] Rejection records
- [x] Duplicate file detection using the hash
- [ ] Complete implementation of the distinction between new collections and reimports
- [ ] JSON reading for selected formats
- [ ] Support for additional input formats

**Expected outcome:** reproducible imports, with queryable results and no unintended duplication.

**Status:** partial. Inventory CSV import is implemented, including validation, normalization, preservation of original data, rejection records, and duplicate file detection using the hash. The complete distinction between new collections and reimports, JSON reading, and support for additional formats are still pending.

### Stage 4 | Assets and reconciliation

- [x] Asset and observation models
- [x] Human decision model
- [x] Decision history
- [x] Protection against multiple active confirmed associations
- [x] Automated assessment model
- [x] Comparison between observations using hostname, MAC, and IP
- [x] Classification of confirmed, probable, and conflicting matches
- [x] Recording of matching, divergent, and unavailable attributes
- [x] Search for candidate observations linked to active, human-confirmed decisions
- [x] Tests for comparison, candidate search, and decision integrity
- [x] Automatic assessment generation and persistence
- [x] Integration of reconciliation into the import workflow
- [ ] Decision and decision replacement workflow in the application

**Expected outcome:** the analyst can review suggested associations, inspect evidence, and decide on links without losing previous observations or decisions.

**Status:** partial. The models, comparison, classification, structured recording of attributes, and candidate search are implemented and tested. During CSV import, new valid observations are compared with candidate observations linked to active, human-confirmed decisions. The resulting assessments are persisted in the same transaction as the import and record the candidate observation used, preserving evidence provenance. Hostname and MAC address are the principal identifiers; IP address is complementary, and IP divergences alone do not determine conflicts. The application workflow for decisions and decision replacement remains pending.
### Stage 5 | Findings

- [x] Finding model
- [x] Stable identification keys
- [x] Association of observations as evidence
- [x] `OPEN`, `RESOLVED`, and `DISMISSED` states
- [x] Link to a previous finding in case of recurrence
- [ ] Automatic identification rules
- [ ] Finding creation and updates through the application workflow
- [ ] Transition history

**Expected outcome:** discrepancies can be tracked without generating duplicates on every collection.

**Status:** models and initial constraints implemented. Automatic identification, finding operations, and transition history are still pending.

### Stage 6 | Investigations

- [ ] Investigation creation and updates
- [ ] Finding associations
- [ ] Evidence source lookup
- [ ] History and notes
- [ ] Analysis interface

**Expected outcome:** an investigation allows navigation through the records supporting a conclusion.

**Status:** planned. These entities do not yet have models or migrations in the current back-end.

### Stage 7 | Vulnerabilities and remediation

- [x] Vulnerability model
- [x] Unique identification by CVE when provided
- [x] CVSS score validation
- [x] Occurrence model linked to observations and scan executions
- [ ] Scanner report import
- [ ] Remediation lifecycle
- [ ] Validation evidence and history
- [ ] Additional NVD lookup, if feasible

**Expected outcome:** detections and corrections remain traceable across collections.

**Status:** models, migration, and tests implemented. Scanner data ingestion, remediation, and lookup workflows are still pending. There is no NVD integration at this stage.

### Stage 8 | Review and demonstration

- [x] Automated back-end tests
- [ ] End-to-end workflow integration tests
- [ ] Historical integrity review
- [x] Fictional data identified as demonstration data
- [ ] Comprehensive error handling
- [x] Local execution documentation
- [ ] Visual review and basic accessibility review

**Expected outcome:** a demonstrable release with a complete workflow and known limitations.

**Status:** partial. Automated back-end tests and fictional demonstration data are already available. Full workflow integration, historical integrity review, and the remaining items are still pending.

## 03 | Criteria for moving forward

A stage will not be considered complete merely because a screen, model, or endpoint exists. The corresponding behavior must be tested and comply with the business rules.

Before moving forward with features that depend on reconciliation, the application must demonstrate that it can preserve observations, distinguish reimports from new collections, and maintain historical decisions.

Automated assessments must remain separate from human decisions. A suggested match does not represent a confirmed association, and candidate searches must consider only active, human-confirmed links.

## 04 | Dependencies to resolve

| Topic | Dependency |
|---|---|
| Import | Define the next input formats and their respective mappings |
| Reimport | Define how to distinguish a new collection from a reimport, beyond identifying identical files |
| Reconciliation | Implement and validate complete classification criteria using representative samples |
| Absence | Define how collection scope and coverage will be represented |
| Vulnerabilities | Choose the initial scanner report format |
| NVD | Decide whether, when, and how to query the external source |

## 05 | Outside the first release

Authentication, multiple users, cloud operation, automated remediation, automatic incident response, unspecified direct integrations, and advanced risk prioritization are outside the initial plan.

The order may change when tests with real data reveal new dependencies, but changes must be recorded and reflected in the documentation.

---

<sub>LASTRO | TECHNICAL DOCUMENTATION | IMPLEMENTATION PLAN | 0.4</sub>